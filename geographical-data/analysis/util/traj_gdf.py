import geopandas as gpd
from shapely import GEOSException
from shapely import Point, LineString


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
