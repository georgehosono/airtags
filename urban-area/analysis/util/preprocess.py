import pandas as pd
import geopandas as gpd
from shapely import Point

from ..params import start_time, end_time


def preprocess_data(gdf, key_times):
    gdf = gdf[gdf.timestamp > start_time]
    gdf = gdf[gdf.timestamp < end_time]

    # Devices 7 and 13 failed partway through the experiment and so have been excluded
    gdf = gdf[gdf.device_id != 7]
    gdf = gdf[gdf.device_id != 13]

    gdf.reset_index(inplace=True, drop=True)
    gdf = gdf.to_crs(epsg=32616)

    key_times.adv_time = pd.to_datetime(key_times.adv_time)
    key_times.rename(columns={"key_hash": "id"}, inplace=True)
    key_times.drop(columns="device_id", inplace=True)
    gdf = gdf.merge(key_times, on="id", how="left")

    return gdf


def preprocess_device_locations(device_locations):
    device_locations = pd.read_csv("data/device_locations.csv")
    device_locations = device_locations.set_index("device_id")
    geometry = [
        Point(x, y)
        for (x, y) in zip(device_locations.longitude, device_locations.latitude)
    ]
    device_locations = gpd.GeoDataFrame(
        device_locations, geometry=geometry, crs="EPSG:4326"
    )
    device_locations = device_locations.to_crs(epsg=32616)
    return device_locations


def check_duplicates(group):
    group = group.drop("datePublished", axis=1)
    assert (group.iloc[0] == group.iloc[1]).all()
