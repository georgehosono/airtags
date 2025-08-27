import matplotlib.pyplot as plt
from ..params import figsize


def batch_stats_plot(gdf):
    publishes = gdf.value_counts("datePublished").reset_index()
    num_bins = 25

    fig, ax = plt.subplots(figsize=figsize)
    ax.hist(publishes["count"], bins=num_bins)
    ax.set_xlim((0, 200))
    ax.set_xlabel("Batch Size (number of reports)")
    ax.set_ylabel("Number of Batches (log scale)")
    ax.set_yscale("log")
    fig.tight_layout()

    return fig


def batch_stats(gdf):
    publishes = gdf.value_counts("datePublished").reset_index()

    mean = publishes["count"].mean()
    median = publishes["count"].median()
    top_quartile = publishes["count"].quantile(0.75)
    std = publishes["count"].std()
    maximum = publishes["count"].max()

    print(
        f"mean: {mean}\nmedian: {median}\nstd_dev: {std}\nmax: {maximum}\ntop quartile: {top_quartile}"
    )

    print(publishes[publishes["count"] > 1])
    print((publishes["count"] >= 5).sum())

    return publishes
