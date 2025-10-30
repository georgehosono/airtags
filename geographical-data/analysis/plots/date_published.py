import pandas as pd
import matplotlib.pyplot as plt
from ..params import figsize, start_time


def date_published_plot(gdf):
    days_since_start = (
        pd.Series(gdf.groupby("datePublished").groups.keys()) - start_time
    ).dt.total_seconds() / 86400
    fig, ax = plt.subplots(figsize=figsize)
    ax.hist(days_since_start, bins=120)
    ax.set_xticks(range(10))
    ax.set_xlim(0)
    ax.set_xlabel("Days Since Start of Experiment")
    ax.set_ylabel("Number of Batches")
    # ax.set_yscale("log")
    fig.tight_layout()

    return fig
