# Pure-SVG Cooking Card Specification (Stoneware & Terracotta Culinary Print)

This document defines the strict pure-SVG layout, connected zero-gap geometry, typography, color, gradient, micro-icon, and tagging specification for generated cooking cards (`1080px` fixed width, dynamic height computed strictly from content). Check each generated card against the layout rules below and run the bundled SVG validator.

---

## 1. Prohibited Features & Document Rules

All cooking cards MUST be **pure SVG 1.1 / 2.0** (`xmlns="http://www.w3.org/2000/svg"`), valid UTF-8 XML 1.0, with **zero trailing whitespace** on any line.

Strictly **FORBID**:
- `<foreignObject>` elements or embedded HTML/XHTML
- `<script>` elements or inline event-handler attributes (`onload`, `onclick`, `onmouseover`, etc.)
- External `<image>` URLs (use pure SVG vector primitives only)
- `javascript:` URIs in any attribute (`href`, `xlink:href`, etc.)
- `@import`, external `@font-face` URLs, or external stylesheets/fonts

Always escape XML reserved characters inside SVG text nodes (`&amp;`, `&lt;`, `&gt;`).

Root `<svg>` element requirements:
- `xmlns="http://www.w3.org/2000/svg"`
- `viewBox="0 0 1080 <TOTAL_HEIGHT>"`
- `width="1080"`
- `height="<TOTAL_HEIGHT>"` (exact integer match with `viewBox` height)
- Full-bleed background `<rect x="0" y="0" width="1080" height="<TOTAL_HEIGHT>" fill="<CANVAS_BG>" data-role="canvas" />` (MUST NOT carry `data-role="cell"`).

---

## 2. Connected Zero-Gap Architectural Grid & Vertical Rhythm

- **Canvas Width:** `1080px`
- **Outer Padding:** `0px` on all four sides (`x` spans `0..1080`, `y` spans `0..TOTAL_HEIGHT`)
- **Inter-cell Gutters:** `0px` horizontal and vertical gutters — all adjacent cells share exact `x` and `y` edges
- **Cell Geometry:** `rx="0"`, zero drop shadows, zero rounded pill buttons, crisp architectural grid borders (`stroke-width="1"`, `shape-rendering="crispEdges"`)

### Vertical Stack Order (`TOTAL_HEIGHT` Computed Strictly from Content)

1. **Split Header Band (`y=0`, `height=88`, bottom `88`):**
   Four zero-gap adjacent `data-role="cell" data-cell-type="header"` rectangles summing to `1080px`:
   - **Left Title Cell (`x=0, y=0, w=588, h=88`):** `34px` bold uppercase title (`letter-spacing="1"`, e.g. `y=52`; max ~26 chars at `34px`, or scale to `26px–28px` for longer titles) + optional `11px` uppercase diet/subtitle line (`y=74`).
   - **`SERVES` Cell (`x=588, y=0, w=132, h=88`):** `11px` uppercase label (`y=28`) + `22px` bold value (`02`, `04`, `16 PCS`, etc. at `y=60`).
   - **`ACTIVE TIME` Cell (`x=720, y=0, w=156, h=88`):** `11px` uppercase label (`y=28`) + `22px` bold value (`25 MIN` at `y=58`) + optional `10px` total time line (`TOTAL: 8H 35M` at `y=76`) when passive soaking/chilling applies.
   - **`EQUIPMENT` Cell (`x=876, y=0, w=204, h=88`):** `11px` uppercase label (`y=28`) + `14px` bold 1–2 line equipment/heat source (`PRESSURE COOKER` / `&amp; GAS STOVE` at `y=50` + `dy="18"`).

2. **Optional `NIGHT BEFORE` Banner (`x=0, y=88, w=1080, h=44`):**
   - Included **ONLY** when soaking, marinating, fermenting, or overnight chilling is required.
   - Tagged `data-role="cell" data-cell-type="setup"`.
   - Overlaid with `fill="url(#grad-water)" data-role="overlay"` + `#icon-droplet` (or `#icon-moon` + `#icon-droplet`).
   - Shifts `SETUP` down to `y=132` and `grid_top` to `y=176`.
   - When omitted, `SETUP` sits directly at `y=88` and `grid_top` is `y=132`.

3. **`SETUP` Banner (`x=0, w=1080, h=44`):**
   - `y=88` (default) or `y=132` (when `NIGHT BEFORE` is present), tagged `data-role="cell" data-cell-type="setup"`.
   - Concise mise-en-place line (`SETUP:` bold accent label + `13px` instructions).

