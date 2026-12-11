import math
import re
from itertools import combinations
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.economic import EconomicObservation, EconomicSeries, IngestionRun
from app.services.status import status_for

router = APIRouter(prefix="/api/v1/analysis", tags=["economic analysis"])
_MAX_HISTORY_ROWS = 5000
_PERIOD_PATTERN = re.compile(r"^(\d{4})(?:-(\d{2}))?$")
_IMPACT_SERIES_IDS = (
    "brent-oil",
    "us-fed-rate",
    "usd-inr",
    "global-cpi",
    "global-gdp",
    "india-cpi",
    "india-cpi-annual",
    "india-gdp",
)
_SECTOR_DEFINITIONS = (
    {
        "id": "agriculture",
        "label": "Agriculture",
        "series_id": "india-agriculture-growth",
        "note": "World Bank agriculture, forestry, and fishing value-added growth; this is a broad annual national-account measure.",
    },
    {
        "id": "banking",
        "label": "Banking",
        "series_id": None,
        "note": "No banking-specific observations are stored. The broad services aggregate is not substituted.",
    },
    {
        "id": "it",
        "label": "Information technology",
        "series_id": None,
        "note": "No IT-specific observations are stored. The broad services aggregate is not substituted.",
    },
    {
        "id": "manufacturing",
        "label": "Manufacturing",
        "series_id": "india-manufacturing-growth",
        "note": "World Bank manufacturing value-added growth; annual national-account measure.",
    },
    {
        "id": "energy",
        "label": "Energy",
        "series_id": None,
        "note": "No energy-sector output or price series is stored.",
    },
    {
        "id": "industry",
        "label": "Industry and construction",
        "series_id": "india-industry-growth",
        "note": "World Bank industry value-added growth, including construction; this aggregate overlaps manufacturing.",
    },
    {
        "id": "services",
        "label": "Services",
        "series_id": "india-services-growth",
        "note": "World Bank services value-added growth; this broad aggregate does not isolate banking or IT.",
    },
)
_TIME_MACHINE_SERIES_IDS = ("global-cpi", "global-gdp", "india-cpi-annual", "india-gdp")
_HISTORICAL_EVENTS = (
    {
        "id": "global-financial-crisis",
        "label": "Global financial crisis",
        "start_year": 2008,
        "end_year": 2009,
        "description": "Explore annual global and India growth and inflation observations around the 2008–2009 financial crisis.",
        "precision_note": "Annual observations describe calendar years; they do not isolate individual crisis months.",
    },
    {
        "id": "demonetisation",
        "label": "India demonetisation",
        "start_year": 2016,
        "end_year": 2016,
        "description": "Explore annual India and global observations around the demonetisation announcement in November 2016.",
        "precision_note": "Annual 2016 data cover the full calendar year and cannot isolate the November announcement or establish its effect.",
    },
    {
        "id": "covid-disruption",
        "label": "COVID-19 disruption",
        "start_year": 2020,
        "end_year": 2021,
        "description": "Explore annual observations through the COVID-19 economic disruption and subsequent recorded years.",
        "precision_note": "Annual observations are broad calendar-year measures; they do not isolate pandemic restrictions or identify causal effects.",
    },
    {
        "id": "global-inflation-2022",
        "label": "Global inflation surge",
        "start_year": 2022,
        "end_year": 2023,
        "description": "Explore global and India growth and inflation observations around the 2022–2023 inflation surge.",
        "precision_note": "Annual data describe calendar years and do not provide a counterfactual or attribute changes to one cause.",
    },
)


class ImpactScenarioRequest(BaseModel):
    scenario_type: Literal["oil_price", "us_fed_rate", "trade_disruption", "tariff"]
    relative_shock_change_percent: float = Field(ge=-100, le=500, allow_inf_nan=False)
    monthly_exposed_spend_inr: float = Field(ge=0, le=100_000_000, allow_inf_nan=False)
    assumed_pass_through_percent: float = Field(ge=0, le=100, allow_inf_nan=False)


def _latest_run(db: Session, provider: str) -> IngestionRun | None:
    return db.scalar(
        select(IngestionRun)
        .where(IngestionRun.provider == provider)
        .order_by(desc(IngestionRun.started_at))
        .limit(1)
    )


