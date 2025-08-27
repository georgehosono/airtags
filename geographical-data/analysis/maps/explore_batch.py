import pandas as pd


def explore_batch(traj_gdf, idx):
    batch = (
        traj_gdf[traj_gdf["num_reports"] >= 10][
            traj_gdf["duration"] < pd.Timedelta(1, "h")
        ]
        .sort_values(
            by="geometry",
            key=lambda s: s.apply(lambda loc: loc.length),
            ascending=False,
        )
        .iloc[[idx]]
    )
    # print(batch)
    return batch.drop("duration", axis=1).explore()
