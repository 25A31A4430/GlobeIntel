import httpx

from app.core.config import ECONOMIC_HTTP_TIMEOUT_SECONDS
from app.providers.base import EconomicProvider, ObservationInput, ProviderError, ProviderResult
from app.providers.validation import make_observation

WORLD_BANK_API = "https://api.worldbank.org/v2"

WORLD_BANK_SERIES = (
    ("india-cpi-annual", "IND", "FP.CPI.TOTL.ZG", "Percent year-over-year"),
    ("india-gdp", "IND", "NY.GDP.MKTP.KD.ZG", "Percent year-over-year"),
    ("india-agriculture-growth", "IND", "NV.AGR.TOTL.KD.ZG", "Percent year-over-year"),
    ("india-manufacturing-growth", "IND", "NV.IND.MANF.KD.ZG", "Percent year-over-year"),
    ("india-industry-growth", "IND", "NV.IND.TOTL.KD.ZG", "Percent year-over-year"),
    ("india-services-growth", "IND", "NV.SRV.TOTL.KD.ZG", "Percent year-over-year"),
    ("global-cpi", "WLD", "FP.CPI.TOTL.ZG", "Percent year-over-year"),
    ("global-gdp", "WLD", "NY.GDP.MKTP.KD.ZG", "Percent year-over-year"),
)


class WorldBankProvider(EconomicProvider):
    name = "world_bank"

    async def fetch(self) -> ProviderResult:
        observations: list[ObservationInput] = []
        missing_values = 0
        async with httpx.AsyncClient(timeout=ECONOMIC_HTTP_TIMEOUT_SECONDS) as client:
            for series_id, country, indicator, unit in WORLD_BANK_SERIES:
                url = f"{WORLD_BANK_API}/country/{country}/indicator/{indicator}"
                try:
                    response = await client.get(url, params={"format": "json", "per_page": 100, "page": 1})
                    response.raise_for_status()
                    payload = response.json()
                except (httpx.HTTPError, ValueError) as error:
                    raise ProviderError(f"World Bank request failed for {series_id}: {error}") from error
                if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
                    raise ProviderError(f"World Bank returned an unexpected response for {series_id}.")
                if not isinstance(payload[0], dict) or not isinstance(payload[0].get("lastupdated"), str):
                    raise ProviderError(f"World Bank omitted its update metadata for {series_id}.")

                for row in payload[1]:
                    if not isinstance(row, dict):
                        raise ProviderError(f"World Bank returned a malformed observation for {series_id}.")
                    value = row.get("value")
                    if value is None:
                        missing_values += 1
                        continue
                    period = str(row.get("date", ""))
                    observation = make_observation(
                        series_id=series_id,
                        period=period,
                        raw_value=value,
                        unit=unit,
                        provider=self.name,
                        source_url=url,
                        provider_observation_id=f"{country}:{indicator}:{period}",
                    )
                    if observation:
                        observations.append(observation)
        return ProviderResult(self.name, observations, missing_values)
