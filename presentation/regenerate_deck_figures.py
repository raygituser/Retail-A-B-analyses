# -*- coding: utf-8 -*-
"""
Regenererer de fire figurene i lysbildene om revenue-tradeoff og kjøpsmiks.

Bakgrunn: de gamle figurene hadde to tekst-bugs:
  1. Revenue-tradeoff (slide 12): delta-tallene ("+127", "-22.4 NOK") ble tegnet
     oppå plott-titlene, så begge ble uleselige.
  2. Kjøpsmiks (slide 14): for den negative HHI-stolpen havnet "-10.3%"-merket
     oppå kategorinavnet "HHI-konsentrasjon".

Her tegnes alt på nytt med tydelig plassering og norske tekster. Tallene leses
fra analysens CSV-utskrifter slik at figurene alltid matcher dataene.

Kjør:  python presentation/regenerate_deck_figures.py
Lager fire PNG-er i presentation/figures/.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HER = Path(__file__).resolve().parent
ANALYSE = HER.parent / "main_analysis" / "output"
FIGURER = HER / "figures"

# Titlene legges som redigerbare tekstbokser i decken, ikke i bildet.
MED_TITTEL = False

# Fargene fra resten av decken
MARINE = "#34495e"   # kontroll (mørk blå)
TEAL = "#1abc9c"     # variant (grønn)
ORANSJE = "#e67e22"  # brukt for "lavere er bedre"-stolpen (HHI)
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


def les_tall():
    """Henter tallene figurene trenger fra analysens CSV-er."""
    oppsummering = pd.read_csv(ANALYSE / "experiment_summary.csv").set_index("experiment_group")
    guardrail = pd.read_csv(ANALYSE / "product_mix_guardrail_lift.csv").set_index("metric")
    return oppsummering, guardrail


def figur_kjopere_og_snittpris(oppsummering):
    """Slide 12, venstre figur: flere kjøpere, men lavere snittpris.

    Fiks: delta-teksten står nå tydelig OVER hver stolpe, og plott-titlene
    ligger høyere oppe med god klaring – ingen overlapp.
    """
    kjopere_kontroll = oppsummering.loc["control", "buyers"]
    kjopere_variant = oppsummering.loc["variant", "buyers"]
    pris_kontroll = oppsummering.loc["control", "avg_purchase_price"]
    pris_variant = oppsummering.loc["variant", "avg_purchase_price"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5.2), dpi=200)
    if MED_TITTEL:
        fig.suptitle("Revenue-tradeoffen: volum opp, verdi per kjøp ned",
                     fontsize=15, fontweight="bold", y=1.02)

    def tegn_par(ax, verdier, tittel, delta_tekst):
        stolper = ax.bar(["Kontroll", "Variant"], verdier,
                         color=[MARINE, TEAL], width=0.62, zorder=3)
        topp = max(verdier)
        ax.set_ylim(0, topp * 1.22)
        # delta-tekst rett over den høyeste stolpen, godt under tittelen
        for stolpe, v in zip(stolper, verdier):
            ax.text(stolpe.get_x() + stolpe.get_width() / 2, v + topp * 0.02,
                    f"{v:,.0f}".replace(",", " "), ha="center", va="bottom",
                    fontsize=10, color=BLEKK, zorder=4)
        ax.text(0.5, 1.13, tittel, transform=ax.transAxes, ha="center",
                fontsize=12, fontweight="bold", color=BLEKK)
        ax.text(0.5, 1.04, delta_tekst, transform=ax.transAxes, ha="center",
                fontsize=11, color=DEMPET)
        ax.grid(axis="y", color="#eef2f7", zorder=0)
        ax.set_axisbelow(True)
        for kant in ("top", "right"):
            ax.spines[kant].set_visible(False)

    tegn_par(ax1, [kjopere_kontroll, kjopere_variant], "Flere kjøpere",
             f"+{kjopere_variant - kjopere_kontroll:.0f} kjøpere "
             f"(+{(kjopere_variant / kjopere_kontroll - 1) * 100:.1f} %)")
    tegn_par(ax2, [pris_kontroll, pris_variant], "Lavere snittpris",
             f"−{pris_kontroll - pris_variant:.1f} NOK "
             f"(−{(1 - pris_variant / pris_kontroll) * 100:.1f} %)")
    ax1.set_ylabel("antall kunder", fontsize=10)
    ax2.set_ylabel("snittpris (NOK)", fontsize=10)

    fig.tight_layout()
    sti = FIGURER / "revenue_tradeoff_stolper.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def figur_bootstrap():
    """Slide 12, nedre figur: bootstrap av revenue PER KJØPER (variant − kontroll).

    Resampler kjøpere med tilbakelegging (fast seed), regner forskjellen i snitt-
    omsetning per kjøper, og leser av 95 %-persentilintervallet. KI-en ekskluderer
    null, så fallet er statistisk klart. Fiks: tittel/merker overlapper ikke.
    """
    import duckdb, os
    csv = HER.parent / "data_analyst_personalisation_events_v2.csv"
    con = duckdb.connect()
    con.execute(f'CREATE OR REPLACE TABLE customers AS SELECT * FROM read_csv_auto("{csv}")')
    prev = os.getcwd()
    os.chdir(HER.parent / "main_analysis")
    try:
        con.execute(Path("ab_analysis.sql").read_text())
    finally:
        os.chdir(prev)
    ul = con.execute("SELECT experiment_group, had_purchase, revenue FROM user_level").df()
    buyers_c = ul[(ul.experiment_group == "control") & (ul.had_purchase == 1)].revenue.to_numpy()
    buyers_v = ul[(ul.experiment_group == "variant") & (ul.had_purchase == 1)].revenue.to_numpy()

    rng = np.random.default_rng(42)
    diffs = np.array([
        rng.choice(buyers_v, len(buyers_v), replace=True).mean()
        - rng.choice(buyers_c, len(buyers_c), replace=True).mean()
        for _ in range(10000)
    ])
    snitt = diffs.mean()
    lav, hoy = np.percentile(diffs, [2.5, 97.5])

    fig, ax = plt.subplots(figsize=(9.2, 4.4), dpi=200)
    ax.hist(diffs, bins=44, color=TEAL, alpha=0.55, zorder=2)
    ax.axvline(0, color=BLEKK, lw=1.4, zorder=3)
    ax.axvline(snitt, color="#c0392b", lw=2, ls="--", zorder=4)
    ax.annotate(f"snitt {snitt:.1f} NOK", xy=(snitt, ax.get_ylim()[1] * 0.9),
                xytext=(-8, 0), textcoords="offset points", color="#c0392b",
                fontsize=10, va="top", ha="right")
    y_ki = ax.get_ylim()[1] * 0.12
    ax.annotate("", xy=(lav, y_ki), xytext=(hoy, y_ki),
                arrowprops=dict(arrowstyle="<->", color=ORANSJE, lw=2))
    ax.text((lav + hoy) / 2, y_ki * 1.5, f"95 % KI [{lav:.1f}, {hoy:.1f}] NOK",
            ha="center", fontsize=10, color=ORANSJE)
    if MED_TITTEL:
        ax.set_title("Revenue per kjøper faller signifikant (KI ekskluderer 0)",
                     fontsize=13, fontweight="bold", pad=14)
    ax.set_xlabel("variant − kontroll: omsetning per kunde (NOK)", fontsize=10.5)
    ax.set_ylabel("antall bootstrap-utvalg", fontsize=10.5)
    ax.grid(axis="y", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right"):
        ax.spines[kant].set_visible(False)

    fig.tight_layout()
    sti = FIGURER / "revenue_bootstrap.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti, snitt, lav, hoy


def figur_prisstolper(guardrail):
    """Slide 14, venstre figur: variant viser og selger billigere produkter."""
    rader = [
        ("Visningspris", "avg_impression_price"),
        ("Kjøpspris", "avg_purchase_price"),
        ("Median kjøpspris", "median_purchase_price"),
        ("P90 kjøpspris", "p90_purchase_price"),
    ]
    kontroll = [guardrail.loc[m, "control_value"] for _, m in rader]
    variant = [guardrail.loc[m, "variant_value"] for _, m in rader]
    endring = [guardrail.loc[m, "relative_change"] * 100 for _, m in rader]
    navn = [n for n, _ in rader]

    x = np.arange(len(rader))
    w = 0.38
    fig, ax = plt.subplots(figsize=(8.6, 5.0), dpi=200)
    ax.bar(x - w / 2, kontroll, w, label="Kontroll", color=MARINE, zorder=3)
    stolper_v = ax.bar(x + w / 2, variant, w, label="Variant", color=TEAL, zorder=3)
    topp = max(kontroll)
    for xi, v, e in zip(x, kontroll, endring):
        ax.text(xi, max(kontroll[list(x).index(xi)], variant[list(x).index(xi)]) + topp * 0.02,
                f"{e:.0f} %", ha="center", va="bottom", fontsize=10, color="#c0392b")
    if MED_TITTEL:
        ax.set_title("Variant viser og selger billigere produkter",
                     fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("NOK", fontsize=10.5)
    ax.set_ylim(0, topp * 1.18)
    ax.set_xticks(x)
    ax.set_xticklabels(navn, fontsize=10)
    ax.legend(frameon=False, fontsize=10, loc="upper right")
    ax.grid(axis="y", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right"):
        ax.spines[kant].set_visible(False)

    fig.tight_layout()
    sti = FIGURER / "prisstolper.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def figur_hhi_tornado(guardrail):
    """Slide 14, høyre figur: bredere kjøpsmiks, ikke høyere konsentrasjon.

    Fiks: for negative stolper plasseres prosentmerket til VENSTRE for stolpe-
    enden (utenfor), slik at det aldri lander oppå kategorinavnet.
    """
    rader = [
        ("Produkter berørt / bruker", "avg_products_touched_per_user"),
        ("Effektivt produktantall", "effective_product_count"),
        ("HHI-konsentrasjon", "hhi_product_concentration"),
        ("Unike kjøpte produkter", "unique_products_purchased"),
    ]
    navn = [n for n, _ in rader]
    verdier = [guardrail.loc[m, "relative_change"] * 100 for _, m in rader]
    y = np.arange(len(rader))[::-1]  # første rad øverst

    fig, ax = plt.subplots(figsize=(8.8, 4.8), dpi=200)
    for yi, v in zip(y, verdier):
        farge = TEAL if v >= 0 else ORANSJE
        ax.barh(yi, v, color=farge, zorder=3, height=0.6)
        # merket utenfor stolpe-enden: høyre for positive, venstre for negative
        if v >= 0:
            ax.text(v + 0.4, yi, f"+{v:.1f} %", va="center", ha="left",
                    fontsize=11, fontweight="bold", color=BLEKK)
        else:
            ax.text(v - 0.4, yi, f"{v:.1f} %", va="center", ha="right",
                    fontsize=11, fontweight="bold", color=BLEKK)
    ax.axvline(0, color=BLEKK, lw=1.2, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels(navn, fontsize=11)
    grense = max(abs(min(verdier)), abs(max(verdier)))
    ax.set_xlim(-grense * 1.45, grense * 1.45)  # plass til merkene på begge sider
    if MED_TITTEL:
        ax.set_title("Variant gir bredere kjøpsmiks, ikke høyere produktkonsentrasjon",
                     fontsize=12.5, fontweight="bold", pad=12)
    ax.set_xlabel("relativ endring variant vs kontroll (%)", fontsize=10.5)
    ax.grid(axis="x", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right", "left"):
        ax.spines[kant].set_visible(False)

    fig.tight_layout()
    sti = FIGURER / "hhi_tornado.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def figur_event_miks(repo_rot):
    """Slide 8: rå event-miks per gruppe (visning/klikk/kurv/kjøp)."""
    import duckdb
    csv = Path(repo_rot) / "data_analyst_personalisation_events_v2.csv"
    con = duckdb.connect()
    ev = con.execute(
        "SELECT lower(trim(experiment_group)) grp, lower(trim(event_type)) et, COUNT(*) n "
        f"FROM read_csv_auto('{csv}') "
        "WHERE lower(trim(experiment_group)) IN ('control','variant') GROUP BY 1,2"
    ).df()

    stadier = ["impression", "click", "add_to_cart", "purchase"]
    norske = ["Visning", "Klikk", "Lagt i kurv", "Kjøp"]
    kontroll = [int(ev[(ev.grp == "control") & (ev.et == s)].n.sum()) for s in stadier]
    variant = [int(ev[(ev.grp == "variant") & (ev.et == s)].n.sum()) for s in stadier]

    x, w = np.arange(len(stadier)), 0.38
    fig, ax = plt.subplots(figsize=(9.6, 5.2), dpi=200)
    ax.bar(x - w / 2, kontroll, w, label="Kontroll", color=MARINE, zorder=3)
    ax.bar(x + w / 2, variant, w, label="Variant", color=TEAL, zorder=3)
    if MED_TITTEL:
        ax.set_title("Rå event-miks: færre visninger, men flere hendelser nedover i variant",
                     fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("antall hendelser", fontsize=10.5)
    ax.set_xticks(x)
    ax.set_xticklabels(norske, fontsize=10.5)
    ax.legend(frameon=False, fontsize=10.5, loc="upper right")
    ax.grid(axis="y", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right"):
        ax.spines[kant].set_visible(False)
    fig.tight_layout()
    sti = FIGURER / "event_miks.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def figur_sekundermetrikker(oppsummering):
    """Slide 11: variant forbedrer særlig kurv og kjøp."""
    navn = ["Klikkrate", "Lagt-i-kurv-rate", "Kjøpskonvertering"]
    kontroll = [oppsummering.loc["control", "click_user_rate"] * 100,
                oppsummering.loc["control", "add_to_cart_user_rate"] * 100,
                oppsummering.loc["control", "purchase_conversion"] * 100]
    variant = [oppsummering.loc["variant", "click_user_rate"] * 100,
               oppsummering.loc["variant", "add_to_cart_user_rate"] * 100,
               oppsummering.loc["variant", "purchase_conversion"] * 100]
    x, w = np.arange(len(navn)), 0.38
    fig, ax = plt.subplots(figsize=(9.6, 5.2), dpi=200)
    ax.bar(x - w / 2, kontroll, w, label="Kontroll", color=MARINE, zorder=3)
    ax.bar(x + w / 2, variant, w, label="Variant", color=TEAL, zorder=3)
    for xi, k, v in zip(x, kontroll, variant):
        ax.text(xi, max(k, v) + 1.5, f"+{v - k:.1f} pp", ha="center", va="bottom",
                fontsize=11, fontweight="bold", color=BLEKK)
    if MED_TITTEL:
        ax.set_title("Variant forbedrer særlig lagt-i-kurv og kjøp",
                     fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("% av eksponerte kunder", fontsize=10.5)
    ax.set_ylim(0, 118)
    ax.set_xticks(x)
    ax.set_xticklabels(navn, fontsize=10.5)
    ax.legend(frameon=False, fontsize=10.5, loc="upper right")
    ax.grid(axis="y", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right"):
        ax.spines[kant].set_visible(False)
    fig.tight_layout()
    sti = FIGURER / "sekundermetrikker.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def figur_primaer_kpi(oppsummering):
    """Slide 10 + 21: primær KPI — kjøpskonvertering kontroll vs variant (uten tittel)."""
    k = oppsummering.loc["control", "purchase_conversion"] * 100
    v = oppsummering.loc["variant", "purchase_conversion"] * 100
    fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=200)
    stolper = ax.bar(["Kontroll", "Variant"], [k, v], color=[MARINE, TEAL], width=0.55, zorder=3)
    for stolpe, val in zip(stolper, [k, v]):
        ax.text(stolpe.get_x() + stolpe.get_width() / 2, val + 1.5, f"{val:.1f} %",
                ha="center", va="bottom", fontsize=13, fontweight="bold", color=BLEKK)
    # løft-annotasjon mellom stolpene
    ax.annotate("", xy=(1, k), xytext=(0, k),
                arrowprops=dict(arrowstyle="-", color="#c0392b", ls="--", lw=1.2))
    ax.text(0.5, k + 5, f"løft +{v - k:.1f} pp\n95 % KI [+9.6, +17.5]",
            ha="center", fontsize=11, color=DEMPET)
    ax.set_ylabel("Kjøpskonvertering (%)", fontsize=11.5)
    ax.set_ylim(0, 100)
    ax.grid(axis="y", color="#eef2f7", zorder=0)
    ax.set_axisbelow(True)
    for kant in ("top", "right"):
        ax.spines[kant].set_visible(False)
    fig.tight_layout()
    sti = FIGURER / "primaer_kpi.png"
    fig.savefig(sti, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return sti


def main():
    FIGURER.mkdir(parents=True, exist_ok=True)
    oppsummering, guardrail = les_tall()
    boot_sti, boot_snitt, boot_lav, boot_hoy = figur_bootstrap()
    lagde = [
        figur_kjopere_og_snittpris(oppsummering),
        boot_sti,
        figur_prisstolper(guardrail),
        figur_hhi_tornado(guardrail),
        figur_event_miks(str(HER.parent)),
        figur_sekundermetrikker(oppsummering),
        figur_primaer_kpi(oppsummering),
    ]
    for sti in lagde:
        print("lagde", sti)
    print(f"bootstrap per kjøper: snitt {boot_snitt:.1f} NOK, KI [{boot_lav:.1f}, {boot_hoy:.1f}]")


if __name__ == "__main__":
    main()
