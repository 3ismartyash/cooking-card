"""Build and smoke-test the public release using only the standard library."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from sync_skills import REPO_ROOT, CANONICAL_SKILL_REL, check_sync

SKILL = REPO_ROOT / CANONICAL_SKILL_REL
DIST = REPO_ROOT / "dist"
EXAMPLES = ("classic-brownies.svg", "garlic-butter-pasta.svg", "rajma-masala.svg")
FILES = ("SKILL.md", "LICENSE", "references/svg-spec.md", "references/svg-template.svg",
         "scripts/validate_svg.py", *("references/examples/" + name for name in EXAMPLES))


def package(name, files):
    path = DIST / (name + ".zip")
    with ZipFile(path, "w") as archive:
        for rel, data in sorted(files.items()):
            entry = ZipInfo("cooking-card/" + rel)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with TemporaryDirectory() as tmp, ZipFile(path) as archive:
        if archive.testzip() or set(archive.namelist()) != {"cooking-card/" + f for f in files}:
            raise ValueError(path)
        archive.extractall(tmp)
        folder = Path(tmp) / "cooking-card"
        if "SKILL.md" in files:
            if not files["SKILL.md"].startswith(b"---\nname: cooking-card\n"):
                raise ValueError("Invalid skill header")
            subprocess.run([sys.executable, "scripts/validate_svg.py",
                            "references/svg-template.svg",
                            *("references/examples/" + f for f in EXAMPLES)],
                           check=True, cwd=folder)
    return path


def main():
    drift = check_sync(REPO_ROOT)
    if drift:
        raise SystemExit("\n".join(drift))
    DIST.mkdir(exist_ok=True)
    files = {rel: (SKILL / rel).read_bytes().replace(b"\r\n", b"\n") for rel in FILES}
    assets = [package("cooking-card", files)]
    chat = files.copy()
    chat["SKILL.md"] += (
        b"\n## ChatGPT delivery\n\nUse the bundled references in this workspace. "
        b"Return a clickable download link to the SVG when file creation is available. "
        b"Never claim the validator ran without a successful tool result.\n"
    )
    assets.append(package("cooking-card-chatgpt", chat))
    samples = {f: files["references/examples/" + f] for f in EXAMPLES}
    assets.append(package("cooking-card-examples", {**samples, "LICENSE": files["LICENSE"]}))
    guide = DIST / "INSTALL.md"
    guide.write_bytes((REPO_ROOT / guide.name).read_bytes().replace(b"\r\n", b"\n"))
    assets.append(guide)
    sums = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in assets)
    (DIST / "SHA256SUMS.txt").write_text(sums, encoding="ascii", newline="\n")


if __name__ == "__main__":
    main()
