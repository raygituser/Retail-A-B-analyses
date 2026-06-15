# Recommended-for-You A/B Test — Solution

**Run:** `pip install -r main_analysis/requirements.txt && python main_analysis/run_analysis.py`
→ writes `output/` (tables + `output/plots/index.html`). The script prints its results in the
same order as the sections below, so code and writeup read side by side.

The treatment changed only the **display order** of the "Recommended for You" component
(control = ordered by most purchased; variant = personalized ranking). Prices, catalog and
logging are unchanged, so **price is not the treatment** — it is a consequence of which
products the ranking surfaces, and therefore a trade-off/guardrail variable. Fixed horizon
(no stopping rule given).

---

## 1. Metric framework / OEC

| Role | Metric | Grain | Inference |
|---|---|---|---|
| **Primary OEC** | Purchase conversion = exposed users who buy / exposed users | user | two-proportion z + 95% CI |
| Secondary | Click-user rate, add-to-cart-user rate | user | two-proportion z + 95% CI |
| **Spend (trade-off)** | Revenue **per buyer** = revenue / buyers | buyer | bootstrap 95% CI |
| Guardrails | Price percentiles, product diversity / concentration | event/product | descriptive |
| Validity | Observed balance / SRM, contamination | user | chi-square / data quality |

Conversion is the OEC because the component's job is to help users find products they buy;
the variant should not ship on click lift alone. We deliberately do **not** report revenue
per *exposed* user (ARPU): revenue only exists for buyers, so spend is reported **per buyer**,
and "how many buy" is already carried by conversion. That keeps the two halves of the
trade-off separate (see §2).

## 2. Results and trade-offs

| Metric | Control | Variant | Lift | 95% CI | p |
|---|---:|---:|---:|---:|---:|
| Purchase conversion (OEC) | 63.5% | 77.1% | **+13.54 pp** | [+9.58, +17.50] pp | <0.0001 |
| Add-to-cart user rate | 89.1% | 95.0% | +5.90 pp | [+3.55, +8.26] pp | <0.0001 |
| Click user rate | 99.7% | 99.9% | +0.20 pp | [−0.19, +0.59] pp | 0.32 (ns) |
| Revenue per buyer (NOK) | 101.3 | 80.7 | **−20.65** | [−27.06, −14.23] | bootstrap |

User-level click rate is **near-saturated** (almost every exposed user clicks *something*), so
it carries no signal between arms — the informative click effect is at the per-product grain
(the nested funnel below and `structure_discovery/`). Cart-reach and purchase conversion are
the secondary/primary movers.

**The trade-off (read from the plots).** The variant is a clear conversion win
(`plots/01_funnel_step_rates.html` — the variant lifts every conditional funnel step) but each
buyer spends ~20% less (`plots/03_revenue_per_buyer_bootstrap.html` — the whole 95% CI is below
0). The decomposition `revenue_per_buyer = purchases_per_buyer × avg_purchase_price`
(`plots/02_revenue_decomposition.html`) shows why:

| Component | Control | Variant | Rel. change |
|---|---:|---:|---:|
| Purchase conversion | 63.5% | 77.1% | +21.3% |
| Purchases per buyer | 1.59 | 1.96 | +22.9% |
| Avg purchase price | 63.59 | 41.19 | **−35.2%** |
| Revenue per buyer | 101.30 | 80.65 | −20.4% |

Buyers convert more *and* buy more items, but at a much lower price point, so spend per buyer
falls. The price/product-mix guardrails (`plots/04_price_product_mix.html`) confirm the
mechanism is a **cheaper, more varied** mix, not catalog narrowing: avg purchase price −35%,
median −35%, p90 −34%; unique products purchased +12%, effective product count +12%, product
concentration (HHI) −10%. So the variant surfaces cheaper long-tail products that convert
better but monetize less per buyer — the central trade-off the business must price in.

