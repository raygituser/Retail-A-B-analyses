# Product-Bucket Heterogeneity (Appendix)

Does the variant's effect differ across products — by **popularity** and by **price**?
Both bucketings are treatment-independent (control exposure / control median price), so
a product keeps its bucket in both arms. A row is a (user, product) pair, so this is a
heterogeneity **diagnostic**, not the launch estimate (that stays user-level in
`main_analysis/`).

## 1. Bucket definitions

| dimension | bucket | n_products | min_score | max_score | basis |
| --- | --- | --- | --- | --- | --- |
| popularity | medium | 176 | 28.00 | 32.00 | control_impressions |
| popularity | niche | 183 | 16.00 | 27.00 | control_impressions |
| popularity | popular | 141 | 33.00 | 44.00 | control_impressions |
| price | cheap | 167 | 5.03 | 47.35 | control_median_purchase_price |
| price | expensive | 167 | 73.76 | 119.60 | control_median_purchase_price |
| price | mid | 166 | 47.37 | 73.66 | control_median_purchase_price |

> Popularity is weak here (control exposure spans only ~16–44 pairs/product), so its
> buckets separate products only loosely. Price has a real spread (~5–120 NOK), so the
> price buckets are the sharper cut. Read each decision table on its own terms.

`conversion` = pairs reaching purchase / pairs (two-proportion 95% CI, BH q across
buckets). `rev_per_buyer` = mean purchase revenue among purchasing pairs (bootstrap
95% CI, n_boot=10000, seed=42). These two columns are the trade-off.

## 2. Decision table by popularity (niche / medium / popular)

| bucket | pairs_control | pairs_variant | conversion_control | conversion_variant | conversion_lift_pp | conversion_ci_low_pp | conversion_ci_high_pp | conversion_p | rev_per_buyer_control | rev_per_buyer_variant | rev_per_buyer_lift | rev_per_buyer_ci_low | rev_per_buyer_ci_high | conversion_q_bh | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| niche | 4462 | 5503 | 0.07 | 0.11 | 4.17 | 3.08 | 5.27 | 0.00 | 66.29 | 40.40 | -25.89 | -30.00 | -21.82 | 0.00 | ship-with-trade-off (more buyers, lower spend each) |
| medium | 5280 | 5203 | 0.07 | 0.10 | 2.63 | 1.55 | 3.71 | 0.00 | 64.31 | 42.27 | -22.04 | -25.73 | -18.41 | 0.00 | ship-with-trade-off (more buyers, lower spend each) |
| popular | 5041 | 4061 | 0.07 | 0.10 | 2.88 | 1.74 | 4.01 | 0.00 | 60.36 | 41.03 | -19.33 | -23.51 | -15.36 | 0.00 | ship-with-trade-off (more buyers, lower spend each) |

Conversion lift is significant in 3/3 popularity buckets; revenue-per-buyer falls significantly in 3/3. The pattern mirrors the main result — the variant converts more pairs while each purchase is cheaper.

## 3. Decision table by price (cheap / mid / expensive)

| bucket | pairs_control | pairs_variant | conversion_control | conversion_variant | conversion_lift_pp | conversion_ci_low_pp | conversion_ci_high_pp | conversion_p | rev_per_buyer_control | rev_per_buyer_variant | rev_per_buyer_lift | rev_per_buyer_ci_low | rev_per_buyer_ci_high | conversion_q_bh | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cheap | 4911 | 4950 | 0.05 | 0.10 | 4.79 | 3.74 | 5.84 | 0.00 | 39.86 | 39.39 | -0.47 | -4.11 | 3.05 | 0.00 | ship (conversion win, spend neutral) |
| mid | 4983 | 4938 | 0.08 | 0.10 | 2.40 | 1.27 | 3.54 | 0.00 | 60.59 | 42.66 | -17.93 | -21.29 | -14.62 | 0.00 | ship-with-trade-off (more buyers, lower spend each) |
| expensive | 4889 | 4879 | 0.07 | 0.10 | 2.62 | 1.50 | 3.73 | 0.00 | 84.27 | 41.58 | -42.70 | -46.06 | -39.25 | 0.00 | ship-with-trade-off (more buyers, lower spend each) |

Conversion lift is significant in 3/3 price buckets; revenue-per-buyer falls significantly in 2/3. The pattern mirrors the main result — the variant converts more pairs while each purchase is cheaper. The absolute spend-per-buyer drop is largest in the **expensive** tier (-42.7 NOK vs -0.5 in cheap), i.e. the variant's cheaper-mix effect bites hardest where products were dear.

