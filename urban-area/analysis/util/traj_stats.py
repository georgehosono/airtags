import datetime
import pandas as pd


def trajectory_stats(trajectories):
    count = 0
    too_fast = 0
    lengths = []
    counts = []
    for traj in trajectories:
        if traj.get_duration() < datetime.timedelta(minutes=60):
            continue
        # if traj.get_length() < 100:
        # continue
        avg_speed = traj.get_length() / traj.get_duration().total_seconds()
        if avg_speed > 50:
            too_fast += 1
            continue
        if traj.size() < 10:
            continue
        count += 1
        counts.append(traj.size())
        lengths.append(traj.get_length())
    print(f"count: {count}")
    print(f"too fast: {too_fast}")
    lens = pd.Series(lengths)
    sizes = pd.Series(counts)

    min_dist = lens.min()
    mean = lens.mean()
    median = lens.median()
    top_quartile = lens.quantile(0.75)
    std = lens.std()
    maximum = lens.max()

    print(
        f"DISTANCE TRAVELED:\nmean: {mean}\nmedian: {median}\nstd_dev: {std}\nmax: {maximum}\ntop quartile: {top_quartile}\nmin: {min_dist}\n"
    )

    min_dist = sizes.min()
    mean = sizes.mean()
    median = sizes.median()
    top_quartile = sizes.quantile(0.75)
    std = sizes.std()
    maximum = sizes.max()

    print(
        f"NUMBER OF REPORTS:\nmean: {mean}\nmedian: {median}\nstd_dev: {std}\nmax: {maximum}\ntop quartile: {top_quartile}\nmin: {min_dist}"
    )


def trajectory_velocities(trajectories):
    for traj in trajectories:
        if traj.get_length() > 5000:
            v = traj.get_length() / traj.get_duration().total_seconds()
            print(f"{v} m/s")
            print(traj.size())
            break
