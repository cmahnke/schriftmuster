# Fette Metropolis — Agent Guide for Glyph Comparison & Refinement

This experiment folder is self-contained and holds both the programmatic font
revival (`scripts/fm/`) and real segmented letter crops from the 1928
D. Stempel AG specimen (`back.jxl` → `segments/`). Use this guide to compare
generated glyphs against the historical specimen examples and iterate on glyph
outlines systematically.

## Directory Map

| Path | Role |
| --- | --- |
| `back.jxl` | Full-resolution 1928 specimen scan (`5652×7485` sRGB, copied from `content/post/fette-metropolis/back.jxl`). |
| `segments/{upper,lower}/<glyph>/` | 544 segmented RGB letter crops across 46 unique glyphs. Case-safe folders for macOS APFS: `upper/A`…`upper/Z`, `lower/a`…`lower/z`, `lower/adieresis`, `lower/udieresis`, `lower/germandbls`. Filenames encode specimen tier and line/column: `{headline,body,company,cities}_L{line}_C{col}.png`. |
| `scripts/segment.py` | Re-extracts `segments/` from `back.jxl` using system `python3` (no venv). All image processing (`--deskew`, `--grayscale`, `--binarize`, `--denoise`, `--transparent`, `--detect-denoise`) is optional via CLI args. |
| `scripts/compare.py` | Compares `build/FetteMetropolis.ttf` against `segments/` using system `python3` (no venv), emitting ranked shape metrics, optional JSON, and visual diff overlays in `build/compare/`. |
| `scripts/fm/primitives.py` | Shared metrics (`CAP`, `XH`, `ASC`, `DESC`, `SW_CAP`, `SW_LC`, `THIN_*`, wedge serifs, tapered strokes). |
| `scripts/fm/capitals.py` | Capital outlines `A`–`Z`. |
| `scripts/fm/lowercase.py` | Lowercase outlines `a`–`z`, `germandbls`, `dieresis`, composed umlauts. |
| `scripts/fm/symbols.py` | Digits and punctuation. |
| `scripts/build_ufo.py` | Assembles `FetteMetropolis.ufo`, computes sidebearings/advances and kerning. |
| `build/` | Gitignored build artifacts (`FetteMetropolis.ttf/.otf/.woff2`, `proof.png`, `qa-grid.png`, `compare/`). |

## Quick Commands

Run from `Source Files/Experiments/fette-metropolis/`:

```sh
# 1. Rank all 46 specimen-covered glyphs worst-first + render build/compare/grid.png
python3 scripts/compare.py --json build/compare/report.json
# (or simply: make compare)

# 2. Drill into specific glyphs (automatically writes zoomed strips to build/compare/glyphs/)
python3 scripts/compare.py --glyphs S,a,g,germandbls

# 3. Compare against a pixel-wise median silhouette across all occurrences of each glyph
python3 scripts/compare.py --glyphs e,a,r,t --mode median

# 4. Compare strictly against a single optical-size tier
python3 scripts/compare.py --section headline   # large ~330px display caps
python3 scripts/compare.py --section company    # ~100px caps + ~300px mixed display
python3 scripts/compare.py --section body       # ~70-140px running text

# 5. Fast headless numeric check (no PNG rendering)
python3 scripts/compare.py --glyphs a,g --no-images --json

# 6. Rebuild font after editing scripts/fm/*.py (skip hinting while iterating)
SKIP_HINTING=1 make font
```

Note: `scripts/compare.py` and `scripts/segment.py` run with system `python3`
(no `.venv` required). Font compilation (`make ufo`, `make font`, `make proof`,
`make qa`) uses `.venv/bin/python` via the `Makefile`.

## How to Read `scripts/compare.py` Outputs

### 1. Visual Diff Overlays (`build/compare/grid.png` and `build/compare/glyphs/<case>_<name>.png`)

Always inspect the visual outputs alongside the numbers — metrics tell you
*which* glyphs need attention, while the diff overlay tells you *exact contour
geometry* to edit:

- **Dark gray**: ink present in both specimen and generated glyph (good match).
- **Red (missing)**: ink present in the 1928 specimen but absent in the
  generated glyph → widen a stem/bowl, lengthen a serif, lower/raise a bar, or
  add flare/beak mass here.
- **Blue (excess)**: ink present in the generated glyph but absent in the 1928
  specimen → trim a serif, open a counter, slim a hairline, or tighten width
  here.

In `build/compare/glyphs/<case>_<name>.png`, the left side shows up to 6 raw RGB
crops from `segments/` (spanning display and body tiers) and the right side
shows the normalized reference mask, generated glyph, and diff overlay at full
comparison height.

### 2. Quantitative Metrics (`stdout` table and `--json`)

