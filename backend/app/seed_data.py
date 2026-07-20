"""
Run with:  python -m app.seed_data

Seeds:
  1. Real airport reference records (OurAirports snapshot).
  2. A small, varied set of flights covering every distinct outcome the pipeline
     can reach: resolved via aircraft swap, resolved via repair-in-place (no
     spare aircraft needed), a recovery that helps but still crosses the 3h
     threshold, and one deliberately WITHOUT any recovery option at all so the
     escalation branch in the LangGraph pipeline is genuinely exercised.
"""
import datetime as dt

from app.database import Base, engine, SessionLocal
from app.data_sources.ourairports import load_airport_records
from app import models

FLIGHTS = [
    dict(
        flight_number="MA287", airline_name="Meridian Airways",
        origin_iata="LHR", destination_iata="JFK",
        aircraft_type="Boeing 777-300ER", tail_number="G-MAEH", passenger_count=244,
        status="aerosync_triggered", delay_minutes=120,
        delay_cause_category="air_carrier",
        fault_description="HYD 2B pressure sensor flagged during walk-around, prior to pushback.",
    ),
    dict(
        flight_number="SC552", airline_name="Solace Airlines",
        origin_iata="FRA", destination_iata="SIN",
        aircraft_type="Boeing 787-9", tail_number="D-ABCS", passenger_count=260,
        status="minor_delay", delay_minutes=145,
        delay_cause_category="nas",
        fault_description=None,  # cause is airspace/ATC flow, not a technical fault
    ),
    dict(
        flight_number="SC118", airline_name="Solace Airlines",
        origin_iata="ORY", destination_iata="ATL",
        aircraft_type="Boeing 737 MAX 8", tail_number="F-SCLB", passenger_count=178,
        status="minor_delay", delay_minutes=150,
        delay_cause_category="air_carrier",
        fault_description="Left engine oil pressure fluctuation reported during pushback checks.",
    ),
    dict(
        flight_number="SC275", airline_name="Solace Airlines",
        origin_iata="MUC", destination_iata="ATL",
        aircraft_type="Airbus A320neo", tail_number="D-SCMU", passenger_count=168,
        status="minor_delay", delay_minutes=125,
        delay_cause_category="air_carrier",
        fault_description="Avionics display flickering intermittently in cockpit, reported by crew.",
        # No spare A320neo in the pool at MUC — this can ONLY resolve via repair-in-place
        # (qualified avionics engineer + in-stock part), not an aircraft swap.
    ),
    dict(
        flight_number="NV104", airline_name="Norvana Air",
        origin_iata="AMS", destination_iata="ORD",
        aircraft_type="Airbus A330-300", tail_number="PH-NLA", passenger_count=220,
        status="minor_delay", delay_minutes=25,
        delay_cause_category="late_aircraft",
        fault_description=None,
    ),
    dict(
        flight_number="MA119", airline_name="Meridian Airways",
        origin_iata="LHR", destination_iata="DXB",
        aircraft_type="Airbus A350-900", tail_number="G-MAFA", passenger_count=298,
        status="boarding", delay_minutes=10,
        delay_cause_category=None,
        fault_description=None,
    ),
    dict(
        flight_number="NV220", airline_name="Norvana Air",
        origin_iata="CDG", destination_iata="JFK",
        aircraft_type="Airbus A330-900", tail_number="F-HNVA", passenger_count=232,
        status="on_time", delay_minutes=0,
        delay_cause_category=None,
        fault_description=None,
    ),
]


ENGINEERS = [
    dict(name="J. Okafor", base_iata="LHR", specializations="hydraulic,avionics", available_in_minutes=10),
    dict(name="R. Singh", base_iata="LHR", specializations="engine", available_in_minutes=45),
    dict(name="M. Dupont", base_iata="FRA", specializations="apu,avionics", available_in_minutes=15),
    dict(name="A. Novak", base_iata="AMS", specializations="hydraulic,engine", available_in_minutes=20),
    dict(name="S. Weber", base_iata="MUC", specializations="avionics,hydraulic", available_in_minutes=20),
    # Deliberately no ORY engineer certified on "engine" — some faults genuinely
    # have no repair-in-place option yet, same as some have no spare aircraft.
    # Add one via POST /resources/engineers (or the UI) to make SC118 resolvable.
]

PARTS_INVENTORY = [
    dict(airport_iata="LHR", component="hydraulic", part_number="HYD-2B-SENSOR-04", on_hand=3, lead_time_minutes=240),
    dict(airport_iata="MUC", component="avionics", part_number="AV-DISP-UNIT-19", on_hand=2, lead_time_minutes=150),
    dict(airport_iata="FRA", component="apu", part_number="APU-STARTER-11", on_hand=0, lead_time_minutes=180),
]

SPARE_AIRCRAFT = [
    dict(airport_iata="AMS", aircraft_type="Airbus A330-300", tail_number="PH-NLX",
         substitute_icao24="48590a", available_from_minutes=20, notes="parked spare, adjacent pier"),
    dict(airport_iata="FRA", aircraft_type="Boeing 787-9", tail_number="D-ABPQ",
         substitute_icao24="3c6547", available_from_minutes=35, notes="inbound from maintenance check, available at gate"),
    dict(airport_iata="LHR", aircraft_type="Boeing 777-300ER", tail_number="G-MAEK",
         substitute_icao24="406b21", available_from_minutes=15, notes="released early from an 18:40Z rotation, adjacent stand"),
]


def seed_airports(db):
    records = load_airport_records()
    for rec in records:
        existing = db.get(models.Airport, rec["iata"])
        if existing:
            continue
        db.add(models.Airport(
            iata=rec["iata"], icao=rec["icao"], name=rec["name"],
            municipality=rec["municipality"], country=rec["country"],
            lat=rec["lat"], lon=rec["lon"],
        ))
    db.commit()
    print(f"Airports: {db.query(models.Airport).count()} on file.")


def seed_flights(db):
    now = dt.datetime.now(dt.timezone.utc)
    for i, f in enumerate(FLIGHTS):
        existing = db.query(models.Flight).filter_by(flight_number=f["flight_number"]).first()
        if existing:
            continue
        scheduled = now - dt.timedelta(minutes=f["delay_minutes"]) - dt.timedelta(hours=1)
        db.add(models.Flight(scheduled_departure=scheduled, **f))
    db.commit()
    print(f"Flights: {db.query(models.Flight).count()} on the ops board.")


def seed_resources(db):
    for e in ENGINEERS:
        if db.query(models.Engineer).filter_by(name=e["name"], base_iata=e["base_iata"]).first():
            continue
        db.add(models.Engineer(**e))

    for p in PARTS_INVENTORY:
        if db.query(models.PartInventory).filter_by(airport_iata=p["airport_iata"], component=p["component"]).first():
            continue
        db.add(models.PartInventory(**p))

    for s in SPARE_AIRCRAFT:
        if db.query(models.SpareAircraft).filter_by(airport_iata=s["airport_iata"], aircraft_type=s["aircraft_type"]).first():
            continue
        db.add(models.SpareAircraft(**s))

    db.commit()
    print(
        f"Resources: {db.query(models.Engineer).count()} engineers, "
        f"{db.query(models.PartInventory).count()} part entries, "
        f"{db.query(models.SpareAircraft).count()} spare aircraft."
    )


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_airports(db)
        seed_flights(db)
        seed_resources(db)
    finally:
        db.close()
