from dataclasses import dataclass

from app.core.config import FRED_API_KEY
from app.models.economic import EconomicSeries


@dataclass(frozen=True)
class SeriesDefinition:
    id: str
    name: str
    geography: str
    unit: str
    frequency: str
    provider: str
    provider_code: str | None
    source_url: str
    expected_interval_days: int
    freshness_limit_days: int
    history_classification: str = "HISTORICAL"
    availability: str = "available"
    availability_note: str | None = None


SERIES_CATALOG = (
    SeriesDefinition("india-cpi", "India CPI inflation", "India", "Percent year-over-year", "monthly", "mospi_esankhyiki", "CPI / 2024 base", "https://esankhyiki.mospi.gov.in/macroindicators?product=cpi", 31, 62, "monthly"),
    SeriesDefinition("india-cpi-annual", "India CPI inflation (annual)", "India", "Percent year-over-year", "annual", "world_bank", "FP.CPI.TOTL.ZG / IND", "https://api.worldbank.org/v2/country/IND/indicator/FP.CPI.TOTL.ZG", 365, 550),
    SeriesDefinition("india-gdp", "India GDP growth", "India", "Percent year-over-year", "annual", "world_bank", "NY.GDP.MKTP.KD.ZG / IND", "https://api.worldbank.org/v2/country/IND/indicator/NY.GDP.MKTP.KD.ZG", 365, 550),
    SeriesDefinition("india-agriculture-growth", "Agriculture value added growth", "India", "Percent year-over-year", "annual", "world_bank", "NV.AGR.TOTL.KD.ZG / IND", "https://api.worldbank.org/v2/country/IND/indicator/NV.AGR.TOTL.KD.ZG", 365, 550),
    SeriesDefinition("india-manufacturing-growth", "Manufacturing value added growth", "India", "Percent year-over-year", "annual", "world_bank", "NV.IND.MANF.KD.ZG / IND", "https://api.worldbank.org/v2/country/IND/indicator/NV.IND.MANF.KD.ZG", 365, 550),
    SeriesDefinition("india-industry-growth", "Industry value added growth", "India", "Percent year-over-year", "annual", "world_bank", "NV.IND.TOTL.KD.ZG / IND", "https://api.worldbank.org/v2/country/IND/indicator/NV.IND.TOTL.KD.ZG", 365, 550),
    SeriesDefinition("india-services-growth", "Services value added growth", "India", "Percent year-over-year", "annual", "world_bank", "NV.SRV.TOTL.KD.ZG / IND", "https://api.worldbank.org/v2/country/IND/indicator/NV.SRV.TOTL.KD.ZG", 365, 550),
    SeriesDefinition("rbi-repo", "RBI policy repo rate", "India", "Percent", "event-based", "rbi", None, "https://www.rbi.org.in/", 90, 180, "HISTORICAL", "access_pending", "Official RBI releases are public; a supported automated series/API and reuse terms are not confirmed."),
    SeriesDefinition("sensex", "BSE Sensex", "India", "Index points", "daily", "bse", None, "https://www.bseindia.com/indices/IndexArchiveData.html", 1, 7, "HISTORICAL", "access_pending", "Official BSE archive exists; automated API/download and redistribution terms need confirmation."),
    SeriesDefinition("usd-inr", "USD / INR spot exchange rate", "India", "INR per USD", "daily", "fred", "DEXINUS", "https://fred.stlouisfed.org/series/DEXINUS", 1, 7, "daily", "credentials", "Requires a registered FRED API key. This series is the US noon buying rate, not RBI's reference rate."),
    SeriesDefinition("india-fuel-delhi-petrol", "Petrol retail price · Delhi", "Delhi, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC publishes daily official PDF reports; an automated machine-readable feed and reuse terms need confirmation."),
    SeriesDefinition("india-fuel-delhi-diesel", "Diesel retail price · Delhi", "Delhi, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC publishes daily official PDF reports; an automated machine-readable feed and reuse terms need confirmation."),
    SeriesDefinition("india-fuel-mumbai-petrol", "Petrol retail price · Mumbai", "Mumbai, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC metro PDF coverage exists; city-level automated feed and reuse terms need confirmation."),
    SeriesDefinition("india-fuel-mumbai-diesel", "Diesel retail price · Mumbai", "Mumbai, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC metro PDF coverage exists; city-level automated feed and reuse terms need confirmation."),
    SeriesDefinition("india-fuel-kolkata-petrol", "Petrol retail price · Kolkata", "Kolkata, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC metro PDF coverage exists; city-level automated feed and reuse terms need confirmation."),
    SeriesDefinition("india-fuel-kolkata-diesel", "Diesel retail price · Kolkata", "Kolkata, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC metro PDF coverage exists; city-level automated feed and reuse terms need confirmation."),
    SeriesDefinition("india-fuel-chennai-petrol", "Petrol retail price · Chennai", "Chennai, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC metro PDF coverage exists; city-level automated feed and reuse terms need confirmation."),
    SeriesDefinition("india-fuel-chennai-diesel", "Diesel retail price · Chennai", "Chennai, India", "INR per litre", "daily", "ppac", None, "https://ppac.gov.in/", 1, 7, "HISTORICAL", "access_pending", "PPAC metro PDF coverage exists; city-level automated feed and reuse terms need confirmation."),
    SeriesDefinition("global-cpi", "Global CPI inflation", "World", "Percent year-over-year", "annual", "world_bank", "FP.CPI.TOTL.ZG / WLD", "https://api.worldbank.org/v2/country/WLD/indicator/FP.CPI.TOTL.ZG", 365, 550),
    SeriesDefinition("us-fed-rate", "US effective federal funds rate", "United States", "Percent", "monthly", "fred", "FEDFUNDS", "https://fred.stlouisfed.org/series/FEDFUNDS", 31, 62, "monthly", "credentials", "Requires a registered FRED API key. This is the effective rate, not the FOMC target range."),
    SeriesDefinition("brent-oil", "Brent crude oil spot price", "Global", "USD per barrel", "daily", "fred", "DCOILBRENTEU", "https://fred.stlouisfed.org/series/DCOILBRENTEU", 1, 7, "daily", "credentials", "Requires a registered FRED API key; underlying observations are sourced from the US EIA."),
    SeriesDefinition("global-gdp", "Global GDP growth", "World", "Percent year-over-year", "annual", "world_bank", "NY.GDP.MKTP.KD.ZG / WLD", "https://api.worldbank.org/v2/country/WLD/indicator/NY.GDP.MKTP.KD.ZG", 365, 550),
)


def effective_availability(definition: SeriesDefinition) -> tuple[str, str | None]:
    if definition.provider == "fred" and not FRED_API_KEY:
        return "credentials", "FRED_API_KEY is not configured."
    return definition.availability, definition.availability_note


def seed_catalog(db) -> None:
    for definition in SERIES_CATALOG:
        row = db.get(EconomicSeries, definition.id)
        availability, note = effective_availability(definition)
        values = {
            "name": definition.name,
            "geography": definition.geography,
            "unit": definition.unit,
            "frequency": definition.frequency,
            "provider": definition.provider,
            "provider_code": definition.provider_code,
            "source_url": definition.source_url,
            "expected_interval_days": definition.expected_interval_days,
            "freshness_limit_days": definition.freshness_limit_days,
            "history_classification": definition.history_classification,
            "availability": availability,
            "availability_note": note,
        }
        if row is None:
            db.add(EconomicSeries(id=definition.id, **values))
        else:
            for key, value in values.items():
                setattr(row, key, value)
    db.commit()
