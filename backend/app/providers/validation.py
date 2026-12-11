import hashlib
import math
import re
from datetime import date

from app.providers.base import ObservationInput, ProviderError


PERIOD_PATTERN = re.compile(r"^\d{4}(?:-\d{2})?(?:-\d{2})?$")


def parse_value(raw: object, field_name: str) -> float | None:
    if raw is None or raw == "" or raw == ".":
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError) as error:
        raise ProviderError(f"Provider returned a non-numeric {field_name} value.") from error
    if not math.isfinite(value):
        raise ProviderError(f"Provider returned a non-finite {field_name} value.")
    return value


def validate_period(period: str) -> str:
    if not PERIOD_PATTERN.fullmatch(period):
        raise ProviderError(f"Provider returned an unsupported observation period: {period!r}.")
    try:
        if len(period) == 10:
            date.fromisoformat(period)
        elif len(period) == 7:
            date.fromisoformat(f"{period}-01")
        else:
            date.fromisoformat(f"{period}-01-01")
    except ValueError as error:
        raise ProviderError(f"Provider returned an invalid observation period: {period!r}.") from error
    return period


def make_observation(
    *,
    series_id: str,
    period: str,
    raw_value: object,
    unit: str,
    provider: str,
    source_url: str,
    provider_observation_id: str | None = None,
    published_at=None,
) -> ObservationInput | None:
    value = parse_value(raw_value, series_id)
    if value is None:
        return None
    validated_period = validate_period(period)
    if not unit.strip():
        raise ProviderError(f"Unit metadata is missing for {series_id}.")
    return ObservationInput(
        series_id=series_id,
        period=validated_period,
        value=value,
        unit=unit,
        provider=provider,
        source_url=source_url,
        provider_observation_id=provider_observation_id,
        published_at=published_at,
    )


def fingerprint(value: float, unit: str) -> str:
    payload = f"{value:.12g}|{unit.strip()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
