# Based out output by Claude Sonnet 4.5

from typing import Dict, List

import geopandas as gpd
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from ortools.graph.python import min_cost_flow
from tqdm.auto import tqdm
from IPython.display import display
from scipy.spatial import KDTree
from shapely.geometry import LineString


class TrajectoryRecovery:
    def __init__(
        self,
        gdf: gpd.GeoDataFrame,
        dist_fn=None,
        time_col="timestamp",
        max_time_gap_s=100,
        max_distance_m=100,
        window_size=100,
        window_overlap=0,
        max_neighbors=30,
        start_cost=200.0,
        end_cost=100.0,
    ):
        self.gdf = gdf.copy()
        if dist_fn:
            self.dist_fn = dist_fn
        self.time_col = time_col
        self.max_time_gap = np.timedelta64(max_time_gap_s, "s")
        self.max_distance_m = max_distance_m
        self.window_size = window_size
        self.window_overlap = window_overlap
        self.max_neighbors = max_neighbors
        self.start_cost = start_cost
        self.end_cost = end_cost

    def dist_fn(self, idx_a, idx_b, gdf: gpd.GeoDataFrame):
        a = gdf.loc[idx_a]
        b = gdf.loc[idx_b]
        euclidean = a.geometry.distance(b.geometry)
        time = a[self.time_col] - b[self.time_col]
        return int(10 * euclidean + time / np.timedelta64(1, "s"))

    def partition_by_time(self) -> List[gpd.GeoDataFrame]:
        gdf_sorted = self.gdf.sort_values(self.time_col).reset_index(drop=True)
        windows = []

        for i in range(0, len(gdf_sorted), self.window_size - self.window_overlap):
            end_idx = min(i + self.window_size, len(gdf_sorted))
            window = gdf_sorted.iloc[i:end_idx]
            windows.append(window)

        print(f"Created {len(windows)} windows")
        return windows

    def build_graph(self, window_gdf: gpd.GeoDataFrame) -> nx.DiGraph:
        G = nx.DiGraph()
        window_gdf = window_gdf.reset_index()

        # Extract data
        positions = np.column_stack(
            [window_gdf.geometry.x.values, window_gdf.geometry.y.values]
        )
        times = window_gdf[self.time_col].values

        # Build spatial index
        tree = KDTree(positions)

        # Add observation nodes
        for idx, row in window_gdf.iterrows():
            G.add_node(idx, x=row.geometry.x, y=row.geometry.y, time=row[self.time_col])

        # Add edges based on spatial-temporal proximity
        for idx, row_i in window_gdf.iterrows():
            # Query nearest spatial neighbors
            distances, neighbor_indices = tree.query(
                positions[idx], k=min(self.max_neighbors + 1, len(positions))
            )

            # Check each neighbor
            for dist, neighbor_idx in zip(distances[1:], neighbor_indices[1:]):
                time_gap = times[idx] - times[neighbor_idx]

                # Only link forward in time
                if time_gap <= np.timedelta64(0) or time_gap > self.max_time_gap:
                    continue

                if (
                    window_gdf.loc[idx].geometry.distance(
                        window_gdf.loc[neighbor_idx].geometry
                    )
                    > self.max_distance_m
                ):
                    continue

                cost = self.dist_fn(idx, neighbor_idx, window_gdf)

                G.add_edge(
                    idx,
                    neighbor_idx,
                    weight=cost,
                    capacity=1,
                )
        assert nx.is_directed_acyclic_graph(G)
        return G

    def solve_window_flow(self, G: nx.DiGraph) -> Dict:
        smcf = min_cost_flow.SimpleMinCostFlow()

        for tail, head, data in G.edges(data=True):
            arc = smcf.add_arc_with_capacity_and_unit_cost(
                tail, int(head), data["capacity"], data["weight"]
            )

        obs_nodes = [n for n in G.nodes() if n not in ["source", "sink"]]
        n_obs = len(obs_nodes)

        # Add source and sink
        demand = int(np.sqrt(n_obs))
        G.add_node("source", demand=-demand)
        G.add_node("sink", demand=demand)

        # Connect source to all observations (trajectory starts)
        for node in obs_nodes:
            G.add_edge("source", node, weight=self.start_cost, capacity=1)

        # Connect all observations to sink (trajectory ends)
        for node in obs_nodes:
            G.add_edge(node, "sink", weight=self.end_cost, capacity=1)

        # Check path exists
        if not nx.has_path(G, "source", "sink"):
            print("No path from source to sink!")

        # Solve min cost flow
        try:
            # flow_dict = nx.max_flow_min_cost(G, "source", "sink")
            flow_dict = nx.min_cost_flow(G)
            print(f"flow dict {flow_dict}")
            return flow_dict
        except nx.NetworkXUnfeasible:
            print("Warning: Infeasible flow problem in window")

    def extract_trajectories_from_flow(
        self, flow_dict: Dict, G: nx.DiGraph
    ) -> List[List[int]]:
        trajectories = []

        # Find trajectory starts (flow from source)
        starts = [
            node
            for node, flow in flow_dict["source"].items()
            if flow > 0 and node != "sink"
        ]

        # Trace each trajectory
        for start in starts:
            trajectory = [start]
            current = start

            # Follow the flow
            while current in flow_dict and current != "sink":
                next_nodes = [
                    node
                    for node, flow in flow_dict[current].items()
                    if flow > 0 and node != "sink"
                ]

                if not next_nodes:
                    break

                # Should only be one next node (capacity=1)
                next_node = next_nodes[0]
                trajectory.append(next_node)
                current = next_node

            trajectories.append(trajectory)

        return trajectories

    def stitch_window_trajectories(
        self, all_trajectories: List[List[List[int]]], windows: List[gpd.GeoDataFrame]
    ) -> List[List[int]]:
        if len(all_trajectories) <= 1:
            return all_trajectories[0] if all_trajectories else []

        # Flatten and track which window each trajectory came from
        traj_with_window = []
        for window_idx, trajs in enumerate(all_trajectories):
            for traj in trajs:
                traj_with_window.append((window_idx, traj))

        # Simple stitching: merge trajectories that share observations
        merged = []
        used = set()

        for i, (win_i, traj_i) in enumerate(traj_with_window):
            if i in used:
                continue

            current_traj = list(traj_i)
            used.add(i)

            # Try to extend with trajectories from next window
            changed = True
            while changed:
                changed = False
                for j, (win_j, traj_j) in enumerate(traj_with_window):
                    if j in used or win_j <= win_i:
                        continue

                    # Check if end of current matches start of candidate
                    if current_traj[-1] == traj_j[0]:
                        current_traj.extend(traj_j[1:])
                        used.add(j)
                        changed = True
                        break

            merged.append(current_traj)

        return merged

    def recover_trajectories(self) -> gpd.GeoDataFrame:
        print("Starting trajectory recovery...")

        # Step 1: Partition into windows
        windows = self.partition_by_time()

        # Step 2: Process each window
        all_trajectories = []
        for i, window in tqdm(enumerate(windows), total=len(windows)):
            # Build graph
            G = self.build_graph(window)
            self.plot_graph(G)
            print(
                f"  Graph: {len(G.nodes())} nodes, {len(G.edges())} edges, {nx.number_weakly_connected_components(G)} components"
            )

            # Solve flow
            flow_dict = self.solve_window_flow(G)
            if not flow_dict:
                continue

            # Extract trajectories
            trajectories = self.extract_trajectories_from_flow(flow_dict, G)
            all_trajectories.append(trajectories)
            print(f"  Found {len(trajectories)} trajectories")

        # Step 3: Stitch across windows
        print("Stitching trajectories across windows...")
        final_trajectories = self.stitch_window_trajectories(all_trajectories, windows)
        print(f"Final trajectory count: {len(final_trajectories)}")

        # Step 4: Create GeoDataFrame with trajectory LineStrings
        traj_data = []
        for traj_id, obs_ids in enumerate(final_trajectories):
            # Get observations for this trajectory
            traj_obs = self.gdf[self.gdf.index.isin(obs_ids)].sort_values(self.time_col)

            if len(traj_obs) < 2:
                continue

            # Create LineString
            coords = [
                (row.geometry.x, row.geometry.y) for _, row in traj_obs.iterrows()
            ]
            line = LineString(coords)

            # Metadata
            traj_data.append(
                {
                    "trajectory_id": traj_id,
                    "geometry": line,
                    "num_points": len(traj_obs),
                    "start_time": traj_obs[self.time_col].min(),
                    "end_time": traj_obs[self.time_col].max(),
                    "duration": traj_obs[self.time_col].max()
                    - traj_obs[self.time_col].min(),
                    "length": line.length,
                    "obs_ids": obs_ids,
                }
            )

        if traj_data:
            traj_df = pd.DataFrame.from_dict(traj_data)
        else:
            traj_df = pd.DataFrame(
                [],
                columns=[
                    "trajectory_id",
                    "geometry",
                    "num_points",
                    "start_time",
                    "end_time",
                    "duration",
                    "length",
                    "obs_ids",
                ],
            )
        trajectories_gdf = gpd.GeoDataFrame(
            traj_df, geometry="geometry", crs=self.gdf.crs
        )

        # Also create point version with trajectory labels
        self.gdf["trajectory_id"] = -1
        for traj_id, obs_ids in enumerate(final_trajectories):
            self.gdf.loc[self.gdf.index.isin(obs_ids), "trajectory_id"] = traj_id

        print(f"Recovered {len(trajectories_gdf)} trajectories")
        print(
            f"Assigned {(self.gdf['trajectory_id'] >= 0).sum()}/{len(self.gdf)} observations"
        )

        return trajectories_gdf

    def plot_graph(self, G):
        fig, ax = plt.subplots()
        pos = nx.arf_layout(G, a=2)
        nx.draw_networkx(G, pos=pos, ax=ax, node_size=50)
        display(fig)
