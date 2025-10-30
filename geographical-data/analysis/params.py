import os
import pandas as pd

MATPLOTLIB_RC_PARAMS = {
    "pgf.texsystem": "pdflatex",
    "font.family": "serif",
    "text.usetex": True,
    "pgf.rcfonts": False,
    # Small font size (ChatGPT)
    "font.size": 8,  # affects all default text sizes
    "axes.labelsize": 8,  # x and y labels
    "xtick.labelsize": 7,  # x-axis tick labels
    "ytick.labelsize": 7,  # y-axis tick labels
    "legend.fontsize": 7,
    "axes.titlesize": 8,
}

figsize = (3.4, 2.55)

start = "2025-07-27T00:01-04:00"
end = "2025-08-02T23:59-04:00"
start_time = pd.to_datetime(start)
end_time = pd.to_datetime(end)

DATA_PATH = "data"
FIGURES_PATH = "figures"

GEOJSON_DATA_PATH = os.path.join(DATA_PATH, "full_week.geojson")
KEY_TIMES_PATH = os.path.join(DATA_PATH, "key_times.csv")
DEVICE_LOCATIONS_PATH = os.path.join(DATA_PATH, "device_locations.csv")
SINGLE_FINDER_REPORTS_PATH = os.path.join(DATA_PATH, "single_finder_reports.geojson")
SINGLE_FINDER_GROUND_TRUTH_PATH = os.path.join(
    DATA_PATH, "single_finder_ground_true.geojson"
)

CUMULATIVE_DISTANCE_PLOT_PATH = os.path.join(FIGURES_PATH, "distances_cumulative.pgf")
BATCH_SIZES_PLOT_PATH = os.path.join(FIGURES_PATH, "batch_sizes.pgf")
DATE_PUBLISHED_PLOT_PATH = os.path.join(FIGURES_PATH, "datePublished.pgf")
TIMESTAMPS_PLOT_PATH = os.path.join(FIGURES_PATH, "timestamps.pgf")
TIMESTAMP_TIME_OF_DAY_PLOT_PATH = os.path.join(
    FIGURES_PATH, "timestamp_time_of_day.pgf"
)
RECOVERED_PATH_EXAMPLE_MAP_PATH = os.path.join(FIGURES_PATH, "recovered_path.png")
