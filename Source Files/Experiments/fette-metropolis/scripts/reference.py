#!/usr/bin/env python3
"""Extract reference crops of the 1928 specimen scan for glyph-drawing QA.

Source: content/post/fette-metropolis/back.jxl (5652x7485). Crops are defined
proportionally so they survive rescan. Output: build/reference/*.png
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SCAN = os.path.join(REPO, "content", "post", "fette-metropolis", "back.jxl")
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "build", "reference"))

# crop regions as fractions of the page: (left, top, right, bottom)
CROPS = {
    "headline": (0.08, 0.05, 0.95, 0.24),
    "body": (0.33, 0.22, 0.95, 0.72),
    "body-detail": (0.35, 0.30, 0.72, 0.44),
    "company": (0.10, 0.745, 0.95, 0.87),
}


def main():
    if not os.path.exists(SCAN):
        sys.exit(f"scan not found: {SCAN}")
    os.makedirs(OUT_DIR, exist_ok=True)
    result = subprocess.run(
        ["vipsheader", "-v", SCAN], capture_output=True, text=True, check=True
    )
    m = re.search(r"(\d+)x(\d+)\s+uchar", result.stdout)
    if not m:
        sys.exit(f"could not parse dimensions from: {result.stdout!r}")
    w, h = int(m.group(1)), int(m.group(2))
    print(f"scan: {w}x{h}")

    for name, (l, t, r, b) in CROPS.items():
        px, py, pw, ph = int(l * w), int(t * h), int((r - l) * w), int((b - t) * h)
        out = os.path.join(OUT_DIR, f"{name}.png")
        tmp = os.path.join(OUT_DIR, f".{name}-full.png")
        subprocess.run(["vips", "extract_area", SCAN, tmp, str(px), str(py), str(pw), str(ph)], check=True)
        scale = min(1.4, 1400.0 / pw)
        subprocess.run(["vips", "resize", tmp, out, str(scale)], check=True)
        os.remove(tmp)
        print(f"Wrote {out}")


if __name__ == "__main__":
    main()
