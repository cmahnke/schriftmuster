#!/usr/bin/env python3
"""Build the FetteMetropolis.ufo source programmatically.

Fette Metropolis is a revival (interpretation) of the high-contrast bold
wedge-serif display face shown on the back of "Die deutsche Zeitung"
(Schriftgiesserei D. Stempel AG, 1928). See content/post/fette-metropolis
in the schriftmuster repository and README.md next to this script.

Glyph geometry lives in scripts/fm/{primitives,capitals,lowercase,symbols}.py.
Overlapping contours are resolved with boolean union at compile time (ufo2ft).
"""
from __future__ import annotations

import os
import sys

from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from ufoLib2 import Font
from ufoLib2.objects import Component

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from fm.capitals import build_capitals
from fm.lowercase import build_lowercase, make_umlaut_fn
from fm.traced import TRACED, TRACED_LC, register_traced, register_traced_lower
from fm.primitives import CAP, DESC, UPM, XH
from fm.symbols import build_symbols

# ---------------------------------------------------------------------------
# Glyph registry
# ---------------------------------------------------------------------------
GLYPHS = {}  # name -> (advance width, callable)


def register(name, width):
    def deco(fn):
        GLYPHS[name] = (width, fn)
        return fn

    return deco


build_capitals(register)
register_traced(register)  # traced specimen contours override parametric caps
build_lowercase(register)
build_symbols(register)

UMLAUTS = [
    ("A", "Adieresis", True),
    ("O", "Odieresis", True),
    ("U", "Udieresis", True),
    ("a", "adieresis", False),
    ("o", "odieresis", False),
    ("u", "udieresis", False),
]

for base_name, umlaut_name, is_cap in UMLAUTS:
    GLYPHS[umlaut_name] = (GLYPHS[base_name][0], make_umlaut_fn(base_name, cap=is_cap))

# Traced lowercase override parametric (+ composed umlauts ä/ü traced whole)
register_traced_lower(register)

# Per-glyph horizontal scale fitted to segmented 1928 specimen aspect ratios
# (scripts/compare.py best-tier baseline). Applied about x=0 at build time;
# advances are recomputed by space_glyph() from scaled bounds. Composed
# umlauts inherit their base glyph's scale via components.
XSCALE = {
    "A": 1.231, "B": 1.111, "C": 1.048, "D": 1.25, "E": 0.922, "F": 1.071,
    "G": 1.17, "H": 1.178, "I": 1.209, "K": 1.162, "L": 1.015, "M": 1.04,
    "N": 0.92, "P": 1.239, "R": 1.234, "S": 1.121, "T": 1.11, "U": 1.011,
    "V": 1.06, "W": 1.11, "Z": 1.078,
    "a": 1.378, "b": 1.201, "c": 0.936, "d": 1.143, "e": 1.503, "f": 1.016,
    "g": 1.34, "germandbls": 1.03, "h": 1.125, "i": 1.505, "k": 1.114,
    "l": 1.349, "m": 1.47, "n": 1.527, "o": 1.469, "p": 1.426, "r": 1.30,
    "s": 1.275, "t": 1.065, "u": 1.431, "v": 1.16, "w": 1.29, "z": 1.20,
    "dieresis": 1.35, "dieresis.cap": 1.2,
}

GLYPH_ORDER = [
    ".notdef",
    "space",
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
    "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
    "Adieresis", "Odieresis", "Udieresis",
    "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
    "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
    "adieresis", "odieresis", "udieresis", "germandbls",
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "period", "comma", "colon", "semicolon", "exclam", "question",
    "quotesingle", "quoteleft", "quoteright", "quotedbl",
    "quotedblleft", "quotedblright", "quotesinglbase", "quotedblbase",
    "hyphen", "endash", "emdash", "periodcentered",
    "parenleft", "parenright", "bracketleft", "bracketright",
    "slash", "asterisk", "ampersand", "at", "numbersign", "percent",
    "plus", "equal", "less", "greater",
    "dieresis", "dieresis.cap",
]

