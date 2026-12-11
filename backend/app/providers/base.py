from dataclasses import dataclass
from datetime import datetime


class ProviderError(Exception):
    pass


@dataclass(frozen=True)
class ObservationInput:
    series_id: str
    period: str
    value: float
    unit: str
    provider: str
    source_url: str
    provider_observation_id: str | None = None
    published_at: datetime | None = None


@dataclass(frozen=True)
class ProviderResult:
    provider: str
    observations: list[ObservationInput]
    missing_values: int = 0


class EconomicProvider:
    name: str

    async def fetch(self) -> ProviderResult:
        raise NotImplementedError
