#!/usr/bin/env python3
"""Render every glyph isolated in a grid for shape QA (Pillow/FreeType).

Usage: qa_grid.py [SIZE] [TAG]
With TAG, an identical copy is kept in build/history/.
"""
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = os.path.normpath(os.path.join(HERE, "..", "build", "FetteMetropolis.ttf"))
OUT = os.path.normpath(os.path.join(HERE, "..", "build", "qa-grid.png"))
HIST = os.path.normpath(os.path.join(HERE, "..", "build", "history"))
PAPER = "#f4ecdb"
INK = "#241f1c"

CHARS = [
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "abcdefghijklmnopqrstuvwxyz",
    "0123456789",
    ".,:;!?'\u2018\u2019\"()[]-/\u00b7*",
    "&@#%+=<>",
    "\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df",
]


def main():
    args = sys.argv[1:]
    size = int(args[0]) if args and args[0].isdigit() else 130
    tag = args[1] if len(args) > 1 else os.environ.get("PROOF_TAG")
    font = ImageFont.truetype(TTF, size)
    pad = 10
    line_h = size * 1.35

    # measure rows
    rows = []
    for line in CHARS:
        widths = []
        for ch in line:
            bb = font.getbbox(ch)
            widths.append(bb[2] - bb[0] + pad)
        rows.append((line, widths, sum(widths) + pad))
    W = max(r[2] for r in rows) + 2 * pad
    H = int(len(rows) * line_h) + 2 * pad

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = pad
    for line, widths, _ in rows:
        x = pad
        for ch, w in zip(line, widths):
            d.text((x, y), ch, font=font, fill=INK)
            x += w
        y += line_h
    img.save(OUT)
    print(f"Wrote {OUT}")

    if tag:
        os.makedirs(HIST, exist_ok=True)
        shutil.copy(OUT, os.path.join(HIST, f"{tag}-qa.png"))
        print(f"Copied to {HIST}/{tag}-qa.png")


if __name__ == "__main__":
    main()