4. **Main Recipe Grid (`grid_top .. grid_bottom`, `72px` per row):**
   - `row_count * 72px` total grid height (`0px` vertical gaps, never add empty padding).
   - Every ingredient row (`h=72`) uses three fixed vertical baselines:
     - Number (`01`, `02`, `03`...): `11px` bold (`#6B635B` light / `#B8ABA0` dark) at `row_y + 19`
     - Line 1 (Primary ingredient + measurement): `16px` bold (`#1E1B18` light / `#F5EFE6` dark) at `row_y + 39`
     - Line 2 (Secondary prep or pairing): `13px` (`#4A443E` light / `#B8ABA0` dark) at `row_y + 58`

5. **Compact Footer Strip (`x=0, y=grid_bottom, w=1080, h=36`):**
   - `#EDE6D8` fill (Stoneware Print) or `#1C1815` (Cast-Iron Dark), tagged `data-role="cell" data-cell-type="footer"`.
   - `WATCH-OUT:` in accent bold (`#9A3412` light / `#FB923C` dark) + beginner watch-out tip (`12.5px`, baseline `footer_y + 23`).

6. **Total Canvas Height:**
   - `TOTAL_HEIGHT = grid_bottom + 36`

---

## 3. Connected Zero-Gap Column Presets (Summing to `1080px`)

### Preset A: 3-Column Standard

| Column | Role | `x` | `width` | Right Edge |
| :--- | :--- | ---: | ---: | ---: |
| Col 1 | Ingredients | `0` | `280` | `280` |
| Col 2 | Stage 1 | `280` | `370` | `650` |
| Col 3 | Final Cook / Serve | `650` | `430` | `1080` |

Sum check: `280 + 370 + 430 = 1080px`.

### Preset B: 4-Column Multi-Stage

| Column | Role | `x` | `width` | Right Edge |
| :--- | :--- | ---: | ---: | ---: |
| Col 1 | Ingredients | `0` | `280` | `280` |
| Col 2 | Stage 1 | `280` | `260` | `540` |
| Col 3 | Stage 2 | `540` | `260` | `800` |
| Col 4 | Final Cook / Serve | `800` | `280` | `1080` |

Sum check: `280 + 260 + 260 + 280 = 1080px`.

### Preset C: 5-Column Complex

| Column | Role | `x` | `width` | Right Edge |
| :--- | :--- | ---: | ---: | ---: |
| Col 1 | Ingredients | `0` | `260` | `260` |
| Col 2 | Stage 1 | `260` | `205` | `465` |
| Col 3 | Stage 2 | `465` | `205` | `670` |
| Col 4 | Stage 3 | `670` | `205` | `875` |
| Col 5 | Final Cook / Serve | `875` | `205` | `1080` |

Sum check: `260 + 205 + 205 + 205 + 205 = 1080px`.

---

## 4. Row Span Math & Pass-Throughs

Let ingredient rows be indexed `0 .. N - 1` (`N <= 14` max rows; `<= 5` columns):
- `row_top[i] = grid_top + i * 72`
- `row_bottom[i] = row_top[i] + 72`

1. **Merged Action Boxes:**
   Every action box spanning ingredient rows `start_row .. end_row` (inclusive) MUST satisfy:
   - `y = row_top[start_row]`
   - `height = (end_row - start_row + 1) * 72`

2. **Final Column Box:**
   - `y = grid_top`
   - `height = N * 72`

3. **Pass-Throughs:**
   Order ingredients chronologically so stage groups sit in contiguous rows. When an ingredient row skips an intermediate stage, leave that stage slot open over the base canvas and draw a horizontal dashed connector arrow (`data-role="connector"`, NEVER `data-role="cell"`) centered at `row_top[i] + 36`.

---

## 5. Tagging Contract for Automated Validation (`validate_svg.py`)

### Structural Cells (`data-role="cell"`)

Every structural container `<rect>` MUST carry `data-role="cell"` and `data-cell-type="<type>"` (`header`, `setup`, `ingredient`, `action`, `final`, `footer`):
- **Zero Overlap:** No two `data-role="cell"` rectangles may overlap (`overlap_x > 1` and `overlap_y > 1`). Shared `1px` edges at exact boundaries have `0px` overlap.
- **Canvas Bounds:** Every cell MUST lie within `0 <= x`, `x + width <= 1080`, `0 <= y`, `y + height <= TOTAL_HEIGHT`.
- **Span Integrity:** Action and final cells MUST align exactly to `row_top` and `row_bottom` boundaries.

### Non-Cell Elements

