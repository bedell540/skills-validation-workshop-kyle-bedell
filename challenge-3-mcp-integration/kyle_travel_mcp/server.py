from typing import Any

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("kyle_travel_mcp")

# Cities Kyle has visited with metadata and coordinates
VISITED_CITIES = {
    "grand rapids": {
        "city": "Grand Rapids",
        "state": "MI",
        "full_name": "Grand Rapids, MI",
        "visited": True,
        "latitude": 42.9634,
        "longitude": -85.6681,
        "description": "Grand Rapids, Michigan - Famous for craft breweries and art prize.",
    },
    "holland": {
        "city": "Holland",
        "state": "MI",
        "full_name": "Holland, MI",
        "visited": True,
        "latitude": 42.7875,
        "longitude": -86.1089,
        "description": "Holland, Michigan - Known for Lake Michigan beaches and Dutch heritage / Tulip Time.",
    },
    "traverse city": {
        "city": "Traverse City",
        "state": "MI",
        "full_name": "Traverse City, MI",
        "visited": True,
        "latitude": 44.7631,
        "longitude": -85.6206,
        "description": "Traverse City, Michigan - Renowned for Grand Traverse Bay and cherry festivals.",
    },
    "detroit": {
        "city": "Detroit",
        "state": "MI",
        "full_name": "Detroit, MI",
        "visited": True,
        "latitude": 42.3314,
        "longitude": -83.0458,
        "description": "Detroit, Michigan - Motor City, rich in automotive history and music culture.",
    },
}


def _normalize_city_name(city_name: str) -> str:
    """Normalize input city string for matching."""
    cleaned = city_name.strip().lower()
    # Remove common suffixes like ', mi', ', michigan', ', usa'
    for suffix in [", mi", " mi", ", michigan", " michigan", ", usa", " usa"]:
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)].strip()
    return cleaned


@mcp.tool()
def check_if_kyle_visited_city(city_name: str) -> dict[str, Any]:
    """Check whether Kyle has visited a specific city.

    Args:
        city_name: Name of the city to query (e.g. 'Grand Rapids, MI', 'Holland', 'Detroit', 'Chicago').

    Returns:
        Structured result indicating if Kyle has been to the city, including coordinates and details if visited.
    """
    key = _normalize_city_name(city_name)
    city_info = VISITED_CITIES.get(key)

    if city_info:
        return {
            "status": "success",
            "query": city_name,
            "has_visited": True,
            "city": city_info["city"],
            "state": city_info["state"],
            "full_name": city_info["full_name"],
            "coordinates": {
                "latitude": city_info["latitude"],
                "longitude": city_info["longitude"],
            },
            "description": city_info["description"],
            "message": f"Yes, Kyle has visited {city_info['full_name']}.",
        }

    return {
        "status": "success",
        "query": city_name,
        "has_visited": False,
        "city": city_name,
        "coordinates": None,
        "message": f"No, Kyle has not visited {city_name}. Kyle has only visited Grand Rapids, MI; Holland, MI; Traverse City, MI; and Detroit, MI.",
    }


@mcp.tool()
def get_all_cities_kyle_visited() -> dict[str, Any]:
    """Retrieve the full list of all cities Kyle has visited with their coordinates.

    Returns:
        List of visited cities, state, and geographic coordinates.
    """
    cities = list(VISITED_CITIES.values())
    return {
        "status": "success",
        "total_visited_cities": len(cities),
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