def _history(db: Session, series_id: str, limit: int = 500) -> list[EconomicObservation]:
    rows = db.scalars(
        select(EconomicObservation)
        .where(EconomicObservation.series_id == series_id)
        .order_by(desc(EconomicObservation.period), desc(EconomicObservation.retrieved_at), desc(EconomicObservation.id))
        .limit(_MAX_HISTORY_ROWS)
    ).all()
    latest_by_period: dict[str, EconomicObservation] = {}
    for row in rows:
        latest_by_period.setdefault(row.period, row)
    return list(reversed(list(latest_by_period.values())[:limit]))


def _trend_payload(db: Session, series: EconomicSeries, limit: int) -> dict:
    observations = _history(db, series.id, limit)
    latest = observations[-1] if observations else None
    status, detail = status_for(series, latest, _latest_run(db, series.provider))
    trend = None
    if len(observations) >= 2:
        prior = observations[-2]
        change = latest.value - prior.value
        trend = {
            "direction": "rising" if change > 0 else "falling" if change < 0 else "unchanged",
            "from_period": prior.period,
            "to_period": latest.period,
            "change": change,
            "change_unit": "percentage points" if "percent" in series.unit.lower() else series.unit,
        }
    return {
        "id": series.id,
        "label": series.name,
        "geography": series.geography,
        "frequency": series.frequency,
        "unit": series.unit,
        "source": series.provider,
        "source_url": series.source_url,
        "availability": series.availability,
        "status": status,
        "status_detail": detail,
        "latest_period": latest.period if latest else None,
        "latest_value": latest.value if latest else None,
        "trend": trend,
        "classification": "historical-observations",
        "observations": [
            {
                "period": row.period,
                "value": row.value,
                "unit": row.unit,
                "published_at": row.published_at.isoformat() if row.published_at else None,
                "retrieved_at": row.retrieved_at.isoformat(),
            }
            for row in observations
        ],
    }


@router.get("/trends")
def economic_trends(
    series_id: str | None = None,
    limit: int = Query(default=120, ge=2, le=500),
    db: Session = Depends(get_db),
):
    query = select(EconomicSeries).order_by(EconomicSeries.id)
    if series_id:
        series = db.get(EconomicSeries, series_id)
        if series is None:
            raise HTTPException(status_code=404, detail="Unknown economic series.")
        selected = [series]
    else:
        selected = db.scalars(query).all()
    series_results = [_trend_payload(db, item, limit) for item in selected]
    return {
        "data_classification": "historical-observations",
        "forecast_included": False,
        "disclaimer": "Trend direction compares adjacent stored observations only. It is not a forecast and does not establish causation.",
        "series": series_results,
    }


def _period_index(period: str, frequency: str) -> int | None:
    match = _PERIOD_PATTERN.fullmatch(period)
    if match is None:
        return None
    year = int(match.group(1))
    month = match.group(2)
    if frequency == "annual" and month is None:
        return year * 12
    if frequency == "monthly" and month is not None and 1 <= int(month) <= 12:
        return year * 12 + int(month) - 1
    return None


def _correlation(values_a: list[float], values_b: list[float]) -> float | None:
    count = len(values_a)
    if count < 2:
        return None
    mean_a = sum(values_a) / count
    mean_b = sum(values_b) / count
    centered_a = [value - mean_a for value in values_a]
    centered_b = [value - mean_b for value in values_b]
    sum_a = sum(value * value for value in centered_a)
    sum_b = sum(value * value for value in centered_b)
    if sum_a == 0 or sum_b == 0:
        return None
    covariance = sum(value_a * value_b for value_a, value_b in zip(centered_a, centered_b, strict=True))
    return covariance / math.sqrt(sum_a * sum_b)


def _lag_result(
    index_a: dict[int, EconomicObservation],
    index_b: dict[int, EconomicObservation],
    lag: int,
    frequency: str,
    minimum_overlap: int,
) -> dict | None:
    step = 12 if frequency == "annual" else 1
    comparison_indexes = sorted(index_a if lag >= 0 else index_b)
    pairs: list[tuple[EconomicObservation, EconomicObservation]] = []
    for period_index in comparison_indexes:
        if lag >= 0:
            row_a = index_a.get(period_index)
            row_b = index_b.get(period_index + lag * step)
        else:
            row_a = index_a.get(period_index + (-lag) * step)
            row_b = index_b.get(period_index)
        if row_a is not None and row_b is not None:
            pairs.append((row_a, row_b))
    if len(pairs) < minimum_overlap:
        return None
    correlation = _correlation(
        [row_a.value for row_a, _ in pairs],
        [row_b.value for _, row_b in pairs],
    )
    if correlation is None:
        return None
    return {
        "lag": lag,
        "correlation": round(correlation, 6),
        "overlap_count": len(pairs),
        "series_a_period_start": pairs[0][0].period,
        "series_a_period_end": pairs[-1][0].period,
        "series_b_period_start": pairs[0][1].period,
        "series_b_period_end": pairs[-1][1].period,
    }


