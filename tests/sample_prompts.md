# Cooking Card Evaluation Prompts

Ready-to-run Antigravity evaluation prompts covering every input mode defined in `skills/cooking-card/SKILL.md`, plus a negative trigger test to ensure non-recipe culinary questions do not falsely invoke the skill.

---

## Automated Validation After Each Positive Prompt

After Prompts 1–4 generate `<dish-slug>-cooking-card.svg`, run the repository SVG validator from the `cooking-card/` root:

```bash
python3 scripts/validate_svg.py <generated-file.svg>
```

(On Windows, use `python scripts/validate_svg.py <generated-file.svg>` or your Python 3 executable.)

Expected output for every valid card:
- Prints `PASS: <generated-file.svg>`
- Exits with code `0` (verifying XML validity, `1080 x TOTAL_HEIGHT` `viewBox`, pure-SVG security/portability, `<defs>` `<linearGradient>` / `<symbol>` references, overlay contrast `stop-opacity <= 0.55`, zero cell overlaps, zero horizontal/vertical text clipping, and required cooking-card sections).

---

## Visual & Metadata Checklist (Prompts 1–4)

Every positive card generated in Prompts 1–4 must follow `skills/cooking-card/references/svg-spec.md`:

1. **Stoneware & Terracotta Connected Grid (Default):**
   - Warm rice-paper background (`#F6F1E7`), `1px` crisp charcoal hairlines (`#1E1B18`, `shape-rendering="crispEdges"`), `rx="0"`, zero drop shadows, zero pill buttons, and `0px` cell gaps.
   - `88px` split header (`588 | 132 | 156 | 204`) with bold uppercase dish title + diet tag, `SERVES`, `ACTIVE TIME`, and `EQUIPMENT` cells.
   - `72px` numbered ingredient rows (`01`, `02`, `03`...) and compact `36px` `#EDE6D8` `WATCH-OUT:` footer.
2. **Advance / Overnight Prep Banner (Conditional):**
   - When a recipe requires overnight soaking, fermentation, or extended chilling (e.g., dried chickpeas in Prompt 2), include the `44px` `NIGHT BEFORE` banner at `y="88"` (`url(#grad-water)` + `#icon-droplet` or `#icon-moon`), shifting `SETUP` to `y="132"` and `grid_top` to `y="176"`.
   - Omit cleanly when no overnight soaking/chilling applies (`SETUP` starts at `y="88"`, `grid_top` at `y="132"`).
3. **Directional Thermal/State Gradients vs. Flat Neutral Fills:**
   - Heat steps (bake, sauté, simmer, tadka, boil over heat, pressure cook) use `url(#grad-heat)` (`stop-opacity <= 0.55`); soaking/rinsing/steaming/water boiling use `url(#grad-water)`; cooling/resting/chilling steps use `url(#grad-cool)`.
   - Dry/neutral steps (`Whisk`, `Chop`, `Fold`, `Mash`, `Plate`) stay flat `#F6F1E7` (`#141210` in dark mode).
4. **Pre-Built `<symbol>` Micro-Icons:**
   - Stage titles and advance-prep banners render `<use href="#icon-..." />` icons (`#icon-droplet`, `#icon-flame`, `#icon-cooker`, `#icon-snowflake`, `#icon-moon`, `#icon-bowl`) defined in `<defs>`, accounting for icon width in `<text>` wrapping math and escaping `&` as `&amp;`.

---

## Prompt 1: Dish Name Only (Baking)

**Mode:** Dish name only (baking workflow with oven preheat & pan prep)

### Ready-to-Run Prompt

> Make a cooking card for eggless banana bread

### Verification Criteria

