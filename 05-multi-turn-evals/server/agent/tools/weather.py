import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from pydantic import BaseModel, Field

from agent.tools.tool import Tool

# WMO weather interpretation codes returned by Open-Meteo.
WEATHER_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherArgs(BaseModel):
    city: str = Field(description="The city name to get the current weather for, e.g. 'Islamabad' or 'London'")


def _fetch_json(url: str) -> dict:
    with urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def get_weather(args: WeatherArgs) -> str:
    try:
        geo_query = urlencode({"name": args.city, "count": 1, "language": "en", "format": "json"})
        geo_data = _fetch_json(f"https://geocoding-api.open-meteo.com/v1/search?{geo_query}")
        results = geo_data.get("results")
        if not results:
            return f"Could not find a city named '{args.city}'."

        place = results[0]
        weather_query = urlencode(
            {
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code",
                "timezone": "auto",
            }
        )
        weather_data = _fetch_json(f"https://api.open-meteo.com/v1/forecast?{weather_query}")
        current = weather_data["current"]
        condition = WEATHER_CODES.get(current.get("weather_code"), "Unknown conditions")

        location = ", ".join(filter(None, [place.get("name"), place.get("country")]))
        return (
            f"Weather in {location}: {condition}, "
            f"{current['temperature_2m']}°C (feels like {current['apparent_temperature']}°C), "
            f"humidity {current['relative_humidity_2m']}%, "
            f"wind {current['wind_speed_10m']} km/h."
        )
    except (URLError, TimeoutError, KeyError) as error:
        return f"Failed to fetch weather for '{args.city}': {error}"


weather_tool = Tool(
    name="get_weather",
    description="Get the current weather conditions and temperature for a given city",
    args=WeatherArgs,
    execute=get_weather,
)
