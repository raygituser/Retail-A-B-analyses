# Initial Exploration (EDA)

The orientation pass we run **before** the formal analysis — to see the shape of the data and
motivate the metric choices. Nothing here is a decision metric.

| Output | What it shows |
|---|---|
| `outputs/event_type_frequency.csv` + `plots/01` | Terminal-stage mix per arm. `event_type` is the **deepest** stage a (user, product) pair reached, so this is already a funnel skew: the variant shows fewer impressions but more clicks/carts/purchases. |
| `outputs/revenue_by_day.csv` + `plots/02` | Purchase revenue and purchases per day (day as a flow index), per arm — watch for drift or day effects. |
| `outputs/day_product_overlap.csv` + `plots/03` | For each day, how many distinct products it shares with every other day (`list_intersect`), per arm. High overlap = the catalogue recurs; low = that day surfaced comparatively unique products. |

## Run

```bash
pip install -r exploration/requirements.txt
python exploration/run_exploration.py
```

Reads `../data_analyst_personalisation_events_v2.csv` (git-ignored), runs `exploration_sql.sql`
in DuckDB, writes CSVs + interactive plots to `outputs/` (`plots/index.html` links them).
Dependencies: `duckdb pandas plotly`.

## Why this matters for the rest of the repo

The terminal-stage mix is the visual proof of the **event semantics** the whole analysis hinges
on: because each pair records only its deepest stage, the four event types are (almost) a
partition, not overlapping flags. That is why every downstream module reads the funnel off
**nested reach flags** rather than co-occurrence — see repo-root [`THEORY.md`](../THEORY.md) §0.
