import asyncio

from app.providers.world_bank import WORLD_BANK_SERIES, WorldBankProvider


class _FakeResponse:
    def __init__(self, country: str, indicator: str):
        self.country = country
        self.indicator = indicator

    def raise_for_status(self):
        return None

    def json(self):
        return [
            {"lastupdated": "2026-11-11"},
            [
                {
                    "indicator": {"id": self.indicator, "value": self.indicator},
                    "country": {"id": self.country, "value": self.country},
                    "countryiso3code": self.country,
                    "date": "2025",
                    "value": 2.5,
                    "unit": "",
                    "obs_status": "",
                    "decimal": 1,
                }
            ],
        ]


class _FakeClient:
    def __init__(self, **_kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get(self, url, params):
        assert params["format"] == "json"
        country, indicator = url.rsplit("/country/", 1)[1].split("/indicator/")
        return _FakeResponse(country, indicator)


def test_world_bank_provider_fetches_sector_growth_series(monkeypatch):
    monkeypatch.setattr("app.providers.world_bank.httpx.AsyncClient", _FakeClient)

    result = asyncio.run(WorldBankProvider().fetch())
    observations_by_series = {item.series_id: item for item in result.observations}
    expected_ids = {
        "india-agriculture-growth",
        "india-manufacturing-growth",
        "india-industry-growth",
        "india-services-growth",
    }

    assert result.provider == "world_bank"
    assert expected_ids <= observations_by_series.keys()
    assert len(result.observations) == len(WORLD_BANK_SERIES)
    assert all(observations_by_series[series_id].period == "2025" for series_id in expected_ids)
    assert all(observations_by_series[series_id].value == 2.5 for series_id in expected_ids)
