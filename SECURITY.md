# Security Policy

## Supported Versions

Security fixes and SVG validator updates are applied to the `main` branch:

| Version / Branch | Supported |
| :--- | :--- |
| `main` | Yes |

## SVG checks

The validator checks common unsafe constructs. It is not a sanitizer. Review untrusted SVGs as text before opening them. The checks cover the following risks.

- **No active scripting**: `<script>` elements and inline `on*` event handler attributes are forbidden.
- **No embedded HTML or frames**: `<foreignObject>` and `<iframe>` elements are forbidden.
- **No external resource loading**: External `<image>` URLs, remote `url(...)` references, CSS `@import` rules, `@font-face` rules, and `<?xml-stylesheet?>` processing instructions are forbidden.
- **No executable URIs**: `javascript:` URIs are forbidden in any attribute or style value.
- **Local symbol & gradient refs only**: `<use>` and `fill="url(#...)"` references must resolve to local `<symbol>` or gradient IDs defined inside the document's `<defs>`.

## Reporting a Vulnerability

If you discover a validator bypass, unsafe SVG construct allowed by `scripts/validate_svg.py`, or packaging issue:

1. **Do not** open a public issue with exploit details before a fix is available.
2. Report privately via **GitHub Security Advisories** on this repository (or contact the repository maintainers privately).
3. Include a minimal reproduction file and the output of `python3 scripts/validate_svg.py <file.svg>`.
