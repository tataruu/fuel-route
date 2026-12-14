import heapq
import math

from cost import edge_time_hours
from grid import haversine_km

MS_TO_KMH = 3.6

# The 8 moves from a node: every (d_row, d_col) around it except staying put.
MOVES = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)]


def find_route(grid, start, goal, wind, tas_ms, max_wind_ms):
    """Fastest route from start to goal as a list of (row, col) nodes, or [] if none.

    A* search: like Dijkstra, but the heap is ordered by g + h, where
    g = best known flight time from start (hours) and
    h = a lower bound on the time left: straight-line distance to the goal
        divided by the fastest possible ground speed (airspeed + strongest wind).
    """
    goal_lat, goal_lon = grid.coords(goal)
    fastest_kmh = (tas_ms + max_wind_ms) * MS_TO_KMH

    def h(node):
        lat, lon = grid.coords(node)
        return haversine_km(lat, lon, goal_lat, goal_lon) / fastest_kmh

    g = {start: 0.0}            # best known time from start to each node
    came_from = {}              # node -> the node before it on the best path
    finished = set()            # nodes whose best time is final
    heap = [(h(start), start)]  # (g + h, node)

    while heap:
        _, node = heapq.heappop(heap)
        if node in finished:
            continue            # an old, worse entry for a node we already finished
        finished.add(node)

        if node == goal:
            return _rebuild_path(came_from, goal)

        lat, lon = grid.coords(node)
        for d_row, d_col in MOVES:
            neighbour = (node[0] + d_row, node[1] + d_col)
            if not grid.in_bounds(neighbour) or neighbour in finished:
                continue

            n_lat, n_lon = grid.coords(neighbour)
            new_g = g[node] + edge_time_hours(lat, lon, n_lat, n_lon, wind, tas_ms)

            if new_g < g.get(neighbour, math.inf):
                g[neighbour] = new_g
                came_from[neighbour] = node
                heapq.heappush(heap, (new_g + h(neighbour), neighbour))

    return []                   # heap empty: the goal can't be reached


def _rebuild_path(came_from, goal):
    """Walk back from the goal along came_from, then reverse."""
    path = [goal]
    while path[-1] in came_from:
        path.append(came_from[path[-1]])
    path.reverse()
    return path