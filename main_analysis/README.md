# Main A/B Analysis — the launch decision

The **source-of-truth** analysis: the user-level total treatment effect and the rollout
recommendation. The modules under `../analyses/` are appendices and do not replace it.

| File | What it is |
|---|---|
| `CASE_SOLUTION.md` | The written solution, organised as the four deliverables (metrics → results/trade-offs → SQL dataset → rollout). |
| `ab_analysis.sql` | DuckDB pipeline — builds the user-level dataset and **every** descriptive/lift/guardrail table. |
| `run_analysis.py` | Runs the SQL, adds significance (two-proportion CIs, bootstrap, MDE, SRM) and plots, prints results in `CASE_SOLUTION.md` order. |
| `requirements.txt` | `duckdb numpy pandas plotly`. |
| `output/` | Tables + `output/plots/index.html`. |

## Run

```bash
pip install -r main_analysis/requirements.txt
python main_analysis/run_analysis.py
```

Reads `../data_analyst_personalisation_events_v2.csv` (git-ignored), executes
`ab_analysis.sql`, writes to `main_analysis/output/`. The console output and
`CASE_SOLUTION.md` are in the same order, so you can read them side by side.

**SQL-first.** All aggregation (rates, the revenue-per-buyer decomposition, the nested-stage
funnel step rates, price/product guardrails, balance counts) is in `ab_analysis.sql`. Python
only does what SQL can't: inference and plotting. It depends only on `duckdb numpy pandas
plotly` — no appendix dependencies leak in. The funnel is read off **nested reach flags**
(`event_type` = deepest stage reached; see [`THEORY.md`](../THEORY.md) §0), not co-occurrence.

**Spend metric.** We report revenue **per buyer** (revenue | purchase), not revenue per
exposed user (ARPU): revenue exists only for buyers, and conversion already carries the
"how many buy" half of the story. Conversion ↑ with revenue-per-buyer ↓ is the trade-off.

## Method → theory

Every formula carries its derivation in a comment in `run_analysis.py`; each is also mapped
to its textbook source in repo-root [`THEORY.md`](../THEORY.md) §1.