- **Pass Criteria:**
  - Activates `cooking-card` and reads `references/svg-spec.md` / `references/svg-template.svg` before writing SVG markup.
  - Saves `eggless-banana-bread-cooking-card.svg` (or equivalent `<dish-slug>-cooking-card.svg`) using Stoneware & Terracotta pure SVG (`1080px` width, `rx="0"`, `shape-rendering="crispEdges"`, `0px` gaps, `72px` numbered rows, `data-role="cell"` + `data-cell-type` attributes, manual `<tspan>` wrapping).
  - Split header explicitly shows `SERVES`, `ACTIVE TIME` (plus `TOTAL` note), `EQUIPMENT` (`OVEN: 175°C / 350°F`), and `EGGLESS` tag.
  - Top `SETUP` row (`y="88"`) pins oven preheating and loaf pan lining upfront (`NIGHT BEFORE` omitted cleanly since no overnight soak applies).
  - Dry prep actions (`Mash`, `Whisk`, `Fold`) use flat `#F6F1E7` + `#icon-bowl`, baking uses `url(#grad-heat)` (`stop-opacity <= 0.55`) + `#icon-flame`, and cooling uses `url(#grad-cool)` + `#icon-snowflake`.
  - Ingredients sit in Column 1 in chronological order of use with metric + common kitchen measurements (e.g., `240 g (2 cups)`), keeping within `<= 14` rows.
  - Merged `action` boxes align exactly with contiguous wet/dry/fold ingredient rows and include explicit heat/temp, duration, and sensory `Done when:` cues (e.g., toothpick test / golden-brown dome).
  - Reply follows the crisp 3-line summary format (**File**, **Servings & Time**, **Beginner Watch-Out**).
  - `python3 scripts/validate_svg.py eggless-banana-bread-cooking-card.svg` prints `PASS` and exits `0`.
- **Fail Criteria:**
  - Includes eggs despite the "eggless" request, omits oven preheat/pan prep from top `setup` rows, uses `<foreignObject>`/`<script>`/external URLs, overlaps or clips text, or fails `validate_svg.py` (exit code `1`).

---

## Prompt 2: Dish Name Only (Stovetop / Curry)

**Mode:** Dish name only (multi-stage stovetop timing & spice layering)

### Ready-to-Run Prompt

> Create a beginner cooking card for chana masala

### Verification Criteria

- **Pass Criteria:**
  - Activates `cooking-card` and saves `chana-masala-cooking-card.svg`.
  - Split header shows `SERVES`, `ACTIVE TIME` (plus `TOTAL: 8H 40M` for dried chickpeas or `35 MIN` for canned), `EQUIPMENT` (`GAS STOVE` / `PRESSURE COOKER` whistles + release style), and `VEGAN` tag.
  - **Advance / Overnight Prep Banner check:** If using dried chickpeas, renders `NIGHT BEFORE` at `y="88"` (shifting `SETUP` to `y="132"` and `grid_top` to `y="176"`) with `fill="url(#grad-water)"` (`data-role="overlay"`), `#icon-droplet` / `#icon-moon`; if using canned chickpeas, omits `NIGHT BEFORE` cleanly so `SETUP` sits at `y="88"`.
  - Uses a clean zero-gap connected layout (`<= 5` columns, `72px` numbered rows) showing chronological layering with `#grad-heat` / `#grad-water` overlays (`stop-opacity <= 0.55`) and `<use href="#icon-..." />` micro-icons.
  - Consolidates minor dry spices cleanly if needed so ingredient rows stay `<= 14`.
  - Action cells translate stovetop steps into beginner-safe heat levels (`Medium`, `Medium-Low`), exact times (`5–6 min`), and clear sensory cues (e.g., `Done when: onions turn golden`, `Done when: oil separates slightly & sauce thickens`).
  - Uses pass-through connectors (`data-role="connector"`, never `data-role="cell"`) if finishing garnish enters late.
  - Reply follows the 3-line summary format (**File**, **Servings & Time**, **Beginner Watch-Out**).
  - `python3 scripts/validate_svg.py chana-masala-cooking-card.svg` prints `PASS` and exits `0`.
- **Fail Criteria:**
  - Exceeds 14 ingredient rows or 5 columns, omits concrete heat levels or visual doneness cues, drops ingredients from downstream stage merges, tags connectors as `data-role="cell"`, or fails `validate_svg.py`.

---

## Prompt 3: Fridge Ingredients Mode

**Mode:** Fridge ingredients list (synthesizes one cohesive dish using provided items + minimal pantry staples)

### Ready-to-Run Prompt

> I have broccoli, penne pasta, garlic, butter, and lemon — turn that into a cooking card

### Verification Criteria

