import hmac
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.date import DateTrigger
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, select, text
from sqlalchemy.orm import Session

from app.core.config import (
    DATA_SCHEDULER_ENABLED,
    ECONOMIC_CORS_ORIGINS,
    INGESTION_API_TOKEN,
)
from app.database import Base, SessionLocal, engine, get_db
from app.api.analysis import router as analysis_router
from app.api.personal import router as personal_router
from app.models.economic import EconomicObservation, EconomicSeries, IngestionRun
from app.models.user import Budget, Expense, User
from app.services.catalog import seed_catalog
from app.services.ingestion import refresh_all, run_scheduled_refresh
from app.services.status import status_for

scheduler = BackgroundScheduler(timezone="UTC")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_catalog(db)
    if DATA_SCHEDULER_ENABLED:
        scheduler.add_job(run_scheduled_refresh, DateTrigger(run_date=datetime.now(timezone.utc)), id="startup-refresh", replace_existing=True)
        scheduler.add_job(run_scheduled_refresh, "cron", hour=2, minute=0, id="daily-refresh", replace_existing=True)
        scheduler.start()
    try:
        yield
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


app = FastAPI(title="GlobeIntel Economic Data API", version="1.0.0", lifespan=lifespan)
app.include_router(personal_router)
app.include_router(analysis_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ECONOMIC_CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


def _latest_run(db: Session, provider: str) -> IngestionRun | None:
    return db.scalar(
        select(IngestionRun)
        .where(IngestionRun.provider == provider)
        .order_by(desc(IngestionRun.started_at))
        .limit(1)
    )


def _latest_observation(db: Session, series_id: str) -> EconomicObservation | None:
    return db.scalar(
        select(EconomicObservation)
        .where(EconomicObservation.series_id == series_id)
        .order_by(desc(EconomicObservation.period), desc(EconomicObservation.retrieved_at))
        .limit(1)
    )


def _series_response(db: Session, series: EconomicSeries) -> dict:
    latest = _latest_observation(db, series.id)
    latest_run = _latest_run(db, series.provider)
    status, status_detail = status_for(series, latest, latest_run)
    history_rows = db.scalars(
        select(EconomicObservation)
        .where(EconomicObservation.series_id == series.id)
        .order_by(desc(EconomicObservation.period), desc(EconomicObservation.retrieved_at))
        .limit(24)
    ).all()
    history_rows = list(reversed(history_rows))
    return {
        "id": series.id,
        "label": series.name,
        "geography": series.geography,
        "value": latest.value if latest else None,
        "unit": series.unit,
        "period": latest.period if latest else None,
        "frequency": series.frequency,
        "status": status,
        "status_detail": status_detail,
        "source": series.provider,
        "source_url": series.source_url,
        "source_observation_id": latest.provider_observation_id if latest else None,
        "published_at": latest.published_at.isoformat() if latest and latest.published_at else None,
        "retrieved_at": latest.retrieved_at.isoformat() if latest else None,
        "series": [row.value for row in history_rows],
        "periods": [row.period for row in history_rows],
        "availability": series.availability,
    }


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected", "scheduler_enabled": DATA_SCHEDULER_ENABLED}


@app.get("/api/v1/economic/dashboard")
def economic_dashboard(db: Session = Depends(get_db)):
    series = db.scalars(select(EconomicSeries).order_by(EconomicSeries.id)).all()
    indicators = [_series_response(db, item) for item in series]
    return {
        "classification": "provider-data",
        "disclaimer": "Provider observations are attributed and period-labelled. LIVE is a freshness label, not a guarantee of real-time market data.",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "indicators": indicators,
        "available_count": sum(item["value"] is not None for item in indicators),
        "status_counts": {
            state: sum(item["status"] == state for item in indicators)
            for state in ("LIVE", "HISTORICAL", "STALE", "UNAVAILABLE", "NOT_CONFIGURED")
        },
    }


@app.get("/api/v1/economic/sources")
def economic_sources(db: Session = Depends(get_db)):
    series = db.scalars(select(EconomicSeries).order_by(EconomicSeries.id)).all()
    return {
        "sources": [
            {
                "id": item.id,
                "name": item.name,
                "provider": item.provider,
                "provider_code": item.provider_code,
                "geography": item.geography,
                "frequency": item.frequency,
                "source_url": item.source_url,
                "status": status_for(item, _latest_observation(db, item.id), _latest_run(db, item.provider))[0],
                "availability": item.availability,
                "note": item.availability_note,
                "latest_period": (latest.period if (latest := _latest_observation(db, item.id)) else None),
            }
            for item in series
        ]
    }


@app.get("/api/v1/economic/observations/{series_id}")
def economic_observations(
    series_id: str,
    start: str | None = Query(default=None, pattern=r"^\d{4}(?:-\d{2})?(?:-\d{2})?$"),
    end: str | None = Query(default=None, pattern=r"^\d{4}(?:-\d{2})?(?:-\d{2})?$"),
    limit: int = Query(default=500, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    series = db.get(EconomicSeries, series_id)
    if series is None:
        raise HTTPException(status_code=404, detail="Unknown economic series.")
    query = select(EconomicObservation).where(EconomicObservation.series_id == series_id)
    if start:
        query = query.where(EconomicObservation.period >= start)
    if end:
        query = query.where(EconomicObservation.period <= end)
    rows = db.scalars(query.order_by(EconomicObservation.period, EconomicObservation.retrieved_at).limit(limit)).all()
    latest = _latest_observation(db, series_id)
    status, detail = status_for(series, latest, _latest_run(db, series.provider))
    return {
        "series_id": series_id,
        "label": series.name,
        "unit": series.unit,
        "frequency": series.frequency,
        "status": status,
        "status_detail": detail,
        "source": series.provider,
        "source_url": series.source_url,
        "observations": [
            {
                "period": row.period,
                "value": row.value,
                "unit": row.unit,
                "provider_observation_id": row.provider_observation_id,
                "published_at": row.published_at.isoformat() if row.published_at else None,
                "retrieved_at": row.retrieved_at.isoformat(),
            }
            for row in rows
        ],
    }


@app.post("/api/v1/economic/refresh")
async def refresh_economic_data(
    authorization: str | None = Header(default=None),
):
    if not INGESTION_API_TOKEN:
        raise HTTPException(status_code=503, detail="Manual refresh is disabled; configure INGESTION_API_TOKEN.")
    expected = f"Bearer {INGESTION_API_TOKEN}"
    if authorization is None or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Valid ingestion credentials are required.")
    return await refresh_all()
