# User purchase-count frequency (descriptive appendix)

User-level distribution of purchase counts per arm: one row per
`(user_id, experiment_group)`, count of `purchase` events binned `0/1/2/3/4/5+`,
zero-purchase users included. **Not** a model and **no** causal claim about purchase
ordering — just a distributional view of whether the variant moves users into higher
purchase-count states.

## How it works

- **Data step is SQL** (`purchase_count_frequency.sql`, DuckDB), matching the repo's
  SQL-first convention in `main_analysis/ab_analysis.sql`. It counts purchases per user
  with `SUM(CASE WHEN event_type='purchase' THEN 1 ELSE 0 END)`, caps at `5` (= "5+"),
  and returns the per-arm frequency table `purchase_count_frequency`.
- **Python is a thin wrapper** (`run_user_purchase_count_frequency.py`): registers the
  CSV as `customers`, runs the SQL, then plots and writes outputs.

## Run

```bash
pip install -r analyses/user_purchase_count_frequency/requirements.txt
python analyses/user_purchase_count_frequency/run_user_purchase_count_frequency.py
```

## Outputs

```
outputs/
  purchase_count_frequency_by_group.csv     # arm x bin -> users, share_within_arm
  purchase_count_frequency_summary.md
  plots/
    purchase_count_frequency_by_group.png    # navy Kontroll / teal Variant
```

The chart is the figure embedded in the "Purchase depth shifted upward in the variant"
slide of `personalisation_ab_case_presentation_no_v13.pptx`.
