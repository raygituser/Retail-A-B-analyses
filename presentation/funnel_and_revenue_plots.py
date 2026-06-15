from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HER = Path(__file__).resolve().parent
FIGURER = HER / "figures"
CSV = HER.parent / "data_analyst_personalisation_events_v2.csv"
SQL = HER / "funnel_and_revenue_plots.sql"

MARINE = "#34495e"
TEAL = "#1abc9c"
BLEKK = "#1f2d3d"
DEMPET = "#6b7a8d"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "text.color": BLEKK,
    "axes.labelcolor": BLEKK,
    "xtick.color": DEMPET,
    "ytick.color": DEMPET,
    "axes.edgecolor": "#cbd5e1",
})


def hent_data():
    con = duckdb.connect()
    con.execute(f"SET variable csv_path = '{CSV.as_posix()}'")
    con.execute(SQL.read_text())
    funnel = con.execute("SELECT * FROM funnel_conditional_probs").df().set_index("experiment_group")
    rev = con.execute("SELECT experiment_group, revenue FROM user_revenue").df()
    return funnel, rev


def figur_funnel_cpt(funnel):
    stadier = [
        ("P(klikk | visning)", "click_given_impression"),
        ("P(kurv | klikk)", "cart_given_click"),
        ("P(kjøp | kurv)", "purchase_given_cart"),
        ("P(kjøp | visning)", "purchase_given_impression"),
    ]
    navn = [n for n, _ in stadier]
    kontroll = [funnel.loc["control", k] * 100 for _, k in stadier]
    variant = [funnel.loc["variant", k] * 100 for _, k in stadier]
    x = np.arange(len(stadier))
    w = 0.38

    fig, ax = plt.subplots(figsize=(10.4, 5.2), dpi=200)
    b1 = ax.bar(x - w / 2, kontroll, w, label="Kontroll", color=MARINE, zorder=3)
    b2 = ax.bar(x + w / 2, variant, w, label="Variant", color=TEAL, zorder=3)
    for bars in (b1, b2):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.8,
                    f"{r.get_height():.1f} %", ha="center", va="bottom", fontsize=9.5, color=BLEKK)
    ax.set_ylabel("betinget sannsynlighet (%)", fontsize=11)
    ax.set_ylim(0, max(max(kontroll), max(variant)) * 1.2)
    ax.set_xticks(x)
    ax.set_xticklabels(navn, fontsize=11)
    ax.legend(frameon=False, fontsize=11, loc="upper right")
    ax.grid(axis="y", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right"):
        ax.spines[kant].set_visible(False)
    fig.tight_layout()
    sti = FIGURER / "funnel_conditional_cpt.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def figur_revenue_spredning(rev, gruppe, farge):
    verdier = np.sort(rev[rev.experiment_group == gruppe].revenue.to_numpy())[::-1]
    fig, ax = plt.subplots(figsize=(10.4, 4.6), dpi=200)
    ax.bar(np.arange(len(verdier)), verdier, color=farge, width=1.0, linewidth=0)
    ax.set_ylabel("omsetning per kjøper (NOK)", fontsize=11)
    ax.set_xlabel(f"kjøpere i {gruppe} (sortert), n = {len(verdier)}", fontsize=11)
    ax.set_xticks([])
    snitt = verdier.mean()
    ax.axhline(snitt, color="#c0392b", lw=1.6, ls="--", zorder=4)
    ax.text(len(verdier) * 0.99, snitt, f"snitt {snitt:.1f} NOK", ha="right", va="bottom",
            color="#c0392b", fontsize=10)
    ax.grid(axis="y", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right"):
        ax.spines[kant].set_visible(False)
    fig.tight_layout()
    sti = FIGURER / f"revenue_spredning_{gruppe}.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def main():
    FIGURER.mkdir(parents=True, exist_ok=True)
    funnel, rev = hent_data()
    lagde = [
        figur_funnel_cpt(funnel),
        figur_revenue_spredning(rev, "control", MARINE),
        figur_revenue_spredning(rev, "variant", TEAL),
    ]
    for sti in lagde:
        print("lagde", sti)


if __name__ == "__main__":
    main()