- Canvas background `<rect>`: `data-role="canvas"`
- Directional thermal/state gradient overlay `<rect>`: `data-role="overlay"` (placed directly above its base cell `<rect>`, `stroke="none"`, NEVER tagged `data-role="cell"`)
- Pass-through arrows / dividers: `data-role="connector"` or `data-role="divider"`
- Micro-icons: `<use href="#icon-..." x="..." y="..." width="15" height="15" color="..." />`

### Cell Grouping & Text Containment

Wrap each cell `<rect data-role="cell">` and its overlay, icon, and `<text>` children inside its own `<g>` container.
Every `<text>` line inside a cell MUST satisfy:
- Horizontal bounds: `(cell_x + 8 .. cell_x + cell_width - 8)` accounting for `text-anchor`
- Vertical baseline bounds: `cell_y + 10 <= baseline_y <= cell_y + cell_height - 6`

---

## 6. Typography, Line Wrapping & Anti-Overflow Math

### Font Stack

Use system sans-serif fonts only (no external font imports):
```text
Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif
```

### Width Estimation Formula

```text
len(line) * font_size * 0.58 <= cell_width - 16
```
And every resolved line span `[left_x, right_x]` MUST remain inside `[cell_x + 8, cell_x + cell_width - 8]`.

### Manual `<tspan>` Wrapping & Safe Character Limits

Wrap multi-line content explicitly with `<tspan x="..." dy="...">` (with `dy="0"` on the first `<tspan>`). When placing a `15x15` micro-icon at `x = cell_text_left`, shift the title `<text>` by **`+20px`** (`text_x = cell_text_left + 20`), reducing available line width on that line by `20px`.

| Cell / Width | Font / Role | Max Chars / Line | Notes |
| :--- | :--- | ---: | :--- |
| Header Title (`588px`) | `34px` bold uppercase | **26 chars** | Scale to `26px–28px` if title is longer |
| Header Equipment (`204px`) | `14px` bold | **21 chars** | Wrap onto 2 lines via `<tspan>` |
| Ingredient (`280px`) | `16px` bold / `13px` prep | **26** / **32 chars** | 3-col & 4-col presets |
| Ingredient (`260px`) | `16px` bold / `13px` prep | **24** / **30 chars** | 5-col preset |
| Action / Final (`430px`) | `13px` body (`14px` icon title) | **50** / **45 chars** | 3-col Final |
| Action (`370px`) | `13px` body (`14px` icon title) | **42** / **38 chars** | 3-col Stage 1 |
| Action / Final (`280px`) | `13px` body (`14px` icon title) | **32** / **27 chars** | 4-col Final |
| Action (`260px`) | `13px` body (`14px` icon title) | **29** / **25 chars** | 4-col Stage 1 & Stage 2 |
| Action / Final (`205px`) | `13px` body (`14px` icon title) | **22** / **19 chars** | 5-col Stage & Final |
| Setup / Night Before (`1080px`) | `13px` | **115 chars** | Single crisp line after label/icons |
| Footer Watch-Out (`1080px`) | `12.5px` | **120 chars** | Single crisp line after `WATCH-OUT:` |

### Action Cell 4-Part Anatomy

1. **Icon + Stage/Verb Title:** `14px` bold (`#9A3412` / `#0284C7` / `#0F766E` print; `#FB923C` / `#38BDF8` / `#2DD4BF` dark) at `cell_text_left + 20` beside `15x15` `<use href="#icon-..." />`.
2. **Heat / Time / Appliance Cue:** `12px` bold (`#C2410C` / `#0284C7` / `#0F766E`).
3. **Clear Instruction:** `13px` primary text wrapped via `<tspan x="..." dy="18">`.
4. **Sensory "Done when:" Cue:** `12px` italic (`#575049` light / `#B8ABA0` dark).

For single-row (`72px`) action cells, keep 3 tight baselines (`row_y + 23`, `row_y + 42`, `row_y + 60`) combining Verb + Heat/Time cue on line 1, a concise 1-line instruction on line 2, and the sensory Done cue on line 3.

---

## 7. Color Palettes

### Default — Stoneware & Terracotta Print

