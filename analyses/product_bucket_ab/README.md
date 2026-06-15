# Product-Bucket Heterogeneity (Appendix)

Does the variant's effect differ across products — by **popularity** and by **price**? Both are
treatment-independent terciles from the shared `shared_product_buckets` module (popularity =
control exposure; price = control median purchase price).

**Two decision tables**, one per dimension, one row per bucket:

| column group | meaning | uncertainty |
|---|---|---|
| `conversion_*` | pairs reaching purchase / pairs (pair-grain conversion) | two-proportion 95% CI + BH q |
| `rev_per_buyer_*` | mean purchase revenue among purchasing pairs (spend) | bootstrap 95% CI |
| `decision` | per-bucket label from those two CIs | — |

`conversion` and `rev_per_buyer` are exactly the **trade-off** the case asks for: the variant
wins more buyers while each buyer spends less. Conversion uses the nested `purchase` reach flag
(corrected event semantics — see [`THEORY.md`](../../THEORY.md) §0).

## Run

```bash
pip install -r analyses/product_bucket_ab/requirements.txt
python analyses/product_bucket_ab/run_product_bucket_ab.py
```

→ `outputs/bucket_decision_table.csv` (popularity), `outputs/price_bucket_decision_table.csv`
(price), and `outputs/product_bucket_ab_report.md`. The code computes the report's sections in
order, so the script output and the markdown line up one-to-one.

## What the two cuts show

- **Popularity** spans only ~16–44 control pairs/product and barely separates products — the
  effect looks uniform across niche/medium/popular.
- **Price** spans ~5–120 NOK and is the sharper cut: spend-per-buyer is **flat for cheap**
  products (a clean ship) and falls hardest for **expensive** ones — the variant substitutes
  cheaper items exactly where products were dear.

## Caveat

**Grain:** a row is a (user, product) pair, so pairs within a user are correlated; the CIs are a
heterogeneity **diagnostic**, not the launch estimate (that is user-level in `main_analysis/`).
BH q-values across the buckets keep the multiple comparison honest.

## Method → theory

Two-proportion test, Benjamini-Hochberg FDR and the bootstrap are mapped to their sources
in repo-root [`THEORY.md`](../../THEORY.md) §2.
