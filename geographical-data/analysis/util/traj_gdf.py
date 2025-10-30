import geopandas as gpd
from shapely import GEOSException
from shapely import Point, LineString
import networkx as nx
from tqdm.auto import tqdm
import pandas as pd


def get_traj_gdf(gdf):
    gdf_sorted = gdf.sort_values(["datePublished", "timestamp"])

    def to_line_string(group):
        try:
            group = group.sort_values("timestamp")
            return LineString(group.geometry.values)
        except GEOSException:
            return Point(group.geometry.values[0])

    trajectories = (
        gdf_sorted.groupby("datePublished")
        .apply(to_line_string, include_groups=True)
        .reset_index(name="geometry")
    )

    trajectory_data = (
        gdf_sorted.groupby("datePublished")
        .agg({"timestamp": ["min", "max"]})
        .reset_index()
    )

    # Flatten column names if needed
    trajectory_data.columns = ["datePublished", "start_time", "end_time"]
    trajectory_data["duration"] = trajectory_data.end_time - trajectory_data.start_time

    # Join with the trajectory geometries
    traj_gdf = trajectory_data.merge(trajectories, on="datePublished")
    traj_gdf = gpd.GeoDataFrame(traj_gdf, geometry="geometry", crs=gdf.crs)
    traj_gdf["num_reports"] = traj_gdf.geometry.apply(lambda loc: len(loc.coords))

    return traj_gdf


def combined_time_dist(row_i, row_j):
    sigma_d = 100
    sigma_t = 60
    D_threshold = 1.0

    # Time difference (seconds)
    dt = abs((row_j["start_time"] - row_i["end_time"]).total_seconds())

    # Spatial distance (meters)
    dspace = Point(row_i["end_point"]).distance(Point(row_j["start_point"]))

    # Combined distance
    D = (dspace / sigma_d) ** 2 + (dt / sigma_t) ** 2

    return D < D_threshold


def get_next_batch(gdf, potential_neighbors):
    gdf["start_point"] = gdf.geometry.apply(
        lambda g: Point(g.coords[0]) if g.geom_type == "LineString" else g
    )
    gdf["end_point"] = gdf.geometry.apply(
        lambda g: Point(g.coords[-1]) if g.geom_type == "LineString" else g
    )

    G = nx.Graph()
    G.add_nodes_from(gdf.index)

    for i, row_i in tqdm(gdf.iterrows(), total=len(gdf)):
        for j, row_j in gdf.iterrows():
            if i == j:
                continue
            # j starts after i ends
            if not (row_j.start_time > row_i.end_time):
                continue

            if potential_neighbors(row_i, row_j):
                G.add_edge(i, j)

    # Group connected features
    groups = list(nx.connected_components(G))
    return groups
    # group_map = {node: gid for gid, g in enumerate(groups) for node in g}
    # gdf["group_id"] = gdf.index.map(group_map)
    #


def group_spatiotemporal(
    gdf: gpd.GeoDataFrame,
    distance_metric,
    time_threshold="20 min",
    dist_threshold=100,
):
    """Fast spatio-temporal grouping without overlap."""
    time_threshold = pd.Timedelta(time_threshold)
    gdf = gdf.reset_index().copy()

    gdf["start_point"] = gdf.geometry.apply(
        lambda g: Point(g.coords[0]) if g.geom_type == "LineString" else g
    )
    gdf["end_point"] = gdf.geometry.apply(
        lambda g: Point(g.coords[-1]) if g.geom_type == "LineString" else g
    )

    # Create two GeoDataFrames for join
    end_gdf = gdf.copy()
    end_gdf = end_gdf.set_geometry("end_point")

    start_gdf = gdf.copy()
    start_gdf = start_gdf.set_geometry("start_point")

    # Narrow choices to batches that begin and end withing 100m of each other
    joined = end_gdf.sjoin(
        start_gdf,
        how="inner",
        predicate="dwithin",
        distance=dist_threshold,
    )

    joined = joined[
        (joined["start_time_right"] >= joined["end_time_left"])
        & ((joined["start_time_right"] - joined["end_time_left"]) <= time_threshold)
    ]

    G = nx.DiGraph()
    G.add_nodes_from(gdf.index)
    G.add_edges_from(zip(joined.index_left, joined.index_right))

    def get_next_batch(batch):
        neighbors = G.neighbors(batch["index"])
        next_batch = sorted(
            neighbors, key=lambda n: distance_metric(batch, gdf.loc[n])
        )[0]
        return next_batch

    # gdf["next_batch"] = gdf.apply(get_next_batch, axis=1)
    def get_candidates(batch):
        neighbors = G.neighbors(batch.name)
        return len(list(neighbors))

    gdf["num_candidates"] = gdf.apply(get_candidates, axis=1)
    return gdf

    # comps = nx.connected_components(G)

    # group_map = {node: gid for gid, comp in enumerate(comps) for node in comp}
    # gdf["group_id"] = gdf.index.map(group_map)
    # return gdf
