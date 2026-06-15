# Code → Theory Reference

Maps every statistical method in this repo to (a) the exact code line, (b) the textbook
result or primary paper it comes from, and (c) the assumptions under which it is valid here.
Written by re-reading the two course textbooks and cross-checking each primary source online.

Code is cited as `path:line`. Source tags:

| Tag | Source |
|---|---|
| **[DB]** | Devore & Berk, *Modern Mathematical Statistics with Applications*, 2nd ed. (Springer, 2012) |
| **[web:…]** | Primary paper / docs cross-checked online (see [References](#references)) |

Design split: **`main_analysis/`** is the launch decision — frequentist, at the **user grain**
(the randomization unit), so independence holds. **`analyses/`** are appendices at the
**(user, product) pair grain**, used as diagnostics, never as the launch estimate.
**`exploration/`** is the orientation pass (EDA), no decision metrics.

---

## 0. Event semantics — the assumption everything rests on

`event_type ∈ {impression, click, add_to_cart, purchase}` records only the **deepest funnel
stage a (user, product) pair reached**, not every event that occurred. A `purchase` row
*implies* impression → click → add_to_cart happened, but **those rows are not in the data**.
Empirically (confirmed on the log): 29,102 / 29,550 pairs have exactly one row, and among
pairs containing a purchase the earlier events are essentially absent (2,520 purchase rows vs
46 impression / 12 click / 9 cart co-occurring).

**Consequence.** Reading events as co-occurrence flags (`MAX(event_type='click')`) is wrong —
it scores a purchased pair as "never clicked," undercounting click-reach by ~43% and cart-reach
~45%. Every module instead takes the deepest stage per pair and **nests** the reach flags
(`ab_analysis.sql` table 3, `shared_buckets_sql.sql` `user_product`):

```
reached_click    = deepest_stage ≥ click          (includes cart, purchase)
reached_cart     = deepest_stage ≥ add_to_cart     (includes purchase)
reached_purchase = deepest_stage  = purchase
```

These flags are **monotone**: `purchase ⇒ cart ⇒ click ⇒ impression`. Two things follow that
the rest of the repo uses directly:
- **Complement information is real, not missing.** A pair whose deepest stage is `click` is
  *known* not to have carted (`reached_cart = 0` is a fact, not a gap).
- **The funnel chains by construction.** So §3 no longer asks *whether* it chains (the earlier
  "mutually exclusive" finding was an artifact of the flag bug); it measures *how strong* each
  step is and how the treatment moves it.

**Terminology — "variant ranking".** The experiment changed only the **display order** of
products: the **variant** ranks by personalized recommendation, the **control** by
most-purchased. "Variant ranking" is that treatment. So `P(reach purchase | variant)` is the probability a shown pair ends in purchase under the personalized ranking
(≈ 0.1015 here), and its control counterpart is ≈ 0.0689.

---

## 1. Main A/B analysis — `main_analysis/`

The descriptive tables are all built in `ab_analysis.sql` (DuckDB); Python adds only
inference. Every formula in `run_analysis.py` carries its derivation in a docstring comment.

### 1.1 Two-proportion z-test — `run_analysis.py:33` `two_proportion`
Conversion (OEC) and the secondary click/cart rates. Pooled-variance SE for the test under
H₀ (`:46`), un-pooled SE for the CI; two-sided p via `erfc(|z|/√2)` (`:49`).
**[DB] §10.4** "Inferences About Two Population Proportions" (p. 519), building on §9.3 and
the large-sample proportion interval §8.2. **Assumptions:** one independent Bernoulli per
user (guaranteed by the user-grain `user_level` table) and large `n·p̂` (n ≈ 1000, rates
0.6–0.99) — both hold.

### 1.2 Non-parametric bootstrap — `run_analysis.py:56` `bootstrap_mean_diff`
95% percentile CI for the difference in **revenue per buyer** (resample buyers with
replacement). **[DB] §8.5** "Bootstrap Confidence Intervals" (p. 411) and §10.6;
Efron (1979). **Why:** revenue is skewed, the regime where the plug-in/resampling interval
is more trustworthy than a normal one. Resampling at the buyer grain keeps the iid
assumption valid.

### 1.3 Minimum detectable effect / power — `run_analysis.py:72` `mde_conversion`
`MDE = (z_{α/2} + z_β)·√(p_c(1−p_c)(1/n_c+1/n_v))` (`:83`), with z_{α/2}=1.96, z_β=0.84.
Full derivation in the docstring: reject when `|d| > z_{α/2}·SE`; power 1−β against δ once
the alternative clears the critical value by z_β SEs, i.e. `δ = (z_{α/2}+z_β)·SE`; **setting
p_v = p_c in the variance** (exact only at H₀) gives the closed form. **[DB] Ch 9** (β /
sample size). Reports the ~6 pp effect the design could detect — the honest companion to any
null secondary.

### 1.4 SRM / observed-balance chi-square — `run_analysis.py:87` `srm_chi_square`
`X² = Σ(obs−exp)²/exp` against an expected 50/50 split; `p = P(χ²₁ > X²) = erfc(√(X²/2))`
(`:96-97`). **[DB] §13.1** "Goodness-of-Fit Tests When Category Probabilities Are Completely
Specified" (p. 724). Framed as **observed balance** (not a definitive SRM) because there is
no assignment log — only event-observed users. The online-experiment SRM convention is a
trust gate run *before* effect analysis (**[web:SRM]**).

### 1.5 Nested-stage funnel, decomposition + HHI (SQL)
`revenue_per_buyer = purchases_per_buyer × avg_purchase_price` (`ab_analysis.sql` table 6) is
an **algebraic identity**, no inference. Product concentration uses the
Herfindahl–Hirschman index `Σ sᵢ²` (`ab_analysis.sql` table 10, **[web:HHI]**) as a
descriptive guardrail. The funnel (table 7) is now the **nested-stage conditional step rate**
`P(reach next | reached current)` computed from the deepest-stage flags (§0) — the empirical
conditional distribution (**[DB] §2.4**). These are genuine probabilities (every shown pair
contributes), unlike the previous timestamp-chain frequencies, which the event semantics made
meaningless.

## 2. Product-bucket heterogeneity — `analyses/product_bucket_ab/`

Two decision tables — one per **popularity** bucket and one per **price** bucket — each giving
the conversion lift (CI) and revenue-per-buyer lift (CI): the trade-off, split by bucket.

### 2.1 Bucketing (popularity + price) — `shared_product_buckets/build_product_dimension.py`
`pd.qcut` terciles of a **treatment-independent** product attribute, so a product keeps its
bucket in both arms (quantile summaries: **[DB] §1.3–1.4**):
- **Popularity** = control-arm exposure (distinct control pairs shown the product). Weak here
  (~16–44), so its buckets separate products only loosely — stated in the report.
- **Price** = control-arm **median purchase price**. We fix price to the control arm because
  raw event price varies by arm (so it cannot define a *shared* bucket); the control median is
  stable and spans a real range (~5–120 NOK), making price the sharper cut.

### 2.2 Per-bucket two-proportion test — `run_product_bucket_ab.py:41` `two_proportion_ci`
Same construction as §1.1, run per bucket on the nested `reached_purchase` flag. **Grain
caveat:** a row is a (user, product) pair, so the binomial independence assumption is
*violated* (pairs within a user correlate); the CIs are a **heterogeneity diagnostic**, not the
launch estimate.

### 2.3 Benjamini–Hochberg FDR — `run_product_bucket_ab.py:71` `benjamini_hochberg`
Step-up q-values `q₍ₖ₎ = minⱼ≥ₖ p₍ⱼ₎·M/j` across the buckets. **[web:FDR]** Benjamini &
Hochberg (1995), *JRSS-B* 57:289–300. Controls the expected false-discovery proportion (the
right target when scanning buckets); valid under independence/PRDS, so read as a ranking aid
given the pair-grain dependence.

### 2.4 Bootstrap revenue-per-buyer — `run_product_bucket_ab.py:59` `bootstrap_mean_diff`
Percentile bootstrap of the spend difference per bucket (§1.2 theory). The price buckets reveal
the structure the trade-off has: spend-per-buyer is flat in **cheap** products (clean win) and
falls hardest in **expensive** ones (the variant substitutes cheaper items).

## 3. Structure discovery — `analyses/structure_discovery/`

Given the corrected semantics (§0), the funnel chains by construction, so this module measures
**how strong each step is**, **whether a real structure learner recovers the chain**, and **how
the variant ranking moves the transition probabilities** — sliced `overall` + per popularity
bucket + per price bucket. Three complementary views; the BN/PC machinery now *adds* value
because the nesting gives it a well-posed, non-degenerate signal (unlike the earlier flag bug).

### 3.1 Funnel edges = chain step probability + MI + χ² (the centerpiece) — `run_structure_discovery.py:funnel_edges`
For each ordered pair from_stage→to_stage (shallower→deeper), one compact row holds: the chain
step `conditional_reach_probability = P(to_stage reached | from_stage reached)` (empirical
conditional distribution, **[DB] §2.4**); the **mutual information**
`I(A;B)=Σ p(a,b)log[p(a,b)/(p(a)p(b))]`
(`sklearn.metrics.mutual_info_score`; **[web:MI]** Cover & Thomas;
**[web:sklearn-mi]**); the **chi-square** independence p-value (`scipy.stats.chi2_contingency`,
**[DB] §13.3**; **[web:scipy]**), giving the `edge` flag and `±` sign. `impression` is the
constant root, so its MI/χ² are undefined (blank) while its transition `P(click | impression)`
is still reported. **Finding:** every testable step is a **positive, significant edge** in every
slice — the funnel chains, the reverse of the earlier artifact.

### 3.2 PC algorithm — `run_structure_discovery.py:pc_skeleton`
The **PC constraint-based structure learner** (`causal-learn`, G² / `gsq` conditional-
independence test) run per slice on the varying variables (impression excluded — constant).
PC starts from the complete graph and removes an edge A–B whenever A ⟂ B | S for some
conditioning set S, then orients colliders (**[web:PC]** Spirtes, Glymour
& Scheines 2000; **[web:causal-learn]**). **Finding:** it recovers `click — cart — purchase`
with **no** direct click–purchase edge in every slice — the textbook chain result (purchase ⟂
click | cart). An independent confirmation of §3.1 from a method that could have disagreed.

### 3.3 Chain Bayesian-network transition CPTs by group — `run_structure_discovery.py:chain_transition_cpts`
A **Bayesian network** (`pgmpy` `DiscreteBayesianNetwork`, chain `click → cart → purchase`) is
fit by maximum likelihood (**[web:pgmpy]**) **separately
for each group** (control vs variant). The conditional probability tables give the chain
transitions `P(reach next | reached current)`; the deterministic `P(child=1|parent=0)
= 0` rows are exactly the nesting/complement of §0, not noise — which is why the CPTs are
meaningful and live in their own table (`chain_transition_cpts.csv`). **Finding:** the
`variant_minus_control` column is positive down the whole tree — **the variant ranking lifts
every transition**, and overall `P(reach purchase | group)` rises 0.0689 → 0.1015. This is
the per-product echo of the user-level conversion win.

---

## 4. Assumptions at a glance

| Method | Code | Key assumption | If violated |
|---|---|---|---|
| Nested reach flags | `ab_analysis.sql` t.3 | event_type = deepest stage reached (§0) | the whole funnel mis-counts |
| Two-proportion z | `run_analysis.py:33` | independent users; large n·p̂ | exact/Fisher; user grain protects it |
| Bootstrap | `run_analysis.py:56` | iid resampling at buyer grain | invalid at pair grain |
| MDE / power | `run_analysis.py:72` | normal test statistic; p_v≈p_c variance | exact power |
| SRM χ² | `run_analysis.py:87` | large expected counts | exact binomial test |
| Per-bucket z | `run_product_bucket_ab.py:41` | **violated** (pairs correlated) | demoted to diagnostic + BH |
| BH-FDR | `run_product_bucket_ab.py:71` | independence / PRDS | q read as ranking |
| Funnel-edge CPT / MI / χ² | `run_structure_discovery.py` | adequate cell counts | merge sparse cells |
| PC algorithm | `run_structure_discovery.py` | faithfulness; reliable CI tests | skeleton only / undirected |
| Chain transition CPTs | `run_structure_discovery.py` | correct chain; MLE large-sample | Bayesian (Dirichlet) smoothing |

---

## Appendix A. How every rate is computed

Every rate below is a count of pairs (or users) reaching a deeper stage divided by the count
reaching the conditioning stage. The foundation (per `(user, product, arm)`): take the deepest
stage and nest (§0): `reached_click = deepest ≥ click`, `reached_cart = deepest ≥ add_to_cart`,
`reached_purchase = deepest = purchase`, `reached_impression = 1`.

**User grain (main decision).** A user "reached X" = OR over their event rows of "row is at stage
≥ X" — `had_click = MAX(event_type IN ('click','add_to_cart','purchase'))`, `had_cart =
MAX(... IN ('add_to_cart','purchase'))`, `had_purchase = MAX(... = 'purchase')`. Rates use the
exposed-user denominator (`Σ had_impression`, = all users here):

| rate | formula |
|---|---|
| `purchase_conversion` (OEC) | `Σ had_purchase / Σ had_impression` = buyers / exposed |
| `click_user_rate` / `add_to_cart_user_rate` | `Σ had_click` (or `had_cart`) `/ Σ had_impression` |
| `revenue_per_buyer` | `Σ revenue / Σ buyers` |
| `purchases_per_buyer` | `Σ purchases / Σ buyers` |
| `avg_purchase_price` | `Σ revenue / Σ purchases` |
| identity | `revenue_per_buyer = purchases_per_buyer × avg_purchase_price` |

**Nested funnel (pair grain, `ordered_funnel_summary`).** Conditional step rates — numerator is a
strict subset of the denominator, so each is a genuine conditional probability:

| rate | formula |
|---|---|
| `click_given_impression` | `Σ reached_click / COUNT(pairs)` |
| `cart_given_click` | `Σ reached_cart / Σ reached_click` |
| `purchase_given_cart` | `Σ reached_purchase / Σ reached_cart` |
| `purchase_given_impression` | `Σ reached_purchase / COUNT(pairs)` |

**Structure discovery (per slice = overall + each bucket; BN also per arm).**
`conditional_reach_probability = mean(to_stage among pairs with from_stage = 1)` — the four
nested-funnel rates above, plus the skip pairs (e.g. impression→cart). `mutual_information =
mutual_info_score(A,B)` over the 2×2 joint counts (one value per event-pair, not per row).
`chi_square_pvalue = chi2_contingency` p; `is_dependency_edge = p < 0.05`; `association_sign = +`
if the observed (1,1) cell exceeds `mean(A)·mean(B)·N`. The BN CPTs are the same conditionals fit
by MLE, e.g. `P(Cart=1 | Click=1) = n₁₁ / (n₁₀ + n₁₁)`.

**Product buckets (`build_decision_table`).** `conversion = mean(reached_purchase)` per
bucket+arm. Because every pair reached impression this **equals** the structural module's
`purchase_given_impression` for the same bucket+arm (same rows of the shared dataset) — they
agree to the digit by construction, a single-source-of-truth consistency check. `rev_per_buyer =
mean(purchase_revenue over pairs with reached_purchase = 1)`.

**Inference / lifts (everywhere).** Two-proportion: `p̂ = successes/trials`; pooled SE for the
test, unpooled for the CI (§1.1). Bootstrap: percentiles of resampled `mean_v − mean_c` (§1.2).
`relative_change = (variant − control) / control` in every `*_lift` table.

---

## References

**Textbooks (course material).**
* **[DB]** J. L. Devore & K. N. Berk. *Modern Mathematical Statistics with Applications*,
  2nd ed. Springer, 2012. Used: §1.3–1.4 (descriptive), §2.4 (conditional probability),
  §6.2/§6.4 (CLT), §8.2/§8.5 (proportion CI, bootstrap), Ch 9 (tests, power/β),
  §10.4 & §10.6 (two proportions, bootstrap), §13.1 & §13.3 (χ² goodness-of-fit and
  contingency tables).

**Primary papers and documentation (web cross-check).**
* **[web:FDR]** Benjamini & Hochberg, "Controlling the False Discovery Rate." *JRSS-B*
  57:289–300, 1995. https://rss.onlinelibrary.wiley.com/doi/10.1111/j.2517-6161.1995.tb02031.x
* **[web:SRM]** Kohavi, Tang & Xu, *Trustworthy Online Controlled Experiments*. CUP, 2020.
  https://en.wikipedia.org/wiki/Online_controlled_experiment
* **[web:HHI]** Herfindahl–Hirschman Index.
  https://en.wikipedia.org/wiki/Herfindahl%E2%80%93Hirschman_index
* **[web:MI]** Cover & Thomas, *Elements of Information Theory*, 2nd ed. Wiley, 2006.
  https://en.wikipedia.org/wiki/Mutual_information
* **[web:sklearn-mi]** scikit-learn `mutual_info_score`.
  https://scikit-learn.org/stable/modules/generated/sklearn.metrics.mutual_info_score.html
* **[web:scipy]** SciPy `chi2_contingency`.
  https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2_contingency.html
* **[web:PC]** Spirtes, Glymour & Scheines, *Causation, Prediction, and Search*, 2nd ed. MIT
  Press, 2000 (the PC algorithm). https://en.wikipedia.org/wiki/PC_algorithm
* **[web:causal-learn]** `causal-learn` PC implementation.
  https://causal-learn.readthedocs.io/en/latest/search_methods_index/Constraint-based%20causal%20discovery%20methods/PC.html
* **[web:pgmpy]** pgmpy `DiscreteBayesianNetwork` / `MaximumLikelihoodEstimator`.
  https://pgmpy.org/models/bayesiannetwork.html
