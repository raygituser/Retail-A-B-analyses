# -*- coding: utf-8 -*-
"""
User purchase-count frequency — a simple descriptive appendix.

Data processing is SQL (DuckDB), in `purchase_count_frequency.sql`, mirroring the
repo's SQL-first convention (see main_analysis/ab_analysis.sql). This Python file is
a thin wrapper: it registers the raw CSV as `customers`, runs the SQL, then plots and
writes the outputs.

The chart shows the user-level distribution of purchase counts (0/1/2/3/4/5+) per arm.
It is descriptive only — NOT a model and NOT a causal claim about purchase ordering.

Outputs:
  outputs/purchase_count_frequency_by_group.csv
  outputs/purchase_count_frequency_summary.md
  outputs/plots/purchase_count_frequency_by_group.png
"""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

MODULE_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODULE_DIR.parents[1]
CSV = REPO_ROOT / "data_analyst_personalisation_events_v2.csv"
SQL = MODULE_DIR / "purchase_count_frequency.sql"
OUT = MODULE_DIR / "outputs"
PLOTS = OUT / "plots"

ARMS = ["control", "variant"]
BINS = ["0", "1", "2", "3", "4", "5+"]
BAR = {"control": "#34495e", "variant": "#1abc9c"}  # deck palette: navy / teal


def build_table() -> "pd.DataFrame":
    """Register the raw CSV as `customers`, run the SQL, return the freq table
    with a '5+' bin label and within-arm share."""
    con = duckdb.connect()
    con.execute(
        """
        CREATE OR REPLACE TABLE customers AS
        SELECT user_id,
               LOWER(TRIM(event_type))       AS event_type,
               LOWER(TRIM(experiment_group)) AS experiment_group
        FROM read_csv_auto(?)
        """,
        [str(CSV)],
    )
    con.execute(SQL.read_text())
    df = con.execute("SELECT * FROM purchase_count_frequency").df()

    df["experiment_group"] = df["experiment_group"].astype(str)
    df["purchase"] = df["purchase"].astype(int)
    df["bin"] = np.where(df["purchase"] >= 5, "5+", df["purchase"].astype(str))
    df["share_within_arm"] = df["freq"] / df.groupby("experiment_group")["freq"].transform("sum")
    return df.rename(columns={"freq": "users"})[
        ["experiment_group", "bin", "users", "share_within_arm"]
    ]


def make_plot(df, path: Path) -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": "#111827"})
    share = (
        df.pivot(index="bin", columns="experiment_group", values="share_within_arm")
        .reindex(BINS)
    )
    x, w = np.arange(len(BINS)), 0.38
    fig, ax = plt.subplots(figsize=(9.4, 5.6), dpi=200)
    for off, arm in zip((-w / 2, w / 2), ARMS):
        vals = share[arm].to_numpy() * 100
        bars = ax.bar(x + off, vals, w, label={"control": "Kontroll", "variant": "Variant"}[arm], color=BAR[arm], zorder=3)
        for r, v in zip(bars, vals):
            if not np.isnan(v):
                ax.text(r.get_x() + r.get_width() / 2, v + 0.7, f"{v:.1f}%",
                        ha="center", va="bottom", fontsize=9)
    ax.set_title("Kjøpsdybde per gruppe: flere brukere i høyere kjøpstall i variant",
                 fontsize=13, pad=14)
    ax.set_xlabel("Antall kjøp per kunde", fontsize=11)
    ax.set_ylabel("Andel kunder i gruppen", fontsize=11)
    ax.set_xticks(x); ax.set_xticklabels(BINS)
    ax.set_ylim(0, np.nanmax(share.to_numpy()) * 100 * 1.18)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="y", color="#e5e9f0", zorder=0); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, loc="upper right", fontsize=10)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def write_summary(df, path: Path) -> None:
    share = df.pivot(index="bin", columns="experiment_group", values="share_within_arm").reindex(BINS)
    users = df.pivot(index="bin", columns="experiment_group", values="users").reindex(BINS)
    two_plus = {a: share.loc[["2", "3", "4", "5+"], a].sum() * 100 for a in ARMS}
    lines = [
        "# User purchase-count frequency by experiment group\n",
        "Descriptive appendix. One row per `(user_id, experiment_group)`; count of "
        "`purchase` events binned 0/1/2/3/4/5+, zero-purchase users included. Data step is "
        "SQL (`purchase_count_frequency.sql`). Distributional view only — **not** a model "
        "and **not** a causal claim about purchase ordering.\n",
        "## Distribution (share of users within arm)\n",
        "| Purchases | " + " | ".join(a.capitalize() for a in ARMS) + " |",
        "|---|" + "---|" * len(ARMS),
    ]
    for b in BINS:
        cells = [f"{share.loc[b, a]*100:.1f}% ({int(users.loc[b, a])})" for a in ARMS]
        lines.append(f"| {b} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Read\n",
        f"- Users with **0 purchases**: control {share.loc['0','control']*100:.1f}% vs "
        f"variant {share.loc['0','variant']*100:.1f}%.",
        f"- Users with **2+ purchases**: control {two_plus['control']:.1f}% vs "
        f"variant {two_plus['variant']:.1f}% ({two_plus['variant']-two_plus['control']:+.1f} pp).",
        "- The variant shifts mass into higher purchase-count bins. Descriptive only.\n",
        "## Slide content\n",
        '**Title:** "Purchase depth shifted upward in the variant"\n',
        "**Interpretation:** The variant does not only increase total purchase volume; it "
        "shifts more users into higher purchase-count states. This is a descriptive "
        "distributional view, not a causal claim about purchase order.\n",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    PLOTS.mkdir(parents=True, exist_ok=True)
    df = build_table()
    df.to_csv(OUT / "purchase_count_frequency_by_group.csv", index=False)
    make_plot(df, PLOTS / "purchase_count_frequency_by_group.png")
    write_summary(df, OUT / "purchase_count_frequency_summary.md")
    print("done — wrote csv, plot, summary")


if __name__ == "__main__":
    main()
