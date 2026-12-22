---
{"description": "Generate a beginner-friendly left-to-right PNG cooking card"}
---

Use the `cooking-card` skill (`skills/cooking-card/SKILL.md`) to turn the user's request into a beginner-friendly, left-to-right cooking card.

Before writing any SVG markup, read `skills/cooking-card/references/svg-spec.md` and `skills/cooking-card/references/svg-template.svg`, include all required header cells, thermal `<defs>` gradients, and pre-built `<symbol>` micro-icons, and validate the output with `python3 scripts/validate_svg.py <file.svg>` when available.

Follow the skill's PNG export and delivery steps.

Request: $ARGUMENTS
