# User purchase-count frequency by experiment group

Descriptive appendix. One row per `(user_id, experiment_group)`; count of `purchase` events binned 0/1/2/3/4/5+, zero-purchase users included. Data step is SQL (`purchase_count_frequency.sql`). Distributional view only — **not** a model and **not** a causal claim about purchase ordering.

## Distribution (share of users within arm)

| Purchases | Control | Variant |
|---|---|---|
| 0 | 36.5% (367) | 22.9% (228) |
| 1 | 36.5% (367) | 31.4% (312) |
| 2 | 18.6% (187) | 26.4% (262) |
| 3 | 6.4% (64) | 12.8% (127) |
| 4 | 2.0% (20) | 4.9% (49) |
| 5+ | 0.1% (1) | 1.6% (16) |

## Read

- Users with **0 purchases**: control 36.5% vs variant 22.9%.
- Users with **2+ purchases**: control 27.0% vs variant 45.7% (+18.6 pp).
- The variant shifts mass into higher purchase-count bins. Descriptive only.

## Slide content

**Title:** "Purchase depth shifted upward in the variant"

**Interpretation:** The variant does not only increase total purchase volume; it shifts more users into higher purchase-count states. This is a descriptive distributional view, not a causal claim about purchase order.