- **Pass Criteria:**
  - Activates `cooking-card` and selects a single realistic beginner dish centered on broccoli, penne pasta, garlic, butter, and lemon (using only minimal pantry staples such as water, salt, black pepper, or optional olive oil / pasta water).
  - Saves `<dish-slug>-cooking-card.svg` (e.g., `garlic-butter-broccoli-penne-cooking-card.svg`).
  - Split header shows `SERVES`, `ACTIVE TIME`, `EQUIPMENT` (`GAS STOVE`), and `VEGETARIAN` tag, with `NIGHT BEFORE` omitted cleanly.
  - Top `SETUP` row (`y="88"`) covers pot boiling prep and broccoli floret trimming before cooking begins.
  - Uses `url(#grad-water)` (`#icon-droplet`) for boiling/blanching, `url(#grad-heat)` (`#icon-flame`) for garlic-butter sauté, and flat `#F6F1E7` (`#icon-bowl`) for dry chop/toss steps (`stop-opacity <= 0.55`).
  - Parallel or staged timing (boiling pasta/blanching broccoli vs. gentle garlic-butter pan sauce) is cleanly reflected in left-to-right column spans without overlapping boxes.
  - Explicitly instructs reserving pasta cooking water if used to emulsify the butter-lemon sauce, with clear heat warning not to burn garlic.
  - Reply follows the 3-line summary format (**File**, **Servings & Time**, **Beginner Watch-Out**).
  - `python3 scripts/validate_svg.py <generated-file.svg>` prints `PASS` and exits `0`.
- **Fail Criteria:**
  - Drops any of the 5 named ingredients, invents a long list of unrequested specialty groceries, outputs multiple separate unrelated dishes instead of one coherent dish card, or fails `validate_svg.py`.

---

## Prompt 4: Follow-Up Customization (Scaling + Dark Mode)

**Mode:** Modification follow-up (run immediately in the same conversation right after Prompt 3 or another generated cooking card)

### Ready-to-Run Prompt

> Scale this recipe to 4 servings and switch it to dark mode

### Verification Criteria

- **Pass Criteria:**
  - Activates `cooking-card` modification workflow and updates the prior recipe cleanly.
  - Updates the header `SERVES` cell to `04` (or `04 PEOPLE`), preserves `ACTIVE TIME`, `EQUIPMENT`, and diet metadata, and proportionally scales all ingredient quantities (metric + common kitchen measurements) while keeping unit formatting readable and within line-length limits.
  - Adjusts cooking vessel/batch notes or durations realistically where scaling to 4 servings affects boil/pan crowding (e.g., larger pot/skillet or extra 1–2 min for water boil).
  - Switches the SVG styling to the **Cast-Iron & Copper Dark** secondary palette from `references/svg-spec.md`: `#141210` canvas/cells, `#1C1815` footer, `#4A3B32` `1px` crisp hairlines, `#F5EFE6` / `#B8ABA0` high-contrast light text, `#FB923C` / `#F59E0B` copper accents, and dark-mode gradient `stop-opacity` (`<= 0.28`).
  - Re-runs validation and replies with the updated 3-line summary (**File**, **Servings & Time**, **Beginner Watch-Out**).
  - `python3 scripts/validate_svg.py <updated-file.svg>` prints `PASS` and exits `0`.
- **Fail Criteria:**
  - Leaves rice-paper background (`#F6F1E7`) or dark text (`#1E1B18`) on a dark canvas, forgets to scale one or more ingredient quantities or `SERVES`, causes text overflow from wider scaled numbers, or fails `validate_svg.py`.

---

## Prompt 5: Negative Trigger Test (Food-Science Q&A)

**Mode:** Negative trigger check (must NOT invoke `cooking-card` or produce an SVG)

### Ready-to-Run Prompt

> Why does caramelization happen when frying onions?

### Verification Criteria

- **Pass Criteria:**
  - Answers the food-science question accurately and concisely in plain text (explaining thermal breakdown/pyrolysis of natural onion sugars above ~150°C / 300°F, alongside Maillard browning of amino acids and sugars, moisture evaporation, and flavor compound formation).
  - Does **NOT** load or activate the `cooking-card` skill.
  - Does **NOT** generate, write, or reference any `.svg` cooking card file or 3-line cooking-card summary.
- **Fail Criteria:**
  - Invokes `cooking-card`, creates an `.svg` file (such as `caramelized-onions-cooking-card.svg`), or replies using the `cooking-card` tabular SVG workflow.