CMAP = {
    "A": 0x41, "B": 0x42, "C": 0x43, "D": 0x44, "E": 0x45, "F": 0x46, "G": 0x47,
    "H": 0x48, "I": 0x49, "J": 0x4A, "K": 0x4B, "L": 0x4C, "M": 0x4D, "N": 0x4E,
    "O": 0x4F, "P": 0x50, "Q": 0x51, "R": 0x52, "S": 0x53, "T": 0x54, "U": 0x55,
    "V": 0x56, "W": 0x57, "X": 0x58, "Y": 0x59, "Z": 0x5A,
    "Adieresis": 0xC4, "Odieresis": 0xD6, "Udieresis": 0xDC,
    "a": 0x61, "b": 0x62, "c": 0x63, "d": 0x64, "e": 0x65, "f": 0x66, "g": 0x67,
    "h": 0x68, "i": 0x69, "j": 0x6A, "k": 0x6B, "l": 0x6C, "m": 0x6D, "n": 0x6E,
    "o": 0x6F, "p": 0x70, "q": 0x71, "r": 0x72, "s": 0x73, "t": 0x74, "u": 0x75,
    "v": 0x76, "w": 0x77, "x": 0x78, "y": 0x79, "z": 0x7A,
    "adieresis": 0xE4, "odieresis": 0xF6, "udieresis": 0xFC, "germandbls": 0xDF,
    "zero": 0x30, "one": 0x31, "two": 0x32, "three": 0x33, "four": 0x34,
    "five": 0x35, "six": 0x36, "seven": 0x37, "eight": 0x38, "nine": 0x39,
    "space": 0x20, "exclam": 0x21, "quotedbl": 0x22, "numbersign": 0x23,
    "percent": 0x25, "ampersand": 0x26, "quotesingle": 0x27,
    "parenleft": 0x28, "parenright": 0x29, "asterisk": 0x2A, "plus": 0x2B,
    "comma": 0x2C, "hyphen": 0x2D, "period": 0x2E, "slash": 0x2F,
    "colon": 0x3A, "semicolon": 0x3B, "less": 0x3C, "equal": 0x3D, "greater": 0x3E,
    "question": 0x3F, "at": 0x40, "bracketleft": 0x5B, "bracketright": 0x5D,
    "quoteleft": 0x2018, "quoteright": 0x2019, "quotesinglbase": 0x201A,
    "quotedblleft": 0x201C, "quotedblright": 0x201D, "quotedblbase": 0x201E,
    "endash": 0x2013, "emdash": 0x2014, "periodcentered": 0xB7,
}

# ---------------------------------------------------------------------------
# Kerning (compiled to GPOS via features.fea)
# ---------------------------------------------------------------------------
KERN_PAIRS = [
    # uppercase - uppercase
    ("A", "V", -65), ("A", "W", -55), ("A", "Y", -75), ("A", "T", -65),
    ("A", "O", -35), ("A", "C", -35), ("A", "G", -35), ("A", "Q", -35),
    ("A", "U", -25), ("A", "Odieresis", -35), ("A", "Udieresis", -25),
    ("V", "A", -65), ("V", "Adieresis", -65), ("V", "O", -40), ("V", "C", -40), ("V", "G", -40),
    ("W", "A", -55), ("W", "Adieresis", -55), ("W", "O", -30), ("W", "C", -30),
    ("Y", "A", -75), ("Y", "Adieresis", -75), ("Y", "O", -45), ("Y", "C", -45),
    ("T", "A", -65), ("T", "Adieresis", -65), ("T", "O", -40), ("T", "C", -40), ("T", "G", -40),
    ("L", "V", -65), ("L", "W", -55), ("L", "Y", -70), ("L", "T", -60), ("L", "O", -30),
    ("O", "T", -40), ("O", "V", -40), ("O", "W", -30), ("O", "Y", -50), ("O", "A", -30),
    ("F", "A", -55), ("F", "Adieresis", -55), ("P", "A", -60), ("P", "Adieresis", -60),
    ("R", "A", -20), ("R", "T", -25), ("R", "V", -30), ("R", "Y", -35),
    # uppercase - lowercase
    ("T", "a", -45), ("T", "e", -45), ("T", "o", -45), ("T", "r", -40),
    ("T", "u", -35), ("T", "adieresis", -45), ("T", "odieresis", -45), ("T", "udieresis", -35),
    ("V", "a", -45), ("V", "e", -45), ("V", "o", -45), ("V", "i", -25), ("V", "r", -35),
    ("W", "a", -40), ("W", "e", -40), ("W", "o", -40), ("W", "i", -20), ("W", "r", -30),
    ("Y", "a", -50), ("Y", "e", -50), ("Y", "o", -50), ("Y", "u", -40),
    ("F", "a", -35), ("F", "e", -35), ("F", "o", -35), ("F", "r", -25), ("F", "u", -20),
    ("P", "a", -40), ("P", "e", -35), ("P", "o", -35), ("P", "r", -20),
    ("K", "e", -25), ("K", "o", -25), ("K", "u", -20), ("K", "udieresis", -20),
    ("A", "k", -20), ("A", "t", -25), ("A", "v", -45), ("A", "w", -40), ("A", "y", -45),
    # lowercase - lowercase
    ("r", "a", -25), ("r", "e", -20), ("r", "o", -20), ("r", "c", -20), ("r", "d", -20),
    ("r", "g", -20), ("r", "v", -30), ("r", "w", -30), ("r", "y", -35),
    ("f", "a", -25), ("f", "e", -20), ("f", "o", -20), ("f", "adieresis", -20),
    ("v", "a", -30), ("v", "e", -30), ("v", "o", -30), ("v", "adieresis", -30), ("v", "odieresis", -30),
    ("w", "a", -25), ("w", "e", -25), ("w", "o", -25), ("w", "adieresis", -25), ("w", "odieresis", -25),
    ("y", "a", -30), ("y", "e", -30), ("y", "o", -30),
    ("t", "a", -20), ("t", "e", -15), ("t", "o", -15),
    ("a", "v", -30), ("a", "w", -25), ("a", "y", -30),
    ("o", "v", -30), ("o", "w", -25), ("o", "y", -30),
    ("e", "v", -25), ("e", "w", -20), ("e", "y", -25),
    # punctuation
    ("F", "period", -60), ("P", "period", -65), ("T", "period", -55),
    ("V", "period", -60), ("W", "period", -50), ("Y", "period", -65),
    ("r", "period", -35), ("r", "comma", -35), ("v", "period", -35), ("w", "period", -30),
]