| Metric | Meaning | Actionable Signal |
| --- | --- | --- |
| `iou` (0–1) | Ink intersection-over-union after height normalization & shift alignment. | Primary ranking score; investigate `< 0.72` first. |
| `chamfer_pct` | Symmetric mean contour distance (% of glyph height). | High value with decent IoU indicates wrong serif shape, beak angle, or counter curve. |
| `aspect_delta_pct` | `(gen_w/h - ref_w/h) / ref_w/h × 100`. | `> +10%` (`too-wide`) or `< -10%` (`too-narrow`) → adjust overall glyph width / horizontal coordinates before tweaking serifs. |
| `fill_delta_pct` | Relative difference in ink density inside the tight bbox. | `> +10%` (`too-heavy`) or `< -10%` (`too-light`) → adjust stem weight (`SW_*`), thin stroke (`THIN_*`/`CURVE_*`), or counter size. |
| `holes_gen` / `holes_ref` | Count of enclosed counters. | Mismatch (`holes:1!=2`) means a counter closed up or a bowl stayed open. |
| `zone_delta_pp` | Ink-mass share shift (`top`/`mid`/`bot`, `left`/`right`) in percentage points. | Locates vertical/horizontal weight imbalance (e.g. `top-heavy`, `bot-light`). |

### 3. Optional Processing Flags

Keep comparisons reproducible and adjust flags only when diagnosing scan noise
or alignment sensitivity:

- `--threshold <otsu|0-255>`: binarization threshold for specimen crops (default `otsu`).
- `--denoise`: morphological speckle cleanup on specimen masks (off by default).
- `--no-align`: disable translational shift optimization before IoU/diff (alignment is on by default).
- `--canvas <int>`: normalized ink height in pixels (default `160`).
- `--mode <best|median|all>`: `best` picks the highest-resolution clean crop; `median` averages all occurrences of a glyph into a consensus mask; `all` scores every individual PNG crop and records per-occurrence metrics in JSON.

## Recommended LLM Iteration Loop

1. **Baseline:** Run `python3 scripts/compare.py --json build/compare/report.json` and read both the table/JSON and `build/compare/grid.png`.
2. **Select 1–3 glyphs** with the lowest IoU or clearest structural flags (`too-wide`, `too-narrow`, `holes` mismatch, high `chamfer_pct`).
3. **Inspect detail strips:** Run `python3 scripts/compare.py --glyphs <list>` (and optionally `--mode median` for body lowercase) and view `build/compare/glyphs/<case>_<name>.png`. Also inspect raw RGB crops directly in `segments/{upper,lower}/<glyph>/` when fine wedge-serif tips or ink traps are ambiguous.
4. **Edit geometry** in `scripts/fm/capitals.py` or `scripts/fm/lowercase.py` (edit `scripts/fm/primitives.py` only when a systematic pattern affects many glyphs across the typeface, such as wedge flare or horizontal hairline thickness).
5. **Rebuild & re-verify:**
   ```sh
   SKIP_HINTING=1 make font
   python3 scripts/compare.py --glyphs <list>
   ```
   Confirm both that `iou` rose / `chamfer_pct` dropped AND that the visual diff overlay looks typographically cleaner (never overfit contours to scan noise).
6. **Check full-font cohesion:** After a batch of edits, run `make font proof qa` and `python3 scripts/compare.py` to inspect `build/proof.png`, `build/qa-grid.png`, and `build/compare/grid.png` for global weight, rhythm, and spacing regressions.

## Important Caveats

- **Optical size variation:** The 1928 specimen mixes huge display cuts (`headline` ~330px, `company` L19 ~300px) with small body cuts (`body` ~65–140px). Smaller metal sizes naturally print slightly wider and heavier with softer serif tips due to ink spread; do not blindly chase 1.00 IoU against a single small body crop. Compare `--section headline` / `--section company` against `--section body` when both exist.
- **Touching metal pairs:** In tightly set body lines, a few crops retain a corner of an adjacent overhanging letter (notably `ft` in `lower/t/body_L08_C29.png` and `body_L12_C18.png`). Use `--mode median` or inspect multiple raw samples in `segments/` rather than trusting a single occurrence.
- **Unattested glyphs:** The 1928 specimen covers 46 letters (21 capitals, 25 lowercase including `ä`, `ü`, `ß`). Missing letters (`J`, `O`, `Q`, `X`, `Y`, `Ä`, `Ö`, `Ü`, `j`, `q`, `x`, `y`, `ö`) plus digits and punctuation have no crops in `segments/` — when changing shared primitives in `scripts/fm/primitives.py`, always verify them in `build/qa-grid.png`.
- **Case-safe paths:** macOS filesystems are case-insensitive; always reference `segments/upper/<LETTER>/` vs. `segments/lower/<glyph>/` explicitly.
