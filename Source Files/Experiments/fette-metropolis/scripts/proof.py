#!/usr/bin/env python3
"""Render a text proof sheet PNG of the compiled TTF using Pillow/FreeType.

Usage: proof.py [TAG]
With TAG (or env PROOF_TAG), an identical copy is kept in build/history/.
"""
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = os.path.normpath(os.path.join(HERE, "..", "build", "FetteMetropolis.ttf"))
OUT = os.path.normpath(os.path.join(HERE, "..", "build", "proof.png"))
HIST = os.path.normpath(os.path.join(HERE, "..", "build", "history"))

PAPER = "#f4ecdb"
INK = "#241f1c"

LINES = [
    (150, "SCHRITT HALTEN MIT DER ZEIT"),
    (100, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    (100, "abcdefghijklmnopqrstuvwxyz"),
    (100, "\u00c4\u00d6\u00dc \u00e4\u00f6\u00fc \u00df 0123456789"),
    (80, ".,:;!?'\u2018\u2019\u201c\u201d()[]-\u2013\u2014\u00b7*/&@#%+=<>"),
    (70, "Victor jagt zw\u00f6lf Boxk\u00e4mpfer quer \u00fcber den gro\u00dfen Sylter Deich"),
    (70, "ist f\u00fcr die Zeitung notwendigerweise erstes Erfordernis, nicht zuletzt"),
    (70, "auch hinsichtlich ihrer \u00e4u\u00dferen Erscheinung. Schriftgie\u00dferei"),
    (70, "D. Stempel \u00b7 Aktien-Ges. Frankfurt am Main \u00b7 Leipzig \u00b7 Wien"),
]


def main():
    if not os.path.exists(TTF):
        sys.exit(f"missing {TTF}; run make font first")
    tag = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PROOF_TAG")

    # measure the sheet
    probe = Image.new("RGB", (10, 10))
    pd = ImageDraw.Draw(probe)
    rows = []
    for size, text in LINES:
        font = ImageFont.truetype(TTF, size)
        left, top, right, bottom = pd.textbbox((0, 0), text, font=font)
        rows.append((size, text, font, right - left, bottom - top, top))

    width = max(r[3] for r in rows) + 120
    height = sum(r[4] + 60 for r in rows) + 80

    img = Image.new("RGB", (width, height), PAPER)
    d = ImageDraw.Draw(img)
    y = 50
    for size, text, font, tw, th, top in rows:
        d.text((60 - min(0, pd.textbbox((0, 0), text, font=font)[0]), y - top), text, font=font, fill=INK)
        y += th + 60
    img.save(OUT)
    print(f"Wrote {OUT}")

    if tag:
        os.makedirs(HIST, exist_ok=True)
        shutil.copy(OUT, os.path.join(HIST, f"{tag}-proof.png"))
        print(f"Copied to {HIST}/{tag}-proof.png")


if __name__ == "__main__":
    main()
