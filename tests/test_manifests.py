#!/usr/bin/env python3
"""Validate plugin/extension manifests, repo support files, and logo SVG."""

from __future__ import annotations

import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET


REPO_ROOT = Path(__file__).resolve().parent.parent

ALL_JSON_MANIFESTS = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".codex-plugin/plugin.json",
    ".agents/plugins/marketplace.json",
)

VERSIONED_MANIFESTS = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
)

LICENSED_MANIFESTS = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
)

REQUIRED_NONEMPTY_FILES = (
    ".opencode/plugins/cooking-card.mjs",
    ".opencode/plugins/cooking-card.js",
    "SECURITY.md",
    ".github/pull_request_template.md",
    ".github/workflows/validate.yml",
    ".codexignore",
)

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n(.*)\Z", re.DOTALL)
EXTERNAL_URL_RE = re.compile(r"^(?:https?:|//|file:)", re.IGNORECASE)
JAVASCRIPT_URI_RE = re.compile(r"javascript\s*:", re.IGNORECASE)
CSS_EXTERNAL_RE = re.compile(r"@import\b|url\(\s*(['\"]?)(?:https?:|//)", re.IGNORECASE)


def _iter_strings(obj: object, prefix: str = "") -> list[tuple[str, str]]:
    """Yield (json_path, string_value) across nested dicts and lists."""
    items: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            key_path = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(key, str):
                items.append((f"{key_path}<key>", key))
            items.extend(_iter_strings(value, key_path))
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            items.extend(_iter_strings(value, f"{prefix}[{idx}]"))
    elif isinstance(obj, str):
        items.append((prefix, obj))
    return items


def _has_key_recursive(obj: object, target_key: str) -> bool:
    """Return True if target_key appears anywhere in nested dicts."""
    if isinstance(obj, dict):
        if target_key in obj:
            return True
        return any(_has_key_recursive(val, target_key) for val in obj.values())
    if isinstance(obj, list):
        return any(_has_key_recursive(val, target_key) for val in obj)
    return False


def _local_name(name: str) -> str:
    """Strip XML namespace prefix if present."""
    return name.rsplit("}", 1)[-1]


