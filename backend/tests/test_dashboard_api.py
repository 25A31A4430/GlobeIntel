import os

os.environ["DATA_SCHEDULER_ENABLED"] = "false"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models.economic import EconomicObservation, EconomicSeries
from app.providers.validation import fingerprint


def test_dashboard_api_returns_source_status_and_history(tmp_path):
    engine = create_engine(
        URL.create("sqlite", database=str(tmp_path / "test.db")),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = test_sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with test_sessions() as db:
        db.add(EconomicSeries(
            id="india-cpi",
            name="India CPI inflation",
            geography="India",
            unit="Percent year-over-year",
            frequency="monthly",
            provider="mospi_esankhyiki",
            source_url="https://example.test/cpi",
            expected_interval_days=31,
            freshness_limit_days=62,
            history_classification="monthly",
            availability="available",
        ))
        db.flush()
        db.add(EconomicObservation(
            series_id="india-cpi",
            period="2025-12",
            value=5.2,
            unit="Percent year-over-year",
            provider="mospi_esankhyiki",
            provider_observation_id="CPI:2024:2025:12",
            value_fingerprint=fingerprint(5.2, "Percent year-over-year"),
        ))
        db.commit()

    try:
        response = TestClient(app).get("/api/v1/economic/dashboard")
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

    assert response.status_code == 200
    payload = response.json()
    assert payload["classification"] == "provider-data"
    assert payload["available_count"] == 1
    assert payload["indicators"][0]["id"] == "india-cpi"
    assert payload["indicators"][0]["value"] == 5.2
    assert payload["indicators"][0]["source"] == "mospi_esankhyiki"
    assert payload["indicators"][0]["periods"] == ["2025-12"]
