from unittest.mock import patch

import pytest
from osrm_routing_mcp.server import (
    calculate_distance_matrix,
    calculate_multi_stop_route,
    calculate_route,
    get_nearest_road,
)


def test_calculate_route_success() -> None:
    mock_osrm_response = {
        "code": "Ok",
        "routes": [
            {
                "distance": 280000.0,
                "duration": 10800.0,
                "weight_name": "routability",
                "legs": [
                    {
                        "summary": "I-5 S",
                        "distance": 280000.0,
                        "duration": 10800.0,
                        "steps": [
                            {
                                "name": "I-5 S",
                                "distance": 1000.0,
                                "duration": 40.0,
                                "maneuver": {
                                    "type": "depart",
                                    "modifier": "right",
                                    "location": [-122.3321, 47.6062],
                                },
                            }
                        ],
                    }
                ],
            }
        ],
        "waypoints": [
            {"name": "Seattle", "location": [-122.3321, 47.6062]},
            {"name": "Portland", "location": [-122.6784, 45.5152]},
        ],
    }

    with patch("osrm_routing_mcp.server._get_json", return_value=mock_osrm_response):
        result = calculate_route(
            start_latitude=47.6062,
            start_longitude=-122.3321,
            end_latitude=45.5152,
            end_longitude=-122.6784,
            profile="driving",
        )

        assert result["status"] == "success"
        assert result["profile"] == "driving"
        assert result["primary_route"]["distance"]["kilometers"] == 280.0
        assert result["primary_route"]["duration"]["hours"] == 3.0
        assert len(result["primary_route"]["legs"][0]["steps"]) == 1
        assert (
            result["primary_route"]["legs"][0]["steps"][0]["instruction"]
            == "depart right"
        )


def test_calculate_multi_stop_route_success() -> None:
    mock_response = {
        "code": "Ok",
        "routes": [
            {
                "distance": 350000.0,
                "duration": 14000.0,
                "legs": [
                    {
                        "summary": "I-5 S",
                        "distance": 150000.0,
                        "duration": 6000.0,
                    },
                    {
                        "summary": "I-5 S",
                        "distance": 200000.0,
                        "duration": 8000.0,
                    },
                ],
            }
        ],
    }

    coordinates = [
        [47.6062, -122.3321],
        [47.0379, -122.9007],
        [45.5152, -122.6784],
    ]

    with patch("osrm_routing_mcp.server._get_json", return_value=mock_response):
        result = calculate_multi_stop_route(coordinates=coordinates, profile="driving")

        assert result["status"] == "success"
        assert result["waypoints_count"] == 3
        assert result["legs_count"] == 2
        assert result["total_distance"]["kilometers"] == 350.0


def test_calculate_distance_matrix_success() -> None:
    mock_response = {
        "code": "Ok",
        "durations": [[0, 5000], [5000, 0]],
        "distances": [[0, 100000], [100000, 0]],
        "sources": [{"location": [-122.33, 47.60]}],
        "destinations": [{"location": [-122.67, 45.51]}],
    }

    coordinates = [[47.6062, -122.3321], [45.5152, -122.6784]]

    with patch("osrm_routing_mcp.server._get_json", return_value=mock_response):
        result = calculate_distance_matrix(coordinates=coordinates, profile="driving")

        assert result["status"] == "success"
        assert len(result["durations_seconds"]) == 2
        assert result["distances_meters"][0][1] == 100000


def test_get_nearest_road_success() -> None:
    mock_response = {
        "code": "Ok",
        "waypoints": [
            {
                "name": "4th Ave",
                "location": [-122.3320, 47.6063],
                "distance": 12.5,
            }
        ],
    }

    with patch("osrm_routing_mcp.server._get_json", return_value=mock_response):
        result = get_nearest_road(latitude=47.6062, longitude=-122.3321)

        assert result["status"] == "success"
        assert len(result["snapped_waypoints"]) == 1
        assert result["snapped_waypoints"][0]["name"] == "4th Ave"
        assert result["snapped_waypoints"][0]["distance_to_road_meters"] == 12.5