@router.get("/relationships")
def economic_relationships(
    minimum_overlap: int = Query(default=8, ge=3, le=120),
    max_lag: int = Query(default=5, ge=0, le=24),
    db: Session = Depends(get_db),
):
    stored_series = db.scalars(select(EconomicSeries).order_by(EconomicSeries.id)).all()
    nodes = []
    excluded_series = []
    indexed_histories: dict[str, dict[int, EconomicObservation]] = {}
    metadata_by_id: dict[str, EconomicSeries] = {}
    latest_runs: dict[str, IngestionRun | None] = {}

    for series in stored_series:
        history = _history(db, series.id, 500)
        latest = history[-1] if history else None
        if series.frequency not in {"annual", "monthly"}:
            excluded_series.append({
                "id": series.id,
                "label": series.name,
                "reason": "Only annual and monthly observations can be compared at regular lags.",
                "observation_count": len(history),
            })
            continue
        if not history:
            excluded_series.append({
                "id": series.id,
                "label": series.name,
                "reason": "No stored observations.",
                "observation_count": 0,
            })
            continue

        period_values = {
            index: row
            for row in history
            if (index := _period_index(row.period, series.frequency)) is not None
        }
        if not period_values:
            excluded_series.append({
                "id": series.id,
                "label": series.name,
                "reason": "Stored period labels do not match the series frequency.",
                "observation_count": len(history),
            })
            continue

        if series.provider not in latest_runs:
            latest_runs[series.provider] = _latest_run(db, series.provider)
        latest_run = latest_runs[series.provider]
        status, status_detail = status_for(series, latest, latest_run)
        nodes.append({
            "id": series.id,
            "label": series.name,
            "geography": series.geography,
            "frequency": series.frequency,
            "unit": series.unit,
            "source": series.provider,
            "source_url": series.source_url,
            "status": status,
            "status_detail": status_detail,
            "observation_count": len(period_values),
        })
        indexed_histories[series.id] = period_values
        metadata_by_id[series.id] = series

    edges = []
    for series_a, series_b in combinations(
        [metadata_by_id[node["id"]] for node in nodes],
        2,
    ):
        if series_a.frequency != series_b.frequency:
            continue
        lag_results = [
            result
            for lag in range(-max_lag, max_lag + 1)
            if (result := _lag_result(
                indexed_histories[series_a.id],
                indexed_histories[series_b.id],
                lag,
                series_a.frequency,
                minimum_overlap,
            )) is not None
        ]
        if not lag_results:
            continue
        best = max(lag_results, key=lambda result: (abs(result["correlation"]), -abs(result["lag"])))
        if best["lag"] > 0:
            from_id, to_id = series_a.id, series_b.id
            explanation = f"{series_a.name} leads {series_b.name} by {best['lag']} {series_a.frequency} period(s)."
        elif best["lag"] < 0:
            from_id, to_id = series_b.id, series_a.id
            explanation = f"{series_b.name} leads {series_a.name} by {-best['lag']} {series_a.frequency} period(s)."
        else:
            from_id, to_id = series_a.id, series_b.id
            explanation = "Same-period association; neither series is treated as leading."
        edges.append({
            "id": f"{series_a.id}:{series_b.id}",
            "series_a_id": series_a.id,
            "series_b_id": series_b.id,
            "from_id": from_id,
            "to_id": to_id,
            "correlation": best["correlation"],
            "lag": best["lag"],
            "lag_unit": series_a.frequency,
            "overlap_count": best["overlap_count"],
            "series_a_period_start": best["series_a_period_start"],
            "series_a_period_end": best["series_a_period_end"],
            "series_b_period_start": best["series_b_period_start"],
            "series_b_period_end": best["series_b_period_end"],
            "explanation": explanation,
            "series_a_source": series_a.provider,
            "series_a_source_url": series_a.source_url,
            "series_b_source": series_b.provider,
            "series_b_source_url": series_b.source_url,
            "lag_results": lag_results,
        })

    return {
        "data_classification": "historical-observations",
        "forecast_included": False,
        "method": "Pearson correlation on exact stored periods after selecting the newest retrieved version of each period.",
        "minimum_overlap": minimum_overlap,
        "max_lag": max_lag,
        "nodes": nodes,
        "edges": edges,
        "excluded_series": excluded_series,
        "disclaimer": "Correlation is not causation. Lag alignment describes timing in these stored observations; it does not establish a causal or predictive relationship.",
    }


