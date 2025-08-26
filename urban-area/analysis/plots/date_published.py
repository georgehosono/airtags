import matplotlib.pyplot as plt
from ..params import figsize, start_time


def date_published_plot(gdf):
    days_since_start = (gdf["datePublished"] - start_time).dt.total_seconds() / 86400
    fig, ax = plt.subplots(figsize=figsize)
    # ax.tick_params(axis='x', labelrotation=45)
    ax.hist(days_since_start, bins=120)
    ax.set_xticks(range(10))
    ax.set_xlabel(r"\texttt{datePublished} fields as days since experiment start")
    ax.set_ylabel("Number of Reports")
    # ax.set_yscale("log")
    fig.tight_layout()

    return fig
