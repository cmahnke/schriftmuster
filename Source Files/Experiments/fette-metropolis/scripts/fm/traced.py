"""Contour-traced uppercase outlines from cleaned specimen segments.

Each traced glyph is derived from its best cleaned specimen crop:
Otsu binarize -> tight ink bbox -> external/hole contours ->
Douglas-Peucker simplify -> Chaikin smoothing -> font-unit Paths.
Target heights match the parametric design (720 flat caps;
748 for overshoot C/G/S; 734 for U). Width follows the specimen
aspect ratio (uniform scale). Advances/bearings are recomputed by
build_ufo.space_glyph from the traced bounds.
"""
from __future__ import annotations

import os
import sys

import cv2
import numpy as np
from PIL import Image

from .primitives import CAP, OVS, Path, holes, paths

_SEG_UPPER = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "segments", "upper"))

# char -> (segment file, target height units, ymin units, eps frac, chaikin iters)
TRACED = {
    "A": ("headline_L01_C09.png", CAP, 0, 0.001, 2),
    "B": ("cities_L20_C30.png", CAP, 0, 0.001, 2),
    "C": ("headline_L01_C02.png", CAP + 2 * OVS, -OVS, 0.001, 2),
    "D": ("headline_L02_C04.png", CAP, 0, 0.001, 2),
    "E": ("headline_L03_C02.png", CAP, 0, 0.001, 2),
    "F": ("cities_L20_C01.png", CAP, 0, 0.001, 2),
    "G": ("company_L19_C18.png", CAP + 2 * OVS, -OVS, 0.001, 2),
    "H": ("headline_L01_C08.png", CAP, 0, 0.001, 2),
    "I": ("headline_L03_C03.png", CAP, 0, 0.001, 2),
    "K": ("body_L15_C07.png", CAP, 0, 0.001, 2),
    "L": ("headline_L01_C10.png", CAP, 0, 0.001, 2),
    "M": ("headline_L02_C01.png", CAP, 0, 0.001, 2),
    "N": ("headline_L01_C13.png", CAP, 0, 0.001, 2),
    "P": ("cities_L20_C34.png", CAP, 0, 0.001, 2),
    "R": ("headline_L02_C06.png", CAP, 0, 0.001, 2),
    "S": ("headline_L01_C01.png", CAP + 2 * OVS, -OVS, 0.001, 2),
    "T": ("headline_L02_C03.png", CAP, 0, 0.001, 2),
    "U": ("cities_L20_C31.png", CAP + OVS, -OVS, 0.001, 2),
    "V": ("body_L17_C18.png", CAP, 0, 0.001, 2),
    "W": ("body_L13_C06.png", CAP, 0, 0.001, 2),
    "Z": ("headline_L03_C01.png", CAP, 0, 0.001, 2),
}


def _chaikin(pts, iters):
    """Corner-preserving Chaikin smoothing: sharp vertices (>50deg turn)
    are kept exact so serif tips/corners stay crisp; smooth stretches
    and straight runs (collinear points) are unaffected in shape."""
    pts = pts.astype(np.float64)
    for _ in range(iters):
        n = len(pts)
        sharp = np.zeros(n, dtype=bool)
        for j in range(n):
            v1 = pts[j] - pts[j - 1]
            v2 = pts[(j + 1) % n] - pts[j]
            n1 = np.hypot(*v1) or 1.0
            n2 = np.hypot(*v2) or 1.0
            cosang = float(np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0))
            sharp[j] = cosang < 0.643  # turn > ~50 degrees
        out = np.empty((2 * n, 2))
        a = pts
        b = np.roll(pts, -1, axis=0)
        qa = np.where(sharp[:, None], a, 0.75 * a + 0.25 * b)
        sharp_b = np.roll(sharp, -1)
        rb = np.where(sharp_b[:, None], b, 0.25 * a + 0.75 * b)
        out[0::2] = qa
        out[1::2] = rb
        pts = out
    return pts


