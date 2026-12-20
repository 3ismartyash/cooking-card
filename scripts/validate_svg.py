#!/usr/bin/env python3
"""Validate pure-SVG cooking cards against geometry, security, and content rules."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import re
import sys
from typing import Iterable, Sequence
import xml.etree.ElementTree as ET


REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_ELEMENTS = frozenset({"script", "foreignobject", "iframe"})
LENGTH_RE = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(?:px)?\s*$",
    re.IGNORECASE,
)
FONT_SIZE_RE = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(px|pt)?\s*$",
    re.IGNORECASE,
)
JAVASCRIPT_URI_RE = re.compile(r"javascript\s*:", re.IGNORECASE)
CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
XML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
XML_STYLESHEET_PI_RE = re.compile(r"<\?xml-stylesheet\b[^?]*\?>", re.IGNORECASE)
CSS_IMPORT_RE = re.compile(r"@import\b", re.IGNORECASE)
CSS_FONT_FACE_RE = re.compile(r"@font-face\s*\{([^}]*)\}", re.IGNORECASE | re.DOTALL)
CSS_URL_RE = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE | re.DOTALL)
FILL_URL_RE = re.compile(r"url\(\s*(['\"]?)([^)'\"]*)\1\s*\)", re.IGNORECASE)
EXTERNAL_SCHEME_RE = re.compile(r"^(?:https?:|//|file:)", re.IGNORECASE)
SETUP_TEXT_RE = re.compile(r"\b(?:setup|mise\s+en\s+place)\b", re.IGNORECASE)

DEFAULT_FONT_SIZE = 14.0
CHAR_WIDTH_RATIO = 0.58
CELL_PADDING_X = 8.0
CELL_PADDING_TOP = 10.0
CELL_PADDING_BOTTOM = 6.0
HORIZ_TOLERANCE = 0.5
OVERLAP_TOLERANCE = 1.0
MAX_OVERLAY_STOP_OPACITY = 0.55
MIN_FALLBACK_CELL_SIZE = 8.0
NON_CELL_ROLES = frozenset({"canvas", "overlay", "badge", "accent"})
EPSILON = 1e-6


@dataclass(frozen=True)
class CellRect:
    """Geometry and metadata for a structural SVG cell rectangle."""

    element: ET.Element
    cell_id: str
    cell_type: str
    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def label(self) -> str:
        type_part = f" type={self.cell_type}" if self.cell_type else ""
        return (
            f"{self.cell_id}{type_part} "
            f"(x={_fmt(self.x)}, y={_fmt(self.y)}, w={_fmt(self.width)}, h={_fmt(self.height)})"
        )


@dataclass
class TextLine:
    """Single resolved visual line extracted from a <text> / <tspan> subtree."""

    x: float
    y: float
    text_anchor: str
    segments: list[tuple[str, float]]

    @property
    def full_text(self) -> str:
        return "".join(seg for seg, _ in self.segments)

    @property
    def estimated_width(self) -> float:
        return sum(len(seg) * fs * CHAR_WIDTH_RATIO for seg, fs in self.segments)

    def horizontal_bounds(self) -> tuple[float, float]:
        width = self.estimated_width
        if self.text_anchor == "middle":
            half = width / 2.0
            return self.x - half, self.x + half
        if self.text_anchor == "end":
            return self.x - width, self.x
        return self.x, self.x + width

    def snippet(self, limit: int = 42) -> str:
        text = self.full_text
        if len(text) <= limit:
            return text
        return text[: limit - 3] + "..."


def _fmt(value: float) -> str:
    """Format float compactly without trailing zeros."""
    if abs(value - round(value)) < 1e-6:
        return str(int(round(value)))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _local_tag(elem: ET.Element) -> str:
    """Return local XML tag name without namespace prefix."""
    tag = elem.tag
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


def _local_attr(name: str) -> str:
    """Return local XML attribute name without namespace prefix."""
    return name.rsplit("}", 1)[-1]


def _parse_length(raw: str | None) -> float | None:
    """Parse numeric length with optional 'px' suffix."""
    if raw is None:
        return None
    match = LENGTH_RE.fullmatch(raw)
    if not match:
        return None
    val = float(match.group(1))
    return val if math.isfinite(val) else None


def _parse_first_length(raw: str | None) -> float | None:
    """Parse first coordinate from an SVG scalar or list attribute."""
    if raw is None:
        return None
    parts = [p for p in re.split(r"[\s,]+", raw.strip()) if p]
    if not parts:
        return None
    return _parse_length(parts[0])


def _parse_font_size_value(raw: str | None) -> float | None:
    """Parse numeric font-size supporting optional 'px' or 'pt' unit."""
    if raw is None:
        return None
    match = FONT_SIZE_RE.fullmatch(raw)
    if not match:
        return None
    val = float(match.group(1))
    if not math.isfinite(val) or val <= 0:
        return None
    unit = (match.group(2) or "px").lower()
    if unit == "pt":
        val *= 4.0 / 3.0
    return val


def _parse_inline_style(style_text: str | None) -> dict[str, str]:
    """Parse CSS declarations from an inline style attribute."""
    if not style_text:
        return {}
    props: dict[str, str] = {}
    for chunk in style_text.split(";"):
        if ":" not in chunk:
            continue
        key, value = chunk.split(":", 1)
        k = key.strip().lower()
        v = value.strip()
        if k and v:
            props[k] = v
    return props


def _build_parent_map(root: ET.Element) -> dict[ET.Element, ET.Element]:
    """Build child -> parent mapping for the element tree."""
    parents: dict[ET.Element, ET.Element] = {}
    for parent in root.iter():
        for child in parent:
            parents[child] = parent
    return parents


def _ancestors(elem: ET.Element, parent_map: dict[ET.Element, ET.Element]) -> list[ET.Element]:
    """Return ancestors ordered from nearest parent up to root."""
    chain: list[ET.Element] = []
    cur = parent_map.get(elem)
    while cur is not None:
        chain.append(cur)
        cur = parent_map.get(cur)
    return chain


def _is_in_defs(elem: ET.Element, parent_map: dict[ET.Element, ET.Element]) -> bool:
    """Return True if element is inside a <defs> block."""
    if _local_tag(elem).lower() == "defs":
        return True
    return any(_local_tag(anc).lower() == "defs" for anc in _ancestors(elem, parent_map))


def _resolve_style_prop(
    elem: ET.Element,
    parent_map: dict[ET.Element, ET.Element],
    prop_name: str,
) -> str | None:
    """Resolve an inherited SVG style/presentation property up the ancestor chain."""
    cur: ET.Element | None = elem
    while cur is not None:
        style_props = _parse_inline_style(cur.get("style"))
        raw = style_props.get(prop_name)
        if raw is None:
            raw = cur.get(prop_name)
        if raw is not None and raw.strip().lower() != "inherit":
            return raw.strip()
        cur = parent_map.get(cur)
    return None


def _resolve_font_size(elem: ET.Element, parent_map: dict[ET.Element, ET.Element]) -> float:
    """Resolve font-size from element, ancestors, or default 14.0."""
    cur: ET.Element | None = elem
    while cur is not None:
        style_props = _parse_inline_style(cur.get("style"))
        for candidate in (style_props.get("font-size"), cur.get("font-size")):
            if candidate and candidate.strip().lower() != "inherit":
                parsed = _parse_font_size_value(candidate)
                if parsed is not None:
                    return parsed
        cur = parent_map.get(cur)
    return DEFAULT_FONT_SIZE


def _resolve_text_anchor(elem: ET.Element, parent_map: dict[ET.Element, ET.Element]) -> str:
    """Resolve text-anchor ('start', 'middle', 'end'), defaulting to 'start'."""
    raw = _resolve_style_prop(elem, parent_map, "text-anchor")
    if raw:
        val = raw.lower()
        if val in {"start", "middle", "end"}:
            return val
    return "start"


def _elem_descriptor(elem: ET.Element, parent_map: dict[ET.Element, ET.Element]) -> str:
    """Return an actionable identifier string for an element."""
    tag = _local_tag(elem) or "element"
    elem_id = elem.get("id")
    if elem_id:
        return f"<{tag} id='{elem_id}'>"
    for anc in _ancestors(elem, parent_map):
        anc_id = anc.get("id")
        if anc_id:
            return f"<{tag}> (in #{anc_id})"
    return f"<{tag}>"


def _check_root_and_viewbox(root: ET.Element) -> tuple[list[str], float, float]:
    """Validate root <svg> tag, viewBox='0 0 W H', and matching width/height."""
    errors: list[str] = []
    root_tag = _local_tag(root)
    if root_tag != "svg":
        errors.append(f"Root element local tag must be 'svg', found '{root_tag}'.")
        return errors, 0.0, 0.0

    vb_raw = root.get("viewBox")
    if not vb_raw:
        errors.append("Root <svg> is missing required 'viewBox' attribute.")
        return errors, 0.0, 0.0

    vb_parts = [p for p in re.split(r"[\s,]+", vb_raw.strip()) if p]
    if len(vb_parts) != 4:
        errors.append(f"Invalid viewBox '{vb_raw}': expected 4 numeric values '0 0 W H'.")
        return errors, 0.0, 0.0

    vb_nums: list[float] = []
    for part in vb_parts:
        try:
            num = float(part)
        except ValueError:
            errors.append(f"Invalid numeric value '{part}' in viewBox='{vb_raw}'.")
            return errors, 0.0, 0.0
        if not math.isfinite(num):
            errors.append(f"Non-finite value '{part}' in viewBox='{vb_raw}'.")
            return errors, 0.0, 0.0
        vb_nums.append(num)

    min_x, min_y, vb_w, vb_h = vb_nums
    if abs(min_x) > EPSILON or abs(min_y) > EPSILON:
        errors.append(f"viewBox must start at '0 0', found '{_fmt(min_x)} {_fmt(min_y)}'.")
    if vb_w <= 0 or vb_h <= 0:
        errors.append(f"viewBox dimensions must be positive, found W={_fmt(vb_w)}, H={_fmt(vb_h)}.")

    width_raw = root.get("width")
    height_raw = root.get("height")
    width_val = _parse_length(width_raw)
    height_val = _parse_length(height_raw)

    if width_raw is None:
        errors.append("Root <svg> is missing 'width' attribute.")
    elif width_val is None:
        errors.append(f"Root <svg> width='{width_raw}' must be a numeric value (optional 'px').")
    elif vb_w > 0 and abs(width_val - vb_w) > 1e-3:
        errors.append(
            f"Root <svg> width='{width_raw}' ({_fmt(width_val)}) does not match "
            f"viewBox width ({_fmt(vb_w)})."
        )

    if height_raw is None:
        errors.append("Root <svg> is missing 'height' attribute.")
    elif height_val is None:
        errors.append(f"Root <svg> height='{height_raw}' must be a numeric value (optional 'px').")
    elif vb_h > 0 and abs(height_val - vb_h) > 1e-3:
        errors.append(
            f"Root <svg> height='{height_raw}' ({_fmt(height_val)}) does not match "
            f"viewBox height ({_fmt(vb_h)})."
        )

    return errors, vb_w, vb_h


def _check_css_text(css: str, source_desc: str) -> list[str]:
    """Inspect CSS content for @import, external @font-face URLs, or external/js URLs."""
    errors: list[str] = []
    cleaned = CSS_COMMENT_RE.sub("", css)

    if JAVASCRIPT_URI_RE.search(cleaned):
        errors.append(f"Security error: forbidden 'javascript:' URI in {source_desc}.")

    if CSS_IMPORT_RE.search(cleaned):
        errors.append(f"Portability error: forbidden '@import' rule in {source_desc}.")

    for ff_match in CSS_FONT_FACE_RE.finditer(cleaned):
        block = ff_match.group(1)
        for url_match in CSS_URL_RE.finditer(block):
            target = url_match.group(2).strip()
            if target and not target.lower().startswith("data:"):
                errors.append(
                    f"Portability error: external @font-face URL '{target}' in {source_desc}."
                )

    for url_match in CSS_URL_RE.finditer(cleaned):
        target = url_match.group(2).strip()
        if JAVASCRIPT_URI_RE.search(target):
            errors.append(f"Security error: forbidden 'javascript:' URL in {source_desc}.")
        elif EXTERNAL_SCHEME_RE.match(target):
            errors.append(
                f"Portability error: external CSS url('{target}') in {source_desc}."
            )

    return errors


def _check_security_and_portability(
    root: ET.Element,
    parent_map: dict[ET.Element, ET.Element],
    raw_text: str,
) -> list[str]:
    """Validate pure-SVG security and zero-external-dependency constraints."""
    errors: list[str] = []

    no_comments = XML_COMMENT_RE.sub("", raw_text)
    for pi_match in XML_STYLESHEET_PI_RE.finditer(no_comments):
        pi_text = pi_match.group(0)
        errors.append(f"Portability error: external stylesheet processing instruction '{pi_text}'.")

    for elem in root.iter():
        tag_lower = _local_tag(elem).lower()
        desc = _elem_descriptor(elem, parent_map)

        if tag_lower in FORBIDDEN_ELEMENTS:
            errors.append(f"Security error: forbidden <{_local_tag(elem)}> element at {desc}.")

        for attr_key, attr_val in elem.attrib.items():
            attr_local = _local_attr(attr_key)
            attr_lower = attr_local.lower()

            if attr_lower.startswith("on") and len(attr_lower) > 2:
                errors.append(
                    f"Security error: inline event attribute '{attr_local}' on {desc}."
                )

            if JAVASCRIPT_URI_RE.search(attr_val):
                errors.append(
                    f"Security error: forbidden 'javascript:' URI in {attr_local}='{attr_val}' on {desc}."
                )

            if attr_lower == "style":
                errors.extend(_check_css_text(attr_val, f"style attribute on {desc}"))

        if tag_lower == "image":
            for attr_key, attr_val in elem.attrib.items():
                attr_lower = _local_attr(attr_key).lower()
                if attr_lower in {"href", "xlink:href", "src"}:
                    ref = attr_val.strip()
                    if EXTERNAL_SCHEME_RE.match(ref) or (ref and not ref.lower().startswith("data:")):
                        errors.append(
                            f"Portability error: external <image> reference {attr_local}='{ref}' at {desc}."
                        )

        elif tag_lower == "link":
            rel_val = (elem.get("rel") or "").lower()
            href_val = ""
            for attr_key, attr_val in elem.attrib.items():
                if _local_attr(attr_key).lower() == "href":
                    href_val = attr_val.strip()
                    break
            if "stylesheet" in rel_val or EXTERNAL_SCHEME_RE.match(href_val):
                errors.append(
                    f"Portability error: external <link> reference '{href_val}' at {desc}."
                )

        elif tag_lower == "use":
            for attr_key, attr_val in elem.attrib.items():
                if _local_attr(attr_key).lower() in {"href", "xlink:href"}:
                    ref = attr_val.strip()
                    if EXTERNAL_SCHEME_RE.match(ref):
                        errors.append(
                            f"Portability error: external <use> reference '{ref}' at {desc}."
                        )

        elif tag_lower == "style":
            css_text = "".join(elem.itertext())
            if css_text.strip():
                errors.extend(_check_css_text(css_text, f"<style> at {desc}"))

    return errors


def _is_cell_rect(elem: ET.Element) -> bool:
    """Return True if <rect> is tagged as a structural cell."""
    if _local_tag(elem).lower() != "rect":
        return False
    if (elem.get("data-role") or "").strip() == "cell":
        return True
    class_tokens = (elem.get("class") or "").split()
    return "cell" in class_tokens


def _extract_cells(
    root: ET.Element,
    parent_map: dict[ET.Element, ET.Element],
    vb_w: float,
    vb_h: float,
) -> tuple[list[CellRect], list[str]]:
    """Parse structural cell <rect>s, falling back to untagged rects when no cell tags exist."""
    cells: list[CellRect] = []
    errors: list[str] = []

    has_tagged_cells = any(
        _is_cell_rect(elem) and not _is_in_defs(elem, parent_map)
        for elem in root.iter()
    )

    for idx, elem in enumerate(root.iter()):
        if _local_tag(elem).lower() != "rect" or _is_in_defs(elem, parent_map):
            continue

        if has_tagged_cells:
            if not _is_cell_rect(elem):
                continue
        else:
            data_role = (elem.get("data-role") or "").strip().lower()
            if data_role in NON_CELL_ROLES:
                continue
            if _extract_fill_url_targets(elem):
                continue

        cell_type = (elem.get("data-cell-type") or "").strip()
        cell_id = (elem.get("id") or "").strip()
        if not cell_id:
            for anc in _ancestors(elem, parent_map):
                anc_id = (anc.get("id") or "").strip()
                if anc_id:
                    cell_id = anc_id
                    break
        if not cell_id:
            cell_id = f"cell#{len(cells)}"

        x_raw = elem.get("x")
        y_raw = elem.get("y")
        w_raw = elem.get("width")
        h_raw = elem.get("height")

        x_val = 0.0 if x_raw is None else _parse_length(x_raw)
        y_val = 0.0 if y_raw is None else _parse_length(y_raw)
        w_val = _parse_length(w_raw)
        h_val = _parse_length(h_raw)

        if x_val is None or y_val is None or w_val is None or h_val is None:
            errors.append(
                f"Cell {cell_id} (index {idx}) has invalid geometry "
                f"(x={x_raw!r}, y={y_raw!r}, width={w_raw!r}, height={h_raw!r})."
            )
            continue

        if not has_tagged_cells:
            if w_val <= MIN_FALLBACK_CELL_SIZE + EPSILON or h_val <= MIN_FALLBACK_CELL_SIZE + EPSILON:
                continue
            fill_val = (
                _parse_inline_style(elem.get("style")).get("fill")
                or elem.get("fill")
                or ""
            ).strip().lower()
            is_solid_fill = fill_val not in {"none", "transparent"}
            if (
                vb_w > 0
                and vb_h > 0
                and is_solid_fill
                and abs(x_val) <= EPSILON
                and abs(y_val) <= EPSILON
                and abs(w_val - vb_w) <= EPSILON
                and abs(h_val - vb_h) <= EPSILON
            ):
                continue

        if w_val <= 0 or h_val <= 0:
            errors.append(
                f"Cell {cell_id} must have positive width/height, found w={_fmt(w_val)}, h={_fmt(h_val)}."
            )
            continue

        cells.append(
            CellRect(
                element=elem,
                cell_id=cell_id,
                cell_type=cell_type,
                x=x_val,
                y=y_val,
                width=w_val,
                height=h_val,
            )
        )

    return cells, errors


def _check_cells_bounds_and_overlaps(
    cells: Sequence[CellRect],
    vb_w: float,
    vb_h: float,
) -> list[str]:
    """Check cell existence, canvas bounds containment, and pairwise overlaps."""
    errors: list[str] = []
    if not cells:
        errors.append("No structural cell <rect> elements found (expected data-role='cell' or class='cell').")
        return errors

    if vb_w > 0 and vb_h > 0:
        for cell in cells:
            if (
                cell.x < -EPSILON
                or cell.y < -EPSILON
                or cell.right > vb_w + EPSILON
                or cell.bottom > vb_h + EPSILON
            ):
                errors.append(
                    f"Cell out of viewBox (0 0 {_fmt(vb_w)} {_fmt(vb_h)}): {cell.label()} "
                    f"reaches right={_fmt(cell.right)}, bottom={_fmt(cell.bottom)}."
                )

    for i in range(len(cells)):
        a = cells[i]
        for j in range(i + 1, len(cells)):
            b = cells[j]
            overlap_x = min(a.right, b.right) - max(a.x, b.x)
            overlap_y = min(a.bottom, b.bottom) - max(a.y, b.y)
            if overlap_x > OVERLAP_TOLERANCE and overlap_y > OVERLAP_TOLERANCE:
                errors.append(
                    f"Cell overlap ({_fmt(overlap_x)}px x {_fmt(overlap_y)}px) between "
                    f"[{a.label()}] and [{b.label()}]."
                )

    return errors


def _extract_text_lines(
    text_elem: ET.Element,
    parent_map: dict[ET.Element, ET.Element],
) -> list[TextLine]:
    """Extract positioned visual lines from a <text> element and its <tspan> children."""
    base_x = _parse_first_length(text_elem.get("x"))
    base_y = _parse_first_length(text_elem.get("y"))
    cur_x = 0.0 if base_x is None else base_x
    cur_y = 0.0 if base_y is None else base_y

    dx_root = _parse_first_length(text_elem.get("dx"))
    dy_root = _parse_first_length(text_elem.get("dy"))
    if dx_root is not None:
        cur_x += dx_root
    if dy_root is not None:
        cur_y += dy_root

    lines: list[TextLine] = []
    current_line: TextLine | None = None

    def append_chunk(raw_text: str | None, owner_elem: ET.Element) -> None:
        nonlocal current_line
        if raw_text is None or not raw_text.strip():
            return
        norm = re.sub(r"\s+", " ", raw_text)
        font_size = _resolve_font_size(owner_elem, parent_map)
        anchor = _resolve_text_anchor(owner_elem, parent_map)
        if current_line is None:
            norm = norm.lstrip()
            if not norm:
                return
            current_line = TextLine(
                x=cur_x,
                y=cur_y,
                text_anchor=anchor,
                segments=[(norm, font_size)],
            )
            lines.append(current_line)
        else:
            current_line.segments.append((norm, font_size))

    def walk_node(node: ET.Element, is_root: bool) -> None:
        nonlocal cur_x, cur_y, current_line
        if not is_root:
            x_attr = node.get("x")
            y_attr = node.get("y")
            dx_attr = node.get("dx")
            dy_attr = node.get("dy")

            has_new_x = x_attr is not None
            has_new_y = y_attr is not None
            new_x = _parse_first_length(x_attr) if has_new_x else None
            new_y = _parse_first_length(y_attr) if has_new_y else None
            dx_val = _parse_first_length(dx_attr) if dx_attr is not None else None
            dy_val = _parse_first_length(dy_attr) if dy_attr is not None else None

            if has_new_x and new_x is not None:
                cur_x = new_x
            if dx_val is not None:
                cur_x += dx_val

            if has_new_y and new_y is not None:
                cur_y = new_y
            if dy_val is not None:
                cur_y += dy_val

            starts_new_line = (
                (has_new_x and new_x is not None)
                or (has_new_y and new_y is not None)
                or (dy_val is not None and abs(dy_val) > EPSILON)
            )
            if starts_new_line:
                current_line = None

        append_chunk(node.text, node)
        for child in node:
            if _local_tag(child).lower() == "tspan":
                walk_node(child, is_root=False)
            append_chunk(child.tail, node)

    walk_node(text_elem, is_root=True)

    cleaned_lines: list[TextLine] = []
    for line in lines:
        segs = list(line.segments)
        while segs and not segs[0][0].lstrip():
            segs.pop(0)
        if segs:
            segs[0] = (segs[0][0].lstrip(), segs[0][1])
        while segs and not segs[-1][0].rstrip():
            segs.pop()
        if segs:
            segs[-1] = (segs[-1][0].rstrip(), segs[-1][1])
        if segs and "".join(s for s, _ in segs):
            cleaned_lines.append(
                TextLine(
                    x=line.x,
                    y=line.y,
                    text_anchor=line.text_anchor,
                    segments=segs,
                )
            )
    return cleaned_lines


def _build_group_cell_ownership(
    root: ET.Element,
    cells: Sequence[CellRect],
    parent_map: dict[ET.Element, ET.Element],
) -> tuple[dict[ET.Element, CellRect], set[ET.Element]]:
    """Map each <g> owning a single cell <rect> to that CellRect, and track groups containing cells."""
    cell_by_elem = {cell.element: cell for cell in cells}
    subtree_cells: dict[ET.Element, list[CellRect]] = {}
    groups_with_cells: set[ET.Element] = set()

    for elem in root.iter():
        if _local_tag(elem).lower() == "g":
            owned = [cell_by_elem[node] for node in elem.iter() if node in cell_by_elem]
            subtree_cells[elem] = owned
            if owned:
                groups_with_cells.add(elem)

    # Exclude wrapper <g> nodes that merely wrap a child <g> already owning that single cell.
    group_owner: dict[ET.Element, CellRect] = {}
    for g_elem, owned in subtree_cells.items():
        if len(owned) != 1:
            continue
        target_cell = owned[0]
        if parent_map.get(target_cell.element) is g_elem:
            group_owner[g_elem] = target_cell
            continue
        child_g_owns = any(
            child is not g_elem
            and _local_tag(child).lower() == "g"
            and len(subtree_cells.get(child, ())) == 1
            for child in g_elem
        )
        if not child_g_owns:
            group_owner[g_elem] = target_cell

    return group_owner, groups_with_cells


def _associate_text_to_cell(
    text_elem: ET.Element,
    lines: Sequence[TextLine],
    cells: Sequence[CellRect],
    parent_map: dict[ET.Element, ET.Element],
    group_owner: dict[ET.Element, CellRect],
    groups_with_cells: set[ET.Element],
) -> CellRect | None:
    """Associate a <text> element with its containing cell via <g> or spatial coordinates."""
    for anc in _ancestors(text_elem, parent_map):
        if _local_tag(anc).lower() != "g":
            continue
        if anc in group_owner:
            return group_owner[anc]
        if anc in groups_with_cells:
            break

    anchor_x = lines[0].x
    anchor_y = lines[0].y
    for cell in cells:
        if (
            cell.x - EPSILON <= anchor_x <= cell.right + EPSILON
            and cell.y - EPSILON <= anchor_y <= cell.bottom + EPSILON
        ):
            return cell
    return None


def _check_texts_and_collect_summary(
    root: ET.Element,
    cells: Sequence[CellRect],
    parent_map: dict[ET.Element, ET.Element],
) -> tuple[list[str], dict[CellRect, list[TextLine]], list[tuple[ET.Element, list[TextLine]]]]:
    """Validate text containment, overflow, and vertical baseline clipping."""
    errors: list[str] = []
    cell_texts: dict[CellRect, list[TextLine]] = {cell: [] for cell in cells}
    all_text_entries: list[tuple[ET.Element, list[TextLine]]] = []
    group_owner, groups_with_cells = _build_group_cell_ownership(root, cells, parent_map)

    for elem in root.iter():
        if _local_tag(elem).lower() != "text" or _is_in_defs(elem, parent_map):
            continue

        lines = _extract_text_lines(elem, parent_map)
        if not lines:
            continue

        all_text_entries.append((elem, lines))
        desc = _elem_descriptor(elem, parent_map)
        cell = _associate_text_to_cell(
            elem, lines, cells, parent_map, group_owner, groups_with_cells
        )

        if cell is None:
            first = lines[0]
            errors.append(
                f"Orphaned <text> outside all cells at (x={_fmt(first.x)}, y={_fmt(first.y)}) "
                f"{desc}: '{first.snippet()}'."
            )
            continue

        cell_texts[cell].extend(lines)

        min_x = cell.x + CELL_PADDING_X
        max_x = cell.right - CELL_PADDING_X
        max_width = cell.width - 2.0 * CELL_PADDING_X
        min_y = cell.y + CELL_PADDING_TOP
        max_y = cell.bottom - CELL_PADDING_BOTTOM

        for line in lines:
            est_width = line.estimated_width
            left_x, right_x = line.horizontal_bounds()

            if est_width > max_width + EPSILON:
                errors.append(
                    f"Text width overflow in {cell.label()} {desc}: "
                    f"est_width={_fmt(est_width)}px > max={_fmt(max_width)}px "
                    f"(len={len(line.full_text)}): '{line.snippet()}'."
                )
            elif left_x < min_x - HORIZ_TOLERANCE or right_x > max_x + HORIZ_TOLERANCE:
                errors.append(
                    f"Text horizontally exits cell bounds in {cell.label()} {desc}: "
                    f"span=[{_fmt(left_x)}, {_fmt(right_x)}] outside "
                    f"[{_fmt(min_x)}, {_fmt(max_x)}] (anchor={line.text_anchor}): '{line.snippet()}'."
                )

            if line.y < min_y - EPSILON or line.y > max_y + EPSILON:
                errors.append(
                    f"Text baseline clipped vertically in {cell.label()} {desc}: "
                    f"baseline y={_fmt(line.y)} outside [{_fmt(min_y)}, {_fmt(max_y)}]: "
                    f"'{line.snippet()}'."
                )

    return errors, cell_texts, all_text_entries


def _infer_effective_cell_types(
    cells: Sequence[CellRect],
    vb_w: float,
) -> dict[CellRect, str]:
    """Return effective cell_type per CellRect, inferring by geometry when data-cell-type is absent."""
    effective: dict[CellRect, str] = {}
    if not cells:
        return effective

    wide_threshold = vb_w * 0.75 if vb_w > 0 else 750.0
    max_cell_bottom = max(c.bottom for c in cells)
    grid_cells: list[CellRect] = []

    for cell in cells:
        if cell.cell_type:
            effective[cell] = cell.cell_type.lower()
            continue

        if cell.y < 60.0 and cell.height >= 48.0 and cell.bottom <= 140.0:
            effective[cell] = "header"
        elif cell.width >= wide_threshold and cell.height <= 64.0:
            if 60.0 <= cell.y < 240.0 and cell.bottom < max_cell_bottom - 30.0:
                effective[cell] = "setup"
            elif cell.bottom >= max_cell_bottom - 10.0:
                effective[cell] = "footer"
            elif cell.y < max_cell_bottom * 0.5:
                effective[cell] = "setup"
            else:
                effective[cell] = "footer"
        else:
            grid_cells.append(cell)

    if grid_cells:
        min_grid_x = min(g.x for g in grid_cells)
        max_grid_right = max(g.right for g in grid_cells)
        has_middle_col = any(
            g.x > min_grid_x + 8.0 and g.right < max_grid_right - 8.0
            for g in grid_cells
        )
        for g in grid_cells:
            if abs(g.x - min_grid_x) <= 8.0:
                effective[g] = "ingredient"
            elif has_middle_col and abs(g.right - max_grid_right) <= 8.0:
                effective[g] = "final"
            else:
                effective[g] = "action"

    return effective


def _check_required_content(
    cells: Sequence[CellRect],
    cell_texts: dict[CellRect, list[TextLine]],
    all_text_entries: Sequence[tuple[ET.Element, list[TextLine]]],
    parent_map: dict[ET.Element, ET.Element],
    vb_w: float,
) -> list[str]:
    """Verify presence of header/title, setup, >=3 ingredients, and >=2 action/final cells."""
    errors: list[str] = []

    effective_types = _infer_effective_cell_types(cells, vb_w)
    by_type: dict[str, list[CellRect]] = {}
    for cell, ctype in effective_types.items():
        if ctype:
            by_type.setdefault(ctype, []).append(cell)

    header_cells = by_type.get("header", [])
    has_header_text = any(bool(cell_texts.get(cell)) for cell in header_cells)
    has_large_title = any(
        _resolve_font_size(text_elem, parent_map) >= 18.0
        or any(fs >= 18.0 for line in lines for _, fs in line.segments)
        for text_elem, lines in all_text_entries
        if lines
    )
    if not (has_header_text or has_large_title):
        errors.append(
            "Missing cooking card title/header: expected data-cell-type='header' with text "
            "or a <text> title with font-size >= 18."
        )

    setup_cells = by_type.get("setup", [])
    has_setup_text = any(
        SETUP_TEXT_RE.search(line.full_text)
        for _, lines in all_text_entries
        for line in lines
    )
    if not (setup_cells or has_setup_text):
        errors.append(
            "Missing setup/prep section: expected at least one data-cell-type='setup' cell "
            "or setup/mise-en-place text."
        )

    ingredient_cells = by_type.get("ingredient", [])
    if len(ingredient_cells) < 3:
        errors.append(
            f"Insufficient ingredient rows: found {len(ingredient_cells)} "
            f"data-cell-type='ingredient' cell(s), require at least 3."
        )

    action_cells = by_type.get("action", [])
    final_cells = by_type.get("final", [])
    total_stage_cells = len(action_cells) + len(final_cells)
    if len(action_cells) < 1 or total_stage_cells < 2:
        errors.append(
            f"Insufficient cooking stage cells: found {len(action_cells)} action and "
            f"{len(final_cells)} final cell(s); require >= 1 action and >= 2 action+final total."
        )

    return errors


def _collect_defs_resources(
    root: ET.Element,
    parent_map: dict[ET.Element, ET.Element],
) -> tuple[dict[str, ET.Element], dict[str, ET.Element]]:
    """Collect <linearGradient id='...'> and <symbol id='...'> elements inside <defs>."""
    gradients: dict[str, ET.Element] = {}
    symbols: dict[str, ET.Element] = {}
    for elem in root.iter():
        if not _is_in_defs(elem, parent_map):
            continue
        tag_lower = _local_tag(elem).lower()
        elem_id = (elem.get("id") or "").strip()
        if not elem_id:
            continue
        if tag_lower == "lineargradient":
            gradients[elem_id] = elem
        elif tag_lower == "symbol":
            symbols[elem_id] = elem
    return gradients, symbols


def _extract_fill_url_targets(elem: ET.Element) -> list[str]:
    """Extract url(...) targets from an element's fill attribute and inline style fill."""
    candidates: list[str] = []
    fill_attr = elem.get("fill")
    if fill_attr:
        candidates.append(fill_attr)
    style_fill = _parse_inline_style(elem.get("style")).get("fill")
    if style_fill and style_fill != fill_attr:
        candidates.append(style_fill)

    targets: list[str] = []
    for raw in candidates:
        for match in FILL_URL_RE.finditer(raw):
            targets.append(match.group(2).strip())
    return targets


