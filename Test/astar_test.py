import math

import pytest

from astar import find_route
from cost import edge_time_hours
from grid import AIRPORTS, NORTH_ATLANTIC, haversine_km
from wind import make_jet_stream, zero_wind

G = NORTH_ATLANTIC
TAS = 250.0
LHR = G.nearest_node(*AIRPORTS["LHR"])
JFK = G.nearest_node(*AIRPORTS["JFK"])
JET = make_jet_stream(center_lat=45.0, width_deg=4.0, peak_ms=60.0)


def route_time(route, wind):
    """Total flight time of a route, flown through the given wind."""
    total = 0.0
    for a, b in zip(route, route[1:]):
        total += edge_time_hours(*G.coords(a), *G.coords(b), wind, TAS)
    return total


def test_route_starts_and_ends_at_the_airports():
    route = find_route(G, LHR, JFK, zero_wind, TAS, max_wind_ms=0.0)
    assert route[0] == LHR
    assert route[-1] == JFK


def test_route_is_a_valid_walk_on_the_grid():
    route = find_route(G, LHR, JFK, zero_wind, TAS, max_wind_ms=0.0)
    assert all(G.in_bounds(n) for n in route)
    assert len(set(route)) == len(route), "visits a node twice"
    for a, b in zip(route, route[1:]):
        assert max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1, "jumps more than one cell"


def test_start_equals_goal():
    assert find_route(G, LHR, LHR, zero_wind, TAS, max_wind_ms=0.0) == [LHR]


def test_zero_wind_route_is_not_faster_than_the_straight_line():
    route = find_route(G, LHR, JFK, zero_wind, TAS, max_wind_ms=0.0)
    straight_line_hours = haversine_km(*G.coords(LHR), *G.coords(JFK)) / (TAS * 3.6)
    assert route_time(route, zero_wind) >= straight_line_hours * 0.999


def test_astar_finds_the_same_time_as_dijkstra():
    # A huge max wind makes h almost 0, which turns A* into Dijkstra.
    astar = find_route(G, JFK, LHR, JET, TAS, max_wind_ms=60.0)
    dijkstra = find_route(G, JFK, LHR, JET, TAS, max_wind_ms=1e9)
    assert route_time(astar, JET) == pytest.approx(route_time(dijkstra, JET))


def test_eastbound_route_uses_the_jet_stream():
    ignoring_wind = find_route(G, JFK, LHR, zero_wind, TAS, max_wind_ms=0.0)
    using_wind = find_route(G, JFK, LHR, JET, TAS, max_wind_ms=60.0)
    assert route_time(using_wind, JET) < route_time(ignoring_wind, JET)


def test_westbound_route_avoids_the_jet_stream():
    ignoring_wind = find_route(G, LHR, JFK, zero_wind, TAS, max_wind_ms=0.0)
    using_wind = find_route(G, LHR, JFK, JET, TAS, max_wind_ms=60.0)
    assert route_time(using_wind, JET) < route_time(ignoring_wind, JET)


def test_unreachable_goal_returns_empty_list():
    def storm(lat, lon):
        return (-1000.0, 0.0)   # blows west at 1000 m/s everywhere: no eastbound edge is possible

    assert find_route(G, JFK, LHR, storm, TAS, max_wind_ms=1000.0) == []