def _tight_mask(path, dotted=False):
    rgb = np.array(Image.open(path).convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    # Uppercase (and most lowercase) glyphs are single-component in print;
    # dotted glyphs (i, umlauts) keep their dots (>=3% of largest).
    # Mirrors compare.tight_ink_crop fragment rejection.
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n > 2:
        largest = 1 + int(np.argmax([stats[i][cv2.CC_STAT_AREA] for i in range(1, n)]))
        max_area = int(stats[largest][cv2.CC_STAT_AREA])
        keep = [largest]
        if dotted:
            keep += [i for i in range(1, n)
                     if i != largest and stats[i][cv2.CC_STAT_AREA] >= 0.03 * max_area]
        mask = np.where(np.isin(labels, keep), 255, 0).astype(np.uint8)
    ys, xs = np.where(mask > 0)
    return mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _bezier_path(pts, spacing=24.0, tol=1.5, window=0.0, collect=None, min_straight=0.0):
    """Emit a smooth Path through dense font-unit polygon points.

    Sharp corners (turn >45deg over a +-2pt window) become mandatory knots
    and are emitted as exact line joins; straight spans (interior points
    within 1.5u of the chord) become single lineTo segments; curved spans
    become cubic Beziers (Catmull-Rom tangents, clamped at corners so the
    curve never overshoots a serif tip or join).
    """
    import math

    n = len(pts)
    if n < 3:
        p = Path().move(*pts[0])
        for pt in pts[1:]:
            p.line(*pt)
        return p.close()

    def turn(i):
        p0 = pts[i - 2]
        p1 = pts[i]
        p2 = pts[(i + 2) % n]
        v1 = (p1[0] - p0[0], p1[1] - p0[1])
        v2 = (p2[0] - p1[0], p2[1] - p1[1])
        n1 = math.hypot(*v1) or 1.0
        n2 = math.hypot(*v2) or 1.0
        cosang = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
        return math.degrees(math.acos(cosang))

    corner = {i for i in range(n) if turn(i) > 45.0}
    if corner:
        s = min(corner)
        pts = pts[s:] + pts[:s]
        corner = {(i - s) % n for i in corner}
    ext = pts + [pts[0]]
    cum = [0.0]
    for i in range(1, n + 1):
        cum.append(cum[-1] + math.hypot(ext[i][0] - ext[i - 1][0],
                                        ext[i][1] - ext[i - 1][1]))
    corner_arcs = sorted(cum[i] for i in corner) + [cum[n]]

    def smoothed_knot(i):
        lo = max((a for a in corner_arcs if a < cum[i]), default=-1e18)
        hi = min((a for a in corner_arcs if a > cum[i]), default=1e18)
        sel = [ext[j] for j in range(max(0, i - 8), min(n, i + 9))
               if abs(cum[j] - cum[i]) <= window and lo < cum[j] < hi]
        if not sel:
            return ext[i]
        return (sum(p[0] for p in sel) / len(sel),
                sum(p[1] for p in sel) / len(sel))

    # Walk with arc-length knot insertion; corners always become knots.
    # Non-corner knots are window-averaged (smoothing spline effect).
    knot_pts = [pts[0]]
    knot_corner = [0 in corner]
    span_pts = []
    cur_span = []
    dist = 0.0
    for i in range(1, n + 1):
        dist += cum[i] - cum[i - 1]
        is_corner = i in corner or i == n
        if is_corner or dist >= spacing:
            kp = ext[i] if (is_corner or window <= 0) else smoothed_knot(i)
            knot_pts.append(kp)
            knot_corner.append(is_corner)
            span_pts.append(cur_span)
            cur_span = []
            dist = 0.0
        else:
            cur_span.append(ext[i])
    # Last knot duplicates the first (wrap); drop it, keep spans aligned:
    # span_pts[k] holds interior points of segment knot k -> knot k+1.
    knot_pts = knot_pts[:-1]
    knot_corner = knot_corner[:-1]
    m = len(knot_pts)
    segments = []
    p = Path().move(*knot_pts[0])
    for k in range(m):
        a = knot_pts[k]
        b = knot_pts[(k + 1) % m]
        straight = True
        if span_pts[k]:
            cx = b[0] - a[0]
            cy = b[1] - a[1]
            clen = math.hypot(cx, cy) or 1.0
            if clen < min_straight:
                straight = False
            for q in span_pts[k]:
                dev = abs(cx * (q[1] - a[1]) - cy * (q[0] - a[0])) / clen
                if dev > tol:
                    straight = False
                    break
        if straight:
            p.line(*b)
            segments.append((a, b, None, None, True))
        else:
            prev = knot_pts[k - 1]
            nxt = knot_pts[(k + 2) % m]
            if knot_corner[k]:
                c1 = (a[0] + (b[0] - a[0]) / 3.0, a[1] + (b[1] - a[1]) / 3.0)
            else:
                c1 = (a[0] + (b[0] - prev[0]) / 6.0, a[1] + (b[1] - prev[1]) / 6.0)
            if knot_corner[(k + 1) % m]:
                c2 = (b[0] - (b[0] - a[0]) / 3.0, b[1] - (b[1] - a[1]) / 3.0)
            else:
                c2 = (b[0] - (nxt[0] - a[0]) / 6.0, b[1] - (nxt[1] - a[1]) / 6.0)
            p.curve(*c1, *c2, *b)
            segments.append((a, b, c1, c2, False))
    if collect is not None:
        collect.update({"knots": knot_pts, "corner": knot_corner,
                        "segments": segments, "dense": pts})
    return p.close()


# Glyphs whose Bezier refit breached the gate (Chamfer >1.5% or holes) fall
# back to the Chaikin-lines emitter. Populated during validation.
BEZIER_FALLBACK = set()


def _paths_from_mask(mask, target_h, ymin, eps_frac=0.001, iters=2, y_scale=1.0, hole_shrink=1.0, bezier=True, name=None,
                     blur_units=0.0, knot_spacing=24.0, straight_tol=1.5, knot_window=0.0, debug=None,
                     min_straight=0.0, chaikin_iters=2, source_is_coverage=False, cov_iso=0.5):
    """Contour-trace a tight binary mask into font-unit (fills, holes)."""
    h, w = mask.shape
    scale = target_h / float(h)
    ink = int(np.count_nonzero(mask))
    if source_is_coverage:
        # Float ink coverage (0..1): optional blur in font units, then
        # iso-0.5 threshold — subpixel edge positions from the scan survive.
        if blur_units > 0:
            sigma_px = blur_units / scale
            mask = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma_px)
        mask = (mask >= cov_iso).astype(np.uint8) * 255
        ink = int(np.count_nonzero(mask))
    elif blur_units > 0:
        # Subpixel smoothing: blur ink coverage (sigma in font units, so
        # small sources get ~1px native blur, median-480 a wider one)
        # and re-threshold — removes pixel staircase before contouring.
        sigma_px = blur_units / scale
        blurred = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma_px)
        mask = (blurred >= 128).astype(np.uint8) * 255
        ink = int(np.count_nonzero(mask))
    if debug is not None:
        debug["mask"] = mask
        debug["contours"] = []
    contours, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    fills, hole_paths = [], []
    use_bezier = bezier and name not in BEZIER_FALLBACK
    for idx, c in enumerate(contours):
        if len(c) < 4:
            continue
        area = abs(cv2.contourArea(c))
        parent = hier[0][idx][3]
        min_area = max(12.0, 0.004 * ink)
        if area < min_area:
            continue
        eps = eps_frac * cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, eps, True)
        if len(approx) < 4:
            approx = c
        sm = _chaikin(approx.reshape(-1, 2), chaikin_iters if use_bezier else iters)
        # Map to font units.
        pts = [((float(x) + 0.5) * scale, ymin + (h - 0.5 - float(y)) * scale * y_scale)
               for x, y in sm]
        if parent >= 0 and hole_shrink != 1.0:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            pts = [(cx + (x - cx) * hole_shrink, cy + (y - cy) * hole_shrink)
                   for x, y in pts]
        if use_bezier:
            cinfo = {} if debug is not None else None
            p = _bezier_path(pts, knot_spacing, straight_tol, knot_window, collect=cinfo,
                             min_straight=min_straight)
            if debug is not None:
                cinfo["is_hole"] = parent >= 0
                debug["contours"].append(cinfo)
        else:
            dense_pts = pts
            # Chaikin-lines fallback: drop points closer than ~2 units.
            kept = [pts[0]]
            for pt in pts[1:]:
                if (pt[0] - kept[-1][0]) ** 2 + (pt[1] - kept[-1][1]) ** 2 >= 4.0:
                    kept.append(pt)
            pts = kept
            p = Path().move(*pts[0])
            for pt in pts[1:]:
                p.line(*pt)
            p.close()
            if debug is not None:
                debug["contours"].append({
                    "knots": pts, "corner": [False] * len(pts),
                    "segments": [(pts[i], pts[i + 1], None, None, True)
                                 for i in range(len(pts) - 1)],
                    "dense": dense_pts, "is_hole": parent >= 0})
        (hole_paths if parent >= 0 else fills).append(p)
    return paths(fills), holes(hole_paths)


