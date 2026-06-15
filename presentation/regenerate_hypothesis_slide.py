# -*- coding: utf-8 -*-
"""
Bygger metode-sliden om hypotesetesting: én tabell over alle testene vi kjører
(to-proporsjons z, bootstrap, SRM kji-kvadrat), med H0, teststørrelse, resultat og
om vi forkaster — pluss en kort forklaring av hver test. Lages som full-bleed PNG
i decken sin stil. Tallene er hentet fra analysens utskrift.

Kjør:  python presentation/regenerate_hypothesis_slide.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HER = Path(__file__).resolve().parent
FIGURER = HER / "figures"

BLEKK = "#1f2d3d"
DEMPET = "#5b6b7d"
TEAL = "#159c83"
MARINE = "#34495e"
RØD = "#c0392b"
LINJE = "#d6dee6"
BG = "#f6f8fb"

# Hver rad: (hva vi tester, H0, test, teststørrelse/resultat, forkaster?, farge på dom)
RADER = [
    ("Kjøpskonvertering\n(primær KPI)", "ingen forskjell\np_variant = p_kontroll",
     "To-proporsjons z\n(pooled SE)", "+13.5 pp\np ≈ 3.5e−11", "JA — på alle nivåer", TEAL),
    ("Lagt-i-kurv-rate", "ingen forskjell",
     "To-proporsjons z", "+5.9 pp\np < 0.001", "JA", TEAL),
    ("Klikkrate", "ingen forskjell",
     "To-proporsjons z", "+0.2 pp\np = 0.32", "NEI — mettet", DEMPET),
    ("Revenue per kjøper\n(guardrail)", "ingen forskjell\ni snitt-omsetning",
     "Persentil-bootstrap\n(10 000 utvalg)", "−20.6 NOK\nKI [−26.9, −14.4]", "JA — KI < 0", RØD),
    ("50/50-balanse\n(sanity)", "tildeling er 50/50",
     "SRM kji-kvadrat\n(df = 1)", "χ² = 0.07\np = 0.79", "NEI — balansen holder", TEAL),
]

FORKLARINGER = [
    ("To-proporsjons z-test", "for ja/nei-rater (klikk, kurv, kjøp). Under H0 deler armene samme "
     "rate, så vi pooler variansen. Forkaster når p < 0.05."),
    ("Persentil-bootstrap", "for skjeve beløp (omsetning). Resampler kjøpere med tilbakelegging "
     "og leser av 95 %-intervallet. Ingen normalantakelse. Forkaster når KI ekskluderer 0."),
    ("SRM kji-kvadrat", "sanity-sjekk av tildelingen mot 50/50. Her er høy p bra — "
     "lav p ville betydd skjev randomisering."),
]


def main():
    FIGURER.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(12.8, 7.2), dpi=160)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")

    # topp-strek + tittel
    ax.add_line(plt.Line2D([0.04, 0.96], [0.965, 0.965], color=TEAL, lw=3))
    ax.text(0.045, 0.90, "Hypotesetesting: hva vi tester, og om vi forkaster",
            fontsize=23, fontweight="bold", color=BLEKK)
    ax.text(0.045, 0.855, "Hver påstand i analysen har en nullhypotese, en test og en eksplisitt dom.",
            fontsize=13, color=DEMPET)

    # ---- tabell ----
    kol_x = [0.045, 0.215, 0.40, 0.565, 0.745]
    kol_tit = ["Hva vi tester", "H0", "Test", "Resultat", "Forkaster H0?"]
    y_topp = 0.78
    rad_h = 0.108
    # header
    for x, t in zip(kol_x, kol_tit):
        ax.text(x, y_topp + 0.03, t, fontsize=12.5, fontweight="bold", color=MARINE)
    ax.add_line(plt.Line2D([0.04, 0.96], [y_topp + 0.012, y_topp + 0.012], color=LINJE, lw=1.5))

    for i, (hva, h0, test, res, dom, farge) in enumerate(RADER):
        y = y_topp - 0.02 - i * rad_h
        if i % 2 == 0:
            ax.add_patch(plt.Rectangle((0.04, y - rad_h + 0.03), 0.92, rad_h,
                                       facecolor=BG, edgecolor="none", zorder=0))
        ax.text(kol_x[0], y, hva, fontsize=11, color=BLEKK, va="top", fontweight="bold")
        ax.text(kol_x[1], y, h0, fontsize=10, color=DEMPET, va="top")
        ax.text(kol_x[2], y, test, fontsize=10, color=DEMPET, va="top")
        ax.text(kol_x[3], y, res, fontsize=10.5, color=BLEKK, va="top")
        ax.text(kol_x[4], y, dom, fontsize=10.5, color=farge, va="top", fontweight="bold")

    # ---- forklaringer nederst ----
    y_forkl = 0.20
    ax.add_line(plt.Line2D([0.04, 0.96], [y_forkl + 0.03, y_forkl + 0.03], color=LINJE, lw=1.2))
    for i, (navn, tekst) in enumerate(FORKLARINGER):
        y = y_forkl - i * 0.058
        ax.text(0.045, y, navn + ": ", fontsize=10.5, fontweight="bold", color=MARINE, va="top")
        ax.text(0.045, y - 0.026, tekst, fontsize=9.8, color=DEMPET, va="top", wrap=True)

    ax.text(0.96, 0.025, "17", fontsize=11, color=DEMPET, ha="right")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)

    sti = FIGURER / "hypotese_slide.png"
    fig.savefig(sti, dpi=160, facecolor="white")
    plt.close(fig)
    print("lagde", sti)


if __name__ == "__main__":
    main()
