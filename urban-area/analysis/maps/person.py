import matplotlib.pyplot as plt
import contextily as ctx


def plot_person_trajectory(traj_gdf, idx):
    fig, ax = plt.subplots(figsize=(10, 10))

    found_person = traj_gdf.loc[[idx]]
    found_person.to_crs(epsg=3857).plot(ax=ax)

    xmin, ymin, xmax, ymax = found_person.to_crs(epsg=3857).total_bounds
    # scale = 0.8
    ax.set_xlim(xmin - 100, xmax + 100)
    ax.set_ylim(ymin - 100, ymax + 100)

    ctx.add_basemap(ax, source=ctx.providers.OpenStreetMap.Mapnik)
    ax.axis("off")

    print(found_person.geometry.length)
    return found_person, fig
