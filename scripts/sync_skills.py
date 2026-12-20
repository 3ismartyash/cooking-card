#!/usr/bin/env python3
"""Mirror canonical cooking-card skill and example SVGs across editor targets."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import sys
from typing import Sequence
import zipfile


REPO_ROOT = Path(__file__).resolve().parent.parent

CANONICAL_SKILL_REL = Path("skills") / "cooking-card"
MIRROR_SKILL_RELS = (
    Path(".agents") / "skills" / "cooking-card",
    Path(".claude") / "skills" / "cooking-card",
)
CANONICAL_EXAMPLES_REL = CANONICAL_SKILL_REL / "references" / "examples"
ASSETS_EXAMPLES_REL = Path("assets") / "examples"

IGNORED_DIR_NAMES = frozenset({"__pycache__"})
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo"})


def _sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_ignored(rel_path: Path) -> bool:
    """Return True for bytecode or cache artifacts that must not be mirrored."""
    if any(part in IGNORED_DIR_NAMES for part in rel_path.parts):
        return True
    return rel_path.suffix.lower() in IGNORED_SUFFIXES


def _collect_tree_files(root_dir: Path) -> dict[str, Path]:
    """Return mapping of POSIX relative file path -> absolute Path inside root_dir."""
    files: dict[str, Path] = {}
    if not root_dir.is_dir():
        return files
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIR_NAMES)
        base = Path(dirpath)
        for filename in sorted(filenames):
            full_path = base / filename
            rel_path = full_path.relative_to(root_dir)
            if not _is_ignored(rel_path):
                files[rel_path.as_posix()] = full_path
    return files


def _collect_tree_dirs(root_dir: Path) -> set[str]:
    """Return POSIX relative subdirectory paths inside root_dir."""
    dirs: set[str] = set()
    if not root_dir.is_dir():
        return dirs
    for dirpath, dirnames, _ in os.walk(root_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIR_NAMES)
        base = Path(dirpath)
        for dirname in dirnames:
            rel_dir = (base / dirname).relative_to(root_dir)
            dirs.add(rel_dir.as_posix())
    return dirs


def _collect_svg_files(folder: Path) -> dict[str, Path]:
    """Return mapping of filename -> Path for top-level *.svg files in folder."""
    if not folder.is_dir():
        return {}
    return {
        p.name: p
        for p in sorted(folder.glob("*.svg"))
        if p.is_file()
    }


def _diff_file_maps(
    canonical: dict[str, Path],
    target: dict[str, Path],
    target_label: str,
) -> list[str]:
    """Compare relative file sets and SHA-256 digests between canonical and target maps."""
    diffs: list[str] = []
    canonical_keys = set(canonical)
    target_keys = set(target)

    for rel in sorted(canonical_keys - target_keys):
        diffs.append(f"[{target_label}] MISSING: {rel}")

    for rel in sorted(target_keys - canonical_keys):
        diffs.append(f"[{target_label}] EXTRA: {rel}")

    for rel in sorted(canonical_keys & target_keys):
        src_hash = _sha256(canonical[rel])
        dst_hash = _sha256(target[rel])
        if src_hash != dst_hash:
            diffs.append(
                f"[{target_label}] MISMATCH: {rel} "
                f"(canonical={src_hash[:12]} != target={dst_hash[:12]})"
            )

    return diffs


def _mirror_tree(canonical_dir: Path, mirror_dir: Path) -> tuple[int, int]:
    """Mirror canonical_dir into mirror_dir, returning (copied_count, removed_count)."""
    canonical_files = _collect_tree_files(canonical_dir)
    canonical_dirs = _collect_tree_dirs(canonical_dir)
    mirror_files = _collect_tree_files(mirror_dir)

    mirror_dir.mkdir(parents=True, exist_ok=True)
    for rel_dir in sorted(canonical_dirs):
        (mirror_dir / rel_dir).mkdir(parents=True, exist_ok=True)

    removed = 0
    for rel in sorted(set(mirror_files) - set(canonical_files)):
        mirror_files[rel].unlink()
        removed += 1

    # Remove stale empty subdirectories inside mirror_dir bottom-up.
    for dirpath, _, _ in os.walk(mirror_dir, topdown=False):
        current = Path(dirpath)
        if current == mirror_dir:
            continue
        rel_dir = current.relative_to(mirror_dir)
        if rel_dir.as_posix() in canonical_dirs or _is_ignored(rel_dir):
            continue
        try:
            current.rmdir()
        except OSError:
            pass

    copied = 0
    for rel, src_path in sorted(canonical_files.items()):
        dst_path = mirror_dir / rel
        if not dst_path.exists() or _sha256(src_path) != _sha256(dst_path):
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst_path)
            copied += 1

    return copied, removed


def _sync_example_svgs(canonical_examples: Path, assets_examples: Path) -> tuple[int, int]:
    """Mirror *.svg files from canonical_examples to assets_examples."""
    canonical_svgs = _collect_svg_files(canonical_examples)
    assets_examples.mkdir(parents=True, exist_ok=True)
    target_svgs = _collect_svg_files(assets_examples)

    removed = 0
    for name in sorted(set(target_svgs) - set(canonical_svgs)):
        target_svgs[name].unlink()
        removed += 1

    copied = 0
    for name, src_path in sorted(canonical_svgs.items()):
        dst_path = assets_examples / name
        if not dst_path.exists() or _sha256(src_path) != _sha256(dst_path):
            shutil.copy2(src_path, dst_path)
            copied += 1

    return copied, removed


def bundled_files(repo_root: Path):
    for name in ("LICENSE", "scripts/validate_svg.py"):
        source = repo_root / name
        if source.is_file():
            yield source, repo_root / CANONICAL_SKILL_REL / name


def check_sync(repo_root: Path) -> list[str]:
    """Return list of sync diff messages; empty list means all targets are in sync."""
    canonical_skill_dir = repo_root / CANONICAL_SKILL_REL
    if not canonical_skill_dir.is_dir():
        return [f"Canonical skill directory missing: {canonical_skill_dir}"]

    diffs = [f"Outdated bundle: {dst}" for src, dst in bundled_files(repo_root)
             if not dst.is_file() or _sha256(src) != _sha256(dst)]
    canonical_files = _collect_tree_files(canonical_skill_dir)
    for mirror_rel in MIRROR_SKILL_RELS:
        mirror_dir = repo_root / mirror_rel
        mirror_files = _collect_tree_files(mirror_dir)
        diffs.extend(_diff_file_maps(canonical_files, mirror_files, mirror_rel.as_posix()))

    canonical_examples = repo_root / CANONICAL_EXAMPLES_REL
    assets_examples = repo_root / ASSETS_EXAMPLES_REL
    diffs.extend(
        _diff_file_maps(
            _collect_svg_files(canonical_examples),
            _collect_svg_files(assets_examples),
            ASSETS_EXAMPLES_REL.as_posix(),
        )
    )
    return diffs


def sync_all(repo_root: Path) -> list[str]:
    """Mirror canonical skill and example SVGs into all targets and return status lines."""
    canonical_skill_dir = repo_root / CANONICAL_SKILL_REL
    if not canonical_skill_dir.is_dir():
        raise FileNotFoundError(f"Canonical skill directory not found: {canonical_skill_dir}")

    for src, dst in bundled_files(repo_root):
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    summary: list[str] = []
    for mirror_rel in MIRROR_SKILL_RELS:
        copied, removed = _mirror_tree(canonical_skill_dir, repo_root / mirror_rel)
        summary.append(
            f"Synced {mirror_rel.as_posix()}: {copied} updated, {removed} removed."
        )

    copied, removed = _sync_example_svgs(
        repo_root / CANONICAL_EXAMPLES_REL,
        repo_root / ASSETS_EXAMPLES_REL,
    )
    summary.append(
        f"Synced {ASSETS_EXAMPLES_REL.as_posix()}: {copied} updated, {removed} removed."
    )
    return summary


def build_skill_zip(repo_root: Path, output_path: Path) -> int:
    """Package skills/cooking-card/ into a zip archive rooted at cooking-card/."""
    canonical_skill_dir = repo_root / CANONICAL_SKILL_REL
    if not canonical_skill_dir.is_dir():
        raise FileNotFoundError(f"Canonical skill directory not found: {canonical_skill_dir}")

    canonical_files = _collect_tree_files(canonical_skill_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for rel, src_path in sorted(canonical_files.items()):
            archive.write(src_path, arcname=f"cooking-card/{rel}")

    return len(canonical_files)


def main(argv: Sequence[str] | None = None, repo_root: Path | None = None) -> int:
    """CLI entry point for syncing, checking, or zip-packaging cooking-card skills."""
    parser = argparse.ArgumentParser(
        description="Sync skills/cooking-card/ to editor mirrors, assets/examples/, or a skill zip."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify mirrors and assets/examples/ match canonical files via SHA-256.",
    )
    parser.add_argument(
        "--zip",
        nargs="?",
        const="cooking-card.zip",
        default=None,
        metavar="OUTPUT_ZIP",
        help=(
            "Package skills/cooking-card/ into a zip archive rooted at cooking-card/ "
            "(default: cooking-card.zip). Cannot be combined with --check."
        ),
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.check and args.zip is not None:
        print("ERROR: --check and --zip cannot be combined.", file=sys.stderr)
        return 1

    root = repo_root if repo_root is not None else REPO_ROOT

    if args.zip is not None:
        zip_path = Path(args.zip)
        if not zip_path.is_absolute() and repo_root is not None:
            zip_path = root / zip_path
        try:
            count = build_skill_zip(root, zip_path)
        except OSError as exc:
            print(f"ZIP FAILED: {exc}", file=sys.stderr)
            return 1
        print(f"Packaged {count} files into {zip_path}")
        return 0

    if args.check:
        diffs = check_sync(root)
        if diffs:
            print("OUT OF SYNC:")
            for line in diffs:
                print(f"  - {line}")
            return 1
        print("IN SYNC: all mirrors and example SVGs match canonical sources.")
        return 0

    try:
        lines = sync_all(root)
    except OSError as exc:
        print(f"SYNC FAILED: {exc}", file=sys.stderr)
        return 1

    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
