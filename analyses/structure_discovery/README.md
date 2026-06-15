# Structure Discovery (Appendix)

How strong is each funnel step, does a real structure learner recover the chain, and how does
the **variant ranking** move the step probabilities — sliced overall and by product
**popularity** and **price** category.

**Event semantics first.** `event_type` records only the *deepest* stage a (user, product) pair
reached, so the reach flags are **nested** (`purchase => cart => click => impression`). The funnel
therefore chains *by construction* — the earlier "events are mutually exclusive" finding was a
bug from reading events as co-occurrence flags. See repo-root [`THEORY.md`](../../THEORY.md) §0.

## What it produces

Run: `python analyses/structure_discovery/run_structure_discovery.py`
→ `outputs/structure_discovery_report.md` (read top-to-bottom; the code computes the sections in
this order) plus three CSVs:

1. **`funnel_edges.csv`** (centerpiece) — for every ordered pair `from_stage -> to_stage`
   (from_stage shallower), in each slice: the `conditional_reach_probability` =
   P(to_stage reached | from_stage reached), the `mutual_information`, the `chi_square_pvalue`,
   the `is_dependency_edge` flag (dependent at p < 0.05) and its `association_sign`. `impression`
   is the constant root (its MI/chi-square are blank, but `P(click | impression)` is reported).
2. **`pc_skeleton.csv`** — the **PC algorithm** (causal-learn, gsq CI test) discovered edges per
   slice. A clean recovery is `click — cart — purchase` with no direct click–purchase edge.
3. **`chain_transition_cpts.csv`** — the **chain Bayesian network** (pgmpy, `click->cart->purchase`)
   fit per **group** (control vs variant); the conditional step probabilities, including the
   bottom-line `P(reach purchase | group)`.

## The finding

Every testable funnel step is a **positive, significant edge** in every slice; PC recovers the
`click->cart->purchase` chain identically across categories; and the chain network shows the
**variant ranking lifts every step** (overall `P(reach purchase | group)` 0.069 -> 0.101). The
structure is stable across popularity and price; only the magnitudes move with the group.

## A note on the theory (so the names are honest)

The four nested flags form a **chain Bayesian network** `impression -> click -> cart -> purchase`.
Two ideas are used, and the code names them for what they are:

- The step probabilities are **maximum-likelihood table-CPDs**: each is simply
  `count(reached both) / count(reached the parent)`, an empirical conditional frequency. This is
  why the function is called `chain_transition_cpts`, not anything to do with clique trees.
- The overall `P(reach purchase)` equals the **product of the three step probabilities** by the
  **chain rule** for a Bayesian network, together with the nesting that zeroes out
  the unreached branches. It is *not* clique-tree calibration — a chain product
  needs no message passing.

## "variant ranking"

The experiment changed only the **display order**: variant = personalized ranking, control =
most-purchased order. So `P(reach purchase | variant)` is the chance a shown pair ends in
purchase under the personalized ranking. Fitting one network per group conditions the whole chain
on the randomized treatment, so the control-vs-variant gap reads as that ranking's effect.

## Run / deps

```bash
pip install -r analyses/structure_discovery/requirements.txt
python analyses/structure_discovery/run_structure_discovery.py
```

Dependencies: `numpy pandas scipy scikit-learn causal-learn pgmpy`. Reads the shared product
dataset (built by `shared_product_buckets/`, rebuilt automatically if missing). Method -> theory:
repo-root [`THEORY.md`](../../THEORY.md) §3.
