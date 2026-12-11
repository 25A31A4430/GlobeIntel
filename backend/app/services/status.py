from datetime import date, datetime, timedelta, timezone

from app.models.economic import EconomicObservation, EconomicSeries, IngestionRun

AVAILABLE_STATUSES = {"LIVE", "HISTORICAL", "STALE", "DEMO", "UNAVAILABLE", "NOT_CONFIGURED"}


def period_end(period: str) -> date:
    if len(period) == 4:
        return date(int(period), 12, 31)
    if len(period) == 7:
        year, month = map(int, period.split("-"))
        if month == 12:
            return date(year, month, 31)
        return date(year, month + 1, 1) - timedelta(days=1)
    return date.fromisoformat(period)


def status_for(
    series: EconomicSeries,
    latest: EconomicObservation | None,
    latest_run: IngestionRun | None,
    now: datetime | None = None,
) -> tuple[str, str]:
    if series.availability == "credentials":
        return "NOT_CONFIGURED", series.availability_note or "Provider credentials are not configured."
    if series.availability == "access_pending":
        return "UNAVAILABLE", series.availability_note or "Automated provider access is not confirmed."
    if latest is None:
        return "UNAVAILABLE", "No provider observations have been ingested yet."
    if latest_run and latest_run.status == "error":
        return "STALE", "The latest provider refresh failed; showing the last successful observation."
    if series.history_classification == "HISTORICAL":
        return "HISTORICAL", "Published historical series; observation frequency is not real-time."

    reference_date = period_end(latest.period)
    current_date = (now or datetime.now(timezone.utc)).date()
    age_days = max((current_date - reference_date).days, 0)
    if age_days <= series.freshness_limit_days:
        return "LIVE", f"Latest published period is {age_days} day(s) old; source cadence is {series.frequency}."
    return "STALE", f"Latest observation is {age_days} days old, beyond the {series.freshness_limit_days}-day freshness limit."
