# Fette Metropolis — digital revival experiment

A programmatically drawn revival (interpretation) of **Fette Metropolis**, the bold
wedge-serif display face shown on a 1928 specimen sheet of **Schriftgießerei
D. Stempel AG** (Frankfurt am Main · Leipzig · Wien · Budapest und Basel). The
specimen — the back page of *Die deutsche Zeitung* — lives in this repository at
[`content/post/fette-metropolis/`](../../../content/post/fette-metropolis/) and is
shown on the blog at
[schriftmuster.projektemacher.org/post/fette-metropolis](https://schriftmuster.projektemacher.org/post/fette-metropolis/).

Like Fritz Lang's film *Metropolis* (1927) the typeface belongs to the late-1920s
modern movement, but in its *fette* (black) cutting with sharp triangular wedge
serifs it is a display face of the "Latin" genre.

## Status

**Experiment.** All outlines are drawn programmatically (no tracing of the scan),
so the result is an interpretation of the style, not a faithful digitisation of
the original. Advances and sidebearings are derived from the drawn ink by a
spacing pass; basic kerning pairs are compiled to GPOS; the TTF is autohinted
with ttfautohint. There is no hand-tuned TrueType hinting and no faithful
digitisation of every glyph. Good for specimen pages, headlines and display use.

## Contents

| Path | Purpose |
| --- | --- |
| `scripts/build_ufo.py` | Generates `FetteMetropolis.ufo` from parametric primitives (wedge stems, annular bands, variable-width strokes, ovals) — the true "source of truth". Also derives spacing (sidebearings/advances from the drawn ink), the kern feature, and composed umlaut glyphs. |
| `FetteMetropolis.ufo` | The generated UFO 3 source — can also be opened/edited in a font editor (FontForge, RoboFont, Glyphs). |
| `scripts/build_oblique.py` | Derives `FetteMetropolis-Oblique.ufo`: shears every outline 8.5° around the baseline, decomposes components, re-spaces. Experimental oblique. |
| `scripts/compile.py` | Compiles both UFOs to TTF and OTF via `ufo2ft`, resolving overlapping contours; autohints the TTFs with ttfautohint (skippable via `SKIP_HINTING=1`). |
| `build/FetteMetropolis.ttf/.otf/.woff2` | Compiled regular style. |
| `build/FetteMetropolis-Oblique.ttf/.otf/.woff2` | Compiled oblique style. |
| `sample/index.html` | Self-contained type specimen page (loads the WOFF2/TTF from `../build/`, includes the oblique). |
| `build/proof.png` | Text proof rendered from the compiled TTF (Pillow/FreeType). |
| `build/qa-grid.png` | Isolated per-glyph QA grid (Pillow/FreeType). |
| `build/reference/` | Reference crops of the 1928 scan (headline, body text, company lines) used while drawing. |
| `back.jxl` | Local copy of the 1928 specimen scan (`content/post/fette-metropolis/back.jxl`) so segmentation and reference extraction are self-contained. |
| `scripts/segment.py` | Segments every Fette Metropolis letter from `back.jxl` into `segments/` using system `python3` (no venv). All image processing (`--deskew`, `--grayscale`, `--binarize`, `--denoise`, `--transparent`, `--detect-denoise`) is optional via CLI arguments. |
| `segments/` | Segmented full-resolution RGB letter crops from the 1928 specimen, grouped by case-safe glyph name (`upper/<LETTER>/`, `lower/<glyph>/`). |
| `scripts/compare.py` | Compares compiled `build/FetteMetropolis.ttf` glyphs against `segments/` using system `python3` (no venv), printing ranked metrics and rendering diff overlays into `build/compare/`. |
| `AGENTS.md` | Guide for LLMs / coding agents explaining how to run `scripts/compare.py`, read diff overlays & metrics, and iteratively refine glyph outlines. |
| `build/history/` | Timestamped/tagged proof and QA snapshots of every iteration (`make proof qa TAG=…`). |
| `OFL.txt` | License for the digital outlines. |

## Glyph coverage

Basic Latin A–Z, a–z, digits 0–9, standard punctuation
(`.,:;!?'"()[]-–—·*/&@#%+=<>`), German `Ä Ö Ü ä ö ü ß`, and `space`.
The regular is compiled from `FetteMetropolis.ufo`; the oblique is a sheared
derivative (`FetteMetropolis-Oblique.ufo`).

Design choices / deviations:

* `a` is drawn as a **double-story** a matching the specimen body text: bottom
  bowl ring, top arm band, right stem; the aperture stays open to the left.
* Accented capitals/lowercase are UFO components of the base glyph plus a
  `dieresis` / `dieresis.cap`.
* The `S` (and `s`) is drawn as a smooth variable-width stroke along a Catmull-Rom
  centerline — see `tapered_stroke()` in the build script.
* Spacing: advances/sidebearings are computed from the ink bounds per glyph class
  (`MARGIN_EXCEPTIONS` in the build script), not hand-tuned per glyph.
* Kerning: ~110 display pairs compiled from `KERN_PAIRS` into a GPOS kern feature.

## Building

Requires [uv](https://docs.astral.sh/uv/) (or any Python 3.12 + pip),
`woff2_compress` (Google woff2) and `make`. Hinting needs `ttfautohint-py`
(listed in `requirements.txt`; `SKIP_HINTING=1 make all` to skip).

```sh
make setup    # create .venv and install ufoLib2/ufo2ft/fontTools/ttfautohint-py
make all      # ufo → ttf/otf (+oblique) → woff2 → proof.png → qa-grid.png → reference crops
make proof qa TAG=step-foo   # snapshot proof/qa into build/history/
make sample   # after all: open the specimen page in a browser
make clean    # remove generated UFO and build directory
```

Individual steps: `make ufo`, `make font`, `make oblique`, `make woff2`,
`make proof`, `make qa`, `make reference`, `make segment` (pass optional flags via `SEGMENT_ARGS="--deskew --binarize"`), `make compare` (pass flags via `COMPARE_ARGS="--glyphs S,a,g --mode median"`).

## Provenance & license

* Original typeface: **Fette Metropolis**, D. Stempel AG, 1928 (shown in the
  repository's scanned specimen). Design long out of trademark/copyright
  protection as a typeface design; the scan itself documents a historical
  specimen.
* Digital outlines, build scripts and this revival: 2026,
  schriftmuster.projektemacher.org — licensed under the
  [SIL Open Font License 1.1](OFL.txt).
