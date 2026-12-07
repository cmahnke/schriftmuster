#!/usr/bin/env python3
"""Derive the oblique (sheared italic) UFO from FetteMetropolis.ufo.

A wedge-serif display face has no historical italic; this produces an
experimental oblique by shearing every outline around the baseline
(decomposing components) and re-spacing the advances from the sheared ink.
"""
import math
import os
import sys

from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from ufoLib2 import Font

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from build_ufo import margins_for  # noqa: E402  (single source of spacing)

SRC = os.path.normpath(os.path.join(HERE, "..", "FetteMetropolis.ufo"))
OUT = os.path.normpath(os.path.join(HERE, "..", "FetteMetropolis-Oblique.ufo"))

ANGLE = 8.5  # degrees, right-leaning
TAN = math.tan(math.radians(ANGLE))

INFO_FIELDS = [
    "unitsPerEm", "ascender", "descender", "capHeight", "xHeight",
    "familyName", "copyright",
    "openTypeOS2WeightClass", "openTypeOS2WidthClass", "openTypeOS2VendorID",
    "versionMajor", "versionMinor",
]


def main():
    font = Font.open(SRC)
    oblique = Font()
    glyph_set = {name: font[name] for name in font.keys()}

    for attr in INFO_FIELDS:
        setattr(oblique.info, attr, getattr(font.info, attr))
    oblique.info.italicAngle = -ANGLE
    oblique.info.styleName = "Oblique"
    oblique.info.postscriptFontName = "FetteMetropolis-Oblique"
    oblique.info.postscriptFullName = "Fette Metropolis Oblique"
    oblique.info.styleMapFamilyName = "Fette Metropolis"
    oblique.info.styleMapStyleName = "italic"

    shear = Transform(1, 0, TAN, 1, 0, 0)

    for name in font.glyphOrder:
        src = font[name]
        out = oblique.newGlyph(name)

        dec = DecomposingRecordingPen(glyph_set)
        src.draw(dec)
        sheared_rec = RecordingPen()
        dec.replay(TransformPen(sheared_rec, shear))

        lsb, rsb = margins_for(name)
        bp = BoundsPen(None)
        sheared_rec.replay(bp)
        if bp.bounds is not None:
            x0, _, x1, _ = bp.bounds
            dx = lsb - x0
            out.width = round(lsb + (x1 - x0) + rsb)
            sheared_rec.replay(TransformPen(out.getPen(), Transform(1, 0, 0, 1, dx, 0)))
        else:
            out.width = src.width
        out.unicode = src.unicode

    oblique.glyphOrder = font.glyphOrder
    oblique.features.text = font.features.text
    oblique.save(OUT, overwrite=True)
    print(f"Wrote {OUT} ({len(oblique.keys())} glyphs, italicAngle {-ANGLE})")


if __name__ == "__main__":
    main()
