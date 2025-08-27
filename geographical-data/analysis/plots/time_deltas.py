import matplotlib.pyplot as plt


def time_deltas_plot(time_delta_filtered):
    fig, ax = plt.subplots()
    ax.hist(time_delta_filtered, bins=100)
    # ax.set_xlim(0)
    ax.set_yscale("log")
    # ax.set_xlabel("Distance from tag (m)")
    # ax.set_ylabel("Number of reports")
    plt.tight_layout()
    plt.show()
    plt.close(fig)