def _extract_stop_opacity(stop_elem: ET.Element) -> tuple[float | None, str]:
    """Extract stop-opacity from style or attribute, defaulting omitted value to 1.0."""
    style_props = _parse_inline_style(stop_elem.get("style"))
    raw = style_props.get("stop-opacity")
    if raw is None:
        raw = stop_elem.get("stop-opacity")
    if raw is None:
        return 1.0, "<omitted (default 1.0)>"
    raw_clean = raw.strip()
    try:
        val = float(raw_clean)
    except ValueError:
        return None, raw_clean
    if not math.isfinite(val):
        return None, raw_clean
    return val, raw_clean


def _check_gradient_stop_opacity(
    grad_id: str,
    grad_elem: ET.Element,
    referrer_desc: str,
) -> list[str]:
    """Verify every <stop> in a cell/overlay gradient has 0.0 <= stop-opacity <= 0.55."""
    errors: list[str] = []
    stops = [child for child in grad_elem if _local_tag(child).lower() == "stop"]
    for idx, stop_elem in enumerate(stops):
        opacity, raw_desc = _extract_stop_opacity(stop_elem)
        offset = stop_elem.get("offset")
        stop_label = f"<stop index={idx}" + (f" offset='{offset}'" if offset else "") + ">"
        if opacity is None:
            errors.append(
                f"Invalid stop-opacity '{raw_desc}' on {stop_label} in "
                f"<linearGradient id='{grad_id}'> (referenced by {referrer_desc})."
            )
        elif opacity < -EPSILON or opacity > MAX_OVERLAY_STOP_OPACITY + EPSILON:
            errors.append(
                f"Overlay contrast error: {stop_label} in <linearGradient id='{grad_id}'> "
                f"(referenced by {referrer_desc}) has stop-opacity={_fmt(opacity)} "
                f"(raw={raw_desc}); must be within [0, {_fmt(MAX_OVERLAY_STOP_OPACITY)}]."
            )
    return errors


