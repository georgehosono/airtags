See the cell outputs in `data_analysis.ipynb`.
You may also set up and run our experiments yourself.
However, for privacy reasons, we are unable to share the data collected through our experiments.
You will need to generate synthetic data that conforms to the description [here](#inputs).

## Setup

- Install [`uv`](https://docs.astral.sh/uv/getting-started/installation/)
- `uv sync`

## Inputs

- `data/full_week.geojson`: TODO
- `data/key_times.csv`: TODO`
- `data/device_locations.csv`: TODO

## Run

Generate figure with:

```py
uv run main.py
```

## Outputs

- `figures/distances_cumulative.pgf`: TODO (Figure TODO)
- `figures/batch_sizes.pgf`: TODO (Figure TODO)
- `figures/datePublished.pgf`: TODO (Figure TODO)
- `figures/timestamps.pgf`: TODO (Figure TODO)
- `figures/timestamp_time_of_day.pgf`: TODO (Figure TODO)
- `figures/recovered_path.png`: TODO (Figure TODO)
