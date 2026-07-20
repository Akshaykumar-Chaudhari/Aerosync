from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/resources", tags=["resources"])


def _check_airport(db: Session, iata: str):
    if not db.get(models.Airport, iata):
        raise HTTPException(
            status_code=400,
            detail=f"Unknown airport '{iata}'. Check GET /data/airports for valid codes.",
        )


VALID_COMPONENTS = {"hydraulic", "engine", "apu", "avionics"}


# --- Engineers ---------------------------------------------------------------

@router.get("/engineers", response_model=list[schemas.EngineerOut])
def list_engineers(db: Session = Depends(get_db)):
    return db.query(models.Engineer).all()


@router.post("/engineers", response_model=schemas.EngineerOut, status_code=201)
def create_engineer(payload: schemas.EngineerCreate, db: Session = Depends(get_db)):
    _check_airport(db, payload.base_iata)

    tags = [s.strip().lower() for s in payload.specializations.split(",") if s.strip()]
    unknown = set(tags) - VALID_COMPONENTS
    if unknown:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown specialization(s) {sorted(unknown)}. Valid: {sorted(VALID_COMPONENTS)}.",
        )

    engineer = models.Engineer(
        name=payload.name,
        base_iata=payload.base_iata,
        specializations=",".join(tags),
        available_in_minutes=payload.available_in_minutes,
    )
    db.add(engineer)
    db.commit()
    db.refresh(engineer)
    return engineer


# --- Parts inventory -----------------------------------------------------------

@router.get("/parts", response_model=list[schemas.PartInventoryOut])
def list_parts(db: Session = Depends(get_db)):
    return db.query(models.PartInventory).all()


@router.post("/parts", response_model=schemas.PartInventoryOut, status_code=201)
def create_part(payload: schemas.PartInventoryCreate, db: Session = Depends(get_db)):
    _check_airport(db, payload.airport_iata)

    component = payload.component.strip().lower()
    if component not in VALID_COMPONENTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown component '{component}'. Valid: {sorted(VALID_COMPONENTS)}.",
        )

    existing = (
        db.query(models.PartInventory)
        .filter_by(airport_iata=payload.airport_iata, component=component)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"A part entry for {component} at {payload.airport_iata} already exists (id={existing.id}) — update quantities there instead of creating a duplicate.",
        )

    part = models.PartInventory(
        airport_iata=payload.airport_iata,
        component=component,
        part_number=payload.part_number,
        on_hand=payload.on_hand,
        lead_time_minutes=payload.lead_time_minutes,
    )
    db.add(part)
    db.commit()
    db.refresh(part)
    return part


# --- Spare aircraft -----------------------------------------------------------

@router.get("/spare-aircraft", response_model=list[schemas.SpareAircraftOut])
def list_spare_aircraft(db: Session = Depends(get_db)):
    return db.query(models.SpareAircraft).all()


@router.post("/spare-aircraft", response_model=schemas.SpareAircraftOut, status_code=201)
def create_spare_aircraft(payload: schemas.SpareAircraftCreate, db: Session = Depends(get_db)):
    _check_airport(db, payload.airport_iata)

    existing = (
        db.query(models.SpareAircraft)
        .filter_by(airport_iata=payload.airport_iata, aircraft_type=payload.aircraft_type)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"A spare {payload.aircraft_type} at {payload.airport_iata} already exists (id={existing.id}, tail {existing.tail_number}).",
        )

    spare = models.SpareAircraft(**payload.model_dump())
    db.add(spare)
    db.commit()
    db.refresh(spare)
    return spare
