#!/usr/bin/env python3
"""Remove neighboring-letter fragments from segmented specimen crops.

Segmentation boxes sometimes include fragments of adjacent letters (e.g.
upper/V body blob = 20% of V ink, upper/W = 11%, lowercase f right-edge
neighbor bits). For each crop: Otsu-binarize, find ink components, keep
only the glyph's own ink and repaint removed pixels with the crop's paper
tone (median border color).

Keep rules:
  - non-dotted glyphs: largest ink component only (single-component print)
  - dotted glyphs (i, ä, ü, ...): largest + components >= 10% of largest
    (true dots are 15-40% of stem ink; neighbor fragments are < 11%)

Usage: python3 scripts/clean_segments.py [--case upper|lower|both] [--dry-run]
"""
import argparse
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SEG_DIR = os.path.normpath(os.path.join(HERE, "..", "segments"))
DOTTED_DIRS = {"i", "j", "adieresis", "odieresis", "udieresis",
               "Adieresis", "Odieresis", "Udieresis"}


def paper_color(rgb):
    border = np.concatenate([
        rgb[0, :, :].reshape(-1, 3), rgb[-1, :, :].reshape(-1, 3),
        rgb[:, 0, :].reshape(-1, 3), rgb[:, -1, :].reshape(-1, 3),
    ])
    return np.median(border, axis=0).astype(np.uint8)


def clean_crop(path, dotted, dry_run=False):
    rgb = np.array(Image.open(path).convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n <= 2:
        return 0
    areas = [(int(stats[i][cv2.CC_STAT_AREA]), i) for i in range(1, n)]
    areas.sort(reverse=True)
    max_area = areas[0][0]
    keep = {areas[0][1]}
    if dotted:
        for area, lbl in areas[1:]:
            if area >= 0.10 * max_area:
                keep.add(lbl)
    removed = [lbl for _, lbl in areas if lbl not in keep]
    # Ignore pure dust specks (<0.5% of main) — not worth repainting noise.
    removed = [lbl for lbl in removed
               if stats[lbl][cv2.CC_STAT_AREA] >= max(8, 0.005 * max_area)]
    if not removed:
        return 0
    removed_px = sum(int(stats[lbl][cv2.CC_STAT_AREA]) for lbl in removed)
    if not dry_run:
        paper = paper_color(rgb)
        for lbl in removed:
            rgb[labels == lbl] = paper
        Image.fromarray(rgb).save(path)
    return removed_px


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case", choices=["upper", "lower", "both"], default="both")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--segments", default=SEG_DIR)
    args = p.parse_args()
    cases = ["upper", "lower"] if args.case == "both" else [args.case]
    total_files = total_px = 0
    for case in cases:
        base = os.path.join(args.segments, case)
        for glyph in sorted(os.listdir(base)):
            gdir = os.path.join(base, glyph)
            if not os.path.isdir(gdir):
                continue
            for f in sorted(os.listdir(gdir)):
                if not f.endswith(".png"):
                    continue
                path = os.path.join(gdir, f)
                px = clean_crop(path, glyph in DOTTED_DIRS, args.dry_run)
                if px:
                    total_files += 1
                    total_px += px
                    print(f"{case}/{glyph}/{f}: repainted {px}px"
                          f"{' (dry-run)' if args.dry_run else ''}")
    print(f"{'Would clean' if args.dry_run else 'Cleaned'} "
          f"{total_files} crops, {total_px}px total")


if __name__ == "__main__":
    sys.exit(main())
