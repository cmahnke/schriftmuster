#!/usr/bin/env python3
"""Compile the UFO sources to TTF and OTF (resolving overlapping contours).

TTFs are autohinted with ttfautohint when available (set SKIP_HINTING=1 to skip).
"""
import os
import sys

import ufoLib2
from ufo2ft import compileOTF, compileTTF

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, "..", "build"))

STYLES = [
    ("FetteMetropolis.ufo", "FetteMetropolis"),
    ("FetteMetropolis-Oblique.ufo", "FetteMetropolis-Oblique"),
]


def hint_ttf(ttf):
    """Autohint a TrueType font in memory with ttfautohint (optional)."""
    if os.environ.get("SKIP_HINTING"):
        print("hinting skipped (SKIP_HINTING set)")
        return
    try:
        import ttfautohint
    except ImportError:
        print("ttfautohint-py not installed; writing unhinted TTF")
        return
    hinted = ttfautohint.ttfautohint(in_buffer=ttf, no_info=True)
    return hinted


def main():
    os.makedirs(BUILD, exist_ok=True)
    for ufo_name, prefix in STYLES:
        ufo_path = os.path.join(HERE, "..", ufo_name)
        if not os.path.exists(ufo_path):
            print(f"skip {ufo_name} (not built yet)")
            continue
        font = ufoLib2.Font.open(ufo_path)
        ttf = compileTTF(font, removeOverlaps=True, useProductionNames=False)
        otf = compileOTF(font, removeOverlaps=True, useProductionNames=False)
        ttf_path = os.path.join(BUILD, f"{prefix}.ttf")
        otf_path = os.path.join(BUILD, f"{prefix}.otf")

        import io

        buf = io.BytesIO()
        ttf.save(buf)
        hinted = hint_ttf(buf.getvalue())
        if hinted is not None:
            with open(ttf_path, "wb") as fh:
                fh.write(hinted)
            print(f"Wrote {ttf_path} (hinted)")
        else:
            ttf.save(ttf_path)
            print(f"Wrote {ttf_path}")
        otf.save(otf_path)
        print(f"Wrote {otf_path}")


if __name__ == "__main__":
    main()
