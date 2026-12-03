import os
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("osrm_routing_mcp")

OSRM_BASE_URL = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org")
USER_AGENT = os.getenv(
    "OSRM_USER_AGENT",
    "challenge-3-mcp-integration/1.0 (contact: student@example.com)",
)


def _get_json(url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute GET request with standardized headers, retries, and error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    transport = httpx.HTTPTransport(retries=3)
    with httpx.Client(timeout=25.0, headers=headers, transport=transport) as client:
        response = client.get(url, params=params)
        response.raise_for_status()
        return response.json()


def _format_distance(meters: float) -> dict[str, Any]:
    """Format meters into km and miles."""
    km = meters / 1000.0
    miles = meters * 0.000621371
    return {
        "meters": round(meters, 1),
        "kilometers": round(km, 2),
        "miles": round(miles, 2),
    }


def _format_duration(seconds: float) -> dict[str, Any]:
    """Format seconds into minutes and hours."""
    minutes = seconds / 60.0
    hours = minutes / 60.0
    return {
        "seconds": round(seconds, 1),
        "minutes": round(minutes, 1),
        "hours": round(hours, 2),
    }


@mcp.tool()
def calculate_route(
    start_latitude: float,
    start_longitude: float,
    end_latitude: float,
    end_longitude: float,
    profile: str = "driving",
    steps: bool = True,
    overview: str = "full",
    alternatives: bool = False,
) -> dict[str, Any]:
    """Calculate driving or travel route between two locations using OSRM HTTP API.

    API reference: https://project-osrm.org/docs/v26.6.1/http/#route-service

    Args:
        start_latitude: Origin latitude (e.g., 47.6062 for Seattle).
        start_longitude: Origin longitude (e.g., -122.3321 for Seattle).
        end_latitude: Destination latitude (e.g., 45.5152 for Portland).
        end_longitude: Destination longitude (e.g., -122.6784 for Portland).
        profile: Mode of transportation ('driving', 'walking', 'cycling'). Default: 'driving'.
        steps: Whether to return step-by-step turn directions. Default: True.
        overview: Level of route geometry detail ('full', 'simplified', 'false'). Default: 'full'.
        alternatives: Whether to search for alternative routes. Default: False.

    Returns:
        Structured route summary including distance, duration, turn-by-turn steps, and waypoints.
    """
    # Note: OSRM expects coordinates in {longitude},{latitude} order
    coordinates = f"{start_longitude},{start_latitude};{end_longitude},{end_latitude}"
    url = f"{OSRM_BASE_URL}/route/v1/{profile}/{coordinates}"
    params = {
        "overview": overview,
        "steps": "true" if steps else "false",
        "alternatives": "true" if alternatives else "false",
        "geometries": "geojson",
    }

    try:
        data = _get_json(url, params=params)
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Failed to calculate route via OSRM: {str(exc)}",
            "source": "OSRM (project-osrm.org)",
            "start": {"lat": start_latitude, "lon": start_longitude},
            "end": {"lat": end_latitude, "lon": end_longitude},
        }

    if data.get("code") != "Ok":
        return {
            "status": "error",
            "message": f"OSRM returned error code: {data.get('code')}",
            "details": data.get("message", ""),
        }

    routes = []
    for r in data.get("routes", []):
        legs = []
        for leg in r.get("legs", []):
            leg_steps = []
            for step in leg.get("steps", []):
                maneuver = step.get("maneuver", {})
                leg_steps.append(
                    {
                        "instruction": f"{maneuver.get('type', '')} {maneuver.get('modifier', '')}".strip(),
                        "name": step.get("name") or "Unnamed road",
                        "distance": _format_distance(step.get("distance", 0.0)),
                        "duration": _format_duration(step.get("duration", 0.0)),
                        "location": maneuver.get("location"),
                    }
                )

            legs.append(
                {
                    "summary": leg.get("summary", ""),
                    "distance": _format_distance(leg.get("distance", 0.0)),
                    "duration": _format_duration(leg.get("duration", 0.0)),
                    "steps": leg_steps,
                }
            )

        routes.append(
            {
                "distance": _format_distance(r.get("distance", 0.0)),
                "duration": _format_duration(r.get("duration", 0.0)),
                "weight_name": r.get("weight_name"),
                "legs": legs,
            }
        )

    return {
        "status": "success",
        "source": "OSRM (project-osrm.org)",
        "profile": profile,
        "start": {"latitude": start_latitude, "longitude": start_longitude},
        "end": {"latitude": end_latitude, "longitude": end_longitude},
        "routes_count": len(routes),
        "primary_route": routes[0] if routes else None,
        "routes": routes,
        "waypoints": data.get("waypoints", []),
    }