@router.get("/global-impact")
def global_impact_context(
    limit: int = Query(default=24, ge=2, le=120),
    db: Session = Depends(get_db),
):
    series_by_id = {
        series.id: series
        for series in db.scalars(
            select(EconomicSeries).where(EconomicSeries.id.in_(_IMPACT_SERIES_IDS))
        ).all()
    }
    return {
        "data_classification": "historical-observations",
        "forecast_included": False,
        "channels_classification": "qualitative-educational-pathways",
        "channels_disclaimer": "These are possible transmission pathways, not measured effects or causal estimates.",
        "transmission_channels": [
            {
                "scenario_type": "oil_price",
                "label": "Global oil-price shock",
                "pathway": "Oil prices can affect import costs and downstream transport or production costs. The pass-through to Indian prices depends on exchange rates, taxes, contracts, and pricing decisions.",
                "related_series": ["brent-oil", "usd-inr", "india-cpi"],
            },
            {
                "scenario_type": "us_fed_rate",
                "label": "US Federal Reserve rate change",
                "pathway": "Changes in US rates can influence global financing conditions and currency markets; the effect on India depends on domestic policy and market responses.",
                "related_series": ["us-fed-rate", "usd-inr", "india-gdp"],
            },
            {
                "scenario_type": "trade_disruption",
                "label": "Conflict or trade disruption",
                "pathway": "Disruptions can affect the availability or cost of traded inputs; exposure varies by product, supplier, inventories, and substitution options.",
                "related_series": ["global-gdp", "india-gdp", "india-cpi"],
            },
            {
                "scenario_type": "tariff",
                "label": "Tariff change",
                "pathway": "A tariff can change the landed cost of affected imports; the eventual domestic price effect depends on coverage, exchange rates, margins, and substitution.",
                "related_series": ["global-gdp", "india-gdp", "india-cpi"],
            },
        ],
        "series": [
            _trend_payload(db, series_by_id[series_id], limit)
            for series_id in _IMPACT_SERIES_IDS
            if series_id in series_by_id
        ],
    }


@router.post("/global-impact/scenario")
def calculate_global_impact_scenario(
    inputs: ImpactScenarioRequest,
    db: Session = Depends(get_db),
):
    channel_by_type = {
        "oil_price": ("Global oil-price shock", ("brent-oil", "usd-inr", "india-cpi")),
        "us_fed_rate": ("US Federal Reserve rate change", ("us-fed-rate", "usd-inr", "india-gdp")),
        "trade_disruption": ("Conflict or trade disruption", ("global-gdp", "india-gdp", "india-cpi")),
        "tariff": ("Tariff change", ("global-gdp", "india-gdp", "india-cpi")),
    }
    scenario_label, related_ids = channel_by_type[inputs.scenario_type]
    context = {
        series.id: _trend_payload(db, series, 2)
        for series in db.scalars(
            select(EconomicSeries).where(EconomicSeries.id.in_(related_ids))
        ).all()
    }
    scenario_amount = (
        inputs.monthly_exposed_spend_inr
        * inputs.relative_shock_change_percent
        * inputs.assumed_pass_through_percent
        / 10_000
    )
    return {
        "data_classification": "hypothetical-scenario",
        "forecast_included": False,
        "scenario_label": scenario_label,
        "inputs": inputs.model_dump(),
        "additional_monthly_amount_inr": round(scenario_amount, 2),
        "formula": "monthly_exposed_spend_inr × relative_shock_change_percent / 100 × assumed_pass_through_percent / 100",
        "context_observations": [
            {
                "series_id": item["id"],
                "label": item["label"],
                "period": item["latest_period"],
                "value": item["latest_value"],
                "unit": item["unit"],
                "source": item["source"],
                "source_url": item["source_url"],
                "classification": "historical-observation" if item["latest_period"] else "unavailable",
            }
            for item in context.values()
        ],
        "disclaimer": "This is user-assumption arithmetic for sensitivity exploration, not an observed result, economic model, causal estimate, or forecast. It assumes the entered pass-through applies directly to the entered monthly spending exposure.",
    }


