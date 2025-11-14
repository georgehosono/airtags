# Originally drafted by GPT-5 mini and edited by hand

import pandas as pd
import geopandas as gpd
import numpy as np
import shapely
from ortools.graph.python import min_cost_flow
from ortools.linear_solver import pywraplp
from collections import defaultdict

UNASSIGNED = -1


def solve_min_cost_flow(
    gdf: gpd.GeoDataFrame,
    max_spatial_dist=100.0,
    max_time_gap=100.0,
    start_cost=0,
    end_cost=0,
    time_weight=15.0,
    traj_size=17,
):
    """
    Solves the trajectory reconstruction problem with min-cost flow.
    gdf: GeoDataFrame with Point geometries and a 'time' column.
    """
    # Sort by time
    gdf = gdf.sort_values("timestamp").reset_index(drop=True)

    # Extract coordinates and time
    coords = np.array([(p.x, p.y, t) for p, t in zip(gdf.geometry, gdf["timestamp"])])
    n = len(coords)
    source, sink = n, n + 1

    # Initialize min-cost flow
    smcf = min_cost_flow.SimpleMinCostFlow()

    # Set node supply = 0 for all detections
    for i in range(n):
        smcf.set_node_supply(i, 0)
    supply = n // traj_size
    smcf.set_node_supply(source, supply)
    smcf.set_node_supply(sink, -supply)

    # Source → detection (track start)
    for i in range(n):
        smcf.add_arc_with_capacity_and_unit_cost(source, i, 1, start_cost)

    # Detection → sink (track end)
    for i in range(n):
        smcf.add_arc_with_capacity_and_unit_cost(i, sink, 1, end_cost)

    # Detection → detection (possible transitions)
    for i in range(n):
        xi, yi, ti = coords[i]
        for j in range(i + 1, n):
            xj, yj, tj = coords[j]
            dt = (tj - ti) / pd.Timedelta(1, "s")
            if 0 < dt <= max_time_gap:
                dist = np.hypot(xi - xj, yi - yj)
                if dist <= max_spatial_dist:
                    raw_cost = dist + time_weight * dt
                    cost = int(np.clip(-100 / raw_cost, -10000, -1))
                    smcf.add_arc_with_capacity_and_unit_cost(i, j, 1, cost)

    # Solve
    status = smcf.solve()

    if status != smcf.OPTIMAL:
        raise RuntimeError(f"Min-cost flow did not find an optimal solution: {status}")

    # Extract flow edges
    edges = []
    for i in range(smcf.num_arcs()):
        if smcf.flow(i) > 0:
            u, v = smcf.tail(i), smcf.head(i)
            if u < n and v < n:  # valid detections
                edges.append((u, v))

    successors = defaultdict(list)
    predecessors = defaultdict(list)
    for u, v in edges:
        successors[u].append(v)
        predecessors[v].append(u)

    # Extract chains (each is one trajectory)
    trajectories = []
    visited = set()
    for i in range(n):
        if i not in predecessors and i not in visited:
            chain = [i]
            cur = i
            while cur in successors:
                nxt = successors[cur][0]
                chain.append(nxt)
                visited.add(nxt)
                cur = nxt
            trajectories.append(chain)

    # Assign trajectory IDs
    traj_id = np.full(n, UNASSIGNED)
    for tid, chain in enumerate(trajectories):
        for idx in chain:
            traj_id[idx] = tid

    gdf["recovered_trajectory_id"] = traj_id
    return gdf, trajectories


def jaccard_distance(a, b):
    a_set = set(a.id)
    b_set = set(b.id)
    return 1 - len(a_set.intersection(b_set)) / len(a_set.union(b_set))


def hausdorff_distance(a, b):
    a_line = shapely.LineString(a.geometry)
    b_line = shapely.LineString(b.geometry)
    dist = shapely.hausdorff_distance(a_line, b_line)
    return dist


# gdf is a GeoDataFrame with a datePublished column a recoverd_trajectory_id column
def assign_recovered_to_real(gdf: gpd.GeoDataFrame, distance_fn=jaccard_distance):
    gdf = gdf.reset_index(drop=True)
    # assign an id to each point
    gdf["id"] = range(len(gdf))

    def list_or_na_1(d):
        if len(d) > 1:
            return list(d)
        else:
            return np.nan

    def list_or_na_10(d):
        if len(d) > 10:
            return list(d)
        else:
            return np.nan

    recovered = (
        gdf[gdf.recovered_trajectory_id != -1]
        .groupby("recovered_trajectory_id")
        .agg(list_or_na_1)
        .dropna()
        .reset_index(drop=True)
    )

    def has_enough_elements(x):
        try:
            return len(x) >= 10
        except Exception as e:
            print(e)
            return False

    true_paths = (
        gdf.groupby("datePublished").agg(list_or_na_10).dropna().reset_index(drop=True)
    )

    solver = pywraplp.Solver.CreateSolver("SCIP")
    assignments = {}

    # Create cost matrix and assignment variables
    costs = np.full([len(recovered), len(true_paths)], np.nan)
    for i, path in recovered.iterrows():
        for j, rec in true_paths.iterrows():
            costs[i][j] = distance_fn(path, rec)
            assignments[i, j] = solver.IntVar(0, 1, "")

    # Constraints
    # Assign each path to only one path. And for whichever set is smaller, make sure every path is assigned to another path.
    for i in range(len(recovered)):
        if len(recovered) < len(true_paths):
            solver.Add(
                solver.Sum([assignments[i, j] for j in range(len(true_paths))]) == 1
            )
        else:
            solver.Add(
                solver.Sum([assignments[i, j] for j in range(len(true_paths))]) <= 1
            )

    for j in range(len(true_paths)):
        if len(recovered) < len(true_paths):
            solver.Add(
                solver.Sum([assignments[i, j] for i in range(len(recovered))]) <= 1
            )
        else:
            solver.Add(
                solver.Sum([assignments[i, j] for i in range(len(recovered))]) == 1
            )

    # Objective
    objective_terms = []
    for i in range(len(recovered)):
        for j in range(len(true_paths)):
            objective_terms.append(costs[i][j] * assignments[i, j])
    solver.Minimize(solver.Sum(objective_terms))

    status = solver.Solve()

    assigned = {}
    assigned_costs = []
    mean = None
    if status == pywraplp.Solver.OPTIMAL or status == pywraplp.Solver.FEASIBLE:
        tot = solver.Objective().Value()
        mean = tot / len(recovered)
        print(f"Total cost = {tot}. Average Cost = {mean}")
        for i in range(len(recovered)):
            for j in range(len(true_paths)):
                if assignments[i, j].solution_value() > 0.5:
                    # print(
                    #     f"Recovered path {i} assigned to true path {j} with cost {costs[i][j]}"
                    # )
                    assigned_costs.append(costs[i][j])
                    assigned[i] = j
    else:
        print(f"no solution found. status: {status}")

    return assigned, recovered, true_paths, mean, assigned_costs
