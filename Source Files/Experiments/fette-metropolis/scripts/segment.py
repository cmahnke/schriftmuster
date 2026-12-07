#!/usr/bin/env python3
"""Segment every Fette Metropolis letter from the 1928 specimen scan.

Source: back.jxl (5652x7485 sRGB, local copy of content/post/fette-metropolis/back.jxl).
Output: segments/{upper,lower}/<glyph>/{section}_L{line:02d}_C{col:02d}.png

By default, exported crops are untouched full-resolution RGB slices taken
directly from the original scan. Every image-processing transform (--deskew,
--grayscale, --binarize, --denoise, --transparent, --detect-denoise) is
optional and controlled via CLI arguments.
"""
import argparse
import math
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_DIR = os.path.normpath(os.path.join(HERE, ".."))
DEFAULT_SCAN = os.path.join(EXP_DIR, "back.jxl")
DEFAULT_OUT = os.path.join(EXP_DIR, "segments")
BUILD_DIR = os.path.join(EXP_DIR, "build")

# Reference scan dimensions (used to express line ROIs proportionally)
REF_W, REF_H = 5652.0, 7485.0

# All 20 Fette Metropolis lines on the specimen, excluding the top/bottom
# decorative borders and the tiny printer imprint at the foot of the page.
# ROI tuples are (left, top, right, bottom) in reference pixel coordinates.
LINES = [
    ("headline", 1,  "SCHRITT HALTEN",                                        (780,  870, 5080, 1280)),
    ("headline", 2,  "MIT DER",                                               (780, 1370, 3200, 1750)),
    ("headline", 3,  "ZEIT",                                                  (780, 1840, 2040, 2240)),
    ("body",     4,  "ist für die Zeitung notwendigerweise",                  (2040, 2045, 5120, 2235)),
    ("body",     5,  "erstes Erfordernis, nicht zuletzt auch",                (2040, 2310, 5120, 2495)),
    ("body",     6,  "hinsichtlich ihrer äußeren Erscheinung.",               (2040, 2575, 5120, 2760)),
    ("body",     7,  "Die modern eingestellte Zeitung, die",                  (2040, 2840, 5120, 3025)),
    ("body",     8,  "ihre Anzeigen=Seiten für die Auftrag=",                 (2040, 3110, 5120, 3295)),
    ("body",     9,  "geber erfolgreich, für die Leser erfreu=",              (2040, 3375, 5120, 3565)),
    ("body",     10, "lich und anziehend und ihrer selbst",                   (2040, 3640, 5120, 3820)),
    ("body",     11, "würdig gestalten will, verwendet nur",                  (2040, 3905, 5120, 4095)),
    ("body",     12, "hochwertige Schriften, wie sie vom heu=",               (2040, 4175, 5120, 4360)),
    ("body",     13, "tigen Werbewesen erwartet werden",                      (2040, 4440, 5120, 4630)),
    ("body",     14, "und wie sie in unseren nach Entwürfen",                 (2040, 4705, 5120, 4895)),
    ("body",     15, "erster Künstler geschaffenen Anzeigen=",                (2040, 4975, 5120, 5165)),
    ("body",     16, "Schriften in reichster Auswahl für den",                (2040, 5240, 5120, 5430)),
    ("body",     17, "Zeitungs=Druck zur Verfügung stehen.",                  (2040, 5505, 5120, 5700)),
    ("company",  18, "SCHRIFTGIESSEREI",                                      (820, 5760, 2200, 5900)),
    ("company",  19, "D · Stempel · Aktien-Ges.",                             (800, 5905, 5150, 6270)),
    ("cities",   20, "FRANKFURT AM MAIN · LEIPZIG · WIEN · BUDAPEST UND BASEL", (800, 6305, 5150, 6460)),
]

# Relative glyph width priors for Fette Metropolis (used only to guide DP
# alignment and touching-pair valley splitting).
WIDTH_PRIORS = {
    # Capitals
    "A": 1.15, "B": 1.05, "C": 1.05, "D": 1.12, "E": 0.98, "F": 0.92,
    "G": 1.12, "H": 1.18, "I": 0.58, "J": 0.78, "K": 1.12, "L": 0.96,
    "M": 1.45, "N": 1.18, "O": 1.18, "P": 1.00, "Q": 1.18, "R": 1.10,
    "S": 0.98, "T": 1.06, "U": 1.12, "V": 1.10, "W": 1.50, "X": 1.10,
    "Y": 1.08, "Z": 1.02, "Ä": 1.15, "Ö": 1.18, "Ü": 1.12,
    # Lowercase
    "a": 0.92, "b": 0.94, "c": 0.80, "d": 0.94, "e": 0.88, "f": 0.65,
    "g": 0.92, "h": 0.98, "i": 0.48, "j": 0.50, "k": 0.92, "l": 0.48,
    "m": 1.48, "n": 0.98, "o": 0.92, "p": 0.94, "q": 0.94, "r": 0.68,
    "s": 0.78, "t": 0.62, "u": 0.96, "v": 0.92, "w": 1.38, "x": 0.90,
    "y": 0.92, "z": 0.82, "ä": 0.92, "ö": 0.92, "ü": 0.96, "ß": 0.96,
    # Punctuation (aligned so ink stays accounted for, excluded from export)
    ".": 0.36, ",": 0.36, "-": 0.55, "=": 0.50, "·": 0.52,
}

