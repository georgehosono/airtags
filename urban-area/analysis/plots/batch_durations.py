import matplotlib.pyplot as plt


def batch_durations_plot(gdf):
    durations = gdf.groupby("datePublished")["timestamp"].agg(
        lambda df: (df.max() - df.min()).total_seconds()
    )

    fig, ax = plt.subplots()
    filtered_durations = durations[durations >= 300][durations < 50000]
    ax.hist(filtered_durations, bins=50)
    # ax.set_xlim(0, 180)
    # ax.set_yscale("log")
    # ax.set_ylim(0, 100)

    return fig