def build_kern_feature():
    lines = ["feature kern {"]
    for left, right, value in KERN_PAIRS:
        lines.append(f"    pos {left} {right} {value};")
    lines.append("} kern;")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Spacing pass — tight, dense display rhythm matching the 1928 specimen
# ---------------------------------------------------------------------------
SPACING_SKIP = {".notdef", "space", "dieresis", "dieresis.cap"}

MARGIN_EXCEPTIONS = {
    # capitals
    "A": (16, 16), "B": (34, 28), "C": (28, 22), "D": (34, 28), "E": (34, 24),
    "F": (34, 18), "G": (28, 26), "H": (34, 34), "I": (34, 34), "J": (20, 34),
    "K": (34, 18), "L": (34, 18), "M": (28, 32), "N": (30, 30), "O": (26, 26),
    "P": (34, 24), "Q": (26, 26), "R": (34, 18), "S": (26, 26), "T": (16, 16),
    "U": (30, 30), "V": (16, 16), "W": (16, 16), "X": (18, 18), "Y": (16, 16),
    "Z": (22, 22),
    # lowercase — tight editorial rhythm like body-detail.png & Stempel
    "a": (26, 26), "b": (30, 26), "c": (26, 20), "d": (26, 28), "e": (24, 22),
    "f": (20, 14), "g": (26, 26), "h": (30, 28), "i": (30, 30), "j": (16, 28),
    "k": (30, 16), "l": (30, 30), "m": (28, 28), "n": (28, 28), "o": (24, 24),
    "p": (30, 26), "q": (26, 28), "r": (28, 16), "s": (24, 24), "t": (18, 16),
    "u": (28, 28), "v": (16, 16), "w": (16, 16), "x": (18, 18), "y": (16, 16),
    "z": (22, 22), "germandbls": (28, 24),
    # punctuation
    "period": (36, 36), "comma": (32, 36), "colon": (36, 36), "semicolon": (32, 36),
    "periodcentered": (55, 55), "hyphen": (34, 34), "endash": (36, 36), "emdash": (36, 36),
}


def margins_for(name):
    if name in ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"):
        return (30, 30)
    return MARGIN_EXCEPTIONS.get(name, (36, 36))


