from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.data_sources.opensky import OpenSkyClient

router = APIRouter(prefix="/data", tags=["public-data"])


@router.get("/airports", response_model=list[schemas.AirportOut])
def list_airports(db: Session = Depends(get_db)):
    """Real reference data seeded from OurAirports (see data_sources/ourairports.py)."""
    return db.query(models.Airport).all()


@router.get("/opensky/{icao24}")
def live_position(icao24: str):
    """Direct passthrough to the real, public OpenSky Network API for a given aircraft."""
    try:
        state = OpenSkyClient().get_state_by_icao24(icao24)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OpenSky lookup failed: {exc}")
    if not state:
        return {"icao24": icao24, "airborne": False, "detail": "No live state currently reported."}
    return {"icao24": icao24, "airborne": True, **state}
