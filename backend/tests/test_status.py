from datetime import datetime, timezone

from app.models.economic import EconomicObservation, EconomicSeries, IngestionRun
from app.services.status import status_for


def make_series(**overrides):
    fields = {
        "id": "india-cpi",
        "name": "India CPI",
        "geography": "India",
        "unit": "Percent year-over-year",
        "frequency": "monthly",
        "provider": "mospi_esankhyiki",
        "source_url": "https://example.test/cpi",
        "expected_interval_days": 31,
        "freshness_limit_days": 62,
        "history_classification": "monthly",
        "availability": "available",
    }
    return EconomicSeries(**(fields | overrides))


def make_observation(period):
    return EconomicObservation(
        id=1,
        series_id="india-cpi",
        period=period,
        value=5.2,
        unit="Percent year-over-year",
        provider="mospi_esankhyiki",
        value_fingerprint="fingerprint",
        retrieved_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )


def test_recent_observation_is_labelled_live():
    status, _ = status_for(
        make_series(),
        make_observation("2025-12"),
        None,
        now=datetime(2026, 1, 31, tzinfo=timezone.utc),
    )

    assert status == "LIVE"


def test_old_observation_is_labelled_stale():
    status, _ = status_for(
        make_series(),
        make_observation("2020-01"),
        None,
        now=datetime(2026, 1, 31, tzinfo=timezone.utc),
    )

    assert status == "STALE"


def test_missing_credentials_override_saved_observations():
    status, detail = status_for(
        make_series(availability="credentials"),
        make_observation("2025-12"),
        None,
    )

    assert status == "NOT_CONFIGURED"
    assert "credentials" in detail.lower()


def test_failed_refresh_marks_saved_observation_stale():
    failed_run = IngestionRun(
        provider="mospi_esankhyiki",
        status="error",
        started_at=datetime(2026, 1, 31, tzinfo=timezone.utc),
    )
    status, detail = status_for(
        make_series(),
        make_observation("2025-12"),
        failed_run,
        now=datetime(2026, 1, 31, tzinfo=timezone.utc),
    )

    assert status == "STALE"
    assert "refresh failed" in detail.lower()
