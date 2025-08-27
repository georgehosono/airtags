import matplotlib.pyplot as plt


def batch_length_box_plot(batch_lengths):
    data = [batch_lengths[i] for i in range(201)]

    fig, ax = plt.subplots(figsize=(20, 5))

    ax.boxplot(data, sym="")
    ax.set_ylim(0, 2000)

    return fig
