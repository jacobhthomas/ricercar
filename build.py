#!/usr/bin/env python3
"""Builds the two editions of Ricercar from one source.

  python3 build.py           write ricercar/ (Claude) and astra/ricercar/ (Codex)
  python3 build.py --check   fail if they don't match the source, or if a file breaks one of the limits below
  python3 build.py --zip DIR also put a zip of each in DIR

Change source/ or editions/, never the built folders.
"""
import pathlib, re, shutil, sys, tempfile, zipfile

ROOT = pathlib.Path(__file__).resolve().parent
LIMIT = 18_000   # characters. Claude Code keeps about 5,000 tokens of a skill when a long chat is shortened


def edition(path):
    head, _, block = path.read_text(encoding="utf-8").partition("=== model\n")
    return {**dict(line.split(": ", 1) for line in head.strip().splitlines()), "block": block.strip()}


def build(ed, into):
    for f in sorted((ROOT / "source").rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts:
            out = into / f.relative_to(ROOT / "source")
            out.parent.mkdir(parents=True, exist_ok=True)
            data = f.read_bytes()
            if f.suffix == ".md":
                data = data.decode("utf-8").replace("{{model}}", ed["block"]).replace("{{call}}", ed["call"]).replace("{{version}}", ed["version"]).replace("{{edition}}", ed["model"]).encode("utf-8")
            out.write_bytes(data)


def problems(ed, folder):
    text = {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8") for p in folder.rglob("*.md")}
    skill = text["SKILL.md"]
    if len(skill) > LIMIT:
        yield f"SKILL.md has {len(skill)} characters; the limit is {LIMIT}"
    if not skill.startswith("---\nname: ricercar\n"):
        yield "SKILL.md must be named ricercar, like its folder"
    for name, body in text.items():
        if "{{" in body:
            yield f"{name} still has a blank to fill"
        for path in re.findall(r"`((?:references|templates|scripts)/[\w./-]+)`", body):
            if not (folder / path).exists():
                yield f"{name} names {path}, which isn't there"
    for ref in (folder / "references").glob("*.md"):
        if not any(ref.name in body for name, body in text.items() if name != f"references/{ref.name}"):
            yield f"nothing says when to read references/{ref.name}"


def same(a, b):
    files = lambda d: {p.relative_to(d): p.read_bytes() for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    x, y = files(a), files(b)
    return sorted(str(k) for k in x.keys() | y.keys() if x.get(k) != y.get(k))


def main():
    bad = []
    for path in sorted((ROOT / "editions").glob("*.md")):
        ed = edition(path)
        with tempfile.TemporaryDirectory() as tmp:
            fresh = pathlib.Path(tmp) / "ricercar"
            build(ed, fresh)
            bad += [f"{ed['folder']}: {p}" for p in problems(ed, fresh)]
            there = ROOT / ed["folder"]
            if "--check" in sys.argv:
                bad += [f"{ed['folder']}/{f} doesn't match the source" for f in (same(fresh, there) if there.exists() else ["(all of it)"])]
            else:
                shutil.rmtree(there, ignore_errors=True)
                shutil.copytree(fresh, there)
            if "--zip" in sys.argv and not bad:
                name = pathlib.Path(sys.argv[sys.argv.index("--zip") + 1]) / f"ricercar-{path.stem}-{ed['version']}.zip"
                with zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED) as z:
                    for f in sorted(p for p in fresh.rglob("*") if p.is_file()):
                        z.write(f, pathlib.Path("ricercar") / f.relative_to(fresh))
            print(f"{ed['folder']}: {ed['version']}, for {ed['model']}, SKILL.md {len((fresh / 'SKILL.md').read_text(encoding='utf-8'))} characters")
    print("\n".join(bad) or "All ok")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
