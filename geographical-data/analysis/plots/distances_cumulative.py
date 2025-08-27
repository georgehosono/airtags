import matplotlib.pyplot as plt
from ..params import figsize


def distances_cumulative_plot(distances):
    # There are 699 reports more than a kilometer away from the tag they belong to.
    # We are filtering them out for the graphs at least.
    distances_filtered = distances[distances < 100]

    num_bins = 50

    fig, ax = plt.subplots(figsize=figsize)
    ax.hist(distances_filtered, bins=num_bins, cumulative=True)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Distance from tag (m)")
    ax.set_ylabel("Number of reports")
    fig.tight_layout()

    return fig
