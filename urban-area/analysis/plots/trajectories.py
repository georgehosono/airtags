import pandas as pd
import movingpandas as mpd
import plotly.express as px
import plotly.graph_objects as go


def get_traj_lengths_reduced(gdf):
    batches = gdf.groupby("datePublished")
    dates = []
    trajectories = []

    for ts, batch in batches:
        dates.append(ts)
        if len(batch) < 2:
            trajectories.append(None)
            continue
        batch.timestamp = batch.timestamp.dt.tz_localize(None)
        traj = mpd.Trajectory(batch, ts, t="timestamp")
        trajectories.append(traj)

    lengths = []
    for traj in trajectories:
        try:
            m = traj.get_length()
        except:
            m = 0.0
        lengths.append(m)
    traj_lengths = pd.DataFrame({"datePublished": dates, "length_m": lengths})

    # lower = traj_lengths.length_m.quantile(0.01)
    # upper = traj_lengths.length_m.quantile(0.99)

    traj_lengths_reduced = traj_lengths

    # traj_lengths_reduced = traj_lengths_reduced[traj_lengths_reduced.length_m > lower]
    # traj_lengths_reduced = traj_lengths_reduced[traj_lengths_reduced.length_m < upper]
    return traj_lengths_reduced


def trajectory_lengths_plot(traj_lengths_reduced):
    fig = px.histogram(traj_lengths_reduced, x="length_m", histnorm="percent")
    fig.update_layout(
        xaxis_title="Trajectory Length (m)",
        yaxis_title="Fraction of Trajectories (%)",
    )

    return fig


def trajectory_lengths_histogram(traj_lengths_reduced):
    fig = go.Figure(
        data=[
            go.Histogram(
                x=traj_lengths_reduced["length_m"],
                cumulative_enabled=True,
                histnorm="percent",
            )
        ]
    )

    return fig


def trajectory_length_stats(traj_lengths_reduced):
    mean = traj_lengths_reduced["length_m"].mean()
    median = traj_lengths_reduced["length_m"].median()
    top_quartile = traj_lengths_reduced["length_m"].quantile(0.75)
    std = traj_lengths_reduced["length_m"].std()
    maximum = traj_lengths_reduced["length_m"].max()

    print(
        f"mean: {mean}\nmedian: {median}\nstd_dev: {std}\nmax: {maximum}\ntop quartile: {top_quartile}"
    )
