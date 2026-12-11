import os
from datetime import datetime, timezone

os.environ["DATA_SCHEDULER_ENABLED"] = "false"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models.economic import EconomicObservation, EconomicSeries
from app.providers.validation import fingerprint


def _client(tmp_path):
    engine = create_engine(
        URL.create("sqlite", database=str(tmp_path / "analysis.db")),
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
    return TestClient(app), test_sessions, engine


def test_trend_api_uses_latest_stored_value_per_period(tmp_path):
    client, test_sessions, engine = _client(tmp_path)
    try:
        with test_sessions() as db:
            db.add_all(
                [
                    EconomicSeries(
                        id="test-cpi",
                        name="Test CPI",
                        geography="India",
                        unit="Percent year-over-year",
                        frequency="monthly",
                        provider="test-provider",
                        source_url="https://example.test/cpi",
                        expected_interval_days=31,
                        freshness_limit_days=62,
                        history_classification="monthly",
                        availability="available",
                    ),
                    EconomicSeries(
                        id="empty-series",
                        name="Empty series",
                        geography="India",
                        unit="Percent",
                        frequency="annual",
                        provider="test-provider",
                        source_url="https://example.test/empty",
                        expected_interval_days=365,
                        freshness_limit_days=550,
                        history_classification="HISTORICAL",
                        availability="available",
                    ),
                ]
            )
            db.flush()
            observations = [
                ("2024-01", 4.0, datetime(2024, 2, 1, tzinfo=timezone.utc)),
                ("2024-02", 5.0, datetime(2024, 3, 1, tzinfo=timezone.utc)),
                ("2024-02", 5.4, datetime(2024, 3, 2, tzinfo=timezone.utc)),
            ]
            for period, value, retrieved_at in observations:
                db.add(
                    EconomicObservation(
                        series_id="test-cpi",
                        period=period,
                        value=value,
                        unit="Percent year-over-year",
                        provider="test-provider",
                        value_fingerprint=fingerprint(value, "Percent year-over-year"),
                        retrieved_at=retrieved_at,
                    )
                )
            db.commit()

        with client:
            response = client.get("/api/v1/analysis/trends?series_id=test-cpi")
            empty_response = client.get("/api/v1/analysis/trends?series_id=empty-series")
            unknown_response = client.get("/api/v1/analysis/trends?series_id=missing")

        assert response.status_code == 200
        payload = response.json()
        assert payload["data_classification"] == "historical-observations"
        assert payload["forecast_included"] is False
        series = payload["series"][0]
        assert [row["period"] for row in series["observations"]] == ["2024-01", "2024-02"]
        assert series["latest_value"] == 5.4
        assert series["trend"]["direction"] == "rising"
        assert abs(series["trend"]["change"] - 1.4) < 1e-8
        assert series["trend"]["change_unit"] == "percentage points"
        assert empty_response.json()["series"][0]["observations"] == []
        assert empty_response.json()["series"][0]["trend"] is None
        assert unknown_response.status_code == 404
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_relationship_api_reports_lagged_association_from_stored_periods(tmp_path):
    client, test_sessions, engine = _client(tmp_path)
    try:
        with test_sessions() as db:
            db.add_all(
                [
                    EconomicSeries(
                        id="alpha",
                        name="Alpha indicator",
                        geography="India",
                        unit="Index points",
                        frequency="annual",
                        provider="test-provider",
                        source_url="https://example.test/alpha",
                        expected_interval_days=365,
                        freshness_limit_days=550,
                        history_classification="HISTORICAL",
                        availability="available",
                    ),
                    EconomicSeries(
                        id="beta",
                        name="Beta indicator",
                        geography="India",
                        unit="Index points",
                        frequency="annual",
                        provider="test-provider",
                        source_url="https://example.test/beta",
                        expected_interval_days=365,
                        freshness_limit_days=550,
                        history_classification="HISTORICAL",
                        availability="available",
                    ),
                    EconomicSeries(
                        id="unsupported",
                        name="Unsupported daily series",
                        geography="India",
                        unit="Index points",
                        frequency="daily",
                        provider="test-provider",
                        source_url="https://example.test/daily",
                        expected_interval_days=1,
                        freshness_limit_days=7,
                        history_classification="HISTORICAL",
                        availability="available",
                    ),
                ]
            )
            db.flush()
            alpha_values = [4, 1, 7, 3, 9, 2, 8, 5, 11, 6]
            beta_values = [100] + alpha_values[:-1]
            for index, (alpha, beta) in enumerate(zip(alpha_values, beta_values, strict=True)):
                period = str(2000 + index)
                for series_id, value in (("alpha", alpha), ("beta", beta)):
                    db.add(
                        EconomicObservation(
                            series_id=series_id,
                            period=period,
                            value=value,
                            unit="Index points",
                            provider="test-provider",
                            value_fingerprint=fingerprint(value, "Index points"),
                            retrieved_at=datetime(2026, 1, 1 + index, tzinfo=timezone.utc),
                        )
                    )
            db.commit()

        with client:
            response = client.get("/api/v1/analysis/relationships?minimum_overlap=8&max_lag=1")
            invalid_response = client.get("/api/v1/analysis/relationships?minimum_overlap=2")

        assert response.status_code == 200
        payload = response.json()
        assert payload["forecast_included"] is False
        assert "Correlation is not causation" in payload["disclaimer"]
        edge = next(item for item in payload["edges"] if item["id"] == "alpha:beta")
        assert edge["lag"] == 1
        assert edge["correlation"] == 1.0
        assert edge["from_id"] == "alpha"
        assert edge["to_id"] == "beta"
        assert edge["overlap_count"] == 9
        assert any(item["id"] == "unsupported" for item in payload["excluded_series"])
        assert invalid_response.status_code == 422
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_global_impact_uses_observations_and_labels_user_input_scenario(tmp_path):
    client, test_sessions, engine = _client(tmp_path)
    try:
        with test_sessions() as db:
            db.add_all(
                [
                    EconomicSeries(
                        id="india-cpi",
                        name="India CPI inflation",
                        geography="India",
                        unit="Percent year-over-year",
                        frequency="monthly",
                        provider="test-provider",
                        source_url="https://example.test/india-cpi",
                        expected_interval_days=31,
                        freshness_limit_days=62,
                        history_classification="monthly",
                        availability="available",
                    ),
                    EconomicSeries(
                        id="brent-oil",
                        name="Brent crude oil spot price",
                        geography="Global",
                        unit="USD per barrel",
                        frequency="daily",
                        provider="test-provider",
                        source_url="https://example.test/brent",
                        expected_interval_days=1,
                        freshness_limit_days=7,
                        history_classification="daily",
                        availability="credentials",
                    ),
                ]
            )
            db.flush()
            db.add(
                EconomicObservation(
                    series_id="india-cpi",
                    period="2025-01",
                    value=4.2,
                    unit="Percent year-over-year",
                    provider="test-provider",
                    value_fingerprint=fingerprint(4.2, "Percent year-over-year"),
                    retrieved_at=datetime(2025, 2, 1, tzinfo=timezone.utc),
                )
            )
            db.commit()

        with client:
            context_response = client.get("/api/v1/analysis/global-impact")
            scenario_response = client.post(
                "/api/v1/analysis/global-impact/scenario",
                json={
                    "scenario_type": "oil_price",
                    "relative_shock_change_percent": 20,
                    "monthly_exposed_spend_inr": 10000,
                    "assumed_pass_through_percent": 50,
                },
            )
            invalid_response = client.post(
                "/api/v1/analysis/global-impact/scenario",
                json={
                    "scenario_type": "oil_price",
                    "relative_shock_change_percent": 600,
                    "monthly_exposed_spend_inr": 10000,
                    "assumed_pass_through_percent": 50,
                },
            )

        assert context_response.status_code == 200
        context = context_response.json()
        assert context["forecast_included"] is False
        india_cpi = next(item for item in context["series"] if item["id"] == "india-cpi")
        assert india_cpi["observations"][0]["value"] == 4.2
        brent = next(item for item in context["series"] if item["id"] == "brent-oil")
        assert brent["observations"] == []

        assert scenario_response.status_code == 200
        scenario = scenario_response.json()
        assert scenario["data_classification"] == "hypothetical-scenario"
        assert scenario["forecast_included"] is False
        assert scenario["additional_monthly_amount_inr"] == 1000
        assert any(
            item["series_id"] == "india-cpi" and item["classification"] == "historical-observation"
            for item in scenario["context_observations"]
        )
        assert "not an observed result" in scenario["disclaimer"]
        assert invalid_response.status_code == 422
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_sector_api_shows_real_sector_values_and_unavailable_categories(tmp_path):
    client, test_sessions, engine = _client(tmp_path)
    try:
        with test_sessions() as db:
            db.add(
                EconomicSeries(
                    id="india-agriculture-growth",
                    name="Agriculture value added growth",
                    geography="India",
                    unit="Percent year-over-year",
                    frequency="annual",
                    provider="world_bank",
                    source_url="https://api.worldbank.org/v2/country/IND/indicator/NV.AGR.TOTL.KD.ZG",
                    expected_interval_days=365,
                    freshness_limit_days=550,
                    history_classification="HISTORICAL",
                    availability="available",
                )
            )
            db.flush()
            db.add(
                EconomicObservation(
                    series_id="india-agriculture-growth",
                    period="2025",
                    value=2.42,
                    unit="Percent year-over-year",
                    provider="world_bank",
                    value_fingerprint=fingerprint(2.42, "Percent year-over-year"),
                    retrieved_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                )
            )
            db.commit()

        with client:
            response = client.get("/api/v1/analysis/sectors")

        assert response.status_code == 200
        payload = response.json()
        assert payload["data_classification"] == "historical-observations"
        assert payload["forecast_included"] is False
        sectors = {item["id"]: item for item in payload["sectors"]}
        assert sectors["agriculture"]["latest_value"] == 2.42
        assert sectors["agriculture"]["latest_period"] == "2025"
        assert sectors["banking"]["availability"] == "unavailable"
        assert sectors["banking"]["observations"] == []
        assert "not substituted" in sectors["banking"]["note"]
        assert sectors["it"]["availability"] == "unavailable"
        assert sectors["energy"]["availability"] == "unavailable"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_time_machine_marks_real_pre_during_and_post_observations(tmp_path):
    client, test_sessions, engine = _client(tmp_path)
    try:
        with test_sessions() as db:
            db.add(
                EconomicSeries(
                    id="india-gdp",
                    name="India GDP growth",
                    geography="India",
                    unit="Percent year-over-year",
                    frequency="annual",
                    provider="world_bank",
                    source_url="https://api.worldbank.org/v2/country/IND/indicator/NY.GDP.MKTP.KD.ZG",
                    expected_interval_days=365,
                    freshness_limit_days=550,
                    history_classification="HISTORICAL",
                    availability="available",
                )
            )
            db.flush()
            for period, value in (("2013", 6.4), ("2016", 8.2), ("2019", 4.1)):
                db.add(
                    EconomicObservation(
                        series_id="india-gdp",
                        period=period,
                        value=value,
                        unit="Percent year-over-year",
                        provider="world_bank",
                        value_fingerprint=fingerprint(value, "Percent year-over-year"),
                        retrieved_at=datetime(int(period) + 1, 1, 1, tzinfo=timezone.utc),
                    )
                )
            db.commit()

        with client:
            response = client.get("/api/v1/analysis/time-machine?event_id=demonetisation")
            unknown_response = client.get("/api/v1/analysis/time-machine?event_id=unknown-event")

        assert response.status_code == 200
        payload = response.json()
        assert payload["forecast_included"] is False
        event = payload["events"][0]
        assert event["start_year"] == 2016
        assert "cannot isolate the November" in event["precision_note"]
        series = event["series"][0]
        assert series["phases"]["before"]["period"] == "2013"
        assert series["phases"]["during"]["period"] == "2016"
        assert series["phases"]["after"]["period"] == "2019"
        assert [row["phase"] for row in series["observations"]] == ["before", "during", "after"]
        assert unknown_response.status_code == 404
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