| Token | Hex | Usage |
| :--- | :--- | :--- |
| Canvas / Cell Base | `#F6F1E7` | Full canvas background and all standard cells |
| Footer Fill | `#EDE6D8` | `36px` bottom watch-out strip |
| Hairline Border Stroke | `#1E1B18` | `stroke-width="1"`, `rx="0"`, `shape-rendering="crispEdges"` |
| Primary Text | `#1E1B18` | Titles, values, primary ingredients, instructions |
| Secondary / Prep Text | `#4A443E` | Secondary prep notes, neutral icons |
| Muted Sensory Cue Text | `#575049` | Italic `Done when:` cues |
| Micro Label / Row Num | `#6B635B` | Uppercase metadata headers and `01`, `02`... numbers |
| Terracotta Accent | `#9A3412` / `#C2410C` | Heat verbs, heat/time cues, `SETUP:` & `WATCH-OUT:` labels |
| Water / Soak Accent | `#0F766E` | Soaking, hydration, steam titles & icons |
| Cool Accent | `#0284C7` | Cooling, resting, chilling titles & icons |

### Secondary — Cast-Iron & Copper Dark (ONLY when user requests `"dark mode"`)

| Token | Hex | Usage |
| :--- | :--- | :--- |
| Canvas / Cell Base | `#141210` | Full canvas background and all standard cells |
| Footer Fill | `#1C1815` | `36px` bottom watch-out strip |
| Hairline Border Stroke | `#4A3B32` | `stroke-width="1"`, `rx="0"`, `shape-rendering="crispEdges"` |
| Primary Text | `#F5EFE6` | Titles, values, primary ingredients, instructions |
| Secondary Text | `#B8ABA0` | Prep notes, labels, row numbers, sensory cues |
| Copper Accent | `#FB923C` / `#F59E0B` | Heat verbs, cues, `WATCH-OUT:` label |
| Water Accent | `#2DD4BF` | Soaking, hydration, steam accents |
| Cool Accent | `#38BDF8` | Cooling, resting, chilling accents |

---

## 8. Exact `<defs>` Gradients & Micro-Icons

### Directional Thermal & State Gradients

Peak `stop-opacity` MUST stay `<= 0.55` (`0.20 / 0.46 / 0.24` in Stoneware Print; `0.18–0.28` in Cast-Iron Dark). Neutral dry/prep cells (`Whisk`, `Chop`, `Fold`, `Plate`) stay flat `#F6F1E7` (or `#141210` dark) with **no** gradient overlay.

| Gradient ID | Direction (`x1,y1 -> x2,y2`) | Stoneware Print Stops | Usage |
| :--- | :--- | :--- | :--- |
| `#grad-water` | `0%,0% -> 100%,0%` | `#14B8A6` (`0.20`) -> `#06B6D4` (`0.08`) -> `#06B6D4` (`0.00`) | Aqua wash: overnight soak, boil/simmer, hydrate |
| `#grad-heat` | `0%,100% -> 0%,0%` | `#C2410C` (`0.46`) -> `#EA580C` (`0.18`) -> `#F59E0B` (`0.02`) | Terracotta/saffron wash: flame, sauté, roast, pressure cook, bake |
| `#grad-cool` | `0%,0% -> 0%,100%` | `#0284C7` (`0.24`) -> `#38BDF8` (`0.08`) -> `#38BDF8` (`0.00`) | Glacial blue wash: chill, freeze, cool down, rest |

### Pre-Built `24x24` Single-Stroke `<symbol>` Icons

Define `#icon-droplet`, `#icon-flame`, `#icon-cooker`, `#icon-snowflake`, `#icon-moon`, and `#icon-bowl` inside `<defs>` (`viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"`). Reference strictly via `<use href="#icon-..." x="..." y="..." width="15" height="15" color="..." />` (no freehand clipart inside cells).

---

## 9. Worked Geometry Walkthrough (Matches `svg-template.svg`)

For a **3-Column Standard** card (`280 | 370 | 430`) with **1 `SETUP` Banner** and **3 Ingredient Rows (`72px` each)**:
- **Header (`y=0, h=88`):** `x=0 w=588`, `x=588 w=132`, `x=720 w=156`, `x=876 w=204`
- **`SETUP` Banner:** `x=0, y=88, w=1080, h=44` (bottom `132`)
- **Grid (`y=132..348`):**
  - Row `01`: `y=132, h=72` (bottom `204`)
  - Row `02`: `y=204, h=72` (bottom `276`)
  - Row `03`: `y=276, h=72` (bottom `348`)
  - Stage 1 (`x=280, w=370`): Rows `01–02` `y=132, h=144` (`#grad-heat` + `#icon-flame`); Row `03` `y=276, h=72` (flat `#F6F1E7` + `#icon-bowl`)
  - Final (`x=650, w=430`): Rows `01–03` `y=132, h=216` (`#grad-cool` + `#icon-snowflake`)
- **Footer:** `x=0, y=348, w=1080, h=36` (bottom `384`)
- **Total Height:** `viewBox="0 0 1080 384"`
