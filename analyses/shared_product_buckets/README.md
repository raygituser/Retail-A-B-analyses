# Shared Product Buckets (single source of truth)

Both appendix modules (`product_bucket_ab` and `structure_discovery`) need the **same** bucket
definitions. This module builds them **once** so the two cannot drift apart.

## What it builds

`build_product_dimension.py` runs `shared_buckets_sql.sql` in DuckDB and writes, to `outputs/`:

| File | Contents |
|---|---|
| `bucket_dataset.csv` | One row per (user, product, arm): nested `impression/click/cart/purchase` reach flags, `purchase_count`, `purchase_revenue`, `popularity_score`, `price_score`, `ProductBucket`, `PriceBucket`. (git-ignored — bulky, regenerable.) |
| `bucket_definitions.csv` | Both dimensions' terciles and their cut points (`dimension` = popularity / price). |
| `product_bucket_counts.csv` | Pairs / buyers per popularity × price × arm. |

## How buckets are defined

Two **treatment-independent** terciles (so a product keeps its bucket in both arms), via
`pd.qcut`:
- `ProductBucket` = **popularity** (`niche` / `medium` / `popular`) = a product's control-arm
  exposure (distinct control pairs shown it). Weak here (~16–44), so it separates products only
  loosely — the appendix reports say so.
- `PriceBucket` = **price** (`cheap` / `mid` / `expensive`) = a product's control-arm **median
  purchase price**. Raw event price varies by arm, so we fix it to control to keep the bucket
  *shared*; the control median spans a real range (~5–120 NOK) and is the sharper cut.

Event columns are **nested reach flags**: `event_type` records only the deepest stage a pair
reached, so `click` means "reached click (incl. cart/purchase)". They are monotone
(`purchase ⇒ cart ⇒ click ⇒ impression`); the funnel order is not imposed, it is inherent. See
repo-root [`THEORY.md`](../../THEORY.md) §0.

## Run

```bash
pip install -r analyses/shared_product_buckets/requirements.txt
python analyses/shared_product_buckets/build_product_dimension.py
```

The appendix runners call `load_shared_bucket_dataset()` automatically, rebuilding if missing.
Dependencies: `duckdb numpy pandas`. Bucketing theory (popularity + price): repo-root
[`THEORY.md`](../../THEORY.md) §2.1.
