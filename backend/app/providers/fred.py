import httpx

from app.core.config import ECONOMIC_HTTP_TIMEOUT_SECONDS, FRED_API_KEY
from app.providers.base import EconomicProvider, ObservationInput, ProviderError, ProviderResult
from app.providers.validation import make_observation

FRED_API = "https://api.stlouisfed.org/fred"
FRED_SERIES = (
    ("us-fed-rate", "FEDFUNDS", "Percent", "US effective federal funds rate"),
    ("usd-inr", "DEXINUS", "INR per USD", "Indian rupees per US dollar"),
    ("brent-oil", "DCOILBRENTEU", "USD per barrel", "Brent crude oil spot price"),
)


class FredProvider(EconomicProvider):
    name = "fred"

    async def fetch(self) -> ProviderResult:
        if not FRED_API_KEY:
            raise ProviderError("FRED_API_KEY is not configured; FRED feeds were not requested.")

        observations: list[ObservationInput] = []
        missing_values = 0
        async with httpx.AsyncClient(timeout=ECONOMIC_HTTP_TIMEOUT_SECONDS) as client:
            for series_id, fred_series_id, unit, _label in FRED_SERIES:
                url = f"{FRED_API}/series/observations"
                try:
                    response = await client.get(
                        url,
                        params={
                            "series_id": fred_series_id,
                            "api_key": FRED_API_KEY,
                            "file_type": "json",
                            "limit": 100000,
                            "sort_order": "asc",
                        },
                    )
                    response.raise_for_status()
                    payload = response.json()
                except (httpx.HTTPError, ValueError) as error:
                    raise ProviderError(f"FRED request failed for {fred_series_id}: {error}") from error
                if not isinstance(payload, dict) or not isinstance(payload.get("observations"), list):
                    api_error = payload.get("error_message") if isinstance(payload, dict) else None
                    raise ProviderError(api_error or f"FRED returned an unexpected response for {fred_series_id}.")

                for row in payload["observations"]:
                    if not isinstance(row, dict):
                        raise ProviderError(f"FRED returned a malformed observation for {fred_series_id}.")
                    value = row.get("value")
                    if value in (None, "", "."):
                        missing_values += 1
                        continue
                    observation = make_observation(
                        series_id=series_id,
                        period=str(row.get("date", "")),
                        raw_value=value,
                        unit=unit,
                        provider=self.name,
                        source_url=f"https://fred.stlouisfed.org/series/{fred_series_id}",
                        provider_observation_id=f"{fred_series_id}:{row.get('date', '')}",
                    )
                    if observation:
                        observations.append(observation)
        return ProviderResult(self.name, observations, missing_values)
