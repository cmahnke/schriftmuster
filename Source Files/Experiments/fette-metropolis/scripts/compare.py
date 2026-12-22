#!/usr/bin/env python3
"""Compare the generated Fette Metropolis font against segmented 1928 specimen examples.

Uses system python3 (no venv). Reads compiled TTF/OTF from build/ and segmented
letter crops from segments/{upper,lower}/<glyph>/, computes quantitative shape
metrics (IoU, Dice, Chamfer contour distance, aspect ratio, ink fill, counter
count, zone balance), and renders side-by-side + color-coded diff overlays into
build/compare/.

Diff overlay legend:
  - dark gray : matched ink (both specimen and generated)
  - red       : specimen-only ink (missing in generated font -> add ink)
  - blue      : generated-only ink (excess in generated font -> trim ink)
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_DIR = os.path.normpath(os.path.join(HERE, ".."))
DEFAULT_FONT = os.path.join(EXP_DIR, "build", "FetteMetropolis.ttf")
DEFAULT_SEGMENTS = os.path.join(EXP_DIR, "segments")
DEFAULT_OUT = os.path.join(EXP_DIR, "build", "compare")

PAPER_RGB = (244, 236, 219)
INK_RGB = (36, 31, 28)
DIFF_BG = (248, 245, 238)
DIFF_MATCH = (40, 38, 36)
DIFF_MISSING = (218, 46, 46)   # red: in specimen, missing in generated
DIFF_EXCESS = (38, 120, 224)   # blue: in generated, not in specimen

GLYPH_TO_CHAR = {
    "Adieresis": "Ä",
    "Odieresis": "Ö",
    "Udieresis": "Ü",
    "adieresis": "ä",
    "odieresis": "ö",
    "udieresis": "ü",
    "germandbls": "ß",
}
CHAR_TO_GLYPH = {v: k for k, v in GLYPH_TO_CHAR.items()}
DOTTED_CHARS = {"i", "j", "ä", "ö", "ü", "Ä", "Ö", "Ü"}


def dir_to_char(case_dir, name):
    """Map ('upper'|'lower', dir_name) to its Unicode character."""
    if name in GLYPH_TO_CHAR:
        return GLYPH_TO_CHAR[name]
    if len(name) == 1:
        return name.upper() if case_dir == "upper" else name.lower()
    return None


def discover_segments(seg_dir, section_filter=None):
    """Discover all glyph folders in segments/{upper,lower}/<glyph>/."""
    if not os.path.isdir(seg_dir):
        sys.exit(f"segments directory not found: {seg_dir} (run: make segment)")
    entries = []
    for case_dir in ("upper", "lower"):
        base = os.path.join(seg_dir, case_dir)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            gdir = os.path.join(base, name)
            if not os.path.isdir(gdir):
                continue
            ch = dir_to_char(case_dir, name)
            if ch is None:
                continue
            files = sorted(
                os.path.join(gdir, f)
                for f in os.listdir(gdir)
                if f.endswith(".png")
            )
            if section_filter:
                prefix = section_filter + "_"
                files = [f for f in files if os.path.basename(f).startswith(prefix)]
            if files:
                entries.append({
                    "key": f"{case_dir}/{name}",
                    "case": case_dir,
                    "name": name,
                    "char": ch,
                    "files": files,
                })
    return entries


def filter_entries(entries, glyphs_arg):
    """Filter discovered glyph entries by --glyphs comma-separated list."""
    if not glyphs_arg:
        return entries
    tokens = [t.strip() for t in glyphs_arg.split(",") if t.strip()]
    matched = []
    seen = set()
    for tok in tokens:
        found = False
        for e in entries:
            if tok in (e["key"], e["char"], f"{e['case']}_{e['name']}") or (
                len(tok) > 1 and tok == e["name"]
            ):
                if e["key"] not in seen:
                    matched.append(e)
                    seen.add(e["key"])
                found = True
        if not found:
            print(f"Warning: glyph {tok!r} not found in segments/", file=sys.stderr)
    return matched


def binarize_specimen(rgb, threshold_arg="otsu", denoise=False):
    """Convert a specimen RGB crop into a binary ink mask (255=ink, 0=paper)."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if threshold_arg == "otsu":
        _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    else:
        _, mask = cv2.threshold(gray, int(threshold_arg), 255, cv2.THRESH_BINARY_INV)
    if denoise:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask


def tight_ink_crop(mask, ch=None):
    """Crop binary mask (0/255) to tight ink bounds, ignoring tiny corner dust."""
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n <= 1:
        return mask, (0, 0, mask.shape[1], mask.shape[0])
    areas = [int(stats[i][cv2.CC_STAT_AREA]) for i in range(1, n)]
    max_area = max(areas)
    # Non-dotted glyphs are single connected components in print; smaller
    # disconnected blobs are neighboring-letter fragments in the crop
    # (e.g. upper/V body_L17_C18 blob = 20% of V ink, upper/W = 11%).
    min_keep = max(8, int(max_area * (0.03 if ch in DOTTED_CHARS else 0.25)))
    kept = []
    for i in range(1, n):
        x, y, w, h, a = [int(v) for v in stats[i]]
        if a >= min_keep:
            kept.append((x, y, x + w, y + h, i))
    if not kept:
        ys, xs = np.where(mask > 0)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        return mask[y0:y1, x0:x1], (x0, y0, x1, y1)

    x0 = min(k[0] for k in kept)
    y0 = min(k[1] for k in kept)
    x1 = max(k[2] for k in kept)
    y1 = max(k[3] for k in kept)
    clean = np.zeros_like(mask)
    for k in kept:
        clean[labels == k[4]] = 255
    return clean[y0:y1, x0:x1], (x0, y0, x1, y1)