def _check_defs_references_and_overlays(
    root: ET.Element,
    parent_map: dict[ET.Element, ET.Element],
) -> list[str]:
    """Verify gradient url(#id), <use> symbol #id, and cell/overlay stop-opacity <= 0.55."""
    errors: list[str] = []
    gradients, symbols = _collect_defs_resources(root, parent_map)
    checked_overlay_grads: set[str] = set()

    for elem in root.iter():
        tag_lower = _local_tag(elem).lower()
        desc = _elem_descriptor(elem, parent_map)

        fill_targets = _extract_fill_url_targets(elem)
        is_cell_or_non_canvas_rect = (
            tag_lower == "rect"
            and not _is_in_defs(elem, parent_map)
            and (elem.get("data-role") or "").strip().lower() != "canvas"
        )
        for target in fill_targets:
            if not target.startswith("#") or len(target) < 2:
                errors.append(
                    f"Malformed gradient reference fill='url({target})' on {desc}: "
                    "expected 'url(#<linearGradient-id>)'."
                )
                continue
            grad_id = target[1:]
            grad_elem = gradients.get(grad_id)
            if grad_elem is None:
                errors.append(
                    f"Missing gradient definition: {desc} references fill='url(#{grad_id})' "
                    "which does not match any <linearGradient id='...'> in <defs>."
                )
                continue
            if is_cell_or_non_canvas_rect and grad_id not in checked_overlay_grads:
                checked_overlay_grads.add(grad_id)
                errors.extend(_check_gradient_stop_opacity(grad_id, grad_elem, desc))

        if tag_lower == "use":
            href_val: str | None = None
            for attr_key, attr_val in elem.attrib.items():
                if _local_attr(attr_key).lower() in {"href", "xlink:href"}:
                    href_val = attr_val
                    if _local_attr(attr_key).lower() == "href":
                        break
            if href_val is None or not href_val.strip():
                errors.append(f"Malformed <use> element at {desc}: missing 'href' or 'xlink:href'.")
                continue
            ref = href_val.strip()
            if not ref.startswith("#") or len(ref) < 2:
                errors.append(
                    f"Malformed <use> reference '{ref}' at {desc}: expected '#<symbol-id>'."
                )
                continue
            sym_id = ref[1:]
            if sym_id not in symbols:
                errors.append(
                    f"Missing symbol definition: {desc} references '{ref}' "
                    "which does not match any <symbol id='...'> in <defs>."
                )

    return errors


