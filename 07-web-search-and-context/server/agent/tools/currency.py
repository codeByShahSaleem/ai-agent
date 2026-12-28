import json
from urllib.error import URLError
from urllib.request import urlopen

from pydantic import BaseModel, Field

from agent.tools.tool import Tool


class CurrencyArgs(BaseModel):
    amount: float = Field(gt=0, description="Amount of money to convert, e.g. 100")
    from_currency: str = Field(
        min_length=3,
        max_length=3,
        description="3-letter source currency ISO code, e.g. 'USD', 'EUR', or 'GBP'",
    )
    to_currency: str = Field(
        min_length=3,
        max_length=3,
        description="3-letter target currency ISO code, e.g. 'PKR', 'EUR', or 'JPY'",
    )


def _fetch_json(url: str) -> dict:
    with urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def convert_currency(args: CurrencyArgs) -> str:
    from_code = args.from_currency.strip().upper()
    to_code = args.to_currency.strip().upper()

    if not (from_code.isalpha() and to_code.isalpha()):
        return "Currency codes must be 3 letters (for example, USD or PKR)."

    if from_code == to_code:
        return f"{args.amount:,.2f} {from_code} = {args.amount:,.2f} {to_code} (rate: 1.0000)"

    try:
        data = _fetch_json(f"https://open.er-api.com/v6/latest/{from_code}")
        if data.get("result") != "success":
            return f"Could not fetch exchange rates for '{from_code}'."

        rates = data.get("rates", {})
        if to_code not in rates:
            return f"Unsupported target currency code: '{to_code}'."

        rate = float(rates[to_code])
        converted = args.amount * rate
        return (
            f"{args.amount:,.2f} {from_code} = {converted:,.2f} {to_code} "
            f"(1 {from_code} = {rate:.4f} {to_code})"
        )
    except (URLError, TimeoutError, KeyError, ValueError) as error:
        return f"Failed to convert {from_code} to {to_code}: {error}"


currency_tool = Tool(
    name="convert_currency",
    description="Convert an amount of money from one currency to another using live exchange rates",
    args=CurrencyArgs,
    execute=convert_currency,
)
