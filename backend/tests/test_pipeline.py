"""
These tests verify the *orchestration and business logic* (routing, escalation
branching, distance/compensation math, DB persistence) without requiring a live
Ollama server or internet access to download the embedding model. The LLM and
vector-retrieval calls are monkeypatched to fast, deterministic fakes.

A separate manual smoke test (see README) exercises the real Ollama + Chroma
stack once those services are actually running.
"""
import os
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine, SessionLocal
from app import models, seed_data
import app.main as main_module
from app.database import get_db

import app.agents.maintenance_agent as maint_mod
import app.agents.scheduling_agent as sked_mod
import app.agents.resource_agent as rsrc_mod
import app.agents.decision_agent as dspt_mod


class FakeResponse:
    def __init__(self, content):
        self.content = content


class FakeLLM:
    def invoke(self, messages):
        role, text = messages[-1]
        return FakeResponse(f"[FAKE-LLM RESPONSE, echoing input for test verification]\n{text}")


def fake_get_llm(temperature=None):
    return FakeLLM()


def fake_retrieve_context(query, k=2):
    return [{"title": "Fake Regulation", "text": "fake regulatory text", "source": "fake-source"}]


@pytest.fixture(scope="session", autouse=True)
def _setup_schema():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    try:
        os.remove("test_aerosync.db")
    except OSError:
        pass


@pytest.fixture(autouse=True)
def _patch_agents(monkeypatch):
    """Every agent module imported `get_llm` / `retrieve_context` by name, so each
    module's own namespace must be patched (patching the source module isn't enough)."""
    for mod in (maint_mod, sked_mod, rsrc_mod, dspt_mod):
        monkeypatch.setattr(mod, "get_llm", fake_get_llm)
        monkeypatch.setattr(mod, "retrieve_context", fake_retrieve_context)
    monkeypatch.setattr(main_module, "ingest_regulations", lambda force=False: 0)


@pytest.fixture()
def db_session():
    session = SessionLocal()
    # clean slate per test so eligibility / escalation assertions are deterministic
    for table in (models.AgentRun, models.CaseLog, models.Flight,
                  models.Engineer, models.PartInventory, models.SpareAircraft, models.Airport):
        session.query(table).delete()
    session.commit()
    seed_data.seed_airports(session)
    seed_data.seed_flights(session)
    seed_data.seed_resources(session)
    yield session
    session.close()


@pytest.fixture()
def client(db_session):
    def _override():
        yield db_session

    main_module.app.dependency_overrides[get_db] = _override
    yield TestClient(main_module.app)
    main_module.app.dependency_overrides.clear()


def _flight_id_by_number(client, number):
    flights = client.get("/flights").json()
    match = [f for f in flights if f["flight_number"] == number]
    assert match, f"seed flight {number} not found"
    return match[0]["id"]


def test_list_flights_returns_the_whole_seeded_board(client):
    resp = client.get("/flights")
    assert resp.status_code == 200
    numbers = {f["flight_number"] for f in resp.json()}
    assert {"MA287", "SC552", "SC118", "SC275", "NV104", "MA119", "NV220"}.issubset(numbers)


def test_ineligible_flight_is_rejected_not_hardcoded_to_one_case(client):
    """NV104 is only delayed 25 minutes — must be rejected regardless of it being
    a totally different flight/route than the original single-flight demo."""
    fid = _flight_id_by_number(client, "NV104")
    resp = client.post(f"/aerosync/run/{fid}")
    assert resp.status_code == 400
    assert "2-hour" in resp.json()["detail"]


def test_scheduling_picks_the_faster_of_swap_vs_repair(client):
    """MA287: 120 min delay, LHR/777-300ER has BOTH a spare (projected 175 min)
    AND a qualified hydraulics engineer + in-stock part (projected 160 min).
    The faster option — repair — should win, not swap-by-default."""
    fid = _flight_id_by_number(client, "MA287")
    resp = client.post(f"/aerosync/run/{fid}")
    assert resp.status_code == 200
    body = resp.json()

    assert body["case"]["status"] == "resolved"
    assert body["case"]["escalation_required"] is False
    assert body["case"]["final_delay_minutes"] == 160
    assert body["case"]["regulatory_exposure_avoided_gbp"] == 520 * 244
    assert [r["agent_name"] for r in body["agent_runs"]] == [
        "maintenance", "scheduling", "resource", "decision_support",
    ]