def validate_file(path: str | Path) -> list[str]:
    """Validate a single SVG file and return a list of actionable error strings."""
    svg_path = Path(path)
    if not svg_path.is_file():
        return [f"File not found: {svg_path}"]

    try:
        raw_text = svg_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return [f"Unable to read UTF-8 file {svg_path}: {exc}"]

    try:
        tree = ET.parse(str(svg_path))
    except (ET.ParseError, OSError, UnicodeError) as exc:
        return [f"Malformed XML: {exc}"]

    root = tree.getroot()
    parent_map = _build_parent_map(root)

    errors: list[str] = []
    root_errors, vb_w, vb_h = _check_root_and_viewbox(root)
    errors.extend(root_errors)
    if _local_tag(root) != "svg":
        return errors

    errors.extend(_check_security_and_portability(root, parent_map, raw_text))
    errors.extend(_check_defs_references_and_overlays(root, parent_map))

    cells, cell_parse_errors = _extract_cells(root, parent_map, vb_w, vb_h)
    errors.extend(cell_parse_errors)
    errors.extend(_check_cells_bounds_and_overlaps(cells, vb_w, vb_h))

    text_errors, cell_texts, all_text_entries = _check_texts_and_collect_summary(
        root, cells, parent_map
    )
    errors.extend(text_errors)
    errors.extend(_check_required_content(cells, cell_texts, all_text_entries, parent_map, vb_w))

    return errors


