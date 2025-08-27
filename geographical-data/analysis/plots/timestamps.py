import matplotlib.pyplot as plt
from ..params import figsize, start_time


def timestamps_plot(gdf):
    days_since_start = (gdf["timestamp"] - start_time).dt.total_seconds() / 86400
    fig, ax = plt.subplots(figsize=figsize)
    ax.hist(days_since_start, bins=84)
    ax.set_xlim(0, 7)
    ax.set_xlabel("Days Since Experiment Start")
    ax.set_xticks(range(8))
    ax.set_ylabel("Number of Reports")
    fig.tight_layout()

    return fig