def test_repair_in_place_resolves_with_no_spare_aircraft_available(client):
    """SC275: 125 min delay, MUC/A320neo has NO spare in the pool at all, but DOES
    have a qualified avionics engineer and an in-stock part -> repair-in-place is
    the only option, and it should still resolve the case (not escalate) with
    Resource actually running to verify the engineer/part."""
    fid = _flight_id_by_number(client, "SC275")
    resp = client.post(f"/aerosync/run/{fid}")
    assert resp.status_code == 200
    body = resp.json()

    assert body["case"]["status"] == "resolved"
    assert body["case"]["escalation_required"] is False
    assert body["case"]["final_delay_minutes"] == 175  # 125 + 20 (engineer) + 0 (in stock) + 30
    assert [r["agent_name"] for r in body["agent_runs"]] == [
        "maintenance", "scheduling", "resource", "decision_support",
    ]
    resource_run = next(r for r in body["agent_runs"] if r["agent_name"] == "resource")
    assert "S. Weber" in resource_run["output_summary"] or "AV-DISP-UNIT-19" in resource_run["output_summary"] \
        or "MRO check" in resource_run["output_summary"]


def test_eligible_flight_with_no_recovery_escalates_and_skips_resource(client):
    """SC118: 150 min delay, ORY/737 MAX 8 has NO spare in the pool, and no
    engineer on the roster is certified for engine faults at ORY -> Scheduling
    must flag escalation, and the graph should skip straight past Resource."""
    fid = _flight_id_by_number(client, "SC118")
    resp = client.post(f"/aerosync/run/{fid}")
    assert resp.status_code == 200
    body = resp.json()

    assert body["case"]["status"] == "escalated"
    assert body["case"]["escalation_required"] is True
    assert [r["agent_name"] for r in body["agent_runs"]] == [
        "maintenance", "scheduling", "decision_support",
    ]


def test_adding_engineer_and_part_turns_a_previously_escalating_flight_resolvable(client):
    """This is the exact gap a user would hit: SC118 escalates today because no
    engineer/part exists for an engine fault at ORY. Adding both through the
    platform (not editing Python) should make the SAME flight resolve on its
    next run — no code change, no restart."""
    # confirm the baseline: escalates as above
    fid = _flight_id_by_number(client, "SC118")
    first = client.post(f"/aerosync/run/{fid}")
    assert first.json()["case"]["status"] == "escalated"

    # add the missing resources through the real API
    eng_resp = client.post("/resources/engineers", json={
        "name": "L. Fabre", "base_iata": "ORY", "specializations": "engine", "available_in_minutes": 25,
    })
    assert eng_resp.status_code == 201

    part_resp = client.post("/resources/parts", json={
        "airport_iata": "ORY", "component": "engine", "part_number": "ENG-OILP-07",
        "on_hand": 1, "lead_time_minutes": 200,
    })
    assert part_resp.status_code == 201

    # add a fresh flight with the same fault profile (SC118's case is already closed)
    flight_resp = client.post("/flights", json={
        "flight_number": "SC119",
        "airline_name": "Solace Airlines",
        "origin_iata": "ORY",
        "destination_iata": "ATL",
        "aircraft_type": "Boeing 737 MAX 8",
        "tail_number": "F-SCLC",
        "passenger_count": 178,
        "delay_minutes": 150,
        "delay_cause_category": "air_carrier",
        "fault_description": "Left engine oil pressure fluctuation reported during pushback checks.",
    })
    assert flight_resp.status_code == 201
    new_fid = flight_resp.json()["id"]

    second = client.post(f"/aerosync/run/{new_fid}")
    assert second.status_code == 200
    body = second.json()
    assert body["case"]["status"] == "resolved"
    assert body["case"]["escalation_required"] is False
    assert body["case"]["final_delay_minutes"] == 150 + 25 + 0 + 30  # engineer + in-stock part + fixed install
    assert [r["agent_name"] for r in body["agent_runs"]] == [
        "maintenance", "scheduling", "resource", "decision_support",
    ]


def test_can_list_and_add_spare_aircraft_through_the_api(client):
    resp = client.get("/resources/spare-aircraft")
    assert resp.status_code == 200
    assert len(resp.json()) == 3  # seeded AMS/FRA/LHR spares

    create = client.post("/resources/spare-aircraft", json={
        "airport_iata": "MUC", "aircraft_type": "Airbus A320neo", "tail_number": "D-SCMV",
        "available_from_minutes": 25, "notes": "test spare",
    })
    assert create.status_code == 201
    assert len(client.get("/resources/spare-aircraft").json()) == 4


