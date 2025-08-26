import matplotlib.pyplot as plt
import pandas as pd
from ..params import figsize


def timestamps_by_time_of_day_plot(gdf):
    timestamp_since_midnight_s = (
        gdf.timestamp.dt.hour
        + gdf.timestamp.dt.minute / 60
        + gdf.timestamp.dt.second / 3600
    )
    fig, ax = plt.subplots(figsize=figsize)
    ax.hist(timestamp_since_midnight_s, bins=24)

    ax.set_xlabel("Time of Day")
    ax.set_xlim((0, 24))
    ax.xaxis.set_ticks([0, 6, 12, 18, 24])

    ax.set_ylabel("Total Number of Reports")

    fig.tight_layout()
    pd.cut(timestamp_since_midnight_s, 24).value_counts().min()

    return fig