@mcp.tool()
def calculate_multi_stop_route(
    coordinates: list[list[float]],
    profile: str = "driving",
    steps: bool = True,
) -> dict[str, Any]:
    """Calculate a route passing through multiple sequential waypoints.

    Args:
        coordinates: List of [latitude, longitude] pairs in visited order (minimum 2 points).
                     Example: [[47.6062, -122.3321], [47.0379, -122.9007], [45.5152, -122.6784]]
        profile: Mode of travel ('driving', 'walking', 'cycling'). Default: 'driving'.
        steps: Whether to return step-by-step turn directions. Default: True.

    Returns:
        Structured multi-leg route summary with total distance and duration.
    """
    if len(coordinates) < 2:
        return {
            "status": "error",
            "message": "At least 2 coordinates (start and destination) are required.",
        }

    # Format into {lon},{lat};{lon},{lat}...
    coord_str = ";".join(f"{coord[1]},{coord[0]}" for coord in coordinates)
    url = f"{OSRM_BASE_URL}/route/v1/{profile}/{coord_str}"
    params = {
        "overview": "full",
        "steps": "true" if steps else "false",
        "geometries": "geojson",
    }

    try:
        data = _get_json(url, params=params)
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Failed to calculate multi-stop route via OSRM: {str(exc)}",
        }

    if data.get("code") != "Ok":
        return {
            "status": "error",
            "message": f"OSRM returned error code: {data.get('code')}",
        }

    primary = data.get("routes", [{}])[0]
    return {
        "status": "success",
        "source": "OSRM (project-osrm.org)",
        "profile": profile,
        "waypoints_count": len(coordinates),
        "total_distance": _format_distance(primary.get("distance", 0.0)),
        "total_duration": _format_duration(primary.get("duration", 0.0)),
        "legs_count": len(primary.get("legs", [])),
        "legs": [
            {
                "leg_index": idx,
                "summary": leg.get("summary", ""),
                "distance": _format_distance(leg.get("distance", 0.0)),
                "duration": _format_duration(leg.get("duration", 0.0)),
            }
            for idx, leg in enumerate(primary.get("legs", []))
        ],
    }


@mcp.tool()
def calculate_distance_matrix(
    coordinates: list[list[float]],
    profile: str = "driving",
) -> dict[str, Any]:
    """Compute travel time and distance matrix between all pairs of given coordinates using OSRM Table service.

    API reference: https://project-osrm.org/docs/v26.6.1/http/#table-service

    Args:
        coordinates: List of [latitude, longitude] pairs.
        profile: Mode of travel ('driving', 'walking', 'cycling'). Default: 'driving'.

    Returns:
        Durations (seconds) and distances (meters) table between all locations.
    """
    if len(coordinates) < 2:
        return {
            "status": "error",
            "message": "At least 2 coordinates are required for distance matrix.",
        }

    coord_str = ";".join(f"{coord[1]},{coord[0]}" for coord in coordinates)
    url = f"{OSRM_BASE_URL}/table/v1/{profile}/{coord_str}"
    params = {
        "annotations": "duration,distance",
    }

    try:
        data = _get_json(url, params=params)
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Failed to compute distance table: {str(exc)}",
        }

    return {
        "status": "success",
        "source": "OSRM (project-osrm.org)",
        "profile": profile,
        "durations_seconds": data.get("durations", []),
        "distances_meters": data.get("distances", []),
        "destinations": data.get("destinations", []),
        "sources": data.get("sources", []),
    }


@mcp.tool()
def get_nearest_road(
    latitude: float,
    longitude: float,
    profile: str = "driving",
    number: int = 1,
) -> dict[str, Any]:
    """Snap a coordinate to the nearest road network point using OSRM Nearest service.

    API reference: https://project-osrm.org/docs/v26.6.1/http/#nearest-service

    Args:
        latitude: Latitude to snap.
        longitude: Longitude to snap.
        profile: Mode of travel ('driving', 'walking', 'cycling'). Default: 'driving'.
        number: Number of nearest snapped points to return. Default: 1.

    Returns:
        Snapped waypoint coordinates and road name.
    """
    url = f"{OSRM_BASE_URL}/nearest/v1/{profile}/{longitude},{latitude}"
    params = {"number": number}

    try:
        data = _get_json(url, params=params)
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Failed to find nearest road: {str(exc)}",
        }

    waypoints = data.get("waypoints", [])
    return {
        "status": "success",
        "source": "OSRM (project-osrm.org)",
        "input": {"latitude": latitude, "longitude": longitude},
        "snapped_waypoints": [
            {
                "name": wp.get("name") or "Unnamed road",
                "snapped_location": {
                    "latitude": wp.get("location", [0, 0])[1],
                    "longitude": wp.get("location", [0, 0])[0],
                },
                "distance_to_road_meters": wp.get("distance"),
            }
            for wp in waypoints
        ],
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
