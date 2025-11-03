# Based out output by Claude Sonnet 4.5

import geopandas as gpd
import pandas as pd
import numpy as np
from scipy.spatial import KDTree
import networkx as nx
from shapely.geometry import LineString
from typing import List, Dict
import matplotlib.pyplot as plt


class TrajectoryRecovery:
    def __init__(
        self,
        gdf,
        time_col="timestamp",
        max_speed=10.0,
        max_time_gap=100.0,
        window_size=200,
        window_overlap=50,
        max_neighbors=30,
        start_cost=20.0,
        end_cost=10.0,
    ):
        self.gdf = gdf.copy()
        self.time_col = time_col
        self.max_speed = max_speed
        self.max_time_gap = max_time_gap
        self.window_size = window_size
        self.window_overlap = window_overlap
        self.max_neighbors = max_neighbors
        self.start_cost = start_cost
        self.end_cost = end_cost

        # Add index to track original observations
        self.gdf["obs_id"] = range(len(self.gdf))

        # Extract coordinates
        self.gdf["x"] = self.gdf.geometry.x
        self.gdf["y"] = self.gdf.geometry.y

        min_time = self.gdf[self.time_col].min()
        self.gdf[self.time_col] = self.gdf[self.time_col].map(
            lambda t: (t - min_time).total_seconds()
        )

    def partition_by_time(self) -> List[gpd.GeoDataFrame]:
        gdf_sorted = self.gdf.sort_values(self.time_col).reset_index(drop=True)
        windows = []

        for i in range(0, len(gdf_sorted), self.window_size - self.window_overlap):
            end_idx = min(i + self.window_size, len(gdf_sorted))
            window = gdf_sorted.iloc[i:end_idx]
            windows.append(window)

        print(f"Created {len(windows)} temporal windows")
        return windows

    def plot_graph(self, G):
        fig, ax = plt.subplots()
        pos = nx.arf_layout(G, a=1.1)
        nx.draw_networkx(G, pos=pos, ax=ax, node_size=50)
        display(fig)

    def build_sparse_graph(self, window_gdf: gpd.GeoDataFrame) -> nx.DiGraph:
        """Build a sparse directed graph for one window"""
        G = nx.DiGraph()

        # Extract data
        positions = np.column_stack([window_gdf["x"].values, window_gdf["y"].values])
        times = window_gdf[self.time_col].values
        indices = window_gdf["obs_id"].values

        # Build spatial index
        tree = KDTree(positions)

        # Add observation nodes
        for idx, (_, row) in enumerate(window_gdf.iterrows()):
            G.add_node(row["obs_id"], x=row["x"], y=row["y"], time=row[self.time_col])

        # Add edges based on spatial-temporal proximity
        for idx, (_, row_i) in enumerate(window_gdf.iterrows()):
            pos_i = positions[idx]
            time_i = times[idx]
            obs_id_i = indices[idx]

            # Query nearest spatial neighbors
            distances, neighbor_indices = tree.query(
                pos_i, k=min(self.max_neighbors + 1, len(positions))
            )

            # Check each neighbor
            for dist, neighbor_idx in zip(distances[1:], neighbor_indices[1:]):
                time_j = times[neighbor_idx]
                obs_id_j = indices[neighbor_idx]

                time_gap = time_j - time_i

                # Only link forward in time
                if time_gap <= 0 or time_gap > self.max_time_gap:
                    continue

                # Compute link cost (distance + time penalty)
                cost = dist + 0.1 * time_gap

                G.add_edge(
                    obs_id_i,
                    obs_id_j,
                    weight=cost,
                    capacity=1,
                    distance=dist,
                    time_gap=time_gap,
                )

        return G

    def solve_window_flow(self, G: nx.DiGraph) -> Dict:
        """Solve minimum cost flow for one window"""
        if len(G.nodes()) == 0:
            return {}

        obs_nodes = [n for n in G.nodes() if n not in ["source", "sink"]]
        n_obs = len(obs_nodes)

        if n_obs == 0:
            return {}

        # Add source and sink with balanced demand
        # Source supplies flow, sink demands it
        # Each observation must have exactly 1 unit of flow through it
        G.add_node("source", demand=-n_obs / 20)
        G.add_node("sink", demand=n_obs / 20)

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
            flow_dict = nx.min_cost_flow(G)
            return flow_dict
        except nx.NetworkXUnfeasible:
            print("Warning: Infeasible flow problem in window")

    def extract_trajectories_from_flow(
        self, flow_dict: Dict, G: nx.DiGraph
    ) -> List[List[int]]:
        """Extract trajectory paths from flow solution"""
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
                print(trajectory)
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
        """Stitch trajectories across window boundaries"""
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
        """
        Main method to recover all trajectories.

        Returns:
        --------
        GeoDataFrame with trajectory LineStrings and metadata
        """
        print("Starting trajectory recovery...")

        # Step 1: Partition into windows
        windows = self.partition_by_time()

        # Step 2: Process each window
        all_trajectories = []
        for i, window in enumerate(windows):
            print(
                f"Processing window {i + 1}/{len(windows)} ({len(window)} observations)..."
            )

            # Build graph
            G = self.build_sparse_graph(window)
            self.plot_graph(G)
            print(
                f"  Graph: {len(G.nodes())} nodes, {len(G.edges())} edges, {nx.number_weakly_connected_components(G)} components"
            )

            # Solve flow
            flow_dict = self.solve_window_flow(G)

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
            traj_obs = self.gdf[self.gdf["obs_id"].isin(obs_ids)].sort_values(
                self.time_col
            )

            if len(traj_obs) < 2:
                continue

            # Create LineString
            coords = [(row["x"], row["y"]) for _, row in traj_obs.iterrows()]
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
            self.gdf.loc[self.gdf["obs_id"].isin(obs_ids), "trajectory_id"] = traj_id

        print(f"Recovered {len(trajectories_gdf)} trajectories")
        print(
            f"Assigned {(self.gdf['trajectory_id'] >= 0).sum()}/{len(self.gdf)} observations"
        )

        return trajectories_gdf
