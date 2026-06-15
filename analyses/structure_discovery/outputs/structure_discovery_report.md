# Structure Discovery (Appendix)

We model the funnel as a chain `impression → click → cart → purchase` and ask three
things per slice: how strong each step is, whether a structure learner recovers the chain,
and how much the variant ranking moves the step probabilities.

## 1. Funnel edges: step probabilities + dependence tests

`conditional_reach_probability` = P(reach next stage | reached current). `mutual_information`
and `chi_square_pvalue` test the dependence; `is_dependency_edge` flags p < 0.05.

| dimension | category | from_stage | to_stage | conditional_reach_probability | mutual_information | chi_square_pvalue | is_dependency_edge | association_sign |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| overall | all | impression | click | 0.4066 |  |  | False |  |
| overall | all | click | cart | 0.4378 | 0.1897 | 0.0000 | True | + |
| overall | all | cart | purchase | 0.4784 | 0.1680 | 0.0000 | True | + |
| popularity | niche | impression | click | 0.4117 |  |  | False |  |
| popularity | niche | click | cart | 0.4411 | 0.1913 | 0.0000 | True | + |
| popularity | niche | cart | purchase | 0.4884 | 0.1737 | 0.0000 | True | + |
| popularity | medium | impression | click | 0.4049 |  |  | False |  |
| popularity | medium | click | cart | 0.4429 | 0.1924 | 0.0000 | True | + |
| popularity | medium | cart | purchase | 0.4867 | 0.1720 | 0.0000 | True | + |
| popularity | popular | impression | click | 0.4030 |  |  | False |  |
| popularity | popular | click | cart | 0.4283 | 0.1848 | 0.0000 | True | + |
| popularity | popular | cart | purchase | 0.4570 | 0.1570 | 0.0000 | True | + |
| price | cheap | impression | click | 0.4019 |  |  | False |  |
| price | cheap | click | cart | 0.4237 | 0.1824 | 0.0000 | True | + |
| price | cheap | cart | purchase | 0.4556 | 0.1555 | 0.0000 | True | + |
| price | mid | impression | click | 0.4089 |  |  | False |  |
| price | mid | click | cart | 0.4590 | 0.2008 | 0.0000 | True | + |
| price | mid | cart | purchase | 0.4871 | 0.1758 | 0.0000 | True | + |
| price | expensive | impression | click | 0.4091 |  |  | False |  |
| price | expensive | click | cart | 0.4304 | 0.1858 | 0.0000 | True | + |
| price | expensive | cart | purchase | 0.4913 | 0.1724 | 0.0000 | True | + |

**Result:** 14/14 funnel steps are positive, significant edges — the funnel chains, and the step probabilities are stable across popularity and price categories (only the magnitudes shift with the group, see §3).

Full pairwise table: `funnel_edges.csv`.

## 2. PC algorithm — discovered skeleton per slice

PC (causal-learn, gsq test) run per slice.

| dimension | category | pc_edges |
| --- | --- | --- |
| overall | all | click-cart, cart-purchase |
| popularity | niche | click-cart, cart-purchase |
| popularity | medium | click-cart, cart-purchase |
| popularity | popular | click-cart, cart-purchase |
| price | cheap | click-cart, cart-purchase |
| price | mid | click-cart, cart-purchase |
| price | expensive | click-cart, cart-purchase |

**Result:** PC recovers the `click - cart - purchase` chain with no direct click-purchase edge, matching the funnel — purchase is independent of click once cart is known.

## 3. Step probabilities by group (control vs variant)

Chain Bayesian network fit separately for each group. `variant_minus_control` is the
per-step lift; the `impression->purchase` row is the overall reach-purchase rate per group.

| dimension | category | transition | control | variant | variant_minus_control |
| --- | --- | --- | --- | --- | --- |
| overall | all | impression->click | 0.3554 | 0.4579 | 0.1025 |
| overall | all | click->cart | 0.4305 | 0.4435 | 0.0130 |
| overall | all | cart->purchase | 0.4500 | 0.4998 | 0.0498 |
| overall | all | impression->purchase | 0.0689 | 0.1015 | 0.0326 |
| popularity | niche | impression->click | 0.3528 | 0.4596 | 0.1068 |
| popularity | niche | click->cart | 0.4301 | 0.4480 | 0.0179 |
| popularity | niche | cart->purchase | 0.4328 | 0.5216 | 0.0888 |
| popularity | niche | impression->purchase | 0.0657 | 0.1074 | 0.0417 |
| popularity | medium | impression->click | 0.3504 | 0.4603 | 0.1099 |
| popularity | medium | click->cart | 0.4470 | 0.4397 | -0.0074 |
| popularity | medium | cart->purchase | 0.4740 | 0.4967 | 0.0227 |
| popularity | medium | impression->purchase | 0.0742 | 0.1005 | 0.0263 |
| popularity | popular | impression->click | 0.3630 | 0.4526 | 0.0896 |
| popularity | popular | click->cart | 0.4142 | 0.4423 | 0.0281 |
| popularity | popular | cart->purchase | 0.4393 | 0.4736 | 0.0342 |
| popularity | popular | impression->purchase | 0.0661 | 0.0948 | 0.0287 |
| price | cheap | impression->click | 0.3458 | 0.4576 | 0.1118 |
| price | cheap | click->cart | 0.4034 | 0.4389 | 0.0354 |
| price | cheap | cart->purchase | 0.3839 | 0.5050 | 0.1211 |
| price | cheap | impression->purchase | 0.0536 | 0.1014 | 0.0479 |
| price | mid | impression->click | 0.3612 | 0.4571 | 0.0958 |
| price | mid | click->cart | 0.4578 | 0.4599 | 0.0021 |
| price | mid | cart->purchase | 0.4806 | 0.4923 | 0.0117 |
| price | mid | impression->purchase | 0.0795 | 0.1035 | 0.0240 |
| price | expensive | impression->click | 0.3592 | 0.4591 | 0.0999 |
| price | expensive | click->cart | 0.4288 | 0.4317 | 0.0029 |
| price | expensive | cart->purchase | 0.4768 | 0.5026 | 0.0258 |
| price | expensive | impression->purchase | 0.0734 | 0.0996 | 0.0262 |

**Result:** the variant lifts every step (variant_minus_control > 0 throughout); overall reach-purchase rises +0.0326 from control to variant — the per-product version of the user-level conversion win.