@router.get("/sectors")
def sector_analysis(
    limit: int = Query(default=36, ge=2, le=120),
    db: Session = Depends(get_db),
):
    sectors = []
    for definition in _SECTOR_DEFINITIONS:
        series = db.get(EconomicSeries, definition["series_id"]) if definition["series_id"] else None
        if series is None:
            sectors.append({
                **definition,
                "availability": "unavailable",
                "latest_value": None,
                "latest_period": None,
                "unit": None,
                "source": None,
                "source_url": None,
                "observations": [],
                "status_detail": definition["note"],
            })
            continue
        payload = _trend_payload(db, series, limit)
        sectors.append({
            **definition,
            "availability": "available" if payload["observations"] else "unavailable",
            "latest_value": payload["latest_value"],
            "latest_period": payload["latest_period"],
            "unit": payload["unit"],
            "source": payload["source"],
            "source_url": payload["source_url"],
            "observations": payload["observations"],
            "status": payload["status"],
            "status_detail": payload["status_detail"] or definition["note"],
        })
    return {
        "data_classification": "historical-observations",
        "forecast_included": False,
        "measure": "Annual value-added growth in percent year-over-year where a connected series exists.",
        "sectors": sectors,
        "disclaimer": "The heatmap reflects measured growth only; it is not an estimate of sector impact, investment performance, or a forecast. Some categories have no connected sector-specific data.",
    }


@router.get("/time-machine")
def economic_time_machine(
    event_id: str | None = None,
    db: Session = Depends(get_db),
):
    if event_id and not any(event["id"] == event_id for event in _HISTORICAL_EVENTS):
        raise HTTPException(status_code=404, detail="Unknown historical event.")

    series_by_id = {
        series.id: series
        for series in db.scalars(
            select(EconomicSeries).where(EconomicSeries.id.in_(_TIME_MACHINE_SERIES_IDS))
        ).all()
    }
    selected_events = [event for event in _HISTORICAL_EVENTS if not event_id or event["id"] == event_id]
    events = []
    for event in selected_events:
        window_start = event["start_year"] - 3
        window_end = event["end_year"] + 3
        event_series = []
        for series_id in _TIME_MACHINE_SERIES_IDS:
            series = series_by_id.get(series_id)
            if series is None:
                continue
            history = _history(db, series_id, 500)
            period_rows = []
            for row in history:
                match = _PERIOD_PATTERN.fullmatch(row.period)
                if match is None or match.group(2) is not None:
                    continue
                year = int(match.group(1))
                if not window_start <= year <= window_end:
                    continue
                phase = "during" if event["start_year"] <= year <= event["end_year"] else "before" if year < event["start_year"] else "after"
                period_rows.append({
                    "period": row.period,
                    "value": row.value,
                    "unit": row.unit,
                    "phase": phase,
                    "retrieved_at": row.retrieved_at.isoformat(),
                })
            status, status_detail = status_for(
                series,
                history[-1] if history else None,
                _latest_run(db, series.provider),
            )
            phases = {}
            for phase in ("before", "during", "after"):
                phase_rows = [row for row in period_rows if row["phase"] == phase]
                phases[phase] = phase_rows[-1] if phase_rows else None
            event_series.append({
                "id": series.id,
                "label": series.name,
                "geography": series.geography,
                "unit": series.unit,
                "frequency": series.frequency,
                "source": series.provider,
                "source_url": series.source_url,
                "status": status,
                "status_detail": status_detail,
                "phases": phases,
                "observations": period_rows,
            })
        events.append({
            **event,
            "window_start_year": window_start,
            "window_end_year": window_end,
            "series": event_series,
        })

    return {
        "data_classification": "historical-observations",
        "forecast_included": False,
        "events": events,
        "disclaimer": "All plotted values are historical observations from their cited sources. Later observations are not forecasts and do not establish that an event caused subsequent changes.",
    }