def _collect_all_examples(repo_root: Path) -> list[Path]:
    """Return sorted example SVG paths across canonical and mirrored example folders."""
    dirs = (
        repo_root / "skills" / "cooking-card" / "references" / "examples",
        repo_root / "assets" / "examples",
    )
    template = dirs[0].parent / "svg-template.svg"
    collected: list[Path] = [template] if template.is_file() else []
    for folder in dirs:
        if folder.is_dir():
            collected.extend(sorted(p for p in folder.glob("*.svg") if p.is_file()))
    return collected


def _deduplicate_paths(paths: Iterable[Path]) -> list[Path]:
    """Preserve order while deduplicating paths by resolved location."""
    seen: set[Path] = set()
    unique: list[Path] = []
    for p in paths:
        key = p.resolve()
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def main(argv: Sequence[str] | None = None, repo_root: Path | None = None) -> int:
    """CLI entry point for validating one or more SVG files."""
    parser = argparse.ArgumentParser(
        description="Validate pure-SVG cooking card diagrams."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="Path(s) to .svg files to validate.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Validate all *.svg files in skills/cooking-card/references/examples and assets/examples.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    root = repo_root if repo_root is not None else REPO_ROOT
    targets: list[Path] = [Path(p) for p in args.paths]
    if args.all:
        targets.extend(_collect_all_examples(root))

    targets = _deduplicate_paths(targets)
    if not targets:
        print("FAIL: No SVG files specified or matched.", file=sys.stderr)
        return 1

    any_failed = False
    for target in targets:
        errors = validate_file(target)
        if errors:
            any_failed = True
            print(f"FAIL: {target}")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"PASS: {target}")

    return 1 if any_failed else 0


if __name__ == "__main__":
    sys.exit(main())
