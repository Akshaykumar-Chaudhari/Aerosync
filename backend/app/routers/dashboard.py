from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=schemas.DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    total_flights = db.query(models.Flight).count()
    total_cases = db.query(models.CaseLog).count()
    resolved_count = db.query(models.CaseLog).filter(models.CaseLog.status == "resolved").count()
    escalated_count = db.query(models.CaseLog).filter(models.CaseLog.status == "escalated").count()
    open_count = db.query(models.CaseLog).filter(models.CaseLog.status == "open").count()

    total_exposure = db.query(
        func.coalesce(func.sum(models.CaseLog.regulatory_exposure_avoided_gbp), 0.0)
    ).scalar()

    avg_delay = (
        db.query(func.avg(models.CaseLog.final_delay_minutes))
        .filter(models.CaseLog.final_delay_minutes.isnot(None))
        .scalar()
    )

    cause_rows = (
        db.query(models.Flight.delay_cause_category, func.count(models.Flight.id))
        .filter(models.Flight.delay_cause_category.isnot(None))
        .group_by(models.Flight.delay_cause_category)
        .all()
    )

    outcome_rows = (
        db.query(models.CaseLog.status, func.count(models.CaseLog.id))
        .group_by(models.CaseLog.status)
        .all()
    )

    # func.date() truncates a timestamp to a calendar day on both SQLite and
    # PostgreSQL, so this works unmodified against either backend.
    day_rows = (
        db.query(func.date(models.CaseLog.opened_at), func.count(models.CaseLog.id))
        .group_by(func.date(models.CaseLog.opened_at))
        .order_by(func.date(models.CaseLog.opened_at))
        .all()
    )

    recent = (
        db.query(models.CaseLog)
        .order_by(models.CaseLog.opened_at.desc())
        .limit(10)
        .all()
    )
    recent_cases = [
        {
            "case_id": c.case_id,
            "flight_number": c.flight.flight_number if c.flight else None,
            "status": c.status,
            "final_delay_minutes": c.final_delay_minutes,
            "regulatory_exposure_avoided_gbp": c.regulatory_exposure_avoided_gbp,
            "opened_at": c.opened_at,
            "closed_at": c.closed_at,
        }
        for c in recent
    ]

    return schemas.DashboardStats(
        total_flights=total_flights,
        total_cases=total_cases,
        resolved_count=resolved_count,
        escalated_count=escalated_count,
        open_count=open_count,
        total_exposure_avoided_gbp=float(total_exposure or 0.0),
        avg_final_delay_minutes=float(avg_delay) if avg_delay is not None else None,
        delay_cause_breakdown=[{"cause": c, "count": n} for c, n in cause_rows],
        case_outcomes=[{"status": s, "count": n} for s, n in outcome_rows],
        cases_by_day=[{"day": str(d), "count": n} for d, n in day_rows],
        recent_cases=recent_cases,
    )