def trace(char, debug=None):
    """Return (fills, holes) Paths for a traced uppercase glyph."""
    fname, target_h, ymin, eps_frac, iters = TRACED[char]
    mask = _tight_mask(os.path.join(_SEG_UPPER, char, fname))
    return _paths_from_mask(mask, target_h, ymin, eps_frac, iters, name=char, debug=debug,
                            knot_spacing=24.0, straight_tol=1.0, knot_window=14.0, min_straight=60.0)


def make_traced_fn(char):
    def fn():
        return trace(char)
    return fn


def register_traced(register):
    for char in TRACED:
        register(char, 600)(make_traced_fn(char))


# ---------------------------------------------------------------------------
# Traced lowercase (median consensus or best crop per Phase-0 ceilings)
# ---------------------------------------------------------------------------
_SEG_LOWER = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "segments", "lower"))
_DOTTED_DIRS = {"i", "j", "adieresis", "odieresis", "udieresis",
                "Adieresis", "Odieresis", "Udieresis"}

# name -> ("median"|"best", segment filename|None, chaikin iters)
# Median where Phase-0 predicted best-ref chamfer < 0.8%; best crop where
# median (body-dominated) mismatches the large company best ref (e,i,n,s,c,r)
# or sample count is tiny. Umlauts traced whole (dots included).
TRACED_LC = {
    "a": ("median", None, 2),
    "adieresis": ("best", "body_L06_C18.png", 1),
    "b": ("best", "body_L09_C03.png", 2),
    "c": ("best", "body_L10_C03.png", 3),
    "d": ("median", None, 2),
    "e": ("best", "company_L19_C19.png", 2),
    "f": ("median", None, 2),
    "g": ("median", None, 2),
    "germandbls": ("best", "body_L06_C20.png", 2),
    "h": ("median", None, 2),
    "i": ("best", "company_L19_C14.png", 2),
    "k": ("best", "company_L19_C12.png", 2),
    "m": ("best", "company_L19_C06.png", 0),
    "n": ("best", "company_L19_C16.png", 2),
    "o": ("median", None, 2),
    "p": ("best", "company_L19_C07.png", 2),
    "r": ("best", "body_L05_C11.png", 2),
    "s": ("best", "company_L19_C20.png", 2),
    "t": ("median", None, 2),
    "u": ("median", None, 2),
    "udieresis": ("best", "body_L04_C05.png", 1),
    "v": ("best", "body_L11_C21.png", 2),
    "w": ("best", "body_L14_C26.png", 2),
    "z": ("median", None, 2),
}

