import matplotlib
import pandas as pd
import geopandas as gpd

from analysis.params import (
    MATPLOTLIB_RC_PARAMS,
    GEOJSON_DATA_PATH,
    KEY_TIMES_PATH,
    DEVICE_LOCATIONS_PATH,
    CUMULATIVE_DISTANCE_PLOT_PATH,
    BATCH_SIZES_PLOT_PATH,
    DATE_PUBLISHED_PLOT_PATH,
    TIMESTAMPS_PLOT_PATH,
    TIMESTAMP_TIME_OF_DAY_PLOT_PATH,
    RECOVERED_PATH_EXAMPLE_MAP_PATH,
)

from analysis.plots.batch_stats import batch_stats_plot
from analysis.plots.date_published import date_published_plot
from analysis.plots.distances_cumulative import distances_cumulative_plot
from analysis.plots.timestamps_time_of_day import timestamps_by_time_of_day_plot
from analysis.plots.timestamps import timestamps_plot

from analysis.maps.person import plot_person_trajectory

from analysis.util.traj_gdf import get_traj_gdf
from analysis.util.preprocess import (
    preprocess_data,
    preprocess_device_locations,
    check_duplicates,
)


def main():
    matplotlib.rcParams.update(MATPLOTLIB_RC_PARAMS)

    print("reading data...")
    gdf = gpd.read_file(GEOJSON_DATA_PATH)
    key_times = pd.read_csv(KEY_TIMES_PATH)

    print("preprocessing data...")
    gdf = preprocess_data(gdf, key_times)

    gdf[gdf.duplicated("finder_public_key", keep=False)].groupby(
        "finder_public_key"
    ).apply(check_duplicates, include_groups=False)

    device_locations = pd.read_csv(DEVICE_LOCATIONS_PATH)
    device_locations = preprocess_device_locations(device_locations)

    print(f"generating '{CUMULATIVE_DISTANCE_PLOT_PATH}'...")
    distances = gdf.distance(device_locations.loc[gdf.device_id].reset_index(drop=True))
    fig = distances_cumulative_plot(distances)
    fig.savefig(CUMULATIVE_DISTANCE_PLOT_PATH, format="pgf")

    print(f"generating '{BATCH_SIZES_PLOT_PATH}'...")
    fig = batch_stats_plot(gdf)
    fig.savefig(BATCH_SIZES_PLOT_PATH, format="pgf")

    print(f"generating '{DATE_PUBLISHED_PLOT_PATH}'...")
    fig = date_published_plot(gdf)
    fig.savefig(DATE_PUBLISHED_PLOT_PATH, format="pgf")

    # print(f"generating '{TIMESTAMPS_PLOT_PATH}'...")
    # fig = timestamps_plot(gdf)
    # fig.savefig(TIMESTAMPS_PLOT_PATH, format="pgf")

    # print(f"generating '{TIMESTAMP_TIME_OF_DAY_PLOT_PATH}'...")
    # fig = timestamps_by_time_of_day_plot(gdf)
    # fig.savefig(TIMESTAMP_TIME_OF_DAY_PLOT_PATH, format="pgf")

    # print(f"generating '{RECOVERED_PATH_EXAMPLE_MAP_PATH}'...")

    # traj_gdf = get_traj_gdf(gdf)

    # idx = 15824
    # found_person, fig = plot_person_trajectory(traj_gdf, idx)
    # fig.savefig(RECOVERED_PATH_EXAMPLE_MAP_PATH, dpi=600, bbox_inches="tight")


if __name__ == "__main__":
    main()
