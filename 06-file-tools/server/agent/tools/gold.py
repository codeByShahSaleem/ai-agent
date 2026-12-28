import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field

from agent.tools.tool import Tool

TROY_OUNCE_IN_GRAMS = 31.1034768
TOLA_IN_GRAMS = 11.6638038
KARAT_PURITY: dict[int, float] = {
    24: 1.0,
    22: 22 / 24,
    21: 21 / 24,
    18: 18 / 24,
}


class GoldArgs(BaseModel):
    currency: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
        description="3-letter ISO currency code for the gold price, e.g. 'USD', 'PKR', 'AED', or 'EUR'",
    )
    karat: int = Field(
        default=24,
        description="Gold purity in karats: 24, 22, 21, or 18",
    )


def _fetch_json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": "my-agent/1.0"})
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def get_gold_rate(args: GoldArgs) -> str:
    currency = args.currency.strip().upper()
    if not currency.isalpha():
        return "Currency code must be 3 letters (for example, USD or PKR)."

    purity = KARAT_PURITY.get(args.karat)
    if purity is None:
        return "Unsupported karat. Please choose 24, 22, 21, or 18."

    try:
        gold_data = _fetch_json("https://api.gold-api.com/price/XAU")
        price_usd_oz = float(gold_data["price"])
        updated_at = gold_data.get("updatedAt", "")

        if currency == "USD":
            fx_rate = 1.0
        else:
            fx_data = _fetch_json("https://open.er-api.com/v6/latest/USD")
            if fx_data.get("result") != "success":
                return f"Could not fetch exchange rate for '{currency}'."
            rates = fx_data.get("rates", {})
            if currency not in rates:
                return f"Unsupported currency code: '{currency}'."
            fx_rate = float(rates[currency])

        per_oz = price_usd_oz * fx_rate * purity
        per_gram = per_oz / TROY_OUNCE_IN_GRAMS
        per_10g = per_gram * 10
        per_tola = per_gram * TOLA_IN_GRAMS

        result = (
            f"Live {args.karat}K Gold Price ({currency}): "
            f"{per_gram:,.2f} / gram, "
            f"{per_10g:,.2f} / 10g, "
            f"{per_tola:,.2f} / tola, "
            f"{per_oz:,.2f} / troy oz."
        )
        if updated_at:
            result += f" (Updated: {updated_at})"
        return result
    except (URLError, TimeoutError, KeyError, ValueError) as error:
        return f"Failed to fetch live gold rate for {currency}: {error}"


gold_tool = Tool(
    name="get_gold_rate",
    description="Get the current live gold price (per gram, 10 grams, tola, and troy ounce) in a given currency and karat purity",
    args=GoldArgs,
    execute=get_gold_rate,
)
