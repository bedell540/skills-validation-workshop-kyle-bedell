from kyle_travel_mcp.server import (
    check_if_kyle_visited_city,
    get_all_cities_kyle_visited,
)


def test_check_visited_city_success() -> None:
    res = check_if_kyle_visited_city("Grand Rapids, MI")
    assert res["status"] == "success"
    assert res["has_visited"] is True
    assert res["city"] == "Grand Rapids"
    assert res["coordinates"]["latitude"] == 42.9634
    assert res["coordinates"]["longitude"] == -85.6681


def test_check_visited_city_case_insensitive() -> None:
    res = check_if_kyle_visited_city("holland")
    assert res["status"] == "success"
    assert res["has_visited"] is True
    assert res["city"] == "Holland"


def test_check_not_visited_city() -> None:
    res = check_if_kyle_visited_city("Chicago, IL")
    assert res["status"] == "success"
    assert res["has_visited"] is False
    assert res["coordinates"] is None
    assert "No, Kyle has not visited" in res["message"]


def test_get_all_visited_cities() -> None:
    res = get_all_cities_kyle_visited()
    assert res["status"] == "success"
    assert res["total_visited_cities"] == 4
    city_names = [c["city"] for c in res["cities"]]
    assert "Grand Rapids" in city_names
    assert "Holland" in city_names
    assert "Traverse City" in city_names
    assert "Detroit" in city_names