**Nested-stage funnel (`nested_funnel_step_rates.csv`).** `event_type` records only the
*deepest* stage each (user, product) reached, so the funnel is read off nested reach flags
(see THEORY.md §0), giving the conditional step rates `P(reach next | reached current)`. The
variant lifts **every** step — click|impression 0.355→0.458, cart|click 0.43→0.44,
purchase|cart 0.45→0.50, and end-to-end purchase|impression 0.069→0.102. (The appendix
`structure_discovery/` confirms this: the funnel chains, a PC structure learner recovers
`click→cart→purchase`, and a chain Bayesian network shows the variant ranking raising
each transition.)

**Validity.** Observed balance vs an expected 50/50 split: chi-square = 0.072, p = 0.79 (no
visible allocation imbalance; not a definitive SRM because there is no assignment log). No
user appears in both arms. The conversion design could detect down to ~6.0 pp at 80% power,
so the +13.5 pp effect is comfortably above the detectable floor.

### 2b. KPI trade-off / prioritization

We compute more KPIs than a ship decision strictly needs; choosing a smaller set is itself a
trade-off (what we gain in focus vs what we stop seeing):

| If we elevate… | We gain | We de-emphasize (risk) |
|---|---|---|
| **Conversion only** (single OEC) | a clean, powered ship signal; simplest decision | blind to the −20% spend-per-buyer slide → could ship a revenue-dilutive change |
| **Conversion + revenue-per-buyer** (our choice) | both halves of the trade-off; matches the business question | two metrics can disagree by segment → needs a tie-break rule |
| **Total revenue / ARPU** | one money number | conflates "how many buy" with "how much each spends"; revenue-per-exposed-user is mostly zeros, low power |
| **Click / cart rates** | early funnel reaction, fast to move | click is saturated here; optimizing it risks engagement that does not convert |

**Prioritization (utility view).** Treat conversion as the OEC and revenue-per-buyer as a
**guardrail with a threshold** (we flag a >5% drop). Shipping is justified when the conversion
utility outweighs the monitored spend cost; the price-bucket appendix shows the cost is
concentrated in expensive products (cheap products are a clean win), which is exactly where a
follow-up should intervene rather than blocking the whole rollout.

## 3. Analysis dataset (SQL)

Everything descriptive is built in **`ab_analysis.sql`** (DuckDB); Python only adds
significance and plots. Pipeline: `cleaned_events` (normalize labels, map `add_to_card`→
`add_to_cart`) → `valid_events` (drop users seen in both arms) → **`user_product`** (deepest
stage per pair → the nested reach flags, see THEORY.md §0) → **`user_level`** (one row per
user = the randomization unit, the decision grain) → `experiment_summary`,
`revenue_decomposition`, `ordered_funnel_summary` (nested step rates), `price_mix_summary`,
`product_mix_summary`, `product_concentration_summary`, and the `*_lift` comparison tables.
Keeping the grain at one row per user is what makes the binomial independence assumption
behind the z-tests defensible. Heterogeneity by product **popularity and price** is built
separately in `analyses/` on a shared bucket dataset.

## 4. Rollout recommendation and next experiments

**Ship the variant**, with the spend trade-off explicitly monitored. The primary OEC improves
by a large, significant margin and the funnel moves up throughout; the only downside is
revenue per buyer, which is a *value/price* effect, not a conversion failure.

Guardrail to watch post-launch: revenue per buyer (and total revenue) — a −20% spend-per-buyer
move is material and should be re-evaluated against the extra conversion volume on the real
population.

Next experiments:
1. **Re-rank with a value/price-aware objective** (e.g. expected revenue, not just purchase
   probability) to keep the conversion lift while arresting the price slide. The price-bucket
   appendix localizes the slide: spend-per-buyer is **flat for cheap products** (a clean win)
   and falls hardest for **expensive** ones (−43 NOK), so the re-rank should protect expensive
   items specifically rather than penalize the whole catalogue.
2. **Hold-out / holdback** to measure the longer-term revenue and retention effect of the
   cheaper-mix shift, since a fixed-horizon test cannot.
3. **Segment the price effect** (built at the popularity- and price-bucket level in the
   appendix; extend to new-vs-returning users) to see where the cheaper mix helps or hurts.