def render_generated_glyph(font, ch):
    """Render character from FreeType font and return tight binary mask (0/255)."""
    size = font.size
    canvas_sz = int(size * 2.2)
    im = Image.new("L", (canvas_sz, canvas_sz), 255)
    draw = ImageDraw.Draw(im)
    draw.text((canvas_sz // 4, canvas_sz // 4), ch, font=font, fill=0)
    arr = np.array(im)
    mask = (arr < 128).astype(np.uint8) * 255
    ys, xs = np.where(mask > 0)
    if len(xs) == 0:
        raise RuntimeError(f"Font produced empty render for {ch!r}")
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    return mask[y0:y1, x0:x1]


def scale_mask_to_height(mask, target_h):
    """Resize binary mask to target_h preserving aspect ratio."""
    h, w = mask.shape
    scale = target_h / max(h, 1)
    new_w = max(1, int(round(w * scale)))
    resized = cv2.resize(mask, (new_w, target_h), interpolation=cv2.INTER_AREA)
    return (resized >= 128).astype(np.uint8) * 255


def load_specimen_item(path, ch, threshold_arg, denoise):
    """Load RGB crop and extract tight binary mask + shape summary."""
    rgb = np.array(Image.open(path).convert("RGB"))
    raw_mask = binarize_specimen(rgb, threshold_arg=threshold_arg, denoise=denoise)
    tight_mask, (x0, y0, x1, y1) = tight_ink_crop(raw_mask, ch=ch)
    th, tw = tight_mask.shape
    aspect = tw / max(th, 1)
    fill = float(np.count_nonzero(tight_mask)) / max(tw * th, 1)
    pad = max(2, int(round(th * 0.05)))
    rx0, ry0 = max(0, x0 - pad), max(0, y0 - pad)
    rx1, ry1 = min(rgb.shape[1], x1 + pad), min(rgb.shape[0], y1 + pad)
    return {
        "path": path,
        "name": os.path.basename(path),
        "section": os.path.basename(path).split("_")[0],
        "rgb": rgb[ry0:ry1, rx0:rx1],
        "mask": tight_mask,
        "w": tw,
        "h": th,
        "aspect": aspect,
        "fill": fill,
    }


def pick_best_specimen(items):
    """Pick the highest-resolution clean specimen (preferring display tiers,
    breaking ties by closeness to median aspect ratio and ink fill).
    """
    if len(items) == 1:
        return items[0]
    max_h = max(it["h"] for it in items)
    # Keep items within 75% of the tallest resolution tier available for this glyph
    top_tier = [it for it in items if it["h"] >= max_h * 0.75]
    med_aspect = float(np.median([it["aspect"] for it in top_tier]))
    med_fill = float(np.median([it["fill"] for it in top_tier]))
    # Score closeness to tier median (penalize extreme aspect/fill outliers)
    def score(it):
        da = abs(it["aspect"] - med_aspect) / max(med_aspect, 0.1)
        df = abs(it["fill"] - med_fill) / max(med_fill, 0.1)
        # Mild bonus for higher pixel height within top tier
        h_bonus = -0.15 * (it["h"] / max(max_h, 1))
        return da * 2.0 + df + h_bonus

    return min(top_tier, key=score)


def build_median_mask(items, target_h):
    """Build pixel-wise median consensus silhouette across specimen occurrences."""
    scaled = [scale_mask_to_height(it["mask"], target_h) for it in items]
    max_w = max(m.shape[1] for m in scaled)
    stack = np.zeros((len(scaled), target_h, max_w), dtype=np.uint8)
    for i, m in enumerate(scaled):
        ox = (max_w - m.shape[1]) // 2
        stack[i, :, ox : ox + m.shape[1]] = (m > 0).astype(np.uint8)
    med = (np.median(stack, axis=0) >= 0.5).astype(np.uint8) * 255
    ys, xs = np.where(med > 0)
    if len(xs) == 0:
        return scaled[0]
    return med[int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1]


def count_holes(mask):
    """Count enclosed interior counters (ignoring tiny scan pinholes)."""
    ink_area = int(np.count_nonzero(mask))
    if ink_area == 0:
        return 0
    padded = cv2.copyMakeBorder(mask, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=0)
    contours, hierarchy = cv2.findContours(padded, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return 0
    min_hole = max(12.0, 0.004 * ink_area)
    holes = 0
    for idx, h_info in enumerate(hierarchy[0]):
        parent = h_info[3]
        if parent >= 0:
            area = cv2.contourArea(contours[idx])
            if area >= min_hole:
                holes += 1
    return holes


def align_masks(ref_s, gen_s, do_align=True):
    """Place scaled masks on a shared canvas and optionally optimize (dx, dy) for IoU."""
    h = max(ref_s.shape[0], gen_s.shape[0])
    w = max(ref_s.shape[1], gen_s.shape[1])
    pad = max(16, int(round(max(h, w) * 0.14)))
    ch, cw = h + 2 * pad, w + 2 * pad

    ref_c = np.zeros((ch, cw), dtype=np.uint8)
    gen_c = np.zeros((ch, cw), dtype=np.uint8)

    ry, rx = (ch - ref_s.shape[0]) // 2, (cw - ref_s.shape[1]) // 2
    gy, gx = (ch - gen_s.shape[0]) // 2, (cw - gen_s.shape[1]) // 2
    ref_c[ry : ry + ref_s.shape[0], rx : rx + ref_s.shape[1]] = (ref_s > 0).astype(np.uint8)
    gen_c[gy : gy + gen_s.shape[0], gx : gx + gen_s.shape[1]] = (gen_s > 0).astype(np.uint8)

    if not do_align:
        return ref_c, gen_c, (0, 0)

    def iou_at(dx, dy):
        # Shift gen_c by (dx, dy)
        shifted = np.zeros_like(gen_c)
        sy0 = max(0, -dy)
        sy1 = min(ch, ch - dy)
        sx0 = max(0, -dx)
        sx1 = min(cw, cw - dx)
        dy0 = max(0, dy)
        dy1 = dy0 + (sy1 - sy0)
        dx0 = max(0, dx)
        dx1 = dx0 + (sx1 - sx0)
        shifted[dy0:dy1, dx0:dx1] = gen_c[sy0:sy1, sx0:sx1]
        inter = int(np.count_nonzero(ref_c & shifted))
        union = int(np.count_nonzero(ref_c | shifted))
        return inter / max(union, 1), shifted

    max_shift = min(pad - 2, max(6, int(round(max(h, w) * 0.10))))
    best_iou, best_shift, best_gen = -1.0, (0, 0), gen_c

    # Coarse search (step 3)
    for dy in range(-max_shift, max_shift + 1, 3):
        for dx in range(-max_shift, max_shift + 1, 3):
            score, sh = iou_at(dx, dy)
            if score > best_iou:
                best_iou, best_shift, best_gen = score, (dx, dy), sh

    # Fine search around best coarse shift
    bdx, bdy = best_shift
    for dy in range(max(-max_shift, bdy - 2), min(max_shift, bdy + 2) + 1):
        for dx in range(max(-max_shift, bdx - 2), min(max_shift, bdx + 2) + 1):
            score, sh = iou_at(dx, dy)
            if score > best_iou:
                best_iou, best_shift, best_gen = score, (dx, dy), sh

    return ref_c, best_gen, best_shift


def chamfer_distance_pct(ref_bin, gen_bin, norm_h):
    """Symmetric mean contour distance expressed as % of normalized glyph height."""
    kernel = np.ones((3, 3), np.uint8)
    ref_edge = ref_bin - cv2.erode(ref_bin, kernel)
    gen_edge = gen_bin - cv2.erode(gen_bin, kernel)

    if np.count_nonzero(ref_edge) == 0 or np.count_nonzero(gen_edge) == 0:
        return 100.0

    dt_ref = cv2.distanceTransform((1 - ref_edge).astype(np.uint8), cv2.DIST_L2, 3)
    dt_gen = cv2.distanceTransform((1 - gen_edge).astype(np.uint8), cv2.DIST_L2, 3)

    d_gen_to_ref = float(dt_ref[gen_edge > 0].mean())
    d_ref_to_gen = float(dt_gen[ref_edge > 0].mean())
    return 100.0 * 0.5 * (d_gen_to_ref + d_ref_to_gen) / max(norm_h, 1)


def zone_balance(mask):
    """Return ink fraction in top/mid/bottom thirds and left/right halves."""
    h, w = mask.shape
    total = float(np.count_nonzero(mask))
    if total == 0:
        return {"top": 0.0, "mid": 0.0, "bot": 0.0, "left": 0.0, "right": 0.0}
    t1, t2 = h // 3, (2 * h) // 3
    xm = w // 2
    return {
        "top": float(np.count_nonzero(mask[:t1, :])) / total,
        "mid": float(np.count_nonzero(mask[t1:t2, :])) / total,
        "bot": float(np.count_nonzero(mask[t2:, :])) / total,
        "left": float(np.count_nonzero(mask[:, :xm])) / total,
        "right": float(np.count_nonzero(mask[:, xm:])) / total,
    }


def make_diff_image(ref_bin, gen_bin):
    """Render RGB diff image tightly cropped around combined ink."""
    combined = ref_bin | gen_bin
    ys, xs = np.where(combined > 0)
    if len(xs) == 0:
        return Image.new("RGB", (64, 64), DIFF_BG)
    pad = 6
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(ref_bin.shape[0], int(ys.max()) + 1 + pad)
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(ref_bin.shape[1], int(xs.max()) + 1 + pad)

    r = ref_bin[y0:y1, x0:x1]
    g = gen_bin[y0:y1, x0:x1]
    out = np.full((y1 - y0, x1 - x0, 3), DIFF_BG, dtype=np.uint8)
    out[(r > 0) & (g > 0)] = DIFF_MATCH
    out[(r > 0) & (g == 0)] = DIFF_MISSING
    out[(r == 0) & (g > 0)] = DIFF_EXCESS
    return Image.fromarray(out, mode="RGB")


def mask_to_styled_rgb(mask, ink_rgb=INK_RGB, bg_rgb=PAPER_RGB, pad=6):
    """Render binary mask (0/255) on specimen paper tone with small padding."""
    h, w = mask.shape
    out = np.full((h + 2 * pad, w + 2 * pad, 3), bg_rgb, dtype=np.uint8)
    out[pad : pad + h, pad : pad + w][mask > 0] = ink_rgb
    return Image.fromarray(out, mode="RGB")


def compare_masks(ref_mask, gen_mask, canvas_h, do_align=True):
    """Compare tight ref_mask and gen_mask (0/255) and return metrics + diff image."""
    ref_s = scale_mask_to_height(ref_mask, canvas_h)
    gen_s = scale_mask_to_height(gen_mask, canvas_h)
    ref_c, gen_c, shift = align_masks(ref_s, gen_s, do_align=do_align)

    inter = int(np.count_nonzero(ref_c & gen_c))
    union = int(np.count_nonzero(ref_c | gen_c))
    ref_px = int(np.count_nonzero(ref_c))
    gen_px = int(np.count_nonzero(gen_c))

    iou = inter / max(union, 1)
    dice = (2.0 * inter) / max(ref_px + gen_px, 1)
    chamfer = chamfer_distance_pct(ref_c, gen_c, canvas_h)

    aspect_ref = ref_mask.shape[1] / max(ref_mask.shape[0], 1)
    aspect_gen = gen_mask.shape[1] / max(gen_mask.shape[0], 1)
    aspect_delta_pct = 100.0 * (aspect_gen - aspect_ref) / max(aspect_ref, 1e-6)

    fill_ref = float(np.count_nonzero(ref_mask)) / max(ref_mask.size, 1)
    fill_gen = float(np.count_nonzero(gen_mask)) / max(gen_mask.size, 1)
    fill_delta_pct = 100.0 * (fill_gen - fill_ref) / max(fill_ref, 1e-6)

    holes_ref = count_holes(ref_s)
    holes_gen = count_holes(gen_s)

    zr = zone_balance(ref_s)
    zg = zone_balance(gen_s)
    zone_deltas = {k: round((zg[k] - zr[k]) * 100.0, 1) for k in zr}

    flags = []
    if aspect_delta_pct > 10.0:
        flags.append("too-wide")
    elif aspect_delta_pct < -10.0:
        flags.append("too-narrow")
    if fill_delta_pct > 10.0:
        flags.append("too-heavy")
    elif fill_delta_pct < -10.0:
        flags.append("too-light")
    if holes_gen != holes_ref:
        flags.append(f"holes:{holes_gen}!={holes_ref}")
    if zone_deltas["top"] > 5.0:
        flags.append("top-heavy")
    elif zone_deltas["top"] < -5.0:
        flags.append("top-light")
    if zone_deltas["bot"] > 5.0:
        flags.append("bot-heavy")
    elif zone_deltas["bot"] < -5.0:
        flags.append("bot-light")

    diff_img = make_diff_image(ref_c, gen_c)
    return {
        "iou": round(iou, 4),
        "dice": round(dice, 4),
        "chamfer_pct": round(chamfer, 2),
        "aspect_ref": round(aspect_ref, 3),
        "aspect_gen": round(aspect_gen, 3),
        "aspect_delta_pct": round(aspect_delta_pct, 1),
        "fill_ref": round(fill_ref, 3),
        "fill_gen": round(fill_gen, 3),
        "fill_delta_pct": round(fill_delta_pct, 1),
        "holes_ref": holes_ref,
        "holes_gen": holes_gen,
        "zone_delta_pp": zone_deltas,
        "shift_px": list(shift),
        "flags": flags,
        "_diff_img": diff_img,
        "_gen_img": mask_to_styled_rgb(gen_s),
        "_ref_mask_img": mask_to_styled_rgb(ref_s),
    }


def load_ui_font(size):
    for path in (
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/Library/Fonts/Arial.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_image(im, max_w, max_h):
    """Scale PIL image proportionally to fit inside (max_w, max_h)."""
    scale = min(max_w / max(im.width, 1), max_h / max(im.height, 1))
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def render_grid(results, out_path, mode, sort_by):
    """Render master visual comparison grid (Specimen | Generated | Red/Blue Diff)."""
    cols = 4
    panel_w, panel_h = 104, 108
    gap = 6
    tile_w = 3 * panel_w + 4 * gap
    header_h = 34
    tile_h = header_h + panel_h + 24
    margin = 14
    banner_h = 46

    n = len(results)
    rows = max(1, math.ceil(n / cols))
    canvas_w = margin * 2 + cols * tile_w + (cols - 1) * margin
    canvas_h = banner_h + margin * 2 + rows * tile_h + (rows - 1) * margin

    canvas = Image.new("RGB", (canvas_w, canvas_h), (232, 228, 220))
    draw = ImageDraw.Draw(canvas)
    f_title = load_ui_font(15)
    f_head = load_ui_font(12)
    f_small = load_ui_font(10)

    # Top legend banner
    draw.rectangle([0, 0, canvas_w, banner_h], fill=(42, 40, 38))
    mean_iou = float(np.mean([r["iou"] for r in results])) if results else 0.0
    mean_ch = float(np.mean([r["chamfer_pct"] for r in results])) if results else 0.0
    draw.text(
        (margin, 8),
        f"Fette Metropolis — Specimen vs Generated ({len(results)} glyphs, mode={mode}, sort={sort_by})  |  Mean IoU {mean_iou:.3f}  Mean Chamfer {mean_ch:.2f}%",
        fill=(245, 240, 230),
        font=f_title,
    )
    lx = margin
    ly = 28
    draw.text((lx, ly), "Panels: [Specimen] [Generated] [Diff]   Legend:", fill=(195, 190, 180), font=f_small)
    lx += 295
    for swatch, lbl in ((DIFF_MATCH, "Match"), (DIFF_MISSING, "Missing (in specimen)"), (DIFF_EXCESS, "Excess (in generated)")):
        draw.rectangle([lx, ly + 1, lx + 10, ly + 11], fill=swatch, outline=(220, 220, 220))
        draw.text((lx + 14, ly), lbl, fill=(235, 230, 220), font=f_small)
        lx += 14 + len(lbl) * 6 + 18

    for idx, rec in enumerate(results):
        r = idx // cols
        c = idx % cols
        tx = margin + c * (tile_w + margin)
        ty = banner_h + margin + r * (tile_h + margin)

        # Tile card
        draw.rectangle([tx, ty, tx + tile_w, ty + tile_h], fill=(248, 245, 238), outline=(185, 180, 170))
        # Tile header bar colored subtly by IoU
        iou = rec["iou"]
        if iou < 0.65:
            hdr_bg = (115, 42, 42)
        elif iou < 0.78:
            hdr_bg = (115, 82, 36)
        else:
            hdr_bg = (48, 86, 58)
        draw.rectangle([tx, ty, tx + tile_w, ty + header_h], fill=hdr_bg)
        draw.text(
            (tx + 8, ty + 4),
            f"{rec['key']}  ({rec['sample_count']}x)",
            fill=(255, 252, 245),
            font=f_head,
        )
        draw.text(
            (tx + 8, ty + 19),
            f"IoU {rec['iou']:.2f}  Ch {rec['chamfer_pct']:.1f}%  w/h {rec['aspect_delta_pct']:+.0f}%  fill {rec['fill_delta_pct']:+.0f}%",
            fill=(235, 232, 222),
            font=f_small,
        )

        # Three panels: Specimen, Generated, Diff
        panels = [rec["_spec_img"], rec["_gen_img"], rec["_diff_img"]]
        for p_idx, pim in enumerate(panels):
            px = tx + gap + p_idx * (panel_w + gap)
            py = ty + header_h + 6
            draw.rectangle([px, py, px + panel_w, py + panel_h], fill=PAPER_RGB if p_idx < 2 else DIFF_BG, outline=(210, 205, 195))
            thumb = fit_image(pim, panel_w - 6, panel_h - 6)
            ox = px + (panel_w - thumb.width) // 2
            oy = py + (panel_h - thumb.height) // 2
            canvas.paste(thumb, (ox, oy))

        # Footer flags / source ref
        foot = ", ".join(rec["flags"]) if rec["flags"] else f"ref: {rec['ref_sample']}"
        draw.text((tx + 8, ty + header_h + panel_h + 9), foot[:52], fill=(70, 66, 60), font=f_small)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.save(out_path)
    print(f"Wrote comparison grid: {out_path}")


def render_per_glyph_strip(rec, items, out_path, canvas_h):
    """Render zoomed-in per-glyph detail strip showing diverse specimen examples + diff."""
    # Pick up to 6 diverse examples (preferring different sections + largest first)
    ordered = sorted(items, key=lambda it: it["h"], reverse=True)
    selected = []
    seen_sec = set()
    for it in ordered:
        if it["section"] not in seen_sec and len(selected) < 6:
            selected.append(it)
            seen_sec.add(it["section"])
    for it in ordered:
        if it not in selected and len(selected) < 6:
            selected.append(it)

    pad = 12
    box_h = max(140, canvas_h)
    sample_box_h = 92
    sample_box_w = 96
    hdr_h = 62

    # Right side: 3 big comparison panels (Ref mask, Generated, Diff)
    big_panels = [
        ("Specimen Ref", rec["_ref_mask_img"]),
        ("Generated TTF", rec["_gen_img"]),
        ("Diff (Red=Miss Blue=Exc)", rec["_diff_img"]),
    ]
    big_thumbs = [(lbl, fit_image(im, int(box_h * 1.45), box_h)) for lbl, im in big_panels]
    big_w = sum(max(130, th.width + 16) + pad for _, th in big_thumbs)

    # Left side: up to 6 raw specimen crops arranged in 2 rows x 3 cols
    s_cols = min(3, max(1, len(selected)))
    s_rows = math.ceil(len(selected) / s_cols)
    left_w = s_cols * (sample_box_w + pad) + pad
    left_h = s_rows * (sample_box_h + 18 + pad) + 22

    body_h = max(left_h, box_h + 36)
    total_w = max(720, left_w + pad + big_w + pad)
    total_h = hdr_h + body_h + pad

    canvas = Image.new("RGB", (total_w, total_h), (236, 232, 224))
    draw = ImageDraw.Draw(canvas)
    f_title = load_ui_font(15)
    f_med = load_ui_font(12)
    f_small = load_ui_font(10)

    # Header
    draw.rectangle([0, 0, total_w, hdr_h], fill=(42, 40, 38))
    flags_str = ", ".join(rec["flags"]) if rec["flags"] else "clean"
    draw.text(
        (pad, 8),
        f"{rec['key']}  '{rec['char']}'   |   IoU={rec['iou']:.3f}   Dice={rec['dice']:.3f}   Chamfer={rec['chamfer_pct']:.2f}%   Holes={rec['holes_gen']}/{rec['holes_ref']}   [{flags_str}]",
        fill=(248, 244, 236),
        font=f_title,
    )
    zd = rec["zone_delta_pp"]
    draw.text(
        (pad, 34),
        f"Aspect w/h: gen {rec['aspect_gen']:.3f} vs ref {rec['aspect_ref']:.3f} ({rec['aspect_delta_pct']:+.1f}%)   |   "
        f"Fill: gen {rec['fill_gen']:.3f} vs ref {rec['fill_ref']:.3f} ({rec['fill_delta_pct']:+.1f}%)   |   "
        f"Zones (pp): top {zd['top']:+.1f} mid {zd['mid']:+.1f} bot {zd['bot']:+.1f} L {zd['left']:+.1f} R {zd['right']:+.1f}",
        fill=(210, 205, 195),
        font=f_small,
    )

    # Left: specimen examples
    draw.text((pad, hdr_h + 6), f"Specimen examples ({len(items)} total, showing {len(selected)}):", fill=(50, 46, 42), font=f_med)
    for i, it in enumerate(selected):
        r = i // s_cols
        c = i % s_cols
        sx = pad + c * (sample_box_w + pad)
        sy = hdr_h + 26 + r * (sample_box_h + 18 + pad)
        draw.rectangle([sx, sy, sx + sample_box_w, sy + sample_box_h], fill=PAPER_RGB, outline=(185, 180, 170))
        im = Image.fromarray(it["rgb"])
        th = fit_image(im, sample_box_w - 6, sample_box_h - 6)
        canvas.paste(th, (sx + (sample_box_w - th.width) // 2, sy + (sample_box_h - th.height) // 2))
        lbl = f"{it['name'].replace('.png', '')} ({it['h']}px)"
        draw.text((sx, sy + sample_box_h + 3), lbl[:19], fill=(70, 66, 60), font=f_small)

    # Right: 3 normalized big comparison panels
    bx = left_w + pad
    by = hdr_h + 26
    for lbl, th in big_thumbs:
        pw = max(130, th.width + 16)
        ph = box_h + 12
        draw.text((bx, hdr_h + 6), lbl, fill=(50, 46, 42), font=f_med)
        draw.rectangle([bx, by, bx + pw, by + ph], fill=DIFF_BG, outline=(170, 165, 155))
        canvas.paste(th, (bx + (pw - th.width) // 2, by + (ph - th.height) // 2))
        bx += pw + pad

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.save(out_path)


def parse_args():
    p = argparse.ArgumentParser(
        description="Compare generated Fette Metropolis font against segmented 1928 specimen examples."
    )
    p.add_argument("--font", default=DEFAULT_FONT, help="Path to compiled TTF/OTF font (default: build/FetteMetropolis.ttf)")
    p.add_argument("--segments", default=DEFAULT_SEGMENTS, help="Path to segmented letters directory (default: segments/)")
    p.add_argument("--output", default=DEFAULT_OUT, help="Output directory for comparison visuals/reports (default: build/compare/)")
    p.add_argument("--glyphs", default=None, help="Comma-separated glyph filter (e.g. 'S,a,g,germandbls' or 'upper/S,lower/a')")
    p.add_argument("--section", choices=["headline", "body", "company", "cities"], default=None, help="Restrict specimen examples to one section")
    p.add_argument("--mode", choices=["best", "median", "all"], default="best", help="Reference selection mode: best (default), median consensus, or all occurrences")
    p.add_argument("--sort", choices=["score", "name"], default="score", help="Sort output by worst IoU first (score) or glyph name (name)")
    p.add_argument("--json", nargs="?", const="-", default=None, metavar="PATH", help="Output JSON report (to PATH, or stdout if no PATH given)")
    p.add_argument("--no-images", action="store_true", help="Skip rendering PNG visual comparisons (metrics only)")
    p.add_argument("--per-glyph", action="store_true", help="Also render zoomed-in per-glyph strips into <output>/glyphs/ (auto-enabled with --glyphs)")

    proc = p.add_argument_group("optional image-processing & alignment parameters")
    proc.add_argument("--threshold", default="otsu", help="Specimen binarization threshold: 'otsu' (default) or 0-255")
    proc.add_argument("--denoise", action="store_true", help="Apply morphological speckle cleanup to specimen masks (off by default)")
    proc.add_argument("--no-align", action="store_true", help="Disable translational shift registration before computing IoU/diff")
    proc.add_argument("--canvas", type=int, default=160, help="Normalized ink height in pixels for comparison (default: 160)")
    return p.parse_args()


def main():
    args = parse_args()
    if not os.path.exists(args.font):
        sys.exit(f"font not found: {args.font} (run: make font)")
    if args.threshold != "otsu":
        val = int(args.threshold)
        if not 0 <= val <= 255:
            sys.exit("--threshold must be 'otsu' or an integer in 0..255")

    entries = discover_segments(args.segments, section_filter=args.section)
    entries = filter_entries(entries, args.glyphs)
    if not entries:
        sys.exit("No matching glyphs found to compare.")

    font = ImageFont.truetype(args.font, max(320, args.canvas * 2))
    do_align = not args.no_align
    want_per_glyph = args.per_glyph or (args.glyphs is not None)

    results = []
    per_glyph_items = {}

    for e in entries:
        ch = e["char"]
        gen_mask = render_generated_glyph(font, ch)
        items = [
            load_specimen_item(f, ch, args.threshold, args.denoise)
            for f in e["files"]
        ]
        per_glyph_items[e["key"]] = items

        best_item = pick_best_specimen(items)
        if args.mode == "median" and len(items) > 1:
            ref_mask = build_median_mask(items, args.canvas)
            metrics = compare_masks(ref_mask, gen_mask, args.canvas, do_align=do_align)
            spec_img = metrics["_ref_mask_img"]
            ref_sample = f"median({len(items)})"
        elif args.mode == "all":
            per_occ = []
            for it in items:
                m = compare_masks(it["mask"], gen_mask, args.canvas, do_align=do_align)
                per_occ.append((it, m))
            # Use best_item for visual tile, aggregate IoU/Chamfer stats across all occurrences
            best_m = next(m for it, m in per_occ if it is best_item)
            metrics = dict(best_m)
            metrics["all_iou_mean"] = round(float(np.mean([m["iou"] for _, m in per_occ])), 4)
            metrics["all_iou_min"] = round(float(min(m["iou"] for _, m in per_occ)), 4)
            metrics["all_iou_max"] = round(float(max(m["iou"] for _, m in per_occ)), 4)
            metrics["iou"] = metrics["all_iou_mean"]
            metrics["occurrences"] = [
                {
                    "file": it["name"],
                    "section": it["section"],
                    "height_px": it["h"],
                    "iou": m["iou"],
                    "chamfer_pct": m["chamfer_pct"],
                    "aspect_delta_pct": m["aspect_delta_pct"],
                    "fill_delta_pct": m["fill_delta_pct"],
                }
                for it, m in per_occ
            ]
            spec_img = Image.fromarray(best_item["rgb"])
            ref_sample = f"all({len(items)}, best={best_item['name']})"
        else:
            metrics = compare_masks(best_item["mask"], gen_mask, args.canvas, do_align=do_align)
            spec_img = Image.fromarray(best_item["rgb"])
            ref_sample = best_item["name"]

        rec = {
            "key": e["key"],
            "case": e["case"],
            "name": e["name"],
            "char": ch,
            "sample_count": len(items),
            "ref_sample": ref_sample,
            **metrics,
            "_spec_img": spec_img,
        }
        results.append(rec)

    if args.sort == "score":
        results.sort(key=lambda r: (r["iou"], -r["chamfer_pct"], r["key"]))
    else:
        results.sort(key=lambda r: r["key"])

    # Print ranked CLI summary table (unless JSON is going straight to stdout)
    if args.json != "-":
        print(
            f"{'Glyph':16s} {'Char':4s} {'N':>3s}  {'IoU':>5s} {'Dice':>5s} {'Chmf%':>6s} "
            f"{'w/h Δ':>7s} {'Fill Δ':>7s} {'Holes':>5s}  {'Flags / Reference'}"
        )
        print("-" * 96)
        for r in results:
            holes = f"{r['holes_gen']}/{r['holes_ref']}"
            note = ", ".join(r["flags"]) if r["flags"] else r["ref_sample"]
            print(
                f"{r['key']:16s} {r['char']:4s} {r['sample_count']:3d}  "
                f"{r['iou']:5.3f} {r['dice']:5.3f} {r['chamfer_pct']:6.2f} "
                f"{r['aspect_delta_pct']:+6.1f}% {r['fill_delta_pct']:+6.1f}% {holes:>5s}  {note}"
            )
        mean_iou = float(np.mean([r["iou"] for r in results]))
        mean_ch = float(np.mean([r["chamfer_pct"] for r in results]))
        print("-" * 96)
        print(f"Summary: {len(results)} glyphs | mean IoU = {mean_iou:.3f} | mean Chamfer = {mean_ch:.2f}%")

    # Visual outputs
    if not args.no_images:
        os.makedirs(args.output, exist_ok=True)
        render_grid(results, os.path.join(args.output, "grid.png"), args.mode, args.sort)
        if want_per_glyph:
            g_out = os.path.join(args.output, "glyphs")
            for r in results:
                out_p = os.path.join(g_out, f"{r['case']}_{r['name']}.png")
                render_per_glyph_strip(r, per_glyph_items[r["key"]], out_p, args.canvas)
            print(f"Wrote {len(results)} per-glyph comparison strips to {g_out}")

    # Optional JSON report
    if args.json is not None:
        clean_results = [
            {k: v for k, v in r.items() if not k.startswith("_")}
            for r in results
        ]
        payload = {
            "font": os.path.relpath(args.font, EXP_DIR),
            "segments": os.path.relpath(args.segments, EXP_DIR),
            "mode": args.mode,
            "section": args.section,
            "threshold": args.threshold,
            "denoise": args.denoise,
            "aligned": do_align,
            "canvas": args.canvas,
            "summary": {
                "glyphs": len(clean_results),
                "mean_iou": round(float(np.mean([r["iou"] for r in clean_results])), 4),
                "mean_chamfer_pct": round(float(np.mean([r["chamfer_pct"] for r in clean_results])), 2),
            },
            "results": clean_results,
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.json == "-":
            print(text)
        else:
            os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
            with open(args.json, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
            print(f"Wrote JSON report: {args.json}")


if __name__ == "__main__":
    main()
