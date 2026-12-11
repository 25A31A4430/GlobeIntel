import json
from datetime import datetime

import httpx

from app.core.config import ECONOMIC_HTTP_TIMEOUT_SECONDS
from app.providers.base import EconomicProvider, ObservationInput, ProviderError, ProviderResult
from app.providers.validation import make_observation

MOSPI_MCP_URL = "https://mcp.mospi.gov.in/"
MOSPI_CPI_URL = "https://esankhyiki.mospi.gov.in/macroindicators?product=cpi"
MOSPI_QUERY = "Scheduled GlobeIntel ingestion of official aggregate CPI data."
MONTHS = {datetime.strptime(f"{month:02}", "%m").strftime("%B").lower(): month for month in range(1, 13)}


class MospiProvider(EconomicProvider):
    name = "mospi_esankhyiki"

    async def fetch(self) -> ProviderResult:
        async with httpx.AsyncClient(
            timeout=ECONOMIC_HTTP_TIMEOUT_SECONDS,
            headers={"Accept": "application/json, text/event-stream", "Content-Type": "application/json"},
        ) as client:
            metadata = await self._tool_call(client, 1, "get_metadata", {
                "dataset": "CPI",
                "base_year": "2024",
                "level": "Group",
                "series": "Current",
                "user_query": MOSPI_QUERY,
            })
            years = _latest_cpi_years(metadata)
            filters = _cpi_filters(metadata, years)
            result = await self._tool_call(client, 2, "get_data", {
                "dataset": "CPI",
                "filters": filters,
                "user_query": MOSPI_QUERY,
            })

        rows = result.get("data")
        if result.get("statusCode") is not True or not isinstance(rows, list):
            raise ProviderError(str(result.get("msg") or result.get("error") or "MoSPI CPI returned no observations."))

        observations: list[ObservationInput] = []
        missing_values = 0
        for row in rows:
            if not isinstance(row, dict):
                raise ProviderError("MoSPI CPI returned a malformed observation.")
            if row.get("state") != "All India" or row.get("sector") != "Combined" or row.get("division") != "CPI (General)":
                continue
            month_name = str(row.get("month", "")).strip().lower()
            month = MONTHS.get(month_name)
            year = row.get("year")
            if month is None or year is None:
                raise ProviderError("MoSPI CPI observation omitted its year or month.")
            raw_value = row.get("inflation")
            if raw_value is None:
                missing_values += 1
                continue
            observation = make_observation(
                series_id="india-cpi",
                period=f"{int(year):04d}-{month:02d}",
                raw_value=raw_value,
                unit="Percent year-over-year",
                provider=self.name,
                source_url=MOSPI_CPI_URL,
                provider_observation_id=f"CPI:{row.get('base_year')}:{year}:{month:02d}:all-india-combined",
            )
            if observation:
                observations.append(observation)
        if not observations:
            raise ProviderError("MoSPI CPI returned no non-missing All India combined inflation observations.")
        return ProviderResult(self.name, observations, missing_values)

    async def _tool_call(self, client: httpx.AsyncClient, request_id: int, name: str, arguments: dict) -> dict:
        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
        try:
            response = await client.post(MOSPI_MCP_URL, json=payload)
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise ProviderError(f"MoSPI MCP request failed during {name}: {error}") from error

        message = _parse_sse_message(response.text)
        if message.get("error"):
            error = message["error"]
            detail = error.get("message", "Unknown MCP error") if isinstance(error, dict) else str(error)
            raise ProviderError(f"MoSPI MCP {name} failed: {detail}")
        result = message.get("result")
        if not isinstance(result, dict) or result.get("isError"):
            raise ProviderError(f"MoSPI MCP {name} returned an error.")
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        content = result.get("content")
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict) and isinstance(item.get("text"), str):
                    try:
                        decoded = json.loads(item["text"])
                    except json.JSONDecodeError as error:
                        raise ProviderError(f"MoSPI MCP {name} returned invalid JSON.") from error
                    if isinstance(decoded, dict):
                        return decoded
        raise ProviderError(f"MoSPI MCP {name} returned an unsupported response.")


def _parse_sse_message(body: str) -> dict:
    for line in body.splitlines():
        if line.startswith("data: "):
            try:
                payload = json.loads(line[6:])
            except json.JSONDecodeError as error:
                raise ProviderError("MoSPI MCP returned invalid server-sent event JSON.") from error
            if isinstance(payload, dict):
                return payload
    raise ProviderError("MoSPI MCP response did not contain a message event.")


def _latest_cpi_years(metadata: dict) -> list[str]:
    data = metadata.get("data")
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        raise ProviderError("MoSPI CPI metadata did not include available periods.")
    year_rows = data[0].get("year")
    if not isinstance(year_rows, list):
        raise ProviderError("MoSPI CPI metadata omitted available years.")
    years = sorted({
        str(row.get("year"))
        for row in year_rows
        if isinstance(row, dict) and row.get("year") is not None and row.get("series", "Current") == "Current"
    })
    if not years:
        raise ProviderError("MoSPI CPI metadata contains no current-series years.")
    return years[-2:]


def _cpi_filters(metadata: dict, years: list[str]) -> dict[str, str]:
    data = metadata.get("data")
    filter_data = data[0] if isinstance(data, list) and data and isinstance(data[0], dict) else {}
    state_code = _code_for(filter_data.get("state"), "state_name", "All India", "state_code")
    sector_code = _code_for(filter_data.get("sector"), "sector_name", "Combined", "sector_code")
    division_code = _code_for(filter_data.get("division"), "division_name", "CPI (General)", "division_code")
    if not all((state_code, sector_code, division_code)):
        raise ProviderError("MoSPI CPI metadata is missing All India / Combined / General CPI filters.")
    return {
        "base_year": "2024",
        "series": "Current",
        "year": ",".join(years),
        "state_code": state_code,
        "sector_code": sector_code,
        "division_code": division_code,
        "Format": "JSON",
        "limit": "100",
    }


def _code_for(rows: object, label_key: str, label_value: str, code_key: str) -> str | None:
    if not isinstance(rows, list):
        return None
    for row in rows:
        if isinstance(row, dict) and row.get(label_key) == label_value and row.get(code_key) is not None:
            return str(row[code_key])
    return None