# Lowercase glyphs where extra smoothing breached Chamfer<=1.5% or broke a
# hole during validation: they keep the pre-smoothing params (blur 0,
# 24u knots, tol 1.5, no knot averaging). Populated during validation.
SMOOTH_FALLBACK = {"c"}

_BOUNDS_CACHE = {}


def _parametric_bounds(name):
    """(ymin, ymax) of the parametric glyph outline for target sizing."""
    if name in ("adieresis", "udieresis"):
        # Composed parametric: base bowl bottom -OVS, dots top 642+80=722.
        return (-float(OVS), 722.0)
    if name not in _BOUNDS_CACHE:
        from fontTools.pens.boundsPen import BoundsPen

        from .lowercase import build_lowercase
        glyphs = {}

        def fake_register(n, w):
            def deco(fn):
                glyphs[n] = fn
                return fn
            return deco

        build_lowercase(fake_register)
        result = glyphs[name]()
        fills, hls = result if isinstance(result, tuple) else (result, [])
        bp = BoundsPen(None)
        for p in list(fills) + list(hls):
            p.draw(bp)
        _, ymin, _, ymax = bp.bounds
        _BOUNDS_CACHE[name] = (float(ymin), float(ymax))
    return _BOUNDS_CACHE[name]


def _scale_to_height(mask, target_h):
    h, w = mask.shape
    new_w = max(1, int(round(w * target_h / float(h))))
    resized = cv2.resize(mask, (new_w, target_h), interpolation=cv2.INTER_AREA)
    return (resized >= 128).astype(np.uint8) * 255


