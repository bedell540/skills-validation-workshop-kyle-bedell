from typing import Any

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("snow_plows_available_mcp")

# Cities in Alaska with snow plows available with metadata and coordinates
SNOW_PLOW_CITIES = {
    "anchorage": {
        "city": "Anchorage",
        "state": "AK",
        "full_name": "Anchorage, AK",
        "has_snow_plows": True,
        "latitude": 61.2181,
        "longitude": -149.9003,
        "description": "Anchorage, Alaska - Major Alaskan city with municipal snow plows available.",
    },
    "fairbanks": {
        "city": "Fairbanks",
        "state": "AK",
        "full_name": "Fairbanks, AK",
        "has_snow_plows": True,
        "latitude": 64.8378,
        "longitude": -147.7164,
        "description": "Fairbanks, Alaska - Interior Alaska hub with dedicated winter snow plows available.",
    },
}


def _normalize_city_name(city_name: str) -> str:
    """Normalize input city string for matching."""
    cleaned = city_name.strip().lower()
    # Remove common suffixes like ', ak', ', alaska', ', usa'
    for suffix in [", ak", " ak", ", alaska", " alaska", ", usa", " usa"]:
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)].strip()
    return cleaned


@mcp.tool()
def check_if_city_has_snow_plows(city_name: str) -> dict[str, Any]:
    """Check whether a specific city has snow plows available.

    Args:
        city_name: Name of the city to query (e.g. 'Anchorage, AK', 'Fairbanks', 'Juneau', 'Seattle').

    Returns:
        Structured result indicating if snow plows are available, including coordinates and details.
    """
    key = _normalize_city_name(city_name)
    city_info = SNOW_PLOW_CITIES.get(key)

    if city_info:
        return {
            "status": "success",
            "query": city_name,
            "has_snow_plows": True,
            "city": city_info["city"],
            "state": city_info["state"],
            "full_name": city_info["full_name"],
            "coordinates": {
                "latitude": city_info["latitude"],
                "longitude": city_info["longitude"],
            },
            "description": city_info["description"],
            "message": f"Yes, snow plows are available in {city_info['full_name']}.",
        }

    return {
        "status": "success",
        "query": city_name,
        "has_snow_plows": False,
        "city": city_name,
        "coordinates": None,
        "message": f"No, snow plows are not available in {city_name}. Snow plows are only available in Anchorage, AK and Fairbanks, AK.",
    }


@mcp.tool()
def get_all_cities_with_snow_plows() -> dict[str, Any]:
    """Retrieve the full list of all cities that have snow plows available with their coordinates.

    Returns:
        List of cities with snow plows, state, and geographic coordinates.
    """
    cities = list(SNOW_PLOW_CITIES.values())
    return {
        "status": "success",
        "total_cities_with_snow_plows": len(cities),
        "cities": [
            {
                "city": c["city"],
                "state": c["state"],
                "full_name": c["full_name"],
                "latitude": c["latitude"],
                "longitude": c["longitude"],
                "description": c["description"],
            }
            for c in cities
        ],
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