# Case-safe directory mapping (macOS APFS is case-insensitive by default)
SPECIAL_GLYPH_NAMES = {
    "Ä": ("upper", "Adieresis"),
    "Ö": ("upper", "Odieresis"),
    "Ü": ("upper", "Udieresis"),
    "ä": ("lower", "adieresis"),
    "ö": ("lower", "odieresis"),
    "ü": ("lower", "udieresis"),
    "ß": ("lower", "germandbls"),
}


def glyph_subdir(ch):
    """Return case-safe relative subdir (e.g. 'upper/A' or 'lower/udieresis')."""
    if ch in SPECIAL_GLYPH_NAMES:
        case_dir, name = SPECIAL_GLYPH_NAMES[ch]
        return os.path.join(case_dir, name)
    if ch.isupper():
        return os.path.join("upper", ch)
    return os.path.join("lower", ch)


def load_image_rgb(path):
    """Load scan image (including .jxl via vips) as an RGB uint8 numpy array."""
    if not os.path.exists(path):
        sys.exit(f"scan not found: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext == ".jxl":
        proc = subprocess.run(
            ["vips", "copy", path, ".png"],
            capture_output=True,
            check=True,
        )
        buf = np.frombuffer(proc.stdout, dtype=np.uint8)
        bgr = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if bgr is None:
            sys.exit(f"failed to decode JXL via vips: {path}")
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    if bgr is None:
        sys.exit(f"failed to read image: {path}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def make_ink_mask(gray, threshold_arg, denoise=False):
    """Create binary ink mask (255=ink, 0=paper) from a grayscale array."""
    if threshold_arg == "otsu":
        _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    else:
        t = int(threshold_arg)
        _, mask = cv2.threshold(gray, t, 255, cv2.THRESH_BINARY_INV)
    if denoise:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask


def estimate_skew_deg(mask):
    """Estimate page skew in degrees from body-text baseline slopes."""
    h, w = mask.shape
    sx, sy = w / REF_W, h / REF_H
    slopes = []
    for section, _, _, (rx0, ry0, rx1, ry1) in LINES:
        if section != "body":
            continue
        x0, y0, x1, y1 = int(rx0 * sx), int(ry0 * sy), int(rx1 * sx), int(ry1 * sy)
        band = mask[y0:y1, x0:x1]
        _, _, stats, _ = cv2.connectedComponentsWithStats(band)
        pts_x, pts_y = [], []
        for s in stats[1:]:
            cx, cy, cw, ch, area = s
            # Select typical x-height body glyphs (no tall ascenders/descenders/dots)
            if 40 * sy <= ch <= 80 * sy and area > 400 * sx * sy:
                pts_x.append(cx + cw * 0.5)
                pts_y.append(cy + ch)
        if len(pts_x) >= 10:
            slope, _ = np.polyfit(pts_x, pts_y, 1)
            slopes.append(slope)
    if not slopes:
        return 0.0
    med_slope = float(np.median(slopes))
    return math.degrees(math.atan(med_slope))


def deskew_rgb(rgb, angle_deg):
    """Rotate RGB image by angle_deg around its center (positive = CCW)."""
    if abs(angle_deg) < 1e-3:
        return rgb
    h, w = rgb.shape[:2]
    mat = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), angle_deg, 1.0)
    return cv2.warpAffine(
        rgb,
        mat,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def extract_clusters(line_mask, line_h):
    """Find horizontal ink clusters in a line mask, merging only vertically
    stacked parts (diacritics above bases, '=' double-hyphen bars) without
    merging side-by-side kerned/overhanging letters (e.g. We, Ve, fo, ft, LT).

    Returns (labels, clusters) where each cluster is a dict with keys:
    'box': (x0, y0, x1, y1), 'area': int, 'label_ids': list[int].
    """
    n, labels, stats, _ = cv2.connectedComponentsWithStats(line_mask)
    min_area = max(35, int(0.0018 * line_h * line_h))
    comps = []
    for lbl in range(1, n):
        x, y, cw, ch, area = [int(v) for v in stats[lbl]]
        if area < min_area or cw == 0 or ch == 0:
            continue
        comps.append((x, y, x + cw, y + ch, area, lbl))

    if not comps:
        return labels, []

    # Use actual max glyph height in the line (not the padded ROI height) to
    # separate full letter bodies (x-height & taller) from diacritic dots/punctuation.
    max_comp_h = max(c[3] - c[1] for c in comps)
    small_h_thresh = 0.32 * max_comp_h

    # Drop isolated vertical outliers (stray specks far above/below the main ink band)
    big = [c for c in comps if (c[3] - c[1]) >= small_h_thresh]
    if big:
        band_top = min(c[1] for c in big)
        band_bot = max(c[3] for c in big)
        margin_y = max(12, int(0.45 * max_comp_h))
        comps = [
            c for c in comps
            if c[3] >= band_top - margin_y and c[1] <= band_bot + margin_y
        ]

    # Two-pass clustering:
    # Pass 1: all full-sized glyph bodies (ch >= small_h_thresh) become clusters.
    #         Side-by-side kerned letters (We, Ve, fo, ft, LT) stay separate!
    # Pass 2: small components (diacritic dots, periods, commas, '=' bars):
    #         - attach to a base cluster directly BELOW them (vertically non-overlapping
    #           and horizontally inside the base, e.g. i/ä/ü dots above stems, never to
    #           an overhanging f whose top shares Y with the dot);
    #         - otherwise merge vertically stacked small components (e.g. '=' double hyphen);
    #         - otherwise keep as standalone punctuation cluster (., , · -).
    base_comps = [c for c in comps if (c[3] - c[1]) >= small_h_thresh]
    small_comps = [c for c in comps if (c[3] - c[1]) < small_h_thresh]

    base_comps.sort(key=lambda c: (c[0], c[1]))
    clusters = [
        {"box": (x0, y0, x1, y1), "base_box": (x0, y0, x1, y1), "area": area, "label_ids": [lbl], "is_base": True}
        for (x0, y0, x1, y1, area, lbl) in base_comps
    ]

    # Attach diacritic dots above their base cluster.
    # Instead of comparing against the whole cluster's top Y (which can be
    # raised by a touching tall neighbor like 'f' in 'für' or 't' in 'ti'),
    # check that the base cluster has ink directly UNDERNEATH the dot's X-span.
    remaining_small = []
    for x0, y0, x1, y1, area, lbl in small_comps:
        dot_cx = 0.5 * (x0 + x1)
        dot_w = x1 - x0
        # Inspect labels strictly below this small component in its X columns
        pad_x = max(2, int(0.15 * dot_w))
        cx_lo = max(0, x0 - pad_x)
        cx_hi = min(labels.shape[1], x1 + pad_x)
        below_region = labels[y1:, cx_lo:cx_hi]
        # Also verify there isn't tall base ink ABOVE the dot in the exact same columns
        # (prevents attaching punctuation inside a descender/overhang)
        above_region = labels[:y0, x0:x1]

        best_idx = -1
        best_score = -1.0
        for idx, cl in enumerate(clusters):
            bx0, by0, bx1, by1 = cl["base_box"]
            tol = max(4, int(0.20 * dot_w))
            if not (bx0 - tol <= dot_cx <= bx1 + tol):
                continue
            base_lbl = cl["label_ids"][0]
            # Must have ink of this base cluster directly below the dot
            below_hits = int(np.count_nonzero(below_region == base_lbl))
            if below_hits < max(8, int(0.15 * dot_w)):
                continue
            # Reject if the same base cluster also has heavy ink directly ABOVE the dot
            above_hits = int(np.count_nonzero(above_region == base_lbl))
            if above_hits > max(10, int(0.25 * area)):
                continue
            # Compute local top Y of the base cluster right underneath the dot
            ys_below = np.where(below_region == base_lbl)[0]
            local_gap = int(ys_below.min())  # vertical gap between dot bottom and stem top
            if local_gap > max(20, int(0.55 * max_comp_h)):
                continue
            # Prefer closest vertical gap & highest column coverage below dot
            score = below_hits - local_gap * 2.0
            if score > best_score:
                best_score = score
                best_idx = idx

        if best_idx >= 0:
            cl = clusters[best_idx]
            cx0, cy0, cx1, cy1 = cl["box"]
            cl["box"] = (min(cx0, x0), min(cy0, y0), max(cx1, x1), max(cy1, y1))
            cl["area"] += area
            cl["label_ids"].append(lbl)
        else:
            remaining_small.append((x0, y0, x1, y1, area, lbl))

    # Merge vertically stacked remaining small components (e.g. '=' double hyphen bars)
    remaining_small.sort(key=lambda c: (c[0], c[1]))
    small_clusters = []
    for x0, y0, x1, y1, area, lbl in remaining_small:
        merged = False
        cw = x1 - x0
        for cl in small_clusters:
            cx0, cy0, cx1, cy1 = cl["box"]
            overlap_x = min(cx1, x1) - max(cx0, x0)
            overlap_y = min(cy1, y1) - max(cy0, y0)
            min_w = min(cx1 - cx0, cw)
            if overlap_y <= max(4, int(0.06 * line_h)) and overlap_x >= 0.20 * min_w:
                cl["box"] = (min(cx0, x0), min(cy0, y0), max(cx1, x1), max(cy1, y1))
                cl["area"] += area
                cl["label_ids"].append(lbl)
                merged = True
                break
        if not merged:
            small_clusters.append({
                "box": (x0, y0, x1, y1),
                "area": area,
                "label_ids": [lbl],
                "is_base": False,
            })

    clusters.extend(small_clusters)
    # Order clusters left-to-right by box center (handles negative kerning like We/LT cleanly)
    clusters.sort(key=lambda cl: (0.5 * (cl["box"][0] + cl["box"][2]), cl["box"][0]))
    return labels, clusters


def align_chars_to_clusters(text, clusters):
    """Align non-space characters of `text` to horizontal ink `clusters` via DP.

    Returns a list of (cluster_indices, char_indices) mappings covering all
    characters in order. Handles both touching glyphs (1 cluster -> k chars)
    and broken glyphs (2 clusters -> 1 char).
    """
    chars = []
    space_after = []
    tokens = text.split()
    for t_idx, tok in enumerate(tokens):
        for c_idx, ch in enumerate(tok):
            chars.append(ch)
            is_word_end = (c_idx == len(tok) - 1) and (t_idx < len(tokens) - 1)
            space_after.append(is_word_end)

    boxes = [cl["box"] for cl in clusters]
    n = len(chars)
    m = len(boxes)
    priors = [WIDTH_PRIORS.get(ch, 0.90) for ch in chars]
    total_prior = sum(priors)
    total_ink_w = sum(b[2] - b[0] for b in boxes)
    # Pixels per unit prior width
    scale = total_ink_w / total_prior if total_prior > 0 else 1.0

    # Gaps between consecutive clusters (can be slightly negative for kerned pairs like We/LT)
    gaps = [boxes[j + 1][0] - boxes[j][2] for j in range(m - 1)]
    med_char_w = scale * 0.90
    # Typical inter-letter gap vs word gap
    pos_gaps = sorted(g for g in gaps if g > 0)
    small_gap = pos_gaps[len(pos_gaps) // 4] if pos_gaps else 0.0

    # DP table: dp[j][i] = min cost to align clusters[:j] to chars[:i]
    INF = 1e18
    dp = [[INF] * (n + 1) for _ in range(m + 1)]
    parent = [[None] * (n + 1) for _ in range(m + 1)]
    dp[0][0] = 0.0

    max_group = 6  # max touching characters in a single connected cluster

    for j in range(m):
        for i in range(n):
            base_cost = dp[j][i]
            if base_cost >= INF * 0.5:
                continue

            # Case 1: 1 cluster (j) -> k chars (i .. i+k-1)
            c_w = boxes[j][2] - boxes[j][0]
            prior_sum = 0.0
            internal_spaces = 0
            for k in range(1, min(max_group, n - i) + 1):
                prior_sum += priors[i + k - 1]
                if k > 1 and space_after[i + k - 2]:
                    internal_spaces += 1

                # Expected width: touching characters lose a tiny bit of sidebearing
                exp_w = scale * prior_sum
                rel_err = (c_w - exp_w) / max(exp_w, 0.35 * scale)
                cost = (rel_err ** 2) * (1.2 + 0.3 * k)

                # Slight preference for 1-to-1 when widths are comparable
                if k > 1:
                    cost += 0.04 * (k - 1)
                # Strong penalty for merging across a word space
                if internal_spaces > 0:
                    cost += 4.0 * internal_spaces

                # Reward aligning a word space with a wide inter-cluster gap
                if j < m - 1:
                    g = gaps[j]
                    if space_after[i + k - 1]:
                        # Word boundary: expect a noticeable gap (smaller in tight lines)
                        if g <= max(2.0, small_gap * 1.1):
                            cost += 0.35
                        else:
                            # Bonus proportional to gap size
                            cost -= min(0.8, 0.6 * (g / max(med_char_w, 1.0)))
                    else:
                        # Intra-word gap: penalize if gap looks like a big word space
                        if g > 0.35 * med_char_w:
                            cost += min(2.5, 2.0 * (g / max(med_char_w, 1.0)))

                nc = base_cost + cost
                if nc < dp[j + 1][i + k]:
                    dp[j + 1][i + k] = nc
                    parent[j + 1][i + k] = (j, i)

            # Case 2: 2 adjacent clusters (j, j+1) -> 1 char (i) (e.g. broken glyph)
            if j + 1 < m:
                span_w = max(boxes[j][2], boxes[j + 1][2]) - min(boxes[j][0], boxes[j + 1][0])
                exp_w = scale * priors[i]
                rel_err = (span_w - exp_w) / max(exp_w, 0.35 * scale)
                g_in = gaps[j]
                if g_in < 0.35 * med_char_w:
                    cost = (rel_err ** 2) * 1.5 + 1.2 + max(0.0, g_in / max(med_char_w, 1.0)) * 2.0
                    if j + 1 < m - 1:
                        g = gaps[j + 1]
                        if space_after[i]:
                            if g > max(2.0, small_gap * 1.1):
                                cost -= min(0.8, 0.6 * (g / max(med_char_w, 1.0)))
                        elif g > 0.35 * med_char_w:
                            cost += min(2.5, 2.0 * (g / max(med_char_w, 1.0)))
                    nc = base_cost + cost
                    if nc < dp[j + 2][i + 1]:
                        dp[j + 2][i + 1] = nc
                        parent[j + 2][i + 1] = (j, i)

    if dp[m][n] >= INF * 0.5:
        raise RuntimeError(f"DP alignment failed for line {text!r} (m={m}, n={n})")

    # Backtrack
    mapping = []
    cj, ci = m, n
    while cj > 0 or ci > 0:
        pj, pi = parent[cj][ci]
        mapping.append((list(range(pj, cj)), list(range(pi, ci))))
        cj, ci = pj, pi
    mapping.reverse()
    return chars, mapping


def split_cluster_columns(line_mask, x0, x1, chars_slice):
    """Split horizontal span [x0, x1] into len(chars_slice) sub-spans via 1D DP.

    Minimizes vertical-projection ink density at cut positions while matching
    expected character-width proportions.
    """
    k = len(chars_slice)
    if k == 1:
        return [(x0, x1)]

    w = x1 - x0
    priors = [WIDTH_PRIORS.get(ch, 0.90) for ch in chars_slice]
    total_p = sum(priors)
    exp_widths = [w * p / total_p for p in priors]

    # Column-wise ink count inside [x0, x1]
    sub = (line_mask[:, x0:x1] > 0).astype(np.float32)
    proj = sub.sum(axis=0)
    # Also slightly penalize cutting through the vertical middle (body) vs top/bottom serif tips
    h = sub.shape[0]
    row_weights = np.ones(h, dtype=np.float32)
    mid_lo, mid_hi = int(h * 0.25), int(h * 0.75)
    row_weights[mid_lo:mid_hi] = 1.6
    weighted_proj = (sub * row_weights[:, None]).sum(axis=0)
    norm_proj = weighted_proj / max(float(weighted_proj.max()), 1.0)

    # DP over cut positions: dp[c_idx][pos] = min cost to place c_idx cuts ending at offset `pos`
    INF = 1e18
    dp = np.full((k, w + 1), INF, dtype=np.float64)
    prev = np.full((k, w + 1), -1, dtype=np.int32)
    dp[0, 0] = 0.0

    min_slice = max(4, int(0.25 * min(exp_widths)))

    for idx in range(1, k):
        exp_w = exp_widths[idx - 1]
        # Cumulative expected position for cut `idx`
        cum_exp = sum(exp_widths[:idx])
        lo = max(min_slice * idx, int(cum_exp - 0.55 * exp_w))
        hi = min(w - min_slice * (k - idx), int(cum_exp + 0.55 * exp_w))
        if hi < lo:
            lo = max(1, int(cum_exp))
            hi = min(w - 1, lo)

        for pos in range(lo, hi + 1):
            cut_ink = float(norm_proj[min(pos, w - 1)])
            # Search previous cut position
            p_lo = 0 if idx == 1 else max(0, pos - int(exp_w * 1.85))
            p_hi = 0 if idx == 1 else min(pos - min_slice, pos - int(exp_w * 0.35))
            if idx > 1 and p_hi < p_lo:
                p_lo = max(0, pos - max(min_slice, int(exp_w * 1.5)))
                p_hi = max(p_lo, pos - min_slice)
            for p_pos in range(p_lo, p_hi + 1):
                base = dp[idx - 1, p_pos]
                if base >= INF * 0.5:
                    continue
                sw = pos - p_pos
                w_err = ((sw - exp_w) / max(exp_w, 1.0)) ** 2
                cost = base + 1.4 * cut_ink + 2.2 * w_err
                if cost < dp[idx, pos]:
                    dp[idx, pos] = cost
                    prev[idx, pos] = p_pos

    # Choose best final cut `k-1` factoring in the last slice's width
    last_exp = exp_widths[-1]
    best_cost = INF
    best_pos = -1
    for pos in range(1, w):
        if dp[k - 1, pos] >= INF * 0.5:
            continue
        last_w = w - pos
        w_err = ((last_w - last_exp) / max(last_exp, 1.0)) ** 2
        total = dp[k - 1, pos] + 2.2 * w_err
        if total < best_cost:
            best_cost = total
            best_pos = pos

    if best_pos < 0:
        # Fallback to pure proportional split
        cuts = [0]
        acc = 0.0
        for ew in exp_widths[:-1]:
            acc += ew
            cuts.append(int(round(acc)))
        cuts.append(w)
    else:
        cuts = [w, best_pos]
        cur = best_pos
        for idx in range(k - 1, 1, -1):
            cur = int(prev[idx, cur])
            cuts.append(cur)
        cuts.append(0)
        cuts.reverse()

    return [(x0 + cuts[i], x0 + cuts[i + 1]) for i in range(k)]


SINGLE_DOT_CHARS = {"i", "j"}
DIERESIS_CHARS = {"ä", "ö", "ü", "Ä", "Ö", "Ü"}
MULTI_PART_PUNCT = {"=", ":", ";", "!", "?"}


def tight_box_for_slice(line_mask, x0, x1, line_h, ch):
    """Recompute tight (x0, y0, x1, y1) inside [x0, x1] for character `ch`.

    Keeps the primary glyph body plus expected diacritic dot(s) for dotted
    letters while ignoring tiny detached slivers from neighboring overhanging
    letters (e.g. f-hooks over e/o/r/t, h/k serifs over c, or stray specks).
    """
    sub = line_mask[:, x0:x1]
    ys, xs = np.where(sub > 0)
    if len(xs) == 0:
        return (x0, 0, x1, line_mask.shape[0])

    n, _, stats, _ = cv2.connectedComponentsWithStats(sub)
    min_dot = max(20, int(0.0010 * line_h * line_h))
    comps = [
        (int(s[0]), int(s[1]), int(s[0] + s[2]), int(s[1] + s[3]), int(s[4]))
        for s in stats[1:]
        if int(s[4]) >= min_dot
    ]
    if not comps:
        return (x0 + int(xs.min()), int(ys.min()), x0 + int(xs.max()) + 1, int(ys.max()) + 1)

    if ch in MULTI_PART_PUNCT:
        kept = comps
    else:
        # Primary glyph body = largest connected component in this slice
        comps.sort(key=lambda c: c[4], reverse=True)
        primary = comps[0]
        px0, py0, px1, py1, parea = primary
        pw = max(1, px1 - px0)
        ph = max(1, py1 - py0)
        kept = [primary]

        # Keep substantial broken-stroke parts ONLY if they are strictly interior
        # (not clipped by the left/right vertical split boundary from an adjacent letter)
        sub_w = x1 - x0
        for c in comps[1:]:
            if c[4] >= 0.25 * parea and c[0] > 0 and c[2] < sub_w:
                kept.append(c)

        if ch in SINGLE_DOT_CHARS:
            # Find the dot directly above the stem
            p_cx = 0.5 * (px0 + px1)
            dot_cands = [
                c for c in comps[1:]
                if c not in kept
                and c[3] <= py0 + 0.20 * ph
                and (px0 - 0.35 * pw) <= 0.5 * (c[0] + c[2]) <= (px1 + 0.35 * pw)
            ]
            if dot_cands:
                dot_cands.sort(key=lambda c: abs(0.5 * (c[0] + c[2]) - p_cx))
                kept.append(dot_cands[0])

        elif ch in DIERESIS_CHARS:
            # Find up to 2 umlaut dots centered above the base letter
            p_cx = 0.5 * (px0 + px1)
            sub_w = x1 - x0
            dot_cands = [
                c for c in comps[1:]
                if c not in kept
                and c[3] <= py0 + 0.20 * ph
                and px0 <= 0.5 * (c[0] + c[2]) <= px1
            ]
            # If an adjacent overhanging f-hook intrudes at the left edge (x == 0),
            # deprioritize slivers touching the slice boundary when >2 candidates exist.
            if len(dot_cands) > 2:
                interior = [c for c in dot_cands if c[0] > 0 and c[2] < sub_w]
                if len(interior) >= 2:
                    dot_cands = interior
            dot_cands.sort(key=lambda c: abs(0.5 * (c[0] + c[2]) - p_cx))
            kept.extend(dot_cands[:2])

    sx0 = min(c[0] for c in kept)
    sy0 = min(c[1] for c in kept)
    sx1 = max(c[2] for c in kept)
    sy1 = max(c[3] for c in kept)
    return (x0 + sx0, sy0, x0 + sx1, sy1)


def process_crop(crop_rgb, args):
    """Apply only explicitly requested optional image processing to a crop."""
    img = crop_rgb

    if args.transparent:
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        mask = make_ink_mask(gray, args.threshold, denoise=args.denoise)
        rgba = np.zeros((img.shape[0], img.shape[1], 4), dtype=np.uint8)
        if args.binarize:
            rgba[:, :, :3] = 0
        elif args.grayscale:
            rgba[:, :, 0] = gray
            rgba[:, :, 1] = gray
            rgba[:, :, 2] = gray
        else:
            rgba[:, :, :3] = img
        rgba[:, :, 3] = mask
        return Image.fromarray(rgba, mode="RGBA")

    if args.binarize:
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        ink = make_ink_mask(gray, args.threshold, denoise=args.denoise)
        out = 255 - ink
        return Image.fromarray(out, mode="L")

    if args.denoise:
        img = cv2.fastNlMeansDenoisingColored(img, None, 6, 6, 7, 15)

    if args.grayscale:
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        return Image.fromarray(gray, mode="L")

    return Image.fromarray(img, mode="RGB")


def render_qa_overlay(rgb, records, out_path):
    """Draw labeled bounding boxes over the scan for visual verification."""
    scale = 0.45
    h, w = rgb.shape[:2]
    small = cv2.resize(rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    pil = Image.fromarray(small)
    draw = ImageDraw.Draw(pil)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 12)
    except Exception:
        font = ImageFont.load_default()

    colors = [(220, 40, 40), (30, 120, 220), (20, 150, 70), (180, 90, 10)]
    for idx, rec in enumerate(records):
        x0, y0, x1, y1 = [int(round(v * scale)) for v in rec["box"]]
        col = colors[idx % len(colors)]
        draw.rectangle([x0, y0, x1, y1], outline=col, width=1)
        draw.text((x0 + 1, max(0, y0 - 13)), rec["char"], fill=col, font=font)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    pil.save(out_path)
    print(f"Wrote QA overlay: {out_path}")


def render_qa_contact_sheet(records, out_dir, out_path):
    """Render a per-letter contact sheet showing every segmented crop grouped by glyph."""
    by_glyph = {}
    for rec in records:
        key = glyph_subdir(rec["char"])
        by_glyph.setdefault(key, []).append(rec)

    thumb_h = 54
    pad = 6
    label_w = 110
    max_per_row = 24
    rows = []
    for key in sorted(by_glyph.keys()):
        items = by_glyph[key]
        for start in range(0, len(items), max_per_row):
            chunk = items[start : start + max_per_row]
            lbl = f"{key} ({len(items)})" if start == 0 else ""
            rows.append((lbl, chunk))

    # Measure canvas width
    max_w = label_w + pad
    loaded_rows = []
    for lbl, chunk in rows:
        thumbs = []
        row_w = label_w + pad
        for rec in chunk:
            im = Image.open(os.path.join(out_dir, rec["rel_path"])).convert("RGB")
            scale = thumb_h / max(im.height, 1)
            tw = max(8, int(round(im.width * scale)))
            thumbs.append(im.resize((tw, thumb_h), Image.Resampling.LANCZOS))
            row_w += tw + pad
        max_w = max(max_w, row_w)
        loaded_rows.append((lbl, thumbs))

    canvas_h = pad + len(loaded_rows) * (thumb_h + pad)
    canvas = Image.new("RGB", (max_w, canvas_h), (235, 232, 224))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 12)
    except Exception:
        font = ImageFont.load_default()

    y = pad
    for lbl, thumbs in loaded_rows:
        if lbl:
            draw.text((8, y + thumb_h // 2 - 7), lbl, fill=(30, 30, 30), font=font)
        x = label_w + pad
        for th in thumbs:
            canvas.paste(th, (x, y))
            draw.rectangle([x, y, x + th.width - 1, y + th.height - 1], outline=(180, 175, 165))
            x += th.width + pad
        y += thumb_h + pad

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.save(out_path)
    print(f"Wrote QA contact sheet: {out_path}")


def parse_args():
    p = argparse.ArgumentParser(
        description="Segment every Fette Metropolis letter from back.jxl into per-glyph folders."
    )
    p.add_argument("--input", default=DEFAULT_SCAN, help="Path to source scan (default: back.jxl)")
    p.add_argument("--output", default=DEFAULT_OUT, help="Output directory for segmented letters (default: segments/)")

    # Optional image-processing transforms (all OFF by default)
    proc = p.add_argument_group("optional image processing (all off by default)")
    proc.add_argument("--deskew", action="store_true", help="Estimate page skew and rotate scan before cropping")
    proc.add_argument("--grayscale", action="store_true", help="Convert exported crops to grayscale")
    proc.add_argument("--binarize", action="store_true", help="Binarize exported crops (black ink on white)")
    proc.add_argument("--denoise", action="store_true", help="Apply denoising to exported crops")
    proc.add_argument("--transparent", action="store_true", help="Export background-removed RGBA cutouts")
    proc.add_argument("--detect-denoise", action="store_true", help="Apply morphological speckle cleanup to the internal detection mask")

    # Detection & crop geometry
    geom = p.add_argument_group("detection & crop geometry")
    geom.add_argument("--threshold", default="otsu", help="Threshold for ink detection and --binarize/--transparent: 'otsu' or 0-255 (default: otsu)")
    geom.add_argument("--pad-ratio", type=float, default=0.06, help="Padding around glyph box as fraction of glyph height (default: 0.06)")
    geom.add_argument("--pad-px", type=int, default=None, help="Fixed pixel padding around glyph box (overrides --pad-ratio)")
    geom.add_argument("--include-punct", action="store_true", help="Also export punctuation marks (., - = ·) into punct/")
    geom.add_argument("--qa", action="store_true", help="Write QA overlay and per-letter contact sheet into build/")
    return p.parse_args()


def main():
    args = parse_args()
    if args.threshold != "otsu":
        val = int(args.threshold)
        if not 0 <= val <= 255:
            sys.exit("--threshold must be 'otsu' or an integer in 0..255")

    rgb = load_image_rgb(args.input)
    h, w = rgb.shape[:2]
    print(f"Loaded scan: {w}x{h}")

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    mask = make_ink_mask(gray, args.threshold, denoise=args.detect_denoise)

    if args.deskew:
        angle = estimate_skew_deg(mask)
        print(f"Deskewing by {angle:+.3f} deg")
        rgb = deskew_rgb(rgb, angle)
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        mask = make_ink_mask(gray, args.threshold, denoise=args.detect_denoise)

    sx, sy = w / REF_W, h / REF_H

    # Clean output directory so stale files from previous runs are removed
    if os.path.exists(args.output):
        shutil.rmtree(args.output)
    os.makedirs(args.output, exist_ok=True)

    records = []
    exported = 0
    unique_glyphs = set()

    for section, line_num, text, (rx0, ry0, rx1, ry1) in LINES:
        x0, y0 = int(round(rx0 * sx)), int(round(ry0 * sy))
        x1, y1 = int(round(rx1 * sx)), int(round(ry1 * sy))
        line_mask = mask[y0:y1, x0:x1]
        line_h = y1 - y0

        labels, clusters = extract_clusters(line_mask, line_h)
        chars, mapping = align_chars_to_clusters(text, clusters)

        line_count = 0
        for c_idxs, ch_idxs in mapping:
            span_x0 = min(clusters[j]["box"][0] for j in c_idxs)
            span_x1 = max(clusters[j]["box"][2] for j in c_idxs)
            # Build an isolated mask containing ONLY the connected component(s)
            # belonging to this cluster group (excludes neighboring overhangs).
            lbl_ids = [lid for j in c_idxs for lid in clusters[j]["label_ids"]]
            cluster_mask = np.isin(labels[:, span_x0:span_x1], lbl_ids).astype(np.uint8) * 255
            sub_chars = [chars[i] for i in ch_idxs]
            rel_slices = split_cluster_columns(cluster_mask, 0, span_x1 - span_x0, sub_chars)

            for ch_idx, (r_x0, r_x1) in zip(ch_idxs, rel_slices):
                ch = chars[ch_idx]
                tx0, ty0, tx1, ty1 = tight_box_for_slice(cluster_mask, r_x0, r_x1, line_h, ch)
                gx0, gy0, gx1, gy1 = x0 + span_x0 + tx0, y0 + ty0, x0 + span_x0 + tx1, y0 + ty1

                is_letter = ch.isalpha()
                if not is_letter and not args.include_punct:
                    continue

                gh = max(1, gy1 - gy0)
                if args.pad_px is not None:
                    pad = max(0, args.pad_px)
                else:
                    pad = max(3, min(24, int(round(gh * args.pad_ratio)))) if args.pad_ratio > 0 else 0

                cx0 = max(0, gx0 - pad)
                cy0 = max(0, gy0 - pad)
                cx1 = min(w, gx1 + pad)
                cy1 = min(h, gy1 + pad)

                crop_rgb = rgb[cy0:cy1, cx0:cx1]
                out_img = process_crop(crop_rgb, args)

                if is_letter:
                    sub = glyph_subdir(ch)
                else:
                    punct_names = {".": "period", ",": "comma", "-": "hyphen", "=": "dblhyphen", "·": "periodcentered"}
                    sub = os.path.join("punct", punct_names.get(ch, f"u{ord(ch):04x}"))

                glyph_dir = os.path.join(args.output, sub)
                os.makedirs(glyph_dir, exist_ok=True)
                fname = f"{section}_L{line_num:02d}_C{ch_idx + 1:02d}.png"
                rel_path = os.path.join(sub, fname)
                out_img.save(os.path.join(args.output, rel_path))

                records.append({
                    "section": section,
                    "line": line_num,
                    "col": ch_idx + 1,
                    "char": ch,
                    "box": (gx0, gy0, gx1, gy1),
                    "crop_box": (cx0, cy0, cx1, cy1),
                    "rel_path": rel_path,
                })
                unique_glyphs.add(sub)
                exported += 1
                line_count += 1

        print(f"  L{line_num:02d} ({section:8s}): {len(clusters):2d} clusters -> {len(chars):2d} chars ({line_count:2d} letters)")

    print(f"Exported {exported} letters across {len(unique_glyphs)} unique glyphs into {args.output}")

    if args.qa:
        render_qa_overlay(rgb, records, os.path.join(BUILD_DIR, "segments-overlay.png"))
        render_qa_contact_sheet(records, args.output, os.path.join(BUILD_DIR, "segments-qa.png"))


if __name__ == "__main__":
    main()
