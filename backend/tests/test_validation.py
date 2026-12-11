import pytest

from app.providers.base import ProviderError
from app.providers.validation import make_observation


def test_missing_provider_value_is_skipped():
    observation = make_observation(
        series_id="india-cpi",
        period="2026-01",
        raw_value=None,
        unit="Percent year-over-year",
        provider="mospi_esankhyiki",
        source_url="https://example.test/cpi",
    )

    assert observation is None


@pytest.mark.parametrize("period", ["2026-13", "26", "2026-02-30"])
def test_invalid_observation_period_is_rejected(period):
    with pytest.raises(ProviderError, match="invalid observation period|unsupported observation period"):
        make_observation(
            series_id="india-cpi",
            period=period,
            raw_value="5.2",
            unit="Percent year-over-year",
            provider="mospi_esankhyiki",
            source_url="https://example.test/cpi",
        )


@pytest.mark.parametrize("raw_value", ["NaN", "inf", "not-a-number"])
def test_non_finite_or_non_numeric_value_is_rejected(raw_value):
    with pytest.raises(ProviderError):
        make_observation(
            series_id="india-cpi",
            period="2026-01",
            raw_value=raw_value,
            unit="Percent year-over-year",
            provider="mospi_esankhyiki",
            source_url="https://example.test/cpi",
        )
