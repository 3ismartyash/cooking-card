#!/usr/bin/env python3
"""Unit tests for validate_svg.py and sync_skills.py."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import sync_skills  # noqa: E402
import validate_svg  # noqa: E402


def _build_valid_svg(
    *,
    svg_attrs: str = 'viewBox="0 0 1080 436" width="1080" height="436"',
    extra_defs: str = "",
    extra_body: str = "",
    header_block: str | None = None,
    setup_block: str | None = None,
    ingredients_block: str | None = None,
    actions_block: str | None = None,
    final_block: str | None = None,
) -> str:
    """Construct a minimal valid pure-SVG cooking card for targeted mutation tests."""
    header = (
        header_block
        if header_block is not None
        else """
  <g id="section-header">
    <rect x="24" y="24" width="1032" height="84" rx="6"
          data-role="cell" data-cell-type="header" />
    <text x="42" y="55" font-size="24">
      <tspan x="42" dy="0">Test Recipe Card</tspan>
    </text>
    <text x="1038" y="53" text-anchor="end" font-size="13">
      <tspan x="1038" dy="0">Quick Dinner</tspan>
    </text>
  </g>"""
    )

    setup = (
        setup_block
        if setup_block is not None
        else """
  <g id="section-setup-0">
    <rect x="24" y="116" width="1032" height="44" rx="6"
          data-role="cell" data-cell-type="setup" />
    <text x="42" y="142" font-size="13">
      <tspan x="42" dy="0">SETUP: Preheat pan over medium heat.</tspan>
    </text>
  </g>"""
    )

    ingredients = (
        ingredients_block
        if ingredients_block is not None
        else """
  <g id="cell-ingredient-0">
    <rect x="24" y="168" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="191" font-size="14">
      <tspan x="40" dy="0">1. Olive oil</tspan>
      <tspan x="40" dy="18" font-size="12">15 ml (1 tbsp)</tspan>
    </text>
  </g>
  <g id="cell-ingredient-1">
    <rect x="24" y="232" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="255" font-size="14">
      <tspan x="40" dy="0">2. Garlic</tspan>
      <tspan x="40" dy="18" font-size="12">3 cloves · minced</tspan>
    </text>
  </g>
  <g id="cell-ingredient-2">
    <rect x="24" y="296" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="319" font-size="14">
      <tspan x="40" dy="0">3. Parsley</tspan>
      <tspan x="40" dy="18" font-size="12">15 g · chopped</tspan>
    </text>
  </g>"""
    )

    actions = (
        actions_block
        if actions_block is not None
        else """
  <g id="cell-action-1">
    <rect x="302" y="168" width="492" height="184" rx="6"
          data-role="cell" data-cell-type="action" />
    <text x="318" y="210" font-size="14">
      <tspan x="318" dy="0">STAGE 1 · SAUTE</tspan>
      <tspan x="318" dy="20" font-size="13">Warm oil and garlic gently.</tspan>
    </text>
  </g>"""
    )

    final = (
        final_block
        if final_block is not None
        else """
  <g id="cell-final">
    <rect x="802" y="168" width="254" height="184" rx="6"
          data-role="cell" data-cell-type="final" />
    <text x="818" y="210" font-size="14">
      <tspan x="818" dy="0">FINAL · SERVE</tspan>
      <tspan x="818" dy="20" font-size="13">Top with fresh parsley.</tspan>
    </text>
  </g>"""
    )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg"\n'
        '     xmlns:xlink="http://www.w3.org/1999/xlink"\n'
        f"     {svg_attrs}>\n"
        f"{extra_defs}\n"
        '  <rect x="0" y="0" width="1080" height="436" fill="#0B0D10" data-role="canvas" />\n'
        f"{header}\n"
        f"{setup}\n"
        f"{ingredients}\n"
        f"{actions}\n"
        f"{final}\n"
        f"{extra_body}\n"
        "</svg>\n"
    )


def _run_validate_cli(args: list[str], repo_root: Path | None = None) -> tuple[int, str, str]:
    """Invoke validate_svg.main capturing stdout and stderr."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = validate_svg.main(args, repo_root=repo_root)
    return code, stdout.getvalue(), stderr.getvalue()


