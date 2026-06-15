# -*- coding: utf-8 -*-
"""
Tegner mockup-grafikken på forsiden (slide 1) på nytt, med korrekt norsk tekst:
"purchase conversion" -> "kjøpskonvertering". Resten av designet beholdes:
to ranking-paneler (Kontroll vs Variant), pil mellom dem, og nøkkeltallet til
høyre. Lages som en gjennomsiktig PNG i samme størrelse som originalen.

Kjør:  python presentation/regenerate_slide1_mockup.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HER = Path(__file__).resolve().parent
FIGURER = HER / "figures"
W, H = 2045, 806

MARINE = (52, 73, 94)
TEAL = (26, 188, 156)
BLEKK = (31, 45, 61)
DEMPET = (107, 122, 141)
ORANSJE = (230, 126, 34)
KORTBG = (247, 249, 252)
KANT = (224, 230, 237)
GRÅSTANG = (148, 163, 178)
LYSSTANG = (210, 218, 226)
FLISER = [(59, 130, 246), (245, 158, 11), (139, 92, 246), (244, 63, 94)]
VARIANT_FLISER = [(139, 92, 246), (59, 130, 246), (244, 63, 94), (245, 158, 11)]


def _font(størrelse, fet=True):
    for navn in [
        "DejaVuSans-Bold.ttf" if fet else "DejaVuSans.ttf",
    ]:
        for bane in ["/usr/share/fonts/truetype/dejavu/" + navn]:
            if Path(bane).exists():
                return ImageFont.truetype(bane, størrelse)
    return ImageFont.load_default()


def _avrundet(draw, boks, radius, fyll=None, kant=None, bredde=2):
    draw.rounded_rectangle(boks, radius=radius, fill=fyll, outline=kant, width=bredde)


def _panel(draw, x0, y0, tittel, tittelfarge, fliser, marker_første=False):
    bredde, høyde = 560, 660
    _avrundet(draw, (x0, y0, x0 + bredde, y0 + høyde), 22, fyll=(255, 255, 255), kant=KANT, bredde=2)
    draw.text((x0 + 40, y0 + 30), tittel, font=_font(30), fill=tittelfarge)
    rad_y = y0 + 95
    for i, farge in enumerate(fliser):
        rh = 92
        markert = marker_første and i == 0
        _avrundet(draw, (x0 + 30, rad_y, x0 + bredde - 30, rad_y + rh), 14,
                  fyll=(240, 253, 250) if markert else KORTBG,
                  kant=TEAL if markert else KANT, bredde=3 if markert else 1)
        _avrundet(draw, (x0 + 50, rad_y + 22, x0 + 50 + 48, rad_y + 22 + 48), 10, fyll=farge)
        draw.rounded_rectangle((x0 + 120, rad_y + 30, x0 + 430, rad_y + 40), radius=5, fill=GRÅSTANG)
        draw.rounded_rectangle((x0 + 120, rad_y + 55, x0 + 330, rad_y + 63), radius=4, fill=LYSSTANG)
        if markert:
            draw.text((x0 + bredde - 130, rad_y + 22), "for deg", font=_font(22), fill=MARINE)
        rad_y += rh + 18


def main():
    FIGURER.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    _panel(draw, 70, 70, "Kontroll · mest kjøpt", MARINE, FLISER)
    _panel(draw, 770, 70, "Variant · personlig ranking", TEAL, VARIANT_FLISER, marker_første=True)

    # pil mellom panelene
    py = 70 + 330
    draw.line((648, py, 752, py), fill=TEAL, width=8)
    draw.polygon([(752, py - 16), (782, py), (752, py + 16)], fill=TEAL)

    # nøkkeltall til høyre
    hx = 1410
    draw.text((hx, 180), "+13.5 pp", font=_font(96), fill=TEAL)
    draw.text((hx, 300), "kjøpskonvertering", font=_font(40), fill=BLEKK)
    draw.text((hx, 360), "63.5 % → 77.1 %  ·  95 % KI [9.6, 17.5] pp", font=_font(28, fet=False), fill=DEMPET)
    draw.line((hx, 430, hx + 360, 430), fill=KANT, width=3)
    draw.text((hx, 470), "Sikringsmål: snittpris −35 %", font=_font(30), fill=ORANSJE)
    draw.text((hx, 525), "Beslutning: rollout med holdout", font=_font(28, fet=False), fill=DEMPET)

    sti = FIGURER / "slide1_mockup.png"
    img.save(sti)
    print("lagde", sti)


if __name__ == "__main__":
    main()
