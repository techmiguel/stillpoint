"""Repository consistency checks that need no network and no EDA tools.

  * every relative link and image in the Markdown files points to a file that exists,
    and every #anchor to a heading that exists (GitHub's heading slugs);
  * the Gerber zip in hardware/fabrication holds exactly the files of the gerber/ folder,
    with the same content (line endings aside), so the zip that gets ordered is the
    board that kicad-verify checked.

Usage (from the repo root): python tools/check_repo.py
"""
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", "deps", "build", "node_modules"}
LINK = re.compile(r"\]\(([^)\s]+)\)|(?:src|href)=\"([^\"]+)\"")


def slug(heading):
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading.strip().lower())
    h = re.sub(r"[`*_]", "", h)
    keep = "".join(c for c in h if c.isalnum() or c in " -" or
                   (ord(c) > 127 and unicodedata.category(c)[0] in "LN"))
    return keep.replace(" ", "-")


def anchors(md):
    seen, out, fence = {}, set(), False
    for line in md.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"#{1,6}\s+(.*)", line)
        if m:
            a = slug(m.group(1))
            n = seen.get(a, 0)
            seen[a] = n + 1
            out.add(a if n == 0 else f"{a}-{n}")
    return out


def check_links():
    errors = []
    for md in sorted(ROOT.rglob("*.md")):
        if SKIP & set(md.relative_to(ROOT).parts):
            continue
        text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for m in LINK.finditer(text):
            url = m.group(1) or m.group(2)
            if re.match(r"[a-z][a-z0-9+.-]*:", url):
                continue
            path, _, frag = url.partition("#")
            target = (md.parent / path).resolve() if path else md
            where = md.relative_to(ROOT)
            if not target.exists():
                errors.append(f"{where}: link to a missing file: {url}")
            elif frag and target.suffix == ".md" and frag not in anchors(target):
                errors.append(f"{where}: link to a missing heading: {url}")
    return errors


def check_gerber_zip():
    fab = ROOT / "hardware" / "fabrication"
    folder = {p.name: p for p in (fab / "gerber").iterdir() if p.is_file()}
    errors = []
    with zipfile.ZipFile(fab / "stillpoint_revA_gerber.zip") as z:
        names = {Path(n).name: n for n in z.namelist() if not n.endswith("/")}
        for name in sorted(set(names) ^ set(folder)):
            errors.append(f"gerber zip and gerber/ differ: {name} is only in one of them")
        for name in sorted(set(names) & set(folder)):
            a = z.read(names[name]).replace(b"\r\n", b"\n")
            b = folder[name].read_bytes().replace(b"\r\n", b"\n")
            if a != b:
                errors.append(f"gerber zip and gerber/ differ in content: {name}")
    return errors


def main():
    errors = check_links() + check_gerber_zip()
    for e in errors:
        print(e)
    print("ok" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