def _run_sync_cli(args: list[str], repo_root: Path | None = None) -> tuple[int, str, str]:
    """Invoke sync_skills.main capturing stdout and stderr."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = sync_skills.main(args, repo_root=repo_root)
    return code, stdout.getvalue(), stderr.getvalue()


class TestTemplateAndSyntheticSVGValidation(unittest.TestCase):
    """Tests for validate_svg.py against svg-template.svg and synthetic SVGs."""

    def test_template_svg_passes(self) -> None:
        template_path = REPO_ROOT / "skills" / "cooking-card" / "references" / "svg-template.svg"
        self.assertTrue(template_path.is_file(), f"Missing template: {template_path}")
        errors = validate_svg.validate_file(template_path)
        self.assertEqual(errors, [], f"Expected template to pass, got: {errors}")

        code, out, _ = _run_validate_cli([str(template_path)])
        self.assertEqual(code, 0)
        self.assertIn("PASS:", out)

    def test_synthetic_valid_baseline_with_px_and_xmlns_xlink(self) -> None:
        svg_text = _build_valid_svg(
            svg_attrs='viewBox="0 0 1080 436" width="1080px" height="436px"',
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "valid.svg"
            path.write_text(svg_text, encoding="utf-8")
            errors = validate_svg.validate_file(path)
            self.assertEqual(errors, [], f"Expected valid baseline to pass, got: {errors}")
            code, _, _ = _run_validate_cli([str(path)])
            self.assertEqual(code, 0)

    def test_malformed_xml_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "malformed.svg"
            path.write_text("<svg><rect></svg", encoding="utf-8")
            errors = validate_svg.validate_file(path)
            self.assertTrue(errors)
            self.assertIn("XML", errors[0])
            code, out, _ = _run_validate_cli([str(path)])
            self.assertEqual(code, 1)
            self.assertIn("FAIL:", out)

    def test_invalid_root_and_viewbox_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_root = Path(tmp) / "bad_root.svg"
            bad_root.write_text('<html><body></body></html>', encoding="utf-8")
            self.assertTrue(validate_svg.validate_file(bad_root))

            bad_vb = Path(tmp) / "bad_vb.svg"
            bad_vb.write_text(
                _build_valid_svg(svg_attrs='viewBox="10 0 1080 436" width="100%" height="436"'),
                encoding="utf-8",
            )
            errors = validate_svg.validate_file(bad_vb)
            self.assertTrue(any("viewBox" in err for err in errors), errors)
            self.assertTrue(any("width" in err for err in errors), errors)
            code, _, _ = _run_validate_cli([str(bad_vb)])
            self.assertEqual(code, 1)

    def test_forbidden_foreignobject_script_and_http_image_fail(self) -> None:
        cases = {
            "foreignObject": "<foreignObject x='40' y='40' width='100' height='40'><div xmlns='http://www.w3.org/1999/xhtml'>hi</div></foreignObject>",
            "script": "<script>alert(1)</script>",
            "iframe": "<iframe src='https://example.com' />",
            "http_image": "<image href='http://example.com/photo.png' x='40' y='40' width='50' height='50' />",
            "https_xlink_image": "<image xlink:href='https://example.com/photo.png' x='40' y='40' width='50' height='50' />",
            "javascript_uri": "<a href='JaVaScRiPt:alert(1)'><rect x='40' y='40' width='10' height='10' /></a>",
            "inline_event": "<rect x='40' y='40' width='10' height='10' onclick='alert(1)' />",
            "style_import": "<style>@import url('https://fonts.example.com/inter.css');</style>",
            "style_font_face": "<style>@font-face { font-family: 'X'; src: url('https://fonts.example.com/x.woff2'); }</style>",
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, payload in cases.items():
                path = Path(tmp) / f"{name}.svg"
                path.write_text(_build_valid_svg(extra_body=payload), encoding="utf-8")
                errors = validate_svg.validate_file(path)
                self.assertTrue(errors, f"Expected security failure for {name}")
                code, _, _ = _run_validate_cli([str(path)])
                self.assertEqual(code, 1, f"Expected exit code 1 for {name}")

    def test_overlapping_cells_and_out_of_bounds_fail(self) -> None:
        overlapping_actions = """
  <g id="cell-action-1">
    <rect x="302" y="168" width="260" height="184" rx="6"
          data-role="cell" data-cell-type="action" />
    <text x="318" y="210" font-size="14">
      <tspan x="318" dy="0">STAGE 1 · SAUTE</tspan>
    </text>
  </g>
  <g id="cell-action-2">
    <rect x="540" y="168" width="250" height="184" rx="6"
          data-role="cell" data-cell-type="action" />
    <text x="556" y="210" font-size="14">
      <tspan x="556" dy="0">STAGE 2 · SIMMER</tspan>
    </text>
  </g>"""
        with tempfile.TemporaryDirectory() as tmp:
            overlap_path = Path(tmp) / "overlap.svg"
            overlap_path.write_text(
                _build_valid_svg(actions_block=overlapping_actions),
                encoding="utf-8",
            )
            errors = validate_svg.validate_file(overlap_path)
            self.assertTrue(any("overlap" in e.lower() for e in errors), errors)
            code, _, _ = _run_validate_cli([str(overlap_path)])
            self.assertEqual(code, 1)

            oob_path = Path(tmp) / "oob.svg"
            oob_final = """
  <g id="cell-final">
    <rect x="850" y="168" width="260" height="184" rx="6"
          class="cell" data-cell-type="final" />
    <text x="866" y="210" font-size="14">
      <tspan x="866" dy="0">FINAL · SERVE</tspan>
    </text>
  </g>"""
            oob_path.write_text(_build_valid_svg(final_block=oob_final), encoding="utf-8")
            oob_errors = validate_svg.validate_file(oob_path)
            self.assertTrue(any("out of viewBox" in e for e in oob_errors), oob_errors)

    def test_text_horizontal_overflow_and_orphan_fail(self) -> None:
        long_text_final = """
  <g id="cell-final">
    <rect x="802" y="168" width="254" height="184" rx="6"
          data-role="cell" data-cell-type="final" />
    <text x="818" y="210" font-size="14">
      <tspan x="818" dy="0">This single line is far too long to fit cleanly inside a 254px wide cell</tspan>
    </text>
  </g>"""
        with tempfile.TemporaryDirectory() as tmp:
            overflow_path = Path(tmp) / "overflow.svg"
            overflow_path.write_text(
                _build_valid_svg(final_block=long_text_final),
                encoding="utf-8",
            )
            errors = validate_svg.validate_file(overflow_path)
            self.assertTrue(
                any("overflow" in e.lower() or "horizontally exits" in e.lower() for e in errors),
                errors,
            )
            code, _, _ = _run_validate_cli([str(overflow_path)])
            self.assertEqual(code, 1)

            anchor_overflow_path = Path(tmp) / "anchor_overflow.svg"
            shifted_end_final = """
  <g id="cell-final">
    <rect x="802" y="168" width="254" height="184" rx="6"
          data-role="cell" data-cell-type="final" />
    <text x="850" y="210" text-anchor="end" font-size="14">
      <tspan x="850" dy="0">Exits Left Edge</tspan>
    </text>
  </g>"""
            anchor_overflow_path.write_text(
                _build_valid_svg(final_block=shifted_end_final),
                encoding="utf-8",
            )
            anchor_errors = validate_svg.validate_file(anchor_overflow_path)
            self.assertTrue(any("horizontally exits" in e for e in anchor_errors), anchor_errors)

            orphan_path = Path(tmp) / "orphan.svg"
            orphan_path.write_text(
                _build_valid_svg(extra_body='<text x="500" y="425" font-size="12">Stray text</text>'),
                encoding="utf-8",
            )
            orphan_errors = validate_svg.validate_file(orphan_path)
            self.assertTrue(any("Orphaned" in e for e in orphan_errors), orphan_errors)

    def test_text_vertical_clipping_fails(self) -> None:
        clipped_ing = """
  <g id="cell-ingredient-0">
    <rect x="24" y="168" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="191" font-size="14">
      <tspan x="40" dy="0">1. Olive oil</tspan>
      <tspan x="40" dy="18" font-size="12">15 ml (1 tbsp)</tspan>
      <tspan x="40" dy="14" font-size="12">Clipped bottom line</tspan>
    </text>
  </g>
  <g id="cell-ingredient-1">
    <rect x="24" y="232" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="255" font-size="14">
      <tspan x="40" dy="0">2. Garlic</tspan>
    </text>
  </g>
  <g id="cell-ingredient-2">
    <rect x="24" y="296" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="302" font-size="14">
      <tspan x="40" dy="0">3. Clipped top baseline</tspan>
    </text>
  </g>"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clipped.svg"
            path.write_text(
                _build_valid_svg(ingredients_block=clipped_ing),
                encoding="utf-8",
            )
            errors = validate_svg.validate_file(path)
            clipped_errors = [e for e in errors if "clipped vertically" in e]
            self.assertEqual(len(clipped_errors), 2, errors)
            code, _, _ = _run_validate_cli([str(path)])
            self.assertEqual(code, 1)

    def test_missing_required_sections_fail(self) -> None:
        two_ingredients = """
  <g id="cell-ingredient-0">
    <rect x="24" y="168" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="191" font-size="14"><tspan x="40" dy="0">1. Salt</tspan></text>
  </g>
  <g id="cell-ingredient-1">
    <rect x="24" y="232" width="270" height="56" rx="6"
          data-role="cell" data-cell-type="ingredient" />
    <text x="40" y="255" font-size="14"><tspan x="40" dy="0">2. Pepper</tspan></text>
  </g>"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "few_ingredients.svg"
            path.write_text(
                _build_valid_svg(ingredients_block=two_ingredients),
                encoding="utf-8",
            )
            errors = validate_svg.validate_file(path)
            self.assertTrue(any("ingredient" in e.lower() for e in errors), errors)
            code, _, _ = _run_validate_cli([str(path)])
            self.assertEqual(code, 1)

            no_setup_path = Path(tmp) / "no_setup.svg"
            no_setup_path.write_text(_build_valid_svg(setup_block=""), encoding="utf-8")
            self.assertTrue(
                any("setup" in e.lower() for e in validate_svg.validate_file(no_setup_path))
            )

            no_action_path = Path(tmp) / "no_action.svg"
            no_action_path.write_text(_build_valid_svg(actions_block=""), encoding="utf-8")
            self.assertTrue(
                any("stage" in e.lower() for e in validate_svg.validate_file(no_action_path))
            )

    def test_cli_no_args_and_all_behavior(self) -> None:
        code_empty, _, err_empty = _run_validate_cli([])
        self.assertEqual(code_empty, 1)
        self.assertIn("No SVG files", err_empty)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            code_none, _, _ = _run_validate_cli(["--all"], repo_root=tmp_root)
            self.assertEqual(code_none, 1)

            ex_dir = tmp_root / "skills" / "cooking-card" / "references" / "examples"
            ex_dir.mkdir(parents=True)
            (ex_dir / "card.svg").write_text(_build_valid_svg(), encoding="utf-8")
            code_ok, out_ok, _ = _run_validate_cli(["--all"], repo_root=tmp_root)
            self.assertEqual(code_ok, 0)
            self.assertIn("PASS:", out_ok)

    def test_missing_gradient_reference_fails(self) -> None:
        overlay_action = """
  <g id="cell-action-1">
    <rect x="302" y="168" width="492" height="184" rx="6"
          data-role="cell" data-cell-type="action" />
    <rect x="302" y="168" width="492" height="184" rx="6"
          fill="url(#unknown-grad)" data-role="overlay" />
    <text x="318" y="210" font-size="14">
      <tspan x="318" dy="0">STAGE 1 · SAUTE</tspan>
    </text>
  </g>"""
        style_overlay_action = """
  <g id="cell-action-1">
    <rect x="302" y="168" width="492" height="184" rx="6"
          data-role="cell" data-cell-type="action" />
    <rect x="302" y="168" width="492" height="184" rx="6"
          style="fill: url(#unknown-style-grad)" data-role="overlay" />
    <text x="318" y="210" font-size="14">
      <tspan x="318" dy="0">STAGE 1 · SAUTE</tspan>
    </text>
  </g>"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "missing_grad.svg"
            path.write_text(_build_valid_svg(actions_block=overlay_action), encoding="utf-8")
            errors = validate_svg.validate_file(path)
            self.assertTrue(any("#unknown-grad" in e for e in errors), errors)
            code, _, _ = _run_validate_cli([str(path)])
            self.assertEqual(code, 1)

            style_path = Path(tmp) / "missing_style_grad.svg"
            style_path.write_text(
                _build_valid_svg(actions_block=style_overlay_action),
                encoding="utf-8",
            )
            style_errors = validate_svg.validate_file(style_path)
            self.assertTrue(any("#unknown-style-grad" in e for e in style_errors), style_errors)
            code_style, _, _ = _run_validate_cli([str(style_path)])
            self.assertEqual(code_style, 1)

    def test_missing_or_malformed_symbol_use_fails(self) -> None:
        cases = {
            "missing_symbol": '<use href="#unknown-icon" x="318" y="180" width="15" height="15" />',
            "missing_xlink_symbol": '<use xlink:href="#unknown-xlink" x="318" y="180" width="15" height="15" />',
            "missing_href": '<use x="318" y="180" width="15" height="15" />',
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, body in cases.items():
                path = Path(tmp) / f"{name}.svg"
                path.write_text(_build_valid_svg(extra_body=body), encoding="utf-8")
                errors = validate_svg.validate_file(path)
                self.assertTrue(errors, f"Expected symbol error for {name}")
                code, _, _ = _run_validate_cli([str(path)])
                self.assertEqual(code, 1, f"Expected exit 1 for {name}")

    def test_overlay_stop_opacity_bounds_fail(self) -> None:
        overlay_action = """
  <g id="cell-action-1">
    <rect x="302" y="168" width="492" height="184" rx="6"
          data-role="cell" data-cell-type="action" />
    <rect x="302" y="168" width="492" height="184" rx="6"
          fill="url(#grad-too-opaque)" data-role="overlay" />
    <text x="318" y="210" font-size="14">
      <tspan x="318" dy="0">STAGE 1 · SAUTE</tspan>
    </text>
  </g>"""
        defs_cases = {
            "high_opacity": """
  <defs>
    <linearGradient id="grad-too-opaque" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#C2410C" stop-opacity="0.75" />
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0" />
    </linearGradient>
  </defs>""",
            "omitted_opacity_defaults_to_1": """
  <defs>
    <linearGradient id="grad-too-opaque" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#EF4444" />
      <stop offset="100%" stop-color="#F97316" stop-opacity="0" />
    </linearGradient>
  </defs>""",
            "negative_opacity": """
  <defs>
    <linearGradient id="grad-too-opaque" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#EF4444" stop-opacity="-0.1" />
    </linearGradient>
  </defs>""",
            "invalid_opacity_syntax": """
  <defs>
    <linearGradient id="grad-too-opaque" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#EF4444" style="stop-opacity: bad" />
    </linearGradient>
  </defs>""",
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, defs in defs_cases.items():
                path = Path(tmp) / f"{name}.svg"
                path.write_text(
                    _build_valid_svg(extra_defs=defs, actions_block=overlay_action),
                    encoding="utf-8",
                )
                errors = validate_svg.validate_file(path)
                self.assertTrue(
                    any("stop-opacity" in e for e in errors),
                    f"Expected stop-opacity error for {name}, got: {errors}",
                )
                code, _, _ = _run_validate_cli([str(path)])
                self.assertEqual(code, 1, f"Expected exit 1 for {name}")

    def test_valid_gradient_overlay_and_symbol_use_pass(self) -> None:
        valid_defs = """
  <defs>
    <linearGradient id="grad-heat" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#C2410C" stop-opacity="0.46" />
      <stop offset="50%" stop-color="#EA580C" stop-opacity="0.18" />
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0.02" />
    </linearGradient>
    <symbol id="icon-flame" viewBox="0 0 24 24" fill="none" stroke="currentColor">
      <path d="M12 2.5C12 2.5 18 8.5 18 14a6 6 0 0 1-12 0z" />
    </symbol>
  </defs>"""
        valid_action = """
  <g id="cell-action-1">
    <rect x="302" y="168" width="492" height="184" rx="6"
          data-role="cell" data-cell-type="action" />
    <rect x="302" y="168" width="492" height="184" rx="6"
          fill="url(#grad-heat)" stroke="none" data-role="overlay" />
    <use href="#icon-flame" x="318" y="197" width="15" height="15" color="#F59E0B" />
    <text x="338" y="210" font-size="14">
      <tspan x="338" dy="0">STAGE 1 · SAUTE</tspan>
      <tspan x="318" dy="20" font-size="13">Warm oil and garlic gently.</tspan>
    </text>
  </g>"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "valid_overlay_icon.svg"
            path.write_text(
                _build_valid_svg(extra_defs=valid_defs, actions_block=valid_action),
                encoding="utf-8",
            )
            errors = validate_svg.validate_file(path)
            self.assertEqual(errors, [], f"Expected valid overlay & icon to pass, got: {errors}")
            code, _, _ = _run_validate_cli([str(path)])
            self.assertEqual(code, 0)

    def test_connected_zero_gap_cells_pass(self) -> None:
        svg_text = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 384" width="1080" height="384">
  <rect x="0" y="0" width="1080" height="384" fill="#F6F1E7" data-role="canvas" />
  <g id="hdr-title">
    <rect x="0" y="0" width="588" height="88" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="header" />
    <text x="20" y="50" font-size="34"><tspan x="20" dy="0">GARLIC PASTA</tspan></text>
  </g>
  <g id="hdr-serves">
    <rect x="588" y="0" width="132" height="88" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="header" />
    <text x="604" y="50" font-size="22"><tspan x="604" dy="0">02</tspan></text>
  </g>
  <g id="hdr-time">
    <rect x="720" y="0" width="156" height="88" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="header" />
    <text x="736" y="50" font-size="22"><tspan x="736" dy="0">15 MIN</tspan></text>
  </g>
  <g id="hdr-equip">
    <rect x="876" y="0" width="204" height="88" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="header" />
    <text x="892" y="50" font-size="14"><tspan x="892" dy="0">GAS STOVE</tspan></text>
  </g>
  <g id="setup">
    <rect x="0" y="88" width="1080" height="44" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="setup" />
    <text x="16" y="114" font-size="13"><tspan x="16" dy="0">SETUP: Warm skillet over medium heat.</tspan></text>
  </g>
  <g id="ing-0">
    <rect x="0" y="132" width="280" height="72" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="ingredient" />
    <text x="16" y="171" font-size="16"><tspan x="16" dy="0">01 · Olive oil</tspan></text>
  </g>
  <g id="ing-1">
    <rect x="0" y="204" width="280" height="72" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="ingredient" />
    <text x="16" y="243" font-size="16"><tspan x="16" dy="0">02 · Garlic</tspan></text>
  </g>
  <g id="ing-2">
    <rect x="0" y="276" width="280" height="72" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="ingredient" />
    <text x="16" y="315" font-size="16"><tspan x="16" dy="0">03 · Parsley</tspan></text>
  </g>
  <g id="act-1">
    <rect x="280" y="132" width="370" height="216" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="action" />
    <text x="296" y="180" font-size="14"><tspan x="296" dy="0">STAGE 1 · SAUTE</tspan></text>
  </g>
  <g id="final">
    <rect x="650" y="132" width="430" height="216" fill="#F6F1E7" stroke="#1E1B18"
          data-role="cell" data-cell-type="final" />
    <text x="668" y="180" font-size="14"><tspan x="668" dy="0">FINAL · SERVE</tspan></text>
  </g>
  <g id="footer">
    <rect x="0" y="348" width="1080" height="36" fill="#EDE6D8" stroke="#1E1B18"
          data-role="cell" data-cell-type="footer" />
    <text x="16" y="370" font-size="12.5"><tspan x="16" dy="0">WATCH-OUT: Do not burn garlic.</tspan></text>
  </g>
</svg>
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "connected.svg"
            path.write_text(svg_text, encoding="utf-8")
            errors = validate_svg.validate_file(path)
            self.assertEqual(errors, [], f"Expected zero-gap connected grid to pass, got: {errors}")
            code, _, _ = _run_validate_cli([str(path)])
            self.assertEqual(code, 0)

    def test_untagged_connected_stoneware_grid_passes_and_catches_faults(self) -> None:
        def make_untagged(action_x: int = 280, action_line: str = "Warm oil gently.") -> str:
            return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 384" width="1080" height="384">
  <defs>
    <linearGradient id="grad-heat" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#C2410C" stop-opacity="0.46" />
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0.02" />
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="1080" height="384" fill="#F6F1E7" />
  <g id="hdr-title">
    <rect x="0" y="0" width="588" height="88" fill="#F6F1E7" stroke="#1E1B18" />
    <text x="20" y="50" font-size="34"><tspan x="20" dy="0">STONEWARE CARD</tspan></text>
  </g>
  <g id="hdr-meta">
    <rect x="588" y="0" width="492" height="88" fill="#F6F1E7" stroke="#1E1B18" />
    <text x="604" y="50" font-size="14"><tspan x="604" dy="0">SERVES 02 · 15 MIN</tspan></text>
  </g>
  <g id="setup">
    <rect x="0" y="88" width="1080" height="44" fill="#F6F1E7" stroke="#1E1B18" />
    <rect x="0" y="88" width="4" height="44" fill="#9A3412" />
    <text x="16" y="114" font-size="13"><tspan x="16" dy="0">SETUP: Measure spices.</tspan></text>
  </g>
  <g id="ing-0">
    <rect x="0" y="132" width="280" height="72" fill="#F6F1E7" stroke="#1E1B18" />
    <text x="16" y="171" font-size="16"><tspan x="16" dy="0">01 · Olive oil</tspan></text>
  </g>
  <g id="ing-1">
    <rect x="0" y="204" width="280" height="72" fill="#F6F1E7" stroke="#1E1B18" />
    <text x="16" y="243" font-size="16"><tspan x="16" dy="0">02 · Garlic</tspan></text>
  </g>
  <g id="ing-2">
    <rect x="0" y="276" width="280" height="72" fill="#F6F1E7" stroke="#1E1B18" />
    <text x="16" y="315" font-size="16"><tspan x="16" dy="0">03 · Herbs</tspan></text>
  </g>
  <g id="act-1">
    <rect x="{action_x}" y="132" width="370" height="216" fill="#F6F1E7" stroke="#1E1B18" />
    <rect x="{action_x}" y="132" width="370" height="216" fill="url(#grad-heat)" stroke="none" />
    <text x="{action_x + 16}" y="180" font-size="13"><tspan x="{action_x + 16}" dy="0">{action_line}</tspan></text>
  </g>
  <g id="final">
    <rect x="650" y="132" width="430" height="216" fill="#F6F1E7" stroke="#1E1B18" />
    <text x="668" y="180" font-size="14"><tspan x="668" dy="0">FINAL · SERVE</tspan></text>
  </g>
  <g id="footer">
    <rect x="0" y="348" width="1080" height="36" fill="#EDE6D8" stroke="#1E1B18" />
    <text x="16" y="370" font-size="12.5"><tspan x="16" dy="0">WATCH-OUT: Watch heat closely.</tspan></text>
  </g>
</svg>
"""

        with tempfile.TemporaryDirectory() as tmp:
            valid_path = Path(tmp) / "untagged_valid.svg"
            valid_path.write_text(make_untagged(), encoding="utf-8")
            errors = validate_svg.validate_file(valid_path)
            self.assertEqual(errors, [], f"Expected untagged connected grid to pass, got: {errors}")
            code_ok, _, _ = _run_validate_cli([str(valid_path)])
            self.assertEqual(code_ok, 0)

            overlap_path = Path(tmp) / "untagged_overlap.svg"
            overlap_path.write_text(make_untagged(action_x=270), encoding="utf-8")
            overlap_errors = validate_svg.validate_file(overlap_path)
            self.assertTrue(any("overlap" in e.lower() for e in overlap_errors), overlap_errors)
            code_ov, _, _ = _run_validate_cli([str(overlap_path)])
            self.assertEqual(code_ov, 1)

            overflow_path = Path(tmp) / "untagged_overflow.svg"
            overflow_path.write_text(
                make_untagged(
                    action_line="This instruction line is far too long to stay inside a 370px untagged cell box"
                ),
                encoding="utf-8",
            )
            overflow_errors = validate_svg.validate_file(overflow_path)
            self.assertTrue(
                any("overflow" in e.lower() or "horizontally exits" in e.lower() for e in overflow_errors),
                overflow_errors,
            )
            code_of, _, _ = _run_validate_cli([str(overflow_path)])
            self.assertEqual(code_of, 1)


class TestExampleCards(unittest.TestCase):
    """Phase 4 / Step 3 deliverable validation tests for canonical example cards."""

    def test_example_classic_brownies_valid(self) -> None:
        path = (
            REPO_ROOT
            / "skills"
            / "cooking-card"
            / "references"
            / "examples"
            / "classic-brownies.svg"
        )
        self.assertTrue(path.is_file(), f"Missing example SVG: {path}")
        errors = validate_svg.validate_file(path)
        self.assertEqual(errors, [], f"classic-brownies.svg failed validation: {errors}")

    def test_example_garlic_butter_pasta_valid(self) -> None:
        path = (
            REPO_ROOT
            / "skills"
            / "cooking-card"
            / "references"
            / "examples"
            / "garlic-butter-pasta.svg"
        )
        self.assertTrue(path.is_file(), f"Missing example SVG: {path}")
        errors = validate_svg.validate_file(path)
        self.assertEqual(errors, [], f"garlic-butter-pasta.svg failed validation: {errors}")

    def test_example_rajma_masala_valid(self) -> None:
        path = (
            REPO_ROOT
            / "skills"
            / "cooking-card"
            / "references"
            / "examples"
            / "rajma-masala.svg"
        )
        self.assertTrue(path.is_file(), f"Missing example SVG: {path}")
        errors = validate_svg.validate_file(path)
        self.assertEqual(errors, [], f"rajma-masala.svg failed validation: {errors}")


class TestSyncSkills(unittest.TestCase):
    """Tests for sync_skills.py mirroring and drift detection."""

    def test_repo_sync_check_passes(self) -> None:
        code, out, _ = _run_sync_cli(["--check"])
        self.assertEqual(code, 0, f"Repo sync check failed:\n{out}")
        self.assertIn("IN SYNC", out)

    def test_sync_and_out_of_sync_detection_in_temp_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            canonical = root / "skills" / "cooking-card"
            refs = canonical / "references"
            examples = refs / "examples"
            examples.mkdir(parents=True)

            (canonical / "SKILL.md").write_text("# Cooking Card\n", encoding="utf-8")
            (refs / "svg-spec.md").write_text("# Spec\n", encoding="utf-8")
            (examples / "sample.svg").write_text("<svg />", encoding="utf-8")

            # Bytecode artifacts in canonical must be ignored during sync and check.
            pycache = canonical / "__pycache__"
            pycache.mkdir()
            (pycache / "temp.cpython-313.pyc").write_bytes(b"bytecode")

            # Seed stale files in mirrors and assets/examples.
            stale_files = []
            for mirror_root in (".agents", ".claude"):
                stale_file = root / mirror_root / "skills" / "cooking-card" / "stale.txt"
                stale_file.parent.mkdir(parents=True)
                stale_file.write_text("old", encoding="utf-8")
                stale_files.append(stale_file)

            stale_asset = root / "assets" / "examples" / "obsolete.svg"
            stale_asset.parent.mkdir(parents=True)
            stale_asset.write_text("<svg />", encoding="utf-8")

            # Before sync: --check must fail.
            code_before, out_before, _ = _run_sync_cli(["--check"], repo_root=root)
            self.assertEqual(code_before, 1)
            self.assertIn("OUT OF SYNC", out_before)

            # Run sync: stale files removed, all 2 mirrors populated, __pycache__ ignored.
            code_sync, _, _ = _run_sync_cli([], repo_root=root)
            self.assertEqual(code_sync, 0)
            for stale_file in stale_files:
                self.assertFalse(stale_file.exists())
            self.assertFalse(stale_asset.exists())
            for mirror_root in (".agents", ".claude"):
                mirror_dir = root / mirror_root / "skills" / "cooking-card"
                self.assertFalse((mirror_dir / "__pycache__").exists())
                self.assertTrue((mirror_dir / "SKILL.md").is_file())
                self.assertTrue((mirror_dir / "references" / "svg-spec.md").is_file())
                self.assertTrue((mirror_dir / "references" / "examples" / "sample.svg").is_file())
            self.assertTrue((root / "assets" / "examples" / "sample.svg").is_file())

            # After sync: --check must pass.
            code_after, out_after, _ = _run_sync_cli(["--check"], repo_root=root)
            self.assertEqual(code_after, 0, out_after)

            # Mutate a file in each of the 2 mirrors -> SHA-256 mismatch caught by --check.
            for mirror_root in (".agents", ".claude"):
                target_skill = root / mirror_root / "skills" / "cooking-card" / "SKILL.md"
                target_skill.write_text(f"# Modified in {mirror_root}!\n", encoding="utf-8")
                code_drift, out_drift, _ = _run_sync_cli(["--check"], repo_root=root)
                self.assertEqual(code_drift, 1, f"Drift not detected for {mirror_root}")
                self.assertIn(f"[{mirror_root}/skills/cooking-card] MISMATCH: SKILL.md", out_drift)
                code_resync, _, _ = _run_sync_cli([], repo_root=root)
                self.assertEqual(code_resync, 0)

            # Mutate assets/examples copy -> caught by --check.
            (root / "assets" / "examples" / "sample.svg").write_text("<svg id='bad'/>", encoding="utf-8")
            code_svg_drift, out_svg_drift, _ = _run_sync_cli(["--check"], repo_root=root)
            self.assertEqual(code_svg_drift, 1)
            self.assertIn("MISMATCH: sample.svg", out_svg_drift)

    def test_zip_packaging_creates_clean_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_zip = Path(tmp) / "dist" / "cooking-card-skill.zip"

            # Combining --check and --zip must fail cleanly with exit code 1.
            code_conflict, _, err_conflict = _run_sync_cli(["--check", "--zip", str(out_zip)])
            self.assertEqual(code_conflict, 1)
            self.assertIn("cannot be combined", err_conflict)
            self.assertFalse(out_zip.exists())

            # Build zip from canonical repo skills/cooking-card/.
            code_zip, out_zip_msg, _ = _run_sync_cli(["--zip", str(out_zip)])
            self.assertEqual(code_zip, 0, out_zip_msg)
            self.assertTrue(out_zip.is_file())

            with zipfile.ZipFile(out_zip, "r") as archive:
                self.assertIsNone(archive.testzip())
                names = set(archive.namelist())

            expected = {
                "cooking-card/SKILL.md",
                "cooking-card/references/svg-spec.md",
                "cooking-card/references/svg-template.svg",
                "cooking-card/references/examples/classic-brownies.svg",
                "cooking-card/references/examples/garlic-butter-pasta.svg",
            }
            self.assertTrue(expected.issubset(names), f"Missing zip entries: {expected - names}")
            self.assertFalse(
                any("__pycache__" in n or n.endswith((".pyc", ".pyo")) for n in names),
                f"Unexpected bytecode entry in zip: {names}",
            )

            # Also verify default --zip (no path argument) writes cooking-card.zip in repo root.
            tmp_repo = Path(tmp) / "repo"
            canonical = tmp_repo / "skills" / "cooking-card"
            (canonical / "__pycache__").mkdir(parents=True)
            (canonical / "SKILL.md").write_text("# Skill\n", encoding="utf-8")
            (canonical / "__pycache__" / "x.pyc").write_bytes(b"pyc")
            code_default, _, _ = _run_sync_cli(["--zip"], repo_root=tmp_repo)
            self.assertEqual(code_default, 0)
            default_zip = tmp_repo / "cooking-card.zip"
            self.assertTrue(default_zip.is_file())
            with zipfile.ZipFile(default_zip, "r") as archive:
                self.assertEqual(archive.namelist(), ["cooking-card/SKILL.md"])


if __name__ == "__main__":
    unittest.main()