class TestManifestsAndAssets(unittest.TestCase):
    """Validation suite for multi-agent manifests, docs/CI files, and logo SVG."""

    def _load_json(self, rel_path: str) -> dict:
        path = REPO_ROOT / rel_path
        self.assertTrue(path.is_file(), f"Missing manifest file: {rel_path}")
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertIsInstance(data, dict, f"Expected JSON object in {rel_path}")
        return data

    def test_all_json_manifests_valid_and_consistent(self) -> None:
        parsed: dict[str, dict] = {}
        for rel_path in ALL_JSON_MANIFESTS:
            data = self._load_json(rel_path)
            parsed[rel_path] = data

            self.assertEqual(
                data.get("name"),
                "cooking-card",
                f"Expected name='cooking-card' in {rel_path}",
            )

            for field_path, text in _iter_strings(data):
                self.assertNotIn(
                    "<",
                    text,
                    f"Placeholder '<' found in {rel_path} at {field_path}: {text!r}",
                )
                self.assertNotIn(
                    ">",
                    text,
                    f"Placeholder '>' found in {rel_path} at {field_path}: {text!r}",
                )

        for rel_path in VERSIONED_MANIFESTS:
            self.assertEqual(
                parsed[rel_path].get("version"),
                "1.0.0",
                f"Expected version='1.0.0' in {rel_path}",
            )

        for rel_path in LICENSED_MANIFESTS:
            self.assertEqual(
                parsed[rel_path].get("license"),
                "MIT",
                f"Expected license='MIT' in {rel_path}",
            )

        for rel_path, data in parsed.items():
            if "license" in data:
                self.assertEqual(data["license"], "MIT", f"Unexpected license in {rel_path}")
            for entry in data.get("plugins", []):
                if isinstance(entry, dict) and "name" in entry:
                    self.assertEqual(
                        entry["name"],
                        "cooking-card",
                        f"Unexpected marketplace plugin name in {rel_path}",
                    )

    def test_manifest_declared_paths_exist(self) -> None:
        codex = self._load_json(".codex-plugin/plugin.json")
        claude_mkt = self._load_json(".claude-plugin/marketplace.json")
        agents_mkt = self._load_json(".agents/plugins/marketplace.json")

        declared_paths = [
            (".codex-plugin/plugin.json:skills", codex["skills"]),
            (".codex-plugin/plugin.json:interface.composerIcon", codex["interface"]["composerIcon"]),
            (".codex-plugin/plugin.json:interface.logo", codex["interface"]["logo"]),
            (".claude-plugin/marketplace.json:plugins[0].source", claude_mkt["plugins"][0]["source"]),
            (
                ".agents/plugins/marketplace.json:plugins[0].source.path",
                agents_mkt["plugins"][0]["source"]["path"],
            ),
        ]

        repo_resolved = REPO_ROOT.resolve()
        for label, rel_target in declared_paths:
            self.assertIsInstance(rel_target, str, f"Expected string path for {label}")
            resolved = (REPO_ROOT / rel_target).resolve()
            self.assertTrue(
                resolved == repo_resolved or repo_resolved in resolved.parents,
                f"Path escapes repo root for {label}: {rel_target}",
            )
            self.assertTrue(
                resolved.exists(),
                f"Declared path does not exist for {label}: {rel_target} -> {resolved}",
            )

    def test_no_unwanted_hooks(self) -> None:
        claude_plugin = self._load_json(".claude-plugin/plugin.json")
        self.assertFalse(
            _has_key_recursive(claude_plugin, "hooks"),
            ".claude-plugin/plugin.json must not declare duplicate 'hooks'.",
        )

    def test_opencode_command_and_required_support_files(self) -> None:
        opencode_cmd = REPO_ROOT / ".opencode" / "command" / "cooking-card.md"
        self.assertTrue(opencode_cmd.is_file(), f"Missing {opencode_cmd}")
        content = opencode_cmd.read_text(encoding="utf-8")
        match = FRONTMATTER_RE.match(content)
        self.assertIsNotNone(
            match,
            ".opencode/command/cooking-card.md must contain frontmatter between --- delimiters.",
        )
        assert match is not None
        frontmatter = json.loads(match.group(1))
        self.assertIsInstance(frontmatter, dict)
        self.assertTrue(frontmatter.get("description"), "Frontmatter must include non-empty description.")
        self.assertTrue(match.group(2).strip(), "Prompt body must be non-empty.")

        for rel_path in REQUIRED_NONEMPTY_FILES:
            target = REPO_ROOT / rel_path
            self.assertTrue(target.is_file(), f"Missing required file: {rel_path}")
            text = target.read_text(encoding="utf-8")
            self.assertTrue(text.strip(), f"Expected non-empty file: {rel_path}")

    def test_logo_svg_valid_and_pure(self) -> None:
        logo_path = REPO_ROOT / "assets" / "logo.svg"
        self.assertTrue(logo_path.is_file(), f"Missing {logo_path}")

        tree = ET.parse(str(logo_path))
        root = tree.getroot()
        self.assertEqual(_local_name(root.tag), "svg")
        self.assertEqual(root.get("viewBox"), "0 0 128 128")

        for elem in root.iter():
            tag_lower = _local_name(elem.tag).lower()
            self.assertNotIn(
                tag_lower,
                {"script", "foreignobject", "iframe"},
                f"Forbidden element <{tag_lower}> in assets/logo.svg",
            )
            for attr_key, attr_val in elem.attrib.items():
                attr_local = _local_name(attr_key).lower()
                self.assertFalse(
                    attr_local.startswith("on") and len(attr_local) > 2,
                    f"Inline event attribute {attr_local} in assets/logo.svg",
                )
                self.assertIsNone(
                    JAVASCRIPT_URI_RE.search(attr_val),
                    f"javascript: URI in assets/logo.svg ({attr_local}={attr_val!r})",
                )
                if tag_lower in {"image", "link", "use"} and attr_local in {"href", "xlink:href", "src"}:
                    self.assertIsNone(
                        EXTERNAL_URL_RE.match(attr_val.strip()),
                        f"External URL in assets/logo.svg: {attr_val!r}",
                    )
                if attr_local == "style":
                    self.assertIsNone(
                        CSS_EXTERNAL_RE.search(attr_val),
                        f"External CSS reference in assets/logo.svg style: {attr_val!r}",
                    )
            if tag_lower == "style":
                css_text = "".join(elem.itertext())
                self.assertIsNone(
                    CSS_EXTERNAL_RE.search(css_text),
                    f"External CSS rule in assets/logo.svg <style>: {css_text!r}",
                )


if __name__ == "__main__":
    unittest.main()
