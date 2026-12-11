import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models.economic import EconomicObservation, IngestionRun
from app.providers.base import EconomicProvider, ProviderError, ProviderResult
from app.providers.fred import FredProvider
from app.providers.mospi import MospiProvider
from app.providers.validation import fingerprint
from app.providers.world_bank import WorldBankProvider
from app.services.catalog import seed_catalog

logger = logging.getLogger(__name__)


def get_providers() -> list[EconomicProvider]:
    return [MospiProvider(), WorldBankProvider(), FredProvider()]


async def refresh_all() -> dict:
    started_at = datetime.now(timezone.utc)
    results = []
    for provider in get_providers():
        results.append(await _refresh_provider(provider, started_at))
    return {
        "started_at": started_at.isoformat(),
        "providers": results,
        "stored_observations": sum(result["records_stored"] for result in results),
        "status": "success" if all(result["status"] == "success" for result in results) else "partial",
    }


async def _refresh_provider(provider: EconomicProvider, started_at: datetime) -> dict:
    try:
        result = await provider.fetch()
        if result.provider != provider.name:
            raise ProviderError("Provider name did not match the connector registry.")
        stored = _store_result(result, started_at)
        return {
            "provider": provider.name,
            "status": "success",
            "records_received": len(result.observations) + result.missing_values,
            "records_stored": stored,
            "missing_values": result.missing_values,
            "error": None,
        }
    except ProviderError as error:
        _record_run(provider.name, "error", 0, 0, 0, str(error), started_at)
        return {
            "provider": provider.name,
            "status": "error",
            "records_received": 0,
            "records_stored": 0,
            "missing_values": 0,
            "error": str(error),
        }
    except SQLAlchemyError as error:
        _record_run(provider.name, "error", 0, 0, 0, "Database write failed.", started_at)
        return {
            "provider": provider.name,
            "status": "error",
            "records_received": 0,
            "records_stored": 0,
            "missing_values": 0,
            "error": f"Database write failed: {error.__class__.__name__}",
        }


def _store_result(result: ProviderResult, started_at: datetime) -> int:
    db = SessionLocal()
    stored = 0
    try:
        seed_catalog(db)
        for item in result.observations:
            fingerprint_value = fingerprint(item.value, item.unit)
            existing = db.scalar(select(EconomicObservation.id).where(
                EconomicObservation.series_id == item.series_id,
                EconomicObservation.period == item.period,
                EconomicObservation.provider == item.provider,
                EconomicObservation.value_fingerprint == fingerprint_value,
            ))
            if existing is not None:
                continue
            db.add(EconomicObservation(
                series_id=item.series_id,
                period=item.period,
                value=item.value,
                unit=item.unit,
                provider=item.provider,
                provider_observation_id=item.provider_observation_id,
                value_fingerprint=fingerprint_value,
                published_at=item.published_at,
                retrieved_at=datetime.now(timezone.utc),
            ))
            stored += 1
        db.add(IngestionRun(
            provider=result.provider,
            status="success",
            records_received=len(result.observations) + result.missing_values,
            records_stored=stored,
            missing_values=result.missing_values,
            error_message=None,
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
        ))
        db.commit()
        return stored
    except SQLAlchemyError:
        db.rollback()
        raise
    finally:
        db.close()


def _record_run(provider: str, status: str, received: int, stored: int, missing: int, error: str, started_at: datetime) -> None:
    db = SessionLocal()
    try:
        db.add(IngestionRun(
            provider=provider,
            status=status,
            records_received=received,
            records_stored=stored,
            missing_values=missing,
            error_message=error[:1000],
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
        ))
        db.commit()
    except SQLAlchemyError:
        try:
            db.rollback()
        except SQLAlchemyError:
            logger.exception("Could not roll back failed ingestion-run logging for %s.", provider)
        logger.exception("Could not record the failed ingestion run for %s.", provider)
    finally:
        db.close()


def run_scheduled_refresh() -> None:
    asyncio.run(refresh_all())