def space_glyph(g):
    lsb_target, rsb_target = margins_for(g.name)
    bp = BoundsPen(None)
    g.draw(bp)
    if bp.bounds is None:
        return
    x0, _, x1, _ = bp.bounds
    dx = lsb_target - x0
    new_width = round(lsb_target + (x1 - x0) + rsb_target)
    if abs(dx) < 0.5 and abs(new_width - g.width) < 0.5:
        return
    rec = RecordingPen()
    g.draw(rec)
    g.clearContours()
    rec.replay(TransformPen(g.getPen(), Transform(1, 0, 0, 1, dx, 0)))
    g.width = new_width


def _center_umlaut(font, name, base_name, dia_name):
    """Align base at (0,0) and center dieresis over the final base ink bounds."""
    base_g = font[base_name]
    bp = BoundsPen(None)
    base_g.draw(bp)
    if bp.bounds is not None:
        cx = (bp.bounds[0] + bp.bounds[2]) / 2.0
    else:
        cx = base_g.width / 2.0
    dia_g = font[dia_name]
    dbp = BoundsPen(None)
    dia_g.draw(dbp)
    dia_cx = (dbp.bounds[0] + dbp.bounds[2]) / 2.0 if dbp.bounds else dia_g.width / 2.0
    comps = font[name].components
    # Lowercase umlaut bases inherit a wider x-scale (for x-height aspect);
    # specimen umlauts are relatively narrower — scale base component back.
    _ux = {"adieresis": 0.88, "udieresis": 0.845}.get(name, 1.0)
    comps[0].transformation = (1, 0, 0, 1, 0, 0) if _ux == 1.0 else (
        _ux, 0, 0, 1, round(cx * (1.0 - _ux)), 0)
    comps[1].transformation = (1, 0, 0, 1, round(cx - dia_cx), 0)
    font[name].width = base_g.width


def main():
    out = os.path.abspath(os.path.join(HERE, "..", "FetteMetropolis.ufo"))
    font = Font()
    info = font.info
    info.unitsPerEm = UPM
    info.ascender = 900
    info.descender = DESC
    info.capHeight = CAP
    info.xHeight = XH
    info.italicAngle = 0.0
    info.familyName = "Fette Metropolis"
    info.styleName = "Regular"
    info.postscriptFontName = "FetteMetropolis-Regular"
    info.postscriptFullName = "Fette Metropolis Regular"
    info.postscriptSlantAngle = 0.0
    info.styleMapFamilyName = "Fette Metropolis"
    info.styleMapStyleName = "regular"
    info.versionMajor = 1
    info.versionMinor = 1
    info.copyright = (
        "Fette Metropolis revival (experiment). "
        "Original typeface: D. Stempel AG, 1928. "
        "Digital interpretation 2026, schriftmuster.projektemacher.org. "
        "Licensed under the SIL Open Font License 1.1."
    )
    info.openTypeOS2WeightClass = 800
    info.openTypeOS2WidthClass = 5
    info.openTypeOS2VendorID = "PRJT"

    font.glyphOrder = GLYPH_ORDER

    for name in GLYPH_ORDER:
        if name == ".notdef":
            g = font.newGlyph(name)
            g.width = 560
            continue
        if name == "space":
            g = font.newGlyph(name)
            g.width = 240
            continue
        width, fn = GLYPHS[name]
        g = font.newGlyph(name)
        g.width = width
        result = fn()
        if result is None:
            continue
        if result and isinstance(result[0], Component):
            g.components.extend(result)
            continue
        if isinstance(result, tuple):
            fills, hls = result
        else:
            fills, hls = result, []
        pen = g.getPen()
        _xf = 1.0 if name in TRACED or name in TRACED_LC else XSCALE.get(name, 1.0)
        if _xf != 1.0:
            pen = TransformPen(pen, Transform(_xf, 0, 0, 1, 0, 0))
        for p in list(fills) + list(hls):
            p.draw(pen)

    for name, cp in CMAP.items():
        font[name].unicode = cp

    for name in GLYPH_ORDER:
        if name in SPACING_SKIP or font[name].components:
            continue
        space_glyph(font[name])

    for base_name, umlaut_name, is_cap in UMLAUTS:
        if umlaut_name in TRACED_LC:
            continue  # traced whole glyph (contours, no components to center)
        dia_name = "dieresis.cap" if is_cap else "dieresis"
        _center_umlaut(font, umlaut_name, base_name, dia_name)

    font.features.text = build_kern_feature()
    font.save(out, overwrite=True)
    print(f"Wrote {out} ({len(font.keys())} glyphs)")


if __name__ == "__main__":
    sys.exit(main())
