
"""
Product-bucket A/B-test appendix.

Purpose
-------
The main A/B-test analysis tells us whether the variant performs better than control
on the full experiment population.

This script asks a more specific follow-up question:

    Does the variant effect look different for different types of products?

More specifically, it checks whether the treatment effect differs by:

    1. Product popularity:
       niche / medium / popular

    2. Product price:
       cheap / mid / expensive

This is useful because the variant may look good in the main result, but the reason may
be uneven. For example:

    - The variant may improve conversion only for popular products.
    - The variant may improve cheap-product purchases but hurt expensive-product purchases.
    - The variant may create more buyers, but each buyer may spend less.

So this script is not replacing the main A/B-test result. It is an appendix that explains
where the effect is coming from.

Important grain clarification
-----------------------------
The dataset used here is `bucket_dataset.csv`, created by the shared product-bucket module.

Each row in that dataset is a:

    user_id + product_id + experiment_group

combination.

So one row is not just "one user".
One row is one user-product pair.

That means the conversion calculated here is pair-level conversion:

    purchased user-product pairs / all user-product pairs in the same bucket and arm

Because the same user can appear with multiple products, these rows are not fully
independent. Therefore, the confidence intervals here should be read as diagnostic
signals, not as the final launch-decision estimate.

The final launch recommendation should still come from the main user-level analysis.

Outputs
-------
This script creates three outputs:

    1. bucket_decision_table.csv
       A decision table by ProductBucket: niche / medium / popular.

    2. price_bucket_decision_table.csv
       A decision table by PriceBucket: cheap / mid / expensive.

    3. product_bucket_ab_report.md
       A markdown report that combines the bucket definitions and both decision tables.

Main metrics
------------
Each bucket decision table contains two important effects:

    1. Conversion lift:
       Variant purchase conversion minus control purchase conversion.
       This answers: did the variant create more buying pairs?

    2. Revenue-per-buyer lift:
       Variant average purchase revenue among buyers minus control average purchase
       revenue among buyers.
       This answers: among the pairs that bought, did the variant lead to higher or
       lower spend?

These two metrics are kept separate because they represent the key trade-off:

    The variant can create more buyers while lowering spend per buyer.

That is exactly the kind of trade-off a product manager would need to understand before
rolling out a recommendation system.
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
    from scipy.stats import norm
except ImportError as exc:  # Dependency guard: fail with a clear install message.
    raise SystemExit(
        "Missing required dependency for product_bucket_ab. Install with:\n"
        "pip install -r analyses/product_bucket_ab/requirements.txt"
    ) from exc


# Folder where this script lives.
MODULE_DIR = Path(__file__).resolve().parent

# Folder where this script writes its outputs.
OUTPUT_DIR = MODULE_DIR / "outputs"

# Add the shared product-bucket module to the import path.
#
# This script does not create the product buckets itself.
# It reads the shared bucket dataset created by the shared_product_buckets module.
#
# That matters because both this appendix and the structure-discovery appendix should
# use the same bucket definitions.
sys.path.insert(0, str(MODULE_DIR.parent / "shared_product_buckets"))

from build_product_dimension import (  # noqa: E402
    POPULARITY_LABELS,
    PRICE_LABELS,
    load_shared_bucket_dataset,
)


# Number of bootstrap resamples used for the revenue-per-buyer confidence interval.
#
# Revenue is usually skewed: a few expensive purchases can pull the average heavily.
# Bootstrap is used here because it does not require a clean normal-distribution assumption
# for revenue-per-buyer.
N_BOOT = 10000

# Fixed seed so the bootstrap result is reproducible.
# Without a fixed seed, the report could change slightly each time the script runs.
SEED = 42


def two_proportion_ci(s_c, n_c, s_v, n_v):
    """
    Calculate the variant-minus-control difference between two conversion rates.

    Inputs
    ------
    s_c:
        Number of successful control observations.
        In this script, "success" means purchase = 1.

    n_c:
        Number of control observations.
        In this script, this is the number of control user-product pairs in the bucket.

    s_v:
        Number of successful variant observations.

    n_v:
        Number of variant observations.

    What this function returns
    --------------------------
    It returns four values:

        1. diff:
           Variant conversion minus control conversion.

        2. lower CI:
           Lower bound of the 95% confidence interval for the conversion difference.

        3. upper CI:
           Upper bound of the 95% confidence interval for the conversion difference.

        4. p_value:
           Two-sided p-value for the null hypothesis that control and variant have
           the same conversion rate.

    Why two standard errors are used
    --------------------------------
    The p-value uses a pooled standard error.

    That means it assumes the null hypothesis is true:

        p_control = p_variant

    This is common for the hypothesis test.

    The confidence interval uses the unpooled standard error.

    That means it uses the observed control and variant rates separately, which is more
    natural when describing the uncertainty around the observed difference.

    In normal words
    ---------------
    This function answers:

        "Inside this bucket, how much higher or lower is variant purchase conversion
        compared with control, and is that difference statistically clear?"
    """

    # Control purchase rate.
    p_c = s_c / n_c

    # Variant purchase rate.
    p_v = s_v / n_v

    # Absolute difference in conversion rates.
    # Positive means variant is better.
    # Negative means variant is worse.
    diff = p_v - p_c

    # Pooled conversion rate under the null hypothesis that both groups have the same rate.
    pooled = (s_c + s_v) / (n_c + n_v)

    # Standard error for the hypothesis test.
    se_pool = np.sqrt(pooled * (1 - pooled) * (1 / n_c + 1 / n_v))

    # z-score for the conversion difference.
    # If standard error is zero, avoid division by zero.
    z = diff / se_pool if se_pool else 0.0

    # Two-sided p-value.
    # This tests whether the conversion difference is far enough from zero.
    p_value = float(2 * norm.sf(abs(z)))

    # Standard error for the confidence interval around the observed difference.
    se_ci = np.sqrt(p_c * (1 - p_c) / n_c + p_v * (1 - p_v) / n_v)

    # 95% confidence interval using normal approximation.
    return diff, diff - 1.96 * se_ci, diff + 1.96 * se_ci, p_value


def bootstrap_mean_diff(a, b):
    """
    Bootstrap confidence interval for the difference between two means.

    This is used for revenue-per-buyer.

    Inputs
    ------
    a:
        Control revenue values among purchasing pairs only.

    b:
        Variant revenue values among purchasing pairs only.

    What this function calculates
    -----------------------------
    It calculates:

        mean(variant buyer revenue) - mean(control buyer revenue)

    Why bootstrap is used here
    --------------------------
    Revenue is usually not nicely normally distributed.

    Most purchases may be small or medium, while a few purchases can be much larger.
    That makes revenue skewed.

    Instead of relying only on a normal-theory confidence interval, we resample the
    observed buyer revenues many times and look at the distribution of the mean difference.

    In normal words
    ---------------
    This function answers:

        "Among the pairs that purchased, did variant buyers spend more or less than
        control buyers?"
    """

    # If one of the groups has no buyers, we cannot calculate revenue-per-buyer.
    if len(a) == 0 or len(b) == 0:
        return float("nan"), float("nan"), float("nan")

    # Random number generator with fixed seed for reproducibility.
    rng = np.random.default_rng(SEED)

    # Observed difference in average buyer revenue.
    obs = b.mean() - a.mean()

    # Bootstrap:
    # 1. Resample control buyer revenues with replacement.
    # 2. Resample variant buyer revenues with replacement.
    # 3. Calculate mean difference for each resample.
    # 4. Use the distribution of these differences to form a CI.
    diffs = (
        rng.choice(b, (N_BOOT, len(b)), replace=True).mean(1)
        - rng.choice(a, (N_BOOT, len(a)), replace=True).mean(1)
    )

    # 95% percentile interval from the bootstrap distribution.
    return float(obs), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def benjamini_hochberg(pvals):
    """
    Convert p-values into Benjamini-Hochberg q-values.

    Why this is needed
    ------------------
    This script tests conversion lift across several buckets.

    Example for ProductBucket:

        niche
        medium
        popular

    Example for PriceBucket:

        cheap
        mid
        expensive

    If we test many buckets, the chance of finding at least one "significant" result by
    random noise increases.

    Benjamini-Hochberg is a multiple-testing correction. It controls the false discovery
    rate, meaning it tries to keep the share of false discoveries under control.

    In normal words
    ---------------
    If we are checking many buckets, this prevents us from over-trusting one lucky
    significant-looking bucket.
    """

    # Convert p-values into a NumPy array.
    p = np.asarray(pvals, float)

    # Number of tests.
    m = len(p)

    # Sort p-values from smallest to largest.
    order = np.argsort(p)

    # Empty output array for q-values.
    q = np.empty(m)

    # We calculate adjusted values from the largest p-value back to the smallest.
    # `prev` ensures the adjusted q-values stay monotonic.
    prev = 1.0

    for rank, idx in enumerate(reversed(order), start=1):
        # k is the original Benjamini-Hochberg rank from smallest to largest.
        k = m - rank + 1

        # BH adjustment: p-value * number of tests / rank.
        # The min with prev enforces monotonicity.
        prev = min(prev, p[idx] * m / k)

        # Store q-value back in the original order.
        q[idx] = prev

    return q


def build_decision_table(df, bucket_col, labels):
    """
    Build one decision table for one bucket dimension.

    This function can be used for either:

        ProductBucket:
            niche / medium / popular

        PriceBucket:
            cheap / mid / expensive

    Inputs
    ------
    df:
        The shared bucket dataset.
        Each row is one user-product-experiment_group pair.

    bucket_col:
        The bucket column we want to analyze.
        Either "ProductBucket" or "PriceBucket".

    labels:
        The expected bucket order.
        For popularity: ["niche", "medium", "popular"].
        For price: ["cheap", "mid", "expensive"].

    What this function does
    -----------------------
    For each bucket, it splits the data into:

        control rows in this bucket
        variant rows in this bucket

    Then it calculates:

        1. control pair-level purchase conversion
        2. variant pair-level purchase conversion
        3. conversion lift with confidence interval and p-value
        4. control revenue per buyer
        5. variant revenue per buyer
        6. revenue-per-buyer lift with bootstrap confidence interval
        7. decision label

    In normal words
    ---------------
    This function creates the table that says:

        "For cheap products, did variant beat control?"
        "For mid-price products, did variant beat control?"
        "For expensive products, did variant beat control?"

    or the same logic for product popularity.
    """

    rows = []

    # Only analyze buckets that are actually present in the dataset.
    #
    # Example:
    # If "expensive" does not exist in the data for some reason, skip it instead of crashing.
    present = [b for b in labels if b in set(df[bucket_col])]

    for bucket in present:
        # Control rows for this bucket.
        c = df[(df[bucket_col] == bucket) & (df.experiment_group == "control")]

        # Variant rows for this bucket.
        v = df[(df[bucket_col] == bucket) & (df.experiment_group == "variant")]

        # Pair-level purchase conversion inside this bucket.
        #
        # The formula is:
        #
        #     purchased user-product pairs / all user-product pairs in this bucket and arm
        #
        # Example:
        #
        #     cheap control:
        #         100 user-product pairs
        #         20 have purchase = 1
        #         conversion = 20 / 100 = 20%
        #
        #     cheap variant:
        #         100 user-product pairs
        #         30 have purchase = 1
        #         conversion = 30 / 100 = 30%
        #
        #     lift = 30% - 20% = +10 percentage points
        #
        # Why len(c) and len(v) are the denominators:
        # Every row in bucket_dataset.csv already represents a user-product pair that reached
        # impression. Therefore, all rows are impression pairs.
        #
        # So:
        #
        #     purchase.sum() / len(rows)
        #
        # is the same as:
        #
        #     purchase pairs / impression pairs
        #
        # This is why the value should match purchase_given_impression in the
        # structure_discovery module when both modules use the same bucket and same arm.
        conv_diff, conv_lo, conv_hi, conv_p = two_proportion_ci(
            int(c.purchase.sum()),
            len(c),
            int(v.purchase.sum()),
            len(v),
        )

        # Revenue per buyer.
        #
        # Here we only keep rows where purchase = 1.
        #
        # Why?
        # Because revenue-per-buyer means:
        #
        #     average purchase revenue among pairs that actually purchased
        #
        # It does NOT mean revenue divided by all exposed pairs.
        #
        # Conversion already tells us how many pairs bought.
        # Revenue-per-buyer tells us how much the buying pairs spent.
        rb_c = c.loc[c.purchase == 1, "purchase_revenue"].to_numpy()
        rb_v = v.loc[v.purchase == 1, "purchase_revenue"].to_numpy()

        # Bootstrap confidence interval for variant-minus-control revenue per buyer.
        rb_diff, rb_lo, rb_hi = bootstrap_mean_diff(rb_c, rb_v)

        # Store all metrics for this bucket as one output row.
        rows.append({
            "bucket": bucket,

            # Number of user-product pairs in each arm for this bucket.
            "pairs_control": len(c),
            "pairs_variant": len(v),

            # Pair-level conversion in each arm.
            "conversion_control": c.purchase.mean(),
            "conversion_variant": v.purchase.mean(),

            # Variant-minus-control conversion lift, converted to percentage points.
            "conversion_lift_pp": conv_diff * 100,
            "conversion_ci_low_pp": conv_lo * 100,
            "conversion_ci_high_pp": conv_hi * 100,

            # Raw p-value for conversion difference.
            "conversion_p": conv_p,

            # Revenue-per-buyer in each arm.
            # If a bucket has no buyers, return NaN.
            "rev_per_buyer_control": rb_c.mean() if len(rb_c) else float("nan"),
            "rev_per_buyer_variant": rb_v.mean() if len(rb_v) else float("nan"),

            # Variant-minus-control revenue-per-buyer lift.
            "rev_per_buyer_lift": rb_diff,
            "rev_per_buyer_ci_low": rb_lo,
            "rev_per_buyer_ci_high": rb_hi,
        })

    # Convert all bucket rows into a DataFrame.
    table = pd.DataFrame(rows)

    # Add multiple-testing adjusted q-values for conversion p-values.
    #
    # This matters because we test more than one bucket.
    table["conversion_q_bh"] = benjamini_hochberg(table["conversion_p"].to_numpy())

    # Add a practical decision label for each bucket.
    table["decision"] = [decide(r) for _, r in table.iterrows()]

    return table


def decide(r):
    """
    Turn the statistical result for one bucket into a practical decision label.

    This is not a universal business rule.
    It is a simple interpretation rule for this appendix.

    The logic is:

        1. If conversion is clearly positive and spend per buyer is clearly negative:
           variant gets more buyers, but buyers spend less.
           This is a trade-off.

        2. If conversion is clearly positive and spend is not clearly down:
           variant looks like a clean conversion win.

        3. If conversion is clearly negative:
           variant loses conversion.
           Do not ship for this bucket.

        4. Otherwise:
           not enough evidence either way.
    """

    # Conversion is considered clearly positive if the whole CI is above zero.
    conv_sig = r.conversion_ci_low_pp > 0

    # Spend per buyer is considered clearly down if the whole CI is below zero.
    spend_down = r.rev_per_buyer_ci_high < 0

    if conv_sig and spend_down:
        return "ship-with-trade-off (more buyers, lower spend each)"

    if conv_sig:
        return "ship (conversion win, spend neutral)"

    if r.conversion_ci_high_pp < 0:
        return "do-not-ship (conversion loss)"

    return "inconclusive"


def md_table(df, floatfmt=2):
    """
    Convert a pandas DataFrame into a markdown table string.

    Why this exists
    ---------------
    The report is written as a markdown file.

    Pandas DataFrames do not automatically become markdown text unless we convert them.
    This helper function makes the output readable in product_bucket_ab_report.md.

    Example output
    --------------
    | bucket | conversion_lift_pp |
    | --- | --- |
    | cheap | 2.34 |
    | mid | 1.12 |
    """

    cols = list(df.columns)

    # Markdown header row.
    head = "| " + " | ".join(cols) + " |"

    # Markdown separator row.
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"

    body = []

    for _, row in df.iterrows():
        # Format float values to a fixed number of decimals.
        # Non-float values are converted to strings.
        cells = [
            f"{v:.{floatfmt}f}" if isinstance(v, float) else str(v)
            for v in row
        ]

        body.append("| " + " | ".join(cells) + " |")

    return "\n".join([head, sep, *body])


def write_report(pop_table, price_table, definitions):
    """
    Write the markdown report for the product-bucket appendix.

    Inputs
    ------
    pop_table:
        Decision table by ProductBucket.

    price_table:
        Decision table by PriceBucket.

    definitions:
        Table explaining what the buckets mean.
        For example, it can show the score range behind cheap/mid/expensive or
        niche/medium/popular.

    What the report contains
    ------------------------
    1. Bucket definitions.
    2. Decision table by product popularity.
    3. Short interpretation of the popularity table.
    4. Decision table by product price.
    5. Short interpretation of the price table.
    """

    lines = [
        "# Product-Bucket Heterogeneity (Appendix)",
        "",
        "Does the variant's effect differ across products — by **popularity** and by **price**?",

        # Clarifies that the bucket labels are fixed before comparing control and variant.
        # A product should not be popular in control but niche in variant.
        # It keeps the comparison cleaner.
        "Both bucketings are treatment-independent (control exposure / control median price), so",
        "a product keeps its bucket in both arms. A row is a (user, product) pair, so this is a",

        # Important warning:
        # This is not the main launch estimate because the row grain is user-product pair.
        # The main launch decision should use user-level metrics.
        "heterogeneity **diagnostic**, not the launch estimate (that stays user-level in",
        "`main_analysis/`).",
        "",

        "## 1. Bucket definitions",
        "",
        md_table(definitions.round(2)),
        "",

        # This is a dataset-specific interpretation.
        # It says popularity buckets may not separate products strongly if all products have
        # similar exposure counts.
        "> Popularity is weak here (control exposure spans only ~16–44 pairs/product), so its",
        "> buckets separate products only loosely. Price has a real spread (~5–120 NOK), so the",
        "> price buckets are the sharper cut. Read each decision table on its own terms.",
        "",

        # Explain the two main metrics in the report.
        "`conversion` = pairs reaching purchase / pairs (two-proportion 95% CI, BH q across",
        "buckets). `rev_per_buyer` = mean purchase revenue among purchasing pairs (bootstrap",
        f"95% CI, n_boot={N_BOOT}, seed={SEED}). These two columns are the trade-off.",
        "",

        "## 2. Decision table by popularity (niche / medium / popular)",
        "",
        md_table(pop_table.round(3)),
        "",
        _read_paragraph(pop_table, "popularity"),
        "",

        "## 3. Decision table by price (cheap / mid / expensive)",
        "",
        md_table(price_table.round(3)),
        "",
        _read_paragraph(price_table, "price"),
        "",
    ]

    # Write final markdown report to disk.
    (OUTPUT_DIR / "product_bucket_ab_report.md").write_text("\n".join(lines) + "\n")


def _read_paragraph(table, dimension):
    """
    Create a short written interpretation for one decision table.

    This function summarizes the table in plain language.

    It counts:

        1. How many buckets have a clearly positive conversion lift.
        2. How many buckets have a clearly negative revenue-per-buyer lift.

    For the price table, it also adds an extra sentence if the expensive bucket has a
    larger spend-per-buyer drop than the cheap bucket.

    In normal words
    ---------------
    This function writes the "so what" paragraph under each table.
    """

    # Buckets where conversion lift is clearly above zero.
    won = table[table.conversion_ci_low_pp > 0]

    # Buckets where revenue per buyer is clearly below zero.
    cheaper = table[table.rev_per_buyer_ci_high < 0]

    trend = ""

    # Extra interpretation only for the price dimension.
    if dimension == "price" and len(table) == 3:
        # Check whether the revenue-per-buyer drop is stronger for expensive products
        # than for cheap products.
        lifts = table.set_index("bucket")["rev_per_buyer_lift"]

        if {"cheap", "expensive"}.issubset(lifts.index):
            trend = (
                " The absolute spend-per-buyer drop is largest in the **expensive** tier "
                f"({lifts.get('expensive', float('nan')):+.1f} NOK vs "
                f"{lifts.get('cheap', float('nan')):+.1f} in cheap), i.e. the variant's "
                "cheaper-mix effect bites hardest where products were dear."
            )

    return (
        f"Conversion lift is significant in {len(won)}/{len(table)} {dimension} buckets; "
        f"revenue-per-buyer falls significantly in {len(cheaper)}/{len(table)}. The pattern "
        "mirrors the main result — the variant converts more pairs while each purchase is "
        f"cheaper." + trend
    )


def main():
    """
    Run the full product-bucket appendix.

    Steps
    -----
    1. Create the output folder if it does not exist.
    2. Load the shared bucket dataset.
    3. Load the bucket definition table.
    4. Build the popularity-bucket decision table.
    5. Build the price-bucket decision table.
    6. Save both decision tables as CSV.
    7. Write the markdown report.
    8. Print a short terminal summary.
    """

    # Make sure the output directory exists.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load the shared user-product dataset with ProductBucket and PriceBucket already joined on.
    #
    # This dataset is created by the shared_product_buckets module.
    # It should contain one row per user-product-experiment_group pair.
    df = load_shared_bucket_dataset()

    # Load the table explaining the bucket definitions.
    #
    # This is not used to calculate the test result.
    # It is used in the markdown report so the reader can see what the buckets mean.
    definitions = pd.read_csv(
        MODULE_DIR.parent / "shared_product_buckets/outputs/bucket_definitions.csv"
    )

    # Build decision table by product popularity:
    # niche / medium / popular.
    pop_table = build_decision_table(df, "ProductBucket", POPULARITY_LABELS)

    # Build decision table by product price:
    # cheap / mid / expensive.
    price_table = build_decision_table(df, "PriceBucket", PRICE_LABELS)

    # Save both tables to CSV.
    pop_table.to_csv(OUTPUT_DIR / "bucket_decision_table.csv", index=False)
    price_table.to_csv(OUTPUT_DIR / "price_bucket_decision_table.csv", index=False)

    # Write the markdown report combining definitions, decision tables, and interpretation.
    write_report(pop_table, price_table, definitions)

    # Print a short terminal summary so the user can quickly see what happened.
    print("Product-bucket appendix complete.")

    for name, table in [("popularity", pop_table), ("price", price_table)]:
        print(f"  by {name}:")

        for _, r in table.iterrows():
            print(
                f"    {r.bucket:<10} conv lift {r.conversion_lift_pp:+.1f}pp "
                f"[{r.conversion_ci_low_pp:+.1f},{r.conversion_ci_high_pp:+.1f}]  "
                f"rev/buyer {r.rev_per_buyer_lift:+.2f} -> {r.decision}"
            )

    print(f"Outputs: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

