import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field

from agent.tools.tool import Tool

FUEL_ALIASES: dict[str, tuple[str, ...]] = {
    "petrol": ("petrol", "motor spirit", "ms"),
    "diesel": ("diesel", "hsd", "high speed diesel"),
    "kerosene": ("kerosene", "sko"),
    "lpg": ("lpg", "liquefied petroleum gas"),
}


class FuelArgs(BaseModel):
    fuel_type: str = Field(
        default="all",
        description="Fuel type to check: 'all', 'petrol', 'diesel', 'kerosene', or 'lpg'",
    )


def _fetch_json(url: str) -> object:
    request = Request(url, headers={"User-Agent": "my-agent/1.0"})
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def _extract_records(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("prices", "data", "products", "items", "latest"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
        if "product" in payload:
            return [payload]
        return [value for value in payload.values() if isinstance(value, dict)]
    return []


def _matches_fuel(product_name: str, query: str) -> bool:
    if query in ("", "all"):
        return True
    name_lower = product_name.lower()
    aliases = FUEL_ALIASES.get(query, (query,))
    return any(alias in name_lower for alias in aliases)


def get_fuel_price(args: FuelArgs) -> str:
    query = args.fuel_type.strip().lower()

    try:
        payload = _fetch_json("https://oilprices.pk/api/latest")
        records = _extract_records(payload)
        if not records:
            return "Could not find any fuel price records from the API."

        matched = [
            record
            for record in records
            if _matches_fuel(str(record.get("product", "")), query)
        ]
        if not matched:
            available = ", ".join(
                str(r.get("product", "Unknown")) for r in records if r.get("product")
            )
            return f"No fuel price found for '{args.fuel_type}'. Available: {available}."

        lines = []
        for record in matched:
            product = record.get("product", "Unknown")
            price = record.get("pricePkr", record.get("price"))
            unit = record.get("unit", "litre")
            effective = record.get("effectiveDate", "")
            price_text = f"{float(price):,.2f}" if price is not None else "N/A"
            entry = f"{product}: {price_text} PKR/{unit}"
            if effective:
                entry += f" (effective {effective})"
            lines.append(entry)

        return "Pakistan Live Fuel Prices (OGRA): " + "; ".join(lines) + "."
    except (URLError, TimeoutError, KeyError, ValueError) as error:
        return f"Failed to fetch live fuel prices: {error}"


fuel_tool = Tool(
    name="get_fuel_price",
    description="Get the latest official Pakistan fuel prices (petrol, diesel, kerosene, LPG) in PKR from OGRA",
    args=FuelArgs,
    execute=get_fuel_price,
)