def test_adding_engineer_with_invalid_specialization_is_rejected(client):
    resp = client.post("/resources/engineers", json={
        "name": "Test Engineer", "base_iata": "LHR", "specializations": "warp-drive",
    })
    assert resp.status_code == 400


def test_recovery_found_but_insufficient_still_resolves_without_avoiding_cost(client):
    """SC552: 145 min delay, FRA/787-9 HAS a spare, but the projected fix (220 min)
    still crosses the 3h line — a realistic case where the fix helps operationally
    but does not avoid compensation liability."""
    fid = _flight_id_by_number(client, "SC552")
    resp = client.post(f"/aerosync/run/{fid}")
    assert resp.status_code == 200
    body = resp.json()

    assert body["case"]["status"] == "resolved"
    assert body["case"]["escalation_required"] is False
    assert body["case"]["final_delay_minutes"] == 220
    assert body["case"]["regulatory_exposure_avoided_gbp"] is None


def test_rerunning_an_already_closed_case_is_rejected(client):
    fid = _flight_id_by_number(client, "MA287")
    first = client.post(f"/aerosync/run/{fid}")
    assert first.status_code == 200
    second = client.post(f"/aerosync/run/{fid}")
    assert second.status_code == 400


def test_can_add_a_new_flight_through_the_api(client):
    """This is the gap the platform was missing: flights shouldn't only come
    from the seed script."""
    resp = client.post("/flights", json={
        "flight_number": "TE999",
        "airline_name": "Testline Airways",
        "origin_iata": "LHR",
        "destination_iata": "ATL",
        "aircraft_type": "Airbus A321neo",
        "tail_number": "G-TEST1",
        "passenger_count": 190,
        "delay_minutes": 130,
        "delay_cause_category": "air_carrier",
        "fault_description": "APU fault reported at gate.",
    })
    assert resp.status_code == 201
    body = resp.json()
    assert body["flight_number"] == "TE999"
    assert body["is_aerosync_eligible"] is True
    assert body["status"] == "aerosync_triggered"

    # it should now actually show up on the board and be runnable
    listed = client.get("/flights").json()
    assert any(f["flight_number"] == "TE999" for f in listed)


def test_adding_a_duplicate_flight_number_is_rejected(client):
    resp = client.post("/flights", json={
        "flight_number": "MA287",  # already exists from seed data
        "airline_name": "Testline Airways",
        "origin_iata": "LHR",
        "destination_iata": "ATL",
        "aircraft_type": "Airbus A321neo",
        "tail_number": "G-TEST2",
        "passenger_count": 190,
        "delay_minutes": 10,
    })
    assert resp.status_code == 400


def test_adding_a_flight_with_unknown_airport_is_rejected(client):
    resp = client.post("/flights", json={
        "flight_number": "TE888",
        "airline_name": "Testline Airways",
        "origin_iata": "ZZZ",  # not seeded
        "destination_iata": "ATL",
        "aircraft_type": "Airbus A321neo",
        "tail_number": "G-TEST3",
        "passenger_count": 190,
        "delay_minutes": 10,
    })
    assert resp.status_code == 400


def test_dashboard_stats_reflects_real_aggregated_outcomes(client):
    """Run all three distinct-outcome flights, then confirm the dashboard's
    numbers are genuinely computed from the resulting case rows, not static."""
    for number in ("MA287", "SC552", "SC118"):
        fid = _flight_id_by_number(client, number)
        assert client.post(f"/aerosync/run/{fid}").status_code == 200

    resp = client.get("/dashboard/stats")
    assert resp.status_code == 200
    body = resp.json()

    assert body["total_flights"] == 7
    assert body["total_cases"] == 3
    assert body["resolved_count"] == 2   # MA287 + SC552
    assert body["escalated_count"] == 1  # SC118
    assert body["open_count"] == 0
    assert body["total_exposure_avoided_gbp"] == 520 * 244  # only MA287 avoided compensation
    assert len(body["recent_cases"]) == 3
    assert {row["cause"] for row in body["delay_cause_breakdown"]} >= {"air_carrier", "nas"}
    assert {row["status"] for row in body["case_outcomes"]} == {"resolved", "escalated"}
    assert sum(row["count"] for row in body["cases_by_day"]) == 3


def test_dashboard_stats_before_any_cases_run(client):
    """Dashboard should return real zeroed-out stats, not error, on a fresh board."""
    resp = client.get("/dashboard/stats")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_flights"] == 7
    assert body["total_cases"] == 0
    assert body["total_exposure_avoided_gbp"] == 0.0
    assert body["recent_cases"] == []
