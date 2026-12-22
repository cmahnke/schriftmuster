#!/usr/bin/env python3
"""Dump trace-source inspection panels into build/trace-sources/.

Per traced glyph: occurrence thumbnails | exact source mask fed to the
tracer (median-480 or best tight crop, post-blur) | outline overlay with
knots/corners/straight-vs-curve spans color-coded. Plus a contact sheet
of all source masks. Run with the venv python (needs cv2/numpy/PIL):
  .venv/bin/python scripts/dump_trace_sources.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from fm.traced import TRACED, TRACED_LC, _SEG_LOWER, _SEG_UPPER, trace, trace_lower  # noqa: E402

EXP_DIR = os.path.normpath(os.path.join(HERE, ".."))
OUT_DIR = os.path.join(EXP_DIR, "build", "trace-sources")
REPORT = os.path.join(EXP_DIR, "build", "compare", "report.json")

PAPER = (244, 236, 219)
INK = (36, 31, 28)
BG = (232, 228, 220)
BLUE = (30, 90, 210)
GREEN = (20, 140, 70)
RED = (210, 30, 30)


def load_ui_font(size):
    for path in ("/System/Library/Fonts/Menlo.ttc",
                 "/System/Library/Fonts/SFNSMono.ttf",
                 "/Library/Fonts/Arial.ttf"):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def mask_rgb(mask, ink=INK, paper=PAPER):
    arr = np.tile(np.array(paper, dtype=np.uint8), (mask.shape[0], mask.shape[1], 1))
    arr[mask > 0] = ink
    return Image.fromarray(arr, "RGB")


def fit(im, box_w, box_h):
    scale = min(box_w / max(im.width, 1), box_h / max(im.height, 1))
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def cubic(p0, c1, c2, p1, steps=14):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * c1[0] + 3 * mt * t**2 * c2[0] + t**3 * p1[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * c1[1] + 3 * mt * t**2 * c2[1] + t**3 * p1[1]
        pts.append((x, y))
    return pts


def glyph_specs():
    """(panel_name, seg_dir, kind_label, traced_key, is_upper) per glyph."""
    specs = []
    for ch in TRACED:
        specs.append((f"upper_{ch}", os.path.join(_SEG_UPPER, ch),
                      f"best {TRACED[ch][0]}", ch, True))
    for name, (kind, fname, _iters) in TRACED_LC.items():
        n = len([f for f in os.listdir(os.path.join(_SEG_LOWER, name))
                 if f.endswith(".png")])
        label = f"median×{n}" if kind == "median" else f"best {fname}"
        specs.append((f"lower_{name}", os.path.join(_SEG_LOWER, name),
                      label, name, False))
    return specs


def occurrence_files(seg_dir, limit=12):
    files = []
    for f in sorted(os.listdir(seg_dir)):
        if f.endswith(".png"):
            with Image.open(os.path.join(seg_dir, f)) as im:
                files.append((im.height, f))
    files.sort(reverse=True)
    return files[:limit], len(files)


def make_panel(panel_name, seg_dir, kind_label, key, is_upper, chamfer):
    debug = {}
    if is_upper:
        trace(key, debug=debug)
    else:
        trace_lower(key, debug=debug)
    src_mask = debug["mask"]
    contours = debug["contours"]

    f_title = load_ui_font(16)
    f_label = load_ui_font(12)
    f_small = load_ui_font(10)

    header_h = 52
    body_h = 580
    left_w = 790
    mid_w = 560
    right_w = 560
    margin = 14
    total_w = margin * 2 + left_w + mid_w + right_w + margin * 2
    total_h = header_h + body_h + margin * 2
    canvas = Image.new("RGB", (total_w, total_h), BG)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, total_w, header_h], fill=(42, 40, 38))
    draw.text((margin, 8), f"{panel_name}  |  source: {kind_label}"
              + (f"  |  chamfer {chamfer}%" if chamfer is not None else ""),
              fill=(245, 240, 230), font=f_title)
    draw.text((margin, 30), "red dot = corner   blue = straight span   "
              "green = curve span   white dot = knot",
              fill=(195, 190, 180), font=f_small)

    # --- left: occurrence thumbnails ---
    lx = margin
    ly = header_h + margin
    draw.text((lx, ly), "Specimen occurrences (largest first):", fill=(50, 46, 42), font=f_label)
    occ, total_occ = occurrence_files(seg_dir)
    cols, tw, th, lab_h = 4, 188, 128, 30
    for i, (h_px, fname) in enumerate(occ):
        r, c = divmod(i, cols)
        x = lx + c * (tw + 8)
        y = ly + 22 + r * (th + lab_h + 8)
        draw.rectangle([x, y, x + tw, y + th], fill=PAPER, outline=(185, 180, 170))
        with Image.open(os.path.join(seg_dir, fname)) as im:
            thumb = fit(im.convert("RGB"), tw - 8, th - 8)
        canvas.paste(thumb, (x + (tw - thumb.width) // 2, y + (th - thumb.height) // 2))
        draw = ImageDraw.Draw(canvas)
        draw.text((x, y + th + 2), fname.replace(".png", "")[:26], fill=(70, 66, 60), font=f_small)
    if total_occ > len(occ):
        draw.text((lx, ly + 22 + 3 * (th + lab_h + 8)),
                  f"+{total_occ - len(occ)} more occurrences", fill=(70, 66, 60), font=f_small)

    # --- middle: trace source mask ---
    mx = margin * 2 + left_w
    my = header_h + margin
    draw.text((mx, my), "Trace source mask (as fed to tracer):", fill=(50, 46, 42), font=f_label)
    src_img = fit(mask_rgb(src_mask), mid_w - 12, body_h - 40)
    draw.rectangle([mx, my + 22, mx + mid_w, my + body_h], fill=PAPER, outline=(170, 165, 155))
    ox = mx + (mid_w - src_img.width) // 2
    oy = my + 22 + (body_h - 22 - src_img.height) // 2
    canvas.paste(src_img, (ox, oy))

    # --- right: outline overlay on source mask ---
    rx = mx + mid_w + margin
    draw = ImageDraw.Draw(canvas)
    draw.text((rx, my), "Traced outline overlay:", fill=(50, 46, 42), font=f_label)
    draw.rectangle([rx, my + 22, rx + right_w, my + body_h], fill=PAPER, outline=(170, 165, 155))
    # font-unit bounds over all dense points
    allpts = [pt for c in contours for pt in c.get("dense", [])]
    if allpts:
        minx = min(p[0] for p in allpts); maxx = max(p[0] for p in allpts)
        miny = min(p[1] for p in allpts); maxy = max(p[1] for p in allpts)
    else:
        minx = miny = 0.0; maxx = maxy = 1.0
    box_w, box_h = right_w - 24, body_h - 46
    s = min(box_w / max(maxx - minx, 1.0), box_h / max(maxy - miny, 1.0))
    ox0 = rx + (right_w - (maxx - minx) * s) / 2
    oy0 = my + 22 + (body_h - 22 - (maxy - miny) * s) / 2

    def to_px(pt):
        return (ox0 + (pt[0] - minx) * s, oy0 + (maxy - pt[1]) * s)

    # source mask underlay, stretched to the same font-bounds rect
    under = mask_rgb(src_mask, ink=(36, 31, 28)).resize(
        (max(1, int(round((maxx - minx) * s))), max(1, int(round((maxy - miny) * s)))),
        Image.Resampling.LANCZOS)
    # soften underlay toward paper
    under_arr = (np.array(under).astype(np.float32) * 0.45
                 + np.array(PAPER, dtype=np.float32) * 0.55).astype(np.uint8)
    canvas.paste(Image.fromarray(under_arr, "RGB"), (int(round(ox0)), int(round(oy0))))
    draw = ImageDraw.Draw(canvas)
    for cinfo in contours:
        for (a, b, c1, c2, straight) in cinfo.get("segments", []):
            if straight:
                pts_px = [to_px(a), to_px(b)]
                col = BLUE
            else:
                pts_px = [to_px(p) for p in cubic(a, c1, c2, b)]
                col = GREEN
            if len(pts_px) > 1:
                draw.line(pts_px, fill=col, width=3)
        for knot, is_corner in zip(cinfo.get("knots", []), cinfo.get("corner", [])):
            cx, cy = to_px(knot)
            if is_corner:
                r = 6
                draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=(255, 255, 255))
            else:
                r = 3
                draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255),
                             outline=(90, 90, 90))
    return canvas


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    chamfers = {}
    key_of = {}
    if os.path.exists(REPORT):
        rep = json.load(open(REPORT))["results"]
        for x in rep:
            chamfers[x["key"]] = x["chamfer_pct"]
    specs = glyph_specs()
    src_thumbs = []
    for panel_name, seg_dir, kind_label, key, is_upper in specs:
        case = "upper" if is_upper else "lower"
        rep_key = f"{case}/{key}"
        chamfer = chamfers.get(rep_key)
        panel = make_panel(panel_name, seg_dir, kind_label, key, is_upper, chamfer)
        out = os.path.join(OUT_DIR, f"{panel_name}.png")
        panel.save(out)
        print(f"wrote {out}")
        src_thumbs.append((panel_name, kind_label, chamfer, panel))

    # Contact sheet: source-mask thumbnails extracted from panel crops is
    # complex; instead re-render compact masks by cropping panel middle.
    # Simpler: rebuild thumbnails from debug masks via make_panel side info
    # is unavailable here, so reuse panel right? Use stored source masks:
    # (recompute quickly per glyph via trace debug)
    f_title = load_ui_font(16)
    f_small = load_ui_font(11)
    cols = 6
    cell_w, cell_h, lab_h = 300, 210, 34
    rows = (len(specs) + cols - 1) // cols
    sheet_w = cols * cell_w + 20
    sheet_h = 56 + rows * (cell_h + lab_h) + 16
    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, 0, sheet_w, 44], fill=(42, 40, 38))
    draw.text((12, 12), "Trace sources — all 45 traced glyphs "
              "(median = overlay of all occurrences; best = single crop)",
              fill=(245, 240, 230), font=f_title)
    for idx, (panel_name, seg_dir, kind_label, key, is_upper) in enumerate(specs):
        debug = {}
        if is_upper:
            trace(key, debug=debug)
        else:
            trace_lower(key, debug=debug)
        r, c = divmod(idx, cols)
        x = 10 + c * cell_w
        y = 56 + r * (cell_h + lab_h)
        draw.rectangle([x, y, x + cell_w - 10, y + cell_h], fill=PAPER, outline=(185, 180, 170))
        thumb = fit(mask_rgb(debug["mask"]), cell_w - 24, cell_h - 12)
        sheet.paste(thumb, (x + (cell_w - 10 - thumb.width) // 2,
                            y + (cell_h - thumb.height) // 2))
        draw = ImageDraw.Draw(sheet)
        case = "upper" if is_upper else "lower"
        ch = chamfers.get(f"{case}/{key}")
        label = f"{panel_name} [{kind_label}]" + (f" ch={ch}%" if ch is not None else "")
        draw.text((x + 2, y + cell_h + 4), label[:44], fill=(50, 46, 42), font=f_small)
    out = os.path.join(OUT_DIR, "contact-sheet.png")
    sheet.save(out)
    print(f"wrote {out} ({len(specs)} glyphs)")


if __name__ == "__main__":
    main()
