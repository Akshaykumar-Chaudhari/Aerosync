from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import datetime as dt

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/flights", tags=["flights"])


def _status_for_delay(delay_minutes: int) -> str:
    if delay_minutes >= 120:
        return "aerosync_triggered"
    if delay_minutes > 0:
        return "minor_delay"
    return "on_time"


@router.post("", response_model=schemas.FlightOut, status_code=201)
def create_flight(payload: schemas.FlightCreate, db: Session = Depends(get_db)):
    """Add a new flight to the ops board. Both airports must already exist in
    the `airports` table (see GET /data/airports for valid codes) — this keeps
    distance/compensation-band math grounded in real coordinates rather than
    letting a typo'd airport code silently break the pipeline later."""
    if db.query(models.Flight).filter_by(flight_number=payload.flight_number).first():
        raise HTTPException(status_code=400, detail=f"Flight {payload.flight_number} already exists.")

    for iata in (payload.origin_iata, payload.destination_iata):
        if not db.get(models.Airport, iata):
            raise HTTPException(
                status_code=400,
                detail=f"Unknown airport '{iata}'. Check GET /data/airports for valid codes, or add it there first.",
            )

    flight = models.Flight(
        flight_number=payload.flight_number,
        airline_name=payload.airline_name,
        origin_iata=payload.origin_iata,
        destination_iata=payload.destination_iata,
        aircraft_type=payload.aircraft_type,
        tail_number=payload.tail_number,
        passenger_count=payload.passenger_count,
        delay_minutes=payload.delay_minutes,
        delay_cause_category=payload.delay_cause_category,
        fault_description=payload.fault_description,
        status=_status_for_delay(payload.delay_minutes),
        scheduled_departure=dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=payload.delay_minutes),
    )
    db.add(flight)
    db.commit()
    db.refresh(flight)
    return flight


@router.get("", response_model=list[schemas.FlightOut])
def list_flights(db: Session = Depends(get_db)):
    """Every flight currently on the ops board — any of them can be run through Aerosync."""
    flights = db.query(models.Flight).order_by(models.Flight.scheduled_departure).all()
    return flights


@router.get("/{flight_id}", response_model=schemas.FlightOut)
def get_flight(flight_id: int, db: Session = Depends(get_db)):
    flight = db.get(models.Flight, flight_id)
    if not flight:
        raise HTTPException(status_code=404, detail="Flight not found")
    return flight


@router.get("/{flight_id}/case", response_model=schemas.CaseLogOut)
def get_case(flight_id: int, db: Session = Depends(get_db)):
    case = db.query(models.CaseLog).filter(models.CaseLog.flight_id == flight_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="No Aerosync case has been opened for this flight yet")
    return case


@router.get("/{flight_id}/agent-runs", response_model=list[schemas.AgentRunOut])
def get_agent_runs(flight_id: int, db: Session = Depends(get_db)):
    runs = (
        db.query(models.AgentRun)
        .filter(models.AgentRun.flight_id == flight_id)
        .order_by(models.AgentRun.created_at)
        .all()
    )
    return runs
