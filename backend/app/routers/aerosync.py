import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.geo import haversine_km, distance_band
from app.agents.graph import get_graph

router = APIRouter(prefix="/aerosync", tags=["aerosync"])


def _build_flight_snapshot(flight: models.Flight) -> dict:
    """Serializes a Flight ORM row (+ its real airport coordinates) into the plain dict
    the LangGraph agents operate on."""
    km = haversine_km(
        flight.origin.lat, flight.origin.lon, flight.destination.lat, flight.destination.lon
    )
    return {
        "flight_number": flight.flight_number,
        "origin_iata": flight.origin_iata,
        "destination_iata": flight.destination_iata,
        "aircraft_type": flight.aircraft_type,
        "tail_number": flight.tail_number,
        "passenger_count": flight.passenger_count,
        "delay_minutes": flight.delay_minutes,
        "fault_description": flight.fault_description,
        "distance_km": round(km, 1),
        "distance_band": distance_band(km),
    }


def _fetch_resource_data(db: Session) -> dict:
    """Pulls the current engineer roster, parts inventory, and spare-aircraft pool
    from the DB into plain dicts/lists — these can be added to at any time via
    POST /resources/*, and every subsequent run picks up the change immediately."""
    engineers = [
        {
            "name": e.name,
            "base_iata": e.base_iata,
            "specializations": e.specializations,
            "specialization_list": e.specialization_list,
            "available_in_minutes": e.available_in_minutes,
        }
        for e in db.query(models.Engineer).all()
    ]
    parts_inventory = [
        {
            "airport_iata": p.airport_iata,
            "component": p.component,
            "part_number": p.part_number,
            "on_hand": p.on_hand,
            "lead_time_minutes": p.lead_time_minutes,
        }
        for p in db.query(models.PartInventory).all()
    ]
    spare_aircraft = [
        {
            "airport_iata": s.airport_iata,
            "aircraft_type": s.aircraft_type,
            "tail_number": s.tail_number,
            "substitute_icao24": s.substitute_icao24,
            "available_from_minutes": s.available_from_minutes,
            "notes": s.notes,
        }
        for s in db.query(models.SpareAircraft).all()
    ]
    return {"engineers": engineers, "parts_inventory": parts_inventory, "spare_aircraft": spare_aircraft}


def _make_case_id(flight: models.Flight) -> str:
    today = dt.datetime.now(dt.timezone.utc).strftime("%m%d")
    return f"{flight.flight_number}-{today}-01"


@router.post("/run/{flight_id}", response_model=schemas.AerosyncRunResponse)
def run_aerosync(flight_id: int, db: Session = Depends(get_db)):
    flight = db.get(models.Flight, flight_id)
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")

    if not flight.is_aerosync_eligible:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Flight {flight.flight_number} is only delayed {flight.delay_minutes} minutes — "
                f"Aerosync engages at the 2-hour (120 minute) mark, per spec."
            ),
        )

    existing_case = db.query(models.CaseLog).filter(models.CaseLog.flight_id == flight.id).first()
    if existing_case and existing_case.status != "open":
        raise HTTPException(status_code=400, detail=f"Case {existing_case.case_id} is already {existing_case.status}.")

    case_id = existing_case.case_id if existing_case else _make_case_id(flight)
    flight.status = "aerosync_triggered"
    db.commit()

    snapshot = _build_flight_snapshot(flight)
    resource_data = _fetch_resource_data(db)
    graph = get_graph()
    result_state = graph.invoke({"flight": snapshot, "case_id": case_id, "resource_data": resource_data})

    # persist every agent's output for auditability
    for agent_name, output_key in [
        ("maintenance", "maintenance_output"),
        ("scheduling", "scheduling_output"),
        ("resource", "resource_output"),
        ("decision_support", "decision_output"),
    ]:
        if output_key in result_state:
            retrieved = result_state.get("retrieved", {}).get(
                {"maintenance": "maintenance", "scheduling": "scheduling",
                 "resource": "resource", "decision_support": "decision"}[agent_name]
            )
            db.add(models.AgentRun(
                flight_id=flight.id,
                case_id=case_id,
                agent_name=agent_name,
                input_summary=f"See prior agent outputs for case {case_id}",
                output_summary=result_state[output_key],
                retrieved_context=str(retrieved) if retrieved else None,
            ))

    final_delay = result_state.get("final_delay_minutes", flight.delay_minutes)
    escalation_required = result_state.get("escalation_required", False)

    flight.delay_minutes = final_delay
    flight.status = "escalated" if escalation_required else "resolved"

    if existing_case:
        case = existing_case
    else:
        case = models.CaseLog(flight_id=flight.id, case_id=case_id)
        db.add(case)

    case.status = "escalated" if escalation_required else "resolved"
    case.closed_at = dt.datetime.now(dt.timezone.utc)
    case.resolution_summary = result_state.get("decision_output")
    case.projected_delay_minutes_unmanaged = flight.delay_minutes + 130 if not escalation_required else None
    case.final_delay_minutes = final_delay
    case.regulatory_exposure_avoided_gbp = result_state.get("regulatory_exposure_avoided_gbp")
    case.escalation_required = escalation_required

    db.commit()
    db.refresh(flight)
    db.refresh(case)

    agent_runs = (
        db.query(models.AgentRun)
        .filter(models.AgentRun.case_id == case_id)
        .order_by(models.AgentRun.created_at)
        .all()
    )

    return schemas.AerosyncRunResponse(flight=flight, case=case, agent_runs=agent_runs)
