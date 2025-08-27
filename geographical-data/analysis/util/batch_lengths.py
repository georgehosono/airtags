from shapely import LineString
from tqdm.notebook import tqdm


def get_batch_lengths(gdf):
    lengths = {}
    for _, publish in tqdm(gdf.sort_values("timestamp").groupby("datePublished")):
        num_reports = len(publish)
        if num_reports not in lengths:
            lengths[num_reports] = []

        distance = 0.0
        if num_reports != 1:
            distance = LineString(publish.sort_values("timestamp").geometry).length

        lengths[num_reports].append(distance)

    return lengths