def _is_clean_occurrence(tight_mask):
    """True unless neighbor ink bleeds into the glyph via a thin bridge.

    Opening (5x5) severs thin bridges: ink pixels of the original mask
    lying >~4px from the opened main component are bridge/spur pixels.
    More than 2.5% such pixels (or a separate opened spur component)
    marks the occurrence contaminated and it is excluded from medians.
    """
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    opened = cv2.morphologyEx(tight_mask, cv2.MORPH_OPEN, kernel)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(opened)
    if n <= 2:
        return True
    areas = [(int(stats[i][cv2.CC_STAT_AREA]), i) for i in range(1, n)]
    areas.sort(reverse=True)
    main_area, main_lbl = areas[0]
    if any(a > 0.01 * main_area for a, _ in areas[1:]):
        return False
    main_opened = (labels == main_lbl).astype(np.uint8) * 255
    dil = cv2.dilate(main_opened, kernel, iterations=2)
    bridge_px = int(np.count_nonzero((tight_mask > 0) & (dil == 0)))
    total = int(np.count_nonzero(tight_mask))
    return bridge_px <= 0.025 * max(total, 1)


def _median_mask(dir_path, dotted, canvas=480):
    files = sorted(f for f in os.listdir(dir_path) if f.endswith(".png"))
    tight_masks = [_tight_mask(os.path.join(dir_path, f), dotted) for f in files]
    clean = [m for m in tight_masks if _is_clean_occurrence(m)]
    if len(clean) >= 3:
        tight_masks = clean
    masks = [_scale_to_height(m, canvas) for m in tight_masks]
    max_w = max(m.shape[1] for m in masks)
    placed = []
    for mm in masks:
        arr = np.zeros((canvas, max_w), dtype=bool)
        ox = (max_w - mm.shape[1]) // 2
        arr[:, ox:ox + mm.shape[1]] = mm > 0
        placed.append(arr)
    # Profile-excursion filter: neighbor ink bleeding in from the side
    # (thick contact, not severable by opening) shows up as left/right
    # edge excursions vs the cross-occurrence median edge in mid bands.
    bands = 10
    bh = canvas // bands

    def edges(arr):
        lefts, rights = [], []
        for b in range(bands):
            cols = np.where(arr[b * bh:(b + 1) * bh].any(axis=0))[0]
            lefts.append(int(cols.min()) if len(cols) else max_w)
            rights.append(int(cols.max()) if len(cols) else -1)
        return lefts, rights

    all_edges = [edges(p) for p in placed]
    # Percentile references: bleed protrudes outward, so the inner
    # (75th-pct left / 25th-pct right) edge estimates the clean stem
    # position even when bleed is the majority (e.g. lower/h spur).
    ref_left = np.percentile([e[0] for e in all_edges], 75, axis=0)
    ref_right = np.percentile([e[1] for e in all_edges], 25, axis=0)

    def max_excursion(e):
        return max(max(ref_left[b] - e[0][b], e[1][b] - ref_right[b])
                   for b in range(1, bands - 1))

    clean_idx = [i for i in range(len(placed)) if max_excursion(all_edges[i]) <= 22]
    if len(clean_idx) >= 3:
        chosen = clean_idx
    else:
        chosen = sorted(range(len(placed)), key=lambda i: max_excursion(all_edges[i]))
        chosen = chosen[:max(3, len(placed) // 2)]
    if os.environ.get("FM_TRACE_DEBUG"):
        print(f"median {os.path.basename(dir_path)}: "
              f"{len(chosen)}/{len(placed)} clean occurrences used", file=sys.stderr)
    stack = np.stack([placed[i] for i in chosen]).astype(np.uint8)
    med = (np.median(stack, axis=0) >= 0.5).astype(np.uint8) * 255
    ys, xs = np.where(med > 0)
    return med[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _tight_coverage(path, dotted=False):
    """Tight ink-coverage crop (uint8 0-255) from a specimen RGB crop.

    Coverage is derived from grayscale (per-crop percentile normalization),
    preserving the scan's anti-aliased subpixel edge positions that Otsu
    binarization discards. Component selection (largest, dots >=3% when
    dotted) mirrors _tight_mask, applied to the >=50% coverage binary.
    """
    rgb = np.array(Image.open(path).convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    lo, hi = np.percentile(gray, 2), np.percentile(gray, 98)
    if hi - lo < 1:
        hi = lo + 1
    cov = np.clip((hi - gray) / (hi - lo), 0.0, 1.0)
    binary = (cov >= 0.5).astype(np.uint8) * 255
    n, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
    if n > 2:
        largest = 1 + int(np.argmax([stats[i][cv2.CC_STAT_AREA] for i in range(1, n)]))
        max_area = int(stats[largest][cv2.CC_STAT_AREA])
        keep = [largest]
        if dotted:
            keep += [i for i in range(1, n)
                     if i != largest and stats[i][cv2.CC_STAT_AREA] >= 0.03 * max_area]
        binary = np.where(np.isin(labels, keep), 255, 0).astype(np.uint8)
    cov_u8 = (cov * 255).astype(np.uint8)
    cov_u8 = np.where(binary > 0, cov_u8, 0).astype(np.uint8)
    ys, xs = np.where(binary > 0)
    return cov_u8[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _scale_coverage(cov_u8, target_h):
    """Scale uint8 coverage to target height as float32 0..1 (cubic)."""
    h, w = cov_u8.shape
    new_w = max(1, int(round(w * target_h / float(h))))
    resized = cv2.resize(cov_u8.astype(np.float32) / 255.0, (new_w, target_h),
                         interpolation=cv2.INTER_CUBIC)
    return np.clip(resized, 0.0, 1.0)


def _tight_crop_float(cov_f):
    ys, xs = np.where(cov_f >= 0.5)
    return cov_f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _median_coverage(dir_path, dotted, canvas=640):
    """Pixelwise median of coverage across clean occurrences at `canvas`px.

    Clean selection mirrors _median_mask: bridge-sever filter at native
    resolution, then profile-excursion filter (percentile references,
    threshold scaled to canvas) at canvas resolution.
    """
    files = sorted(f for f in os.listdir(dir_path) if f.endswith(".png"))
    covs = [_tight_coverage(os.path.join(dir_path, f), dotted) for f in files]
    clean = [c for c in covs
             if _is_clean_occurrence(((c >= 128).astype(np.uint8) * 255))]
    if len(clean) >= 3:
        covs = clean
    scaled = [_scale_coverage(c, canvas) for c in covs]
    max_w = max(m.shape[1] for m in scaled)
    offsets = [(max_w - m.shape[1]) // 2 for m in scaled]
    bands = 10
    bh = canvas // bands

    def edges(mm, ox):
        lefts, rights = [], []
        for b in range(bands):
            cols = np.where((mm[b * bh:(b + 1) * bh] >= 0.5).any(axis=0))[0]
            lefts.append(int(ox + cols.min()) if len(cols) else max_w)
            rights.append(int(ox + cols.max()) if len(cols) else -1)
        return lefts, rights

    all_edges = [edges(m, ox) for m, ox in zip(scaled, offsets)]
    ref_left = np.percentile([e[0] for e in all_edges], 75, axis=0)
    ref_right = np.percentile([e[1] for e in all_edges], 25, axis=0)
    thresh = 22.0 * canvas / 480.0

    def max_excursion(e):
        return max(max(ref_left[b] - e[0][b], e[1][b] - ref_right[b])
                   for b in range(1, bands - 1))

    clean_idx = [i for i in range(len(scaled)) if max_excursion(all_edges[i]) <= thresh]
    if len(clean_idx) >= 3:
        chosen = clean_idx
    else:
        order = sorted(range(len(scaled)), key=lambda i: max_excursion(all_edges[i]))
        chosen = order[:max(3, len(scaled) // 2)]
    if os.environ.get("FM_TRACE_DEBUG"):
        print(f"median-cov {os.path.basename(dir_path)}: "
              f"{len(chosen)}/{len(scaled)} clean occurrences used", file=sys.stderr)
    med = np.zeros((canvas, max_w), dtype=np.float32)
    for y0 in range(0, canvas, 128):
        y1 = min(canvas, y0 + 128)
        stack = np.zeros((len(chosen), y1 - y0, max_w), dtype=np.float32)
        for k, i in enumerate(chosen):
            ox = offsets[i]
            stack[k, :, ox:ox + scaled[i].shape[1]] = scaled[i][y0:y1]
        med[y0:y1] = np.median(stack, axis=0)
    return _tight_crop_float(med)


def _best_coverage(path, dotted, canvas=640):
    cov = _tight_coverage(path, dotted)
    return _tight_crop_float(_scale_coverage(cov, canvas))


def trace_lower(name, debug=None):
    """Return (fills, holes) Paths for a traced lowercase glyph."""
    kind, fname, iters = TRACED_LC[name]
    dotted = name in _DOTTED_DIRS
    dir_path = os.path.join(_SEG_LOWER, name)
    if kind == "median":
        mask = _median_coverage(dir_path, dotted)
    else:
        mask = _best_coverage(os.path.join(dir_path, fname), dotted)
    ymin, ymax = _parametric_bounds(name)
    # c: narrow apex rows clip below 50% coverage at compare render size
    # (~6% height loss measured); compensate with anisotropic Y stretch.
    # m: fine epsilon preserves arch apex heights at large native scale.
    eps = 0.0005 if name in ("c", "m") else 0.001
    y_scale = 1.056 if name == "c" else 1.0
    # ß: shrink counters slightly so the waist stroke survives hinting
    # (counters merged/opened under ttfautohint at compare render size).
    hole_shrink = 0.82 if name == "germandbls" else 1.0
    if name in SMOOTH_FALLBACK:
        blur_u, spacing, tol, win, min_s, ch_it = 0.0, 24.0, 1.5, 0.0, 0.0, 1
    else:
        blur_u, spacing, tol, win, min_s, ch_it = 8.0, 28.0, 1.2, 14.0, 60.0, 2
    return _paths_from_mask(mask, ymax - ymin, ymin, eps, iters, y_scale, hole_shrink, name=name,
                            blur_units=blur_u, knot_spacing=spacing, straight_tol=tol, knot_window=win,
                            min_straight=min_s, chaikin_iters=ch_it, source_is_coverage=True,
                            cov_iso=0.5 if name == "c" else 0.42,
                            debug=debug)


def make_traced_lower_fn(name):
    def fn():
        return trace_lower(name)
    return fn


def register_traced_lower(register):
    for name in TRACED_LC:
        register(name, 600)(make_traced_lower_fn(name))
