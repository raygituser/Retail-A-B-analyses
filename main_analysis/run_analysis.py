"""Recommended-for-You A/B test — the launch decision.

SQL-first: `ab_analysis.sql` (DuckDB) builds every descriptive table (user-level dataset,
rates, revenue-per-buyer decomposition, conditional funnel step rates, price/product guardrails,
balance counts). This script only adds what SQL cannot do — significance (two-proportion
CIs, a bootstrap, an MDE/power figure, an SRM chi-square) and plots — then prints the
results in the SAME order as CASE_SOLUTION.md so the code and the writeup read side by side.

Deliverables, in order:
  1. Metric framework / OEC
  2. Results and trade-offs
  3. Analysis dataset (the SQL above)
  4. Rollout recommendation
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SCRIPT_DIR / "output"
PLOTS_DIR = OUTPUT_DIR / "plots"
REVENUE_GUARDRAIL_REL = -0.05  # a >5% drop in spend-per-buyer is a material trade-off

# --- Unified presentation theme (one design language across every figure) -------------------
# Premium, light, consultant-grade. Control = neutral slate baseline; variant = confident
# indigo accent; emerald/rose for good/bad deltas; teal for the bootstrap CI band.
FONT_FAMILY = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
PALETTE = {
    "control": "#94a3b8",   # slate-400  — baseline arm
    "variant": "#4f46e5",   # indigo-600 — treatment arm
    "positive": "#059669",  # emerald-600
    "negative": "#e11d48",  # rose-600
    "neutral": "#475569",   # slate-600  — reference lines
    "boot": "#6366f1",      # indigo-500 — bootstrap bars
    "observed": "#f59e0b",  # amber-500  — observed marker
    "ci": "#14b8a6",        # teal-500   — CI band
    "grid": "#eef2f7",
    "zero": "#cbd5e1",
    "ink": "#0f172a",       # slate-900  — text
}


def _signed(values):
    """Emerald for non-negative, rose for negative — consistent good/bad colouring."""
    return [PALETTE["positive"] if v >= 0 else PALETTE["negative"] for v in values]
Z_ALPHA, Z_POWER = 1.96, 0.84  # two-sided 5% and 80%-power normal quantiles


def two_proportion(s_c, n_c, s_v, n_v):
    """Variant-minus-control rate difference: lift, 95% CI, and a two-sided p-value.

    It's a two-proportion z-test. For the p-value we test H0: the rates are equal, so we
    pool both groups into one rate and use that for the standard error (pooled SE). For the
    CI we don't assume equality, so we estimate each group's variance separately (unpooled).
    Same split as the textbook two-proportion test (Devore & Berk 10.4).
    """
    p_c, p_v = s_c / n_c, s_v / n_v
    d = p_v - p_c
    p_bar = (s_c + s_v) / (n_c + n_v)
    se0 = math.sqrt(p_bar * (1 - p_bar) * (1 / n_c + 1 / n_v))
    z = d / se0 if se0 else 0.0
    p_value = math.erfc(abs(z) / math.sqrt(2))                      # 2*(1-Phi(|z|))
    se_ci = math.sqrt(p_c * (1 - p_c) / n_c + p_v * (1 - p_v) / n_v)
    return {"control": p_c, "variant": p_v, "lift_pp": d * 100,
            "ci_low_pp": (d - Z_ALPHA * se_ci) * 100, "ci_high_pp": (d + Z_ALPHA * se_ci) * 100,
            "p_value": p_value}


def bootstrap_mean_diff(a, b, n_boot=10000, seed=42):
    """95% percentile-bootstrap CI for mean(b) - mean(a).

    Resample each group with replacement many times, recompute the difference in means, and
    read the 2.5/97.5 percentiles. We use it for revenue because the spend distribution is
    skewed, so a normal-based interval would be unreliable.
    """
    rng = np.random.default_rng(seed)
    obs = b.mean() - a.mean()
    diffs = (rng.choice(b, (n_boot, len(b))).mean(1) - rng.choice(a, (n_boot, len(a))).mean(1))
    return {"observed_diff": float(obs), "ci_low": float(np.percentile(diffs, 2.5)),
            "ci_high": float(np.percentile(diffs, 97.5)),
            "rel_change": float(obs / a.mean()), "_samples": diffs}


def mde_conversion(p_c, n_c, n_v):
    """Smallest conversion lift the test could reliably catch, at 80% power.

    The detectable effect is (z_alpha/2 + z_beta) standard errors: the critical value sits
    z_alpha/2 SEs from zero, and to have 80% power the true effect must sit a further z_beta
    SEs beyond it. We use the control rate for the variance (the usual simplification).
    """
    mde = (Z_ALPHA + Z_POWER) * math.sqrt(p_c * (1 - p_c) * (1 / n_c + 1 / n_v))
    return {"mde_pp": mde * 100, "mde_relative_to_control": mde / p_c}


def srm_chi_square(n_c, n_v):
    """Sample-ratio-mismatch check: is the split consistent with 50/50?

    A Pearson chi-square goodness-of-fit (1 dof) comparing observed group sizes to an equal
    split. A HIGH p-value is good here — it means the assignment looks balanced; a low one
    would flag a randomization or logging problem. (erfc(sqrt(X2/2)) is just the chi-square_1
    tail.) Called "observed balance" since we only see event-observed users, not an
    assignment log.
    """
    exp = (n_c + n_v) / 2
    x2 = (n_c - exp) ** 2 / exp + (n_v - exp) ** 2 / exp
    return {"chi_square": x2, "p_value": math.erfc(math.sqrt(x2 / 2))}


def write_plot(fig, filename, title, subtitle=None):
    head = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:#64748b'>{subtitle}</span>"
                                if subtitle else "")
    fig.update_layout(
        title=dict(text=head, font=dict(size=22, color=PALETTE["ink"]), x=0.02, xanchor="left"),
        template="plotly_white",
        font=dict(family=FONT_FAMILY, size=14, color=PALETTE["ink"]),
        paper_bgcolor="white",
        plot_bgcolor="white",
        bargap=0.28,
        margin=dict(t=90, r=40, b=60, l=70),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1.0,
                    title_text="", bgcolor="rgba(0,0,0,0)"),
        colorway=[PALETTE["control"], PALETTE["variant"]],
        hoverlabel=dict(font_family=FONT_FAMILY),
    )
    fig.update_xaxes(showgrid=True, gridcolor=PALETTE["grid"], zerolinecolor=PALETTE["zero"],
                     linecolor=PALETTE["zero"], ticks="outside", tickcolor=PALETTE["zero"])
    fig.update_yaxes(showgrid=True, gridcolor=PALETTE["grid"], zerolinecolor=PALETTE["zero"],
                     linecolor=PALETTE["zero"])
    fig.update_traces(marker_line_width=0, selector=dict(type="bar"))
    path = PLOTS_DIR / filename
    fig.write_html(path, include_plotlyjs="cdn", full_html=True,
                   config={"displayModeBar": False, "staticPlot": True})
    return path


def make_plots(summ, funnel, decomp_lift, guard_lift, rev_boot):
    """Four plots that make the trade-off visible (the case asks to identify trade-offs by
    looking): (1) conditional funnel step rates, (2) revenue-per-buyer decomposition,
    (3) spend bootstrap, (4) price/product mix shift."""
    import plotly.graph_objects as go
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    f = {r.experiment_group: r for _, r in funnel.iterrows()}

    # 1) conditional funnel step rates P(reach next | reached current) — the three real
    #    transitions. We drop purchase|impression: it's just the overall purchase rate (the
    #    product of the three), reported elsewhere, not a separate step.
    steps = [("Click | impression", "click_given_impression"),
             ("Cart | click", "cart_given_click"),
             ("Purchase | cart", "purchase_given_cart")]
    fig = go.Figure()
    for arm in ["control", "variant"]:
        fig.add_bar(name=arm.capitalize(), x=[lbl for lbl, _ in steps],
                    y=[f[arm][c] * 100 for _, c in steps], marker_color=PALETTE[arm],
                    text=[f"{f[arm][c]*100:.1f}%" for _, c in steps], textposition="outside",
                    textfont=dict(size=13), cliponaxis=False)
    fig.update_yaxes(title_text="% betinget på forrige steg", ticksuffix="%")
    paths.append(write_plot(fig, "01_funnel_step_rates.html",
                            "Trakt-steg per arm",
                            "Varianten løfter hvert steg i kjøpstrakten (kjede-sannsynligheter)"))

    # 2) revenue-per-buyer decomposition: more items/buyer but much cheaper -> spend down
    dl = decomp_lift.set_index("metric")["relative_change"] * 100
    order = ["purchase_conversion", "purchases_per_buyer", "avg_purchase_price", "revenue_per_buyer"]
    labels = {"purchase_conversion": "Conversion", "purchases_per_buyer": "Kjøp / kjøper",
              "avg_purchase_price": "Snittpris", "revenue_per_buyer": "Revenue / kjøper"}
    fig = go.Figure(go.Bar(x=[labels[m] for m in order], y=[dl[m] for m in order],
                           text=[f"{dl[m]:+.1f}%" for m in order], textposition="outside",
                           textfont=dict(size=13), cliponaxis=False,
                           marker_color=_signed([dl[m] for m in order])))
    fig.add_hline(y=0, line_color=PALETTE["neutral"], line_width=1)
    fig.update_yaxes(title_text="variant vs control (%)", ticksuffix="%")
    paths.append(write_plot(fig, "02_revenue_decomposition.html",
                            "Dekomponering av revenue per kjøper",
                            "Flere kjøp per kjøper, men mye lavere snittpris → netto lavere forbruk"))

    # 3) bootstrap of the revenue-per-buyer difference: is the spend drop real?
    fig = go.Figure(go.Histogram(x=rev_boot["_samples"], nbinsx=60, marker_color=PALETTE["boot"],
                                 opacity=0.9, name="bootstrap"))
    fig.add_vrect(x0=rev_boot["ci_low"], x1=rev_boot["ci_high"], fillcolor=PALETTE["ci"],
                  opacity=0.18, line_width=0, annotation_text="95% KI",
                  annotation_position="top left")
    fig.add_vline(x=0, line_color=PALETTE["neutral"], line_dash="dash", annotation_text="0")
    fig.add_vline(x=rev_boot["observed_diff"], line_color=PALETTE["observed"], line_width=2,
                  annotation_text="observert", annotation_position="top")
    fig.update_xaxes(title_text="variant − control: revenue per kjøper (NOK)")
    fig.update_yaxes(title_text="antall bootstrap-utvalg")
    paths.append(write_plot(fig, "03_revenue_per_buyer_bootstrap.html",
                            "Bootstrap av forskjell i revenue per kjøper",
                            "10 000 reutvalg; hele 95%-KI ligger under 0 → fallet er reelt"))

    # 4) price / product-mix guardrails: the variant surfaces cheaper, more varied products
    gl = guard_lift.set_index("metric")["relative_change"] * 100
    mix = ["avg_impression_price", "avg_purchase_price", "median_purchase_price",
           "p90_purchase_price", "unique_products_purchased", "effective_product_count"]
    mix_labels = {"avg_impression_price": "Snittpris (vist)", "avg_purchase_price": "Snittpris (kjøpt)",
                  "median_purchase_price": "Medianpris (kjøpt)", "p90_purchase_price": "P90-pris (kjøpt)",
                  "unique_products_purchased": "Unike produkter", "effective_product_count": "Effektivt ant. produkter"}
    fig = go.Figure(go.Bar(orientation="h", y=[mix_labels[m] for m in mix], x=[gl[m] for m in mix],
                           text=[f"{gl[m]:+.1f}%" for m in mix], textposition="outside",
                           textfont=dict(size=13), cliponaxis=False,
                           marker_color=_signed([gl[m] for m in mix])))
    fig.add_vline(x=0, line_color=PALETTE["neutral"], line_width=1)
    fig.update_xaxes(title_text="variant vs control (%)", ticksuffix="%")
    paths.append(write_plot(fig, "04_price_product_mix.html",
                            "Guardrails: pris og produktmiks",
                            "Billigere, bredere katalog — ikke en innsnevring til få produkter"))

    (PLOTS_DIR / "index.html").write_text(
        "<html><body><h1>A/B plots</h1><ol>"
        + "".join(f'<li><a href="{p.name}">{p.stem}</a></li>' for p in paths)
        + "</ol></body></html>\n")
    return paths


def main():
    os.chdir(SCRIPT_DIR)  # so ab_analysis.sql resolves ../data...csv and writes are local
    OUTPUT_DIR.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(Path("ab_analysis.sql").read_text())
    summ = con.execute("SELECT * FROM experiment_summary").df()
    decomp = con.execute("SELECT * FROM revenue_decomposition").df()
    decomp_lift = con.execute("SELECT * FROM revenue_decomposition_lift").df()
    funnel = con.execute("SELECT * FROM ordered_funnel_summary").df()
    guard_lift = con.execute("SELECT * FROM product_mix_guardrail_lift").df()
    ul = con.execute("SELECT experiment_group, had_purchase, revenue FROM user_level").df()
    c, v = (summ[summ.experiment_group == g].iloc[0] for g in ["control", "variant"])

    # ---- Deliverable 1: metric framework / OEC -------------------------------------------
    print("== 1. Metric framework ==")
    print("OEC = purchase conversion among exposed users. Secondary: click & cart rates.")
    print("Spend metric = revenue per buyer (revenue | purchase). Guardrails: price/product mix.")

    # ---- Deliverable 2: results and trade-offs -------------------------------------------
    print("\n== 2. Results ==")
    metrics = {
        "click_user_rate": two_proportion(c.click_users, c.exposed_users, v.click_users, v.exposed_users),
        "add_to_cart_user_rate": two_proportion(c.cart_users, c.exposed_users, v.cart_users, v.exposed_users),
        "purchase_conversion": two_proportion(c.buyers, c.exposed_users, v.buyers, v.exposed_users),
    }
    metric_rows = []
    for name, m in metrics.items():
        print(f"  {name:<22} {m['control']*100:5.1f}% -> {m['variant']*100:5.1f}%  "
              f"{m['lift_pp']:+.2f}pp [{m['ci_low_pp']:+.2f},{m['ci_high_pp']:+.2f}]  p={m['p_value']:.4f}")
        metric_rows.append({"metric": name, **m})

    # revenue per buyer (the trade-off): variant buyers spend less even though they buy more
    rb_c = ul[(ul.experiment_group == "control") & (ul.had_purchase == 1)].revenue.to_numpy()
    rb_v = ul[(ul.experiment_group == "variant") & (ul.had_purchase == 1)].revenue.to_numpy()
    rev_boot = bootstrap_mean_diff(rb_c, rb_v)
    print(f"  revenue_per_buyer      {rb_c.mean():5.1f}  -> {rb_v.mean():5.1f}   "
          f"{rev_boot['observed_diff']:+.2f} NOK [{rev_boot['ci_low']:+.2f},{rev_boot['ci_high']:+.2f}]  "
          f"({rev_boot['rel_change']*100:+.1f}%)")
    print("  TRADE-OFF: conversion up (more buyers), revenue per buyer down (cheaper mix). "
          "See plots 01/02/04.")
    print("  decomposition revenue_per_buyer = purchases_per_buyer x avg_purchase_price:")
    print(decomp[["experiment_group", "purchase_conversion", "purchases_per_buyer",
                  "avg_purchase_price", "revenue_per_buyer"]].round(2).to_string(index=False))

    # conditional funnel step rates P(reach next | reached current). event_type stores only the
    # DEEPEST stage reached per (user, product), so "reached cart" already includes purchases —
    # these are the real drop-offs on the corrected counts.
    print("\n  conditional funnel step rates (variant lifts every step):")
    print(funnel[["experiment_group", "click_given_impression", "cart_given_click",
                  "purchase_given_cart"]].round(4).to_string(index=False))

    # ---- Deliverable 3: analysis dataset (built in ab_analysis.sql) ----------------------
    print("\n== 3. Analysis dataset ==")
    print("Built in ab_analysis.sql: user_level (decision grain) + summary/lift/guardrail tables.")

    # ---- Deliverable 4: rollout recommendation -------------------------------------------
    conv = metrics["purchase_conversion"]
    ship = conv["ci_low_pp"] > 0
    spend_down = rev_boot["rel_change"] < REVENUE_GUARDRAIL_REL
    srm = srm_chi_square(c.observed_users, v.observed_users)
    mde = mde_conversion(conv["control"], c.exposed_users, v.exposed_users)
    rec = ("Ship — conversion gain is significant; accept the lower spend-per-buyer as a "
           "monitored trade-off and run a follow-up on price/value." if ship and spend_down
           else "Ship." if ship else "Do not ship yet.")
    print("\n== 4. Recommendation ==")
    print(f"  balance/SRM: chi2={srm['chi_square']:.3f} p={srm['p_value']:.3f}  "
          f"(MDE conversion ~{mde['mde_pp']:.2f}pp)")
    print(f"  {rec}")

    # ---- machine-readable outputs + plots ------------------------------------------------
    pd.DataFrame(metric_rows).to_csv(OUTPUT_DIR / "metric_results.csv", index=False)
    summ.to_csv(OUTPUT_DIR / "experiment_summary.csv", index=False)
    decomp_lift.to_csv(OUTPUT_DIR / "revenue_decomposition_lift.csv", index=False)
    funnel.to_csv(OUTPUT_DIR / "conditional_funnel_step_rates.csv", index=False)
    guard_lift.to_csv(OUTPUT_DIR / "product_mix_guardrail_lift.csv", index=False)
    (OUTPUT_DIR / "rollout_recommendation.json").write_text(json.dumps({
        "conversion": conv, "revenue_per_buyer_diff": {k: rev_boot[k] for k in
            ("observed_diff", "ci_low", "ci_high", "rel_change")},
        "srm": srm, "mde": mde, "recommendation": rec}, indent=2))
    plots = make_plots(summ, funnel, decomp_lift, guard_lift, rev_boot)
    print(f"\nOutputs: {OUTPUT_DIR}  |  plots: {PLOTS_DIR}/index.html ({len(plots)} figures)")


if __name__ == "__main__":
    main()
