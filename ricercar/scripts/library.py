#!/usr/bin/env python3
"""A library of primary sources, kept as plain files, that a person or an assistant can search and quote from.

  library.py add 2504.00025              an arXiv paper: PDF, text by page, and its TeX where there is any
  library.py add paper.pdf --key noether1918 --title "…" --authors "…" --date 1918
  library.py search "symmetry breaking"  every page or line that has all the words, in every source
  library.py show noether1918 4          the text of page 4 (or lines 80-120 of a source without pages)
  library.py check notes.md              is every quotation really in its source, on the page given?
  library.py list                        what is here
  library.py newer                       which arXiv papers have a later version than yours

Quotations are written “exact words” [key, p. 4]. Pages are counted from the front of the PDF.
The library is ./library unless you give --library. It needs Python 3.9 or later, and pdftotext or pypdf for PDFs.
The files are other people's work. The library tells git to ignore it; keep it out of anything else that is public.
"""
import argparse, datetime, functools, gzip, hashlib, html, io, json, pathlib, re, shutil, subprocess, sys, tarfile, time, unicodedata
import urllib.parse, urllib.request
import xml.etree.ElementTree as ET

ARXIV = re.compile(r"(?:arxiv:|https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/)?(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?(?:\.pdf)?$", re.I)
PAGE = "[[p. %d]]"
CITE = re.compile(r"[“\"]([^“”\"]+?)[”\"]\s*\[([\w.+-]+)(?:,\s*([^\]]*))?\]")
MAX_TEX = 20_000_000
# Old TeX fonts have no table of letters, so "fi" and its relatives come out as control characters.
LIGATURES = {0x1B: "ff", 0x1C: "fi", 0x1D: "fl", 0x1E: "ffi", 0x1F: "ffl", 0x0B: "ff", 0x0C: "fi", 0x0E: "ffi", 0x0F: "ffl"}


def stop(message):
    sys.exit("library: " + message)


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "ricercar-library/1.0 (personal research use)"})
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            return reply.read()
    except Exception as error:
        stop(f"couldn't get {url} ({error}). If this machine can't reach the site, download the file yourself and add it by name.")


def pdf_pages(path):
    if shutil.which("pdftotext") and shutil.which("pdfinfo"):
        read = lambda *more: subprocess.run(["pdftotext", "-enc", "UTF-8", *more, str(path), "-"], capture_output=True)
        count = re.search(rb"^Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(path)], capture_output=True).stdout, re.M)
        done = read()
        if done.returncode == 0 and count:
            pages = done.stdout.decode("utf-8", "replace").split("\f")[:-1]
            if len(pages) != int(count[1]):              # a control character was taken for the end of a page
                each = (read("-f", str(n), "-l", str(n)).stdout.decode("utf-8", "replace") for n in range(1, int(count[1]) + 1))
                pages = [page[:-1] if page.endswith("\f") else page for page in each]
            return [page.translate(LIGATURES) for page in pages]
    try:
        import pypdf
    except ImportError:
        stop("reading a PDF needs pdftotext (from Poppler) or the pypdf package")
    return [page.extract_text() or "" for page in pypdf.PdfReader(str(path)).pages]


def tex_from(blob):
    """The .tex and .bbl files of an arXiv source, joined. Nothing is unpacked to disk."""
    if blob[:4] == b"%PDF":
        return ""
    try:
        with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
            parts, size = [], 0
            for member in tar:
                if member.isfile() and member.name.lower().endswith((".tex", ".bbl")):
                    size += member.size
                    if size > MAX_TEX:
                        break
                    parts.append(f"%% file: {member.name}\n" + tar.extractfile(member).read().decode("utf-8", "replace"))
            return "\n".join(parts)
    except tarfile.ReadError:
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(blob)) as single:
                return single.read(MAX_TEX).decode("utf-8", "replace")
        except OSError:
            return ""


def arxiv_entries(ids):
    feed = ET.fromstring(fetch("https://export.arxiv.org/api/query?max_results=100&id_list=" + urllib.parse.quote(",".join(ids), safe=",/")))
    a = "{http://www.w3.org/2005/Atom}"
    for entry in feed.findall(a + "entry"):
        found = re.search(r"abs/(.+?)(v\d+)$", entry.findtext(a + "id", ""))
        if found:
            clean = lambda tag: " ".join(entry.findtext(a + tag, "").split())
            yield {"arxiv": found[1], "version": found[2], "title": clean("title"), "date": clean("published")[:10],
                   "version date": clean("updated")[:10], "authors": [" ".join(n.text.split()) for n in entry.iter(a + "name")],
                   "comment": " ".join((entry.findtext("{http://arxiv.org/schemas/atom}comment") or "").split())}


def make_key(meta, wanted, lib):
    if wanted:
        if not re.fullmatch(r"[\w.+-]+", wanted):
            stop("a key can hold letters, digits and . _ + - only")
        return wanted
    who = unicodedata.normalize("NFKD", (meta["authors"] or ["source"])[0].split()[-1]).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]", "", who) or "source"
    key = base + (meta["date"][:4] if meta["date"] else "")
    return next(key + s for s in ["", *"bcdefghijklmnopqrstuvwxyz"] if not (lib / (key + s)).exists())


def add(args, lib):
    found, tex, today = ARXIV.match(args.source), "", datetime.date.today().isoformat()
    if found and not pathlib.Path(args.source).exists():
        entries = list(arxiv_entries([found[1] + (found[2] or "")]))
        if not entries:
            stop(f"arXiv has no {found[1]}")
        meta = entries[0]
        name = meta["arxiv"] + meta["version"]
        meta["link"] = "https://arxiv.org/abs/" + name
        for old in lib.glob("*/meta.json"):
            if json.loads(old.read_text(encoding="utf-8")).get("link") == meta["link"]:
                stop(f"already here as {old.parent.name}")
        time.sleep(3)                                   # arXiv asks for three seconds between requests
        data, suffix = fetch("https://arxiv.org/pdf/" + name), ".pdf"
        if not args.no_tex:
            time.sleep(3)
            tex = tex_from(fetch("https://arxiv.org/e-print/" + name))
    else:
        path = pathlib.Path(args.source).expanduser()
        if not path.is_file():
            stop(f"{args.source} is neither a file here nor an arXiv number. Save the page or paper first, then add the file.")
        data, suffix = path.read_bytes(), path.suffix.lower()
        meta = {"title": args.title or path.stem, "authors": [a.strip() for a in (args.authors or "").split(";") if a.strip()],
                "date": args.date or "", "link": args.link or ""}
    if suffix not in (".pdf", ".txt", ".md", ".tex", ".html", ".htm"):
        stop(f"can't read {suffix or 'a file with no ending'}; save it as PDF, HTML or text")
    digest = hashlib.sha256(data).hexdigest()
    for old in lib.glob("*/meta.json"):
        if json.loads(old.read_text(encoding="utf-8")).get("sha256") == digest:
            stop(f"already here as {old.parent.name}")
    key = make_key(meta, args.key, lib)
    if (lib / key).exists():
        stop(f"{key} is taken; give another --key")
    folder = lib / (key + ".part")
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    if not (lib / ".gitignore").exists():                # other people's work: git leaves the whole folder alone
        (lib / ".gitignore").write_text("*\n", encoding="utf-8")
    try:
        original = folder / ("original" + suffix)
        original.write_bytes(data)
        if suffix == ".pdf":
            pages = pdf_pages(original)
            text = "".join(PAGE % n + "\n" + page.strip("\n") + "\n" for n, page in enumerate(pages, 1))
            meta["pages"], meta["empty pages"] = len(pages), [n for n, page in enumerate(pages, 1) if len(page.split()) < 5]
        else:
            text = data.decode("utf-8", "replace")
            if suffix in (".html", ".htm"):
                text = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", text)
                text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?i)<(br|/p|/h\d|/li|/div|/tr)\b[^>]*>", "\n", text)))
        (folder / "text.txt").write_text(text, encoding="utf-8")
        if tex.strip():
            (folder / "tex.txt").write_text(tex, encoding="utf-8")
        meta.update({"key": key, "sha256": digest, "added": today})
        (folder / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
        note = pathlib.Path(__file__).resolve().parent.parent / "templates" / "source.md"
        filled = note.read_text(encoding="utf-8") if note.exists() else "# [Title]\n"
        for blank, value in {"[Title]": meta["title"], "[Authors]": ", ".join(meta["authors"]) or "[Authors]", "[date]": meta["date"] or "[date]",
                             "[version]": meta.get("version", "[version]"), "[link]": meta["link"] or "[link]", "[key]": key}.items():
            filled = filled.replace(blank, value)
        (folder / "notes.md").write_text(filled, encoding="utf-8")
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    folder.rename(lib / key)
    print(f"Added {key}: {meta['title']}" + (f", {meta['pages']} pages" if "pages" in meta else "") + (", with its TeX" if tex.strip() else ""))
    if meta.get("empty pages"):
        print(f"Almost no text could be read on pages {', '.join(map(str, meta['empty pages']))}: figures or scans. Look at them in the PDF.")


def sources(lib):
    found = sorted(p.parent for p in lib.glob("*/meta.json") if not p.parent.name.endswith(".part"))
    if not found:
        stop(f"nothing in {lib} yet")
    return found


def pages_of(folder):
    """[(place, text)]: pages for a PDF, otherwise the whole text as one."""
    text = (folder / "text.txt").read_text(encoding="utf-8")
    parts = re.split(r"^\[\[p\. (\d+)\]\]\n", text, flags=re.M)
    return [(int(parts[i]), parts[i + 1]) for i in range(1, len(parts), 2)] if len(parts) > 1 else [(None, text)]


def plain(text):
    """The same words however a PDF broke, joined or curled them."""
    text = re.sub("[⁰¹²³⁴-⁹]+", lambda m: "^" + m[0], text)      # so that 10² isn't taken for 102
    text = unicodedata.normalize("NFKC", text).replace("\u00ad", "").casefold()
    text = re.sub(r"[‘’‛`´]", "'", re.sub(r"[“”„«»]", '"', re.sub(r"[‐‑‒–—―−]", "-", text)))
    return re.sub(r"\s+", " ", re.sub(r"(?<=[^\W\d_])-\s*(?=[^\W\d_])", "", text)).strip()


def search(args, lib):
    words, hits = [plain(w) for w in args.words], 0
    for folder in sources(lib):
        meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        for place, text in pages_of(folder):
            for n, block in enumerate([text] if place else text.splitlines(), 1):
                flat = plain(block)
                if all(w in flat for w in words):
                    hits += 1
                    at = flat.find(words[0])
                    where = f"p. {place}" if place else f"line {n}"
                    print(f"{folder.name}, {where}: …{flat[max(0, at - 80):at + 120]}…")
        notes = folder / "notes.md"
        for n, line in enumerate(notes.read_text(encoding="utf-8").splitlines() if notes.exists() else [], 1):
            if all(w in plain(line) for w in words):
                hits += 1
                print(f"{folder.name}, your notes, line {n}: {line.strip()[:200]}")
    print(f"{hits} places in {len(sources(lib))} sources, in the order of their keys. Words searched for: {', '.join(args.words)}")


def show(args, lib):
    folder = lib / args.key
    if not (folder / "meta.json").exists():
        stop(f"no source called {args.key}")
    span = re.fullmatch(r"(\d+)(?:-(\d+))?", args.where)
    if not span:
        stop("give a page or a range, such as 4 or 4-6")
    first, last = int(span[1]), int(span[2] or span[1])
    parts = pages_of(folder)
    if parts[0][0]:
        chosen = [(f"p. {n}", text) for n, text in parts if first <= n <= last]
    else:
        lines = parts[0][1].splitlines()[first - 1:last]
        chosen = [(f"lines {first}-{last}", "\n".join(lines))] if lines else []
    if not chosen:
        stop(f"{args.key} has no such place")
    for place, text in chosen:
        print(f"[{args.key}, {place}]\n{text.strip()}\n")


@functools.lru_cache(maxsize=None)
def joined_text(folder):
    """The whole source as one plain line, and where in it each page (or, without pages, each line) starts."""
    marks, joined, parts = [], "", pages_of(folder)
    if not parts[0][0]:
        parts = [(-n, line) for n, line in enumerate(parts[0][1].splitlines(), 1)]          # lines are kept as negative numbers
    for place, text in parts:
        piece = plain(re.sub(r"\A\s*\d{1,4}[ \t]*\n|\n[ \t]*\d{1,4}\s*\Z", "\n", text) if place > 0 else text)   # a printed page number
        glue = "" if re.search(r"[^\W\d_]-$", joined) else " "
        joined = (joined[:-1] if not glue else joined) + glue + piece
        marks.append((len(joined) - len(piece), place))
    return joined, marks


def find_quote(quote, folder):
    """Where a quotation is, as a set of pages (lines count as negative; "tex" if only the TeX has it), and what its dots leave out."""
    pieces = [p for p in (plain(x).strip(" .,;:") for x in re.split(r"…|\.\.\.|\[[^\]]*\]", quote)) if p]
    joined, marks = joined_text(folder)
    page_at = lambda at: [place for start, place in marks if start <= at][-1:] or [marks[0][1]]
    found, left_out, start = set(), [], joined.find(pieces[0]) if pieces else -1
    while start >= 0:
        at, gaps, good = start + len(pieces[0]), [], True
        for piece in pieces[1:]:
            later = joined.find(piece, at)
            if later < 0 or later - at > 3000:
                good = False
                break
            gaps.append(joined[at:later].strip())
            at = later + len(piece)
        if good:
            left_out = left_out if found else gaps
            found |= set(page_at(start)) | set(page_at(at - 1))
        start = joined.find(pieces[0], start + 1)
    if not found and pieces and (folder / "tex.txt").exists():
        if all(piece in plain((folder / "tex.txt").read_text(encoding="utf-8")) for piece in pieces):
            return {"tex"}, []
    return found, left_out


TURNS = re.compile(r"\b(not|no|never|none|neither|nor|cannot|without|except|unless|only|fail(?:s|ed)?|if|\w+n't)\b")


def check(args, lib):
    """Says what it looked at as well as what it found: a check that looked at nothing must not read as a pass."""
    text = pathlib.Path(args.file).read_text(encoding="utf-8")
    good, bad, look, unplaced, cited = 0, [], [], 0, set()
    for m in CITE.finditer(text):
        cited.add(m.start())
        quote, key, where = re.sub(r"\n[ \t]*>", "\n", m[1]), m[2], m[3] or ""
        line, folder = text.count("\n", 0, m.start()) + 1, lib / key
        name = f"line {line}: “{' '.join(quote.split())[:70]}” [{key}{', ' + where if where else ''}]: "
        if not (folder / "meta.json").exists():
            bad.append(name + "no such source in the library")
            continue
        (found, left_out), paged = find_quote(quote, folder), bool(pages_of(folder)[0][0])
        place = re.search((r"\bpp?\." if paged else r"\b(?:lines?|l\.)") + r"\s*(\d+)(?:\s*[-–]\s*(\d+))?", where)
        asked = {n if paged else -n for n in range(int(place[1]), int(place[2] or place[1]) + 1)} if place else set()
        turned = [w for gap in left_out for w in TURNS.findall(gap)]
        if not found:
            bad.append(name + "not found in the text. Open the source: it may be misquoted, or hold mathematics, a figure or a page heading that got in the way")
        elif place and not found & ({"tex"} | asked):
            bad.append(name + "found, but on " + ("p. " if paged else "line ") + ", ".join(str(abs(n)) for n in sorted(found, key=abs)))
        elif not where:
            bad.append(name + "found, but no place is given")
        elif turned:
            bad.append(name + "the dots leave out " + ", ".join(f"“{w}”" for w in dict.fromkeys(turned)) + ", which may change the meaning")
        else:
            good += 1
            unplaced += not place
            look += [name + f"the dots leave out “{gap[:160]}{'…' if len(gap) > 160 else ''}”" for gap in left_out if gap]
    for m in re.finditer(r"[“\"]([^“”\"]+)[”\"]", text):
        if m.start() not in cited and len(m[1].split()) > 2:
            bad.append(f"line {text.count(chr(10), 0, m.start()) + 1}: “{' '.join(m[1].split())[:70]}”: names no source")
    for m in re.finditer(r"(?:^[ \t]*>.*\n?)+", text, re.M):
        if not re.search("[“\"]", m[0]) and not re.match(r"\s*>\s*Distilled by", m[0]):
            bad.append(f"line {text.count(chr(10), 0, m.start()) + 1}: set as a quotation without quotation marks, so it wasn't checked")
    section, claims, loose, heads = "", 0, [], []
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("#"):
            section = line.strip("# ").casefold(); heads.append(section)
        elif section.startswith("what it says") and re.match(r"\s*[-*\d]+[.)]?\s+\S", line):
            claims += 1
            if not re.search(r"\[[\w.+-]+,[^\]]+\]", line):
                loose.append(f"line {n}: no place given: {line.strip()[:80]}")
    if heads and heads[0].startswith("distilled") and not claims:
        bad.append("there are no claims under “What it says”, so none were looked at")
    if not cited and not claims and not bad:
        bad.append("nothing was checked: no quotation here names a source")
    print("\n".join(bad + loose + [f"look: {x}" for x in look]), end="\n" if bad or loose or look else "")
    print(f"{good} of {len(cited)} quotations found where the note says."
          + (f" {unplaced} place{'' if unplaced == 1 else 's'} can't be checked here, such as a theorem or a section." if unplaced else "")
          + (f" {claims - len(loose)} of {claims} claims give a place." if claims else "")
          + " This compares words. It doesn't check that a paraphrase is fair.")
    sys.exit(bool(bad or loose))


def listing(args, lib):
    rows = [json.loads((f / "meta.json").read_text(encoding="utf-8")) for f in sources(lib)]
    for m in sorted(rows, key=lambda m: (m["date"], m["key"])):
        print(f"{m['key']}: {m['title']} · {', '.join(m['authors'][:3]) or 'authors not given'}{' and others' if len(m['authors']) > 3 else ''} · {m['date'] or 'no date'} {m.get('version', '')}".rstrip())


def newer(args, lib):
    mine = {m["arxiv"]: m for m in (json.loads((f / "meta.json").read_text(encoding="utf-8")) for f in sources(lib)) if m.get("arxiv")}
    if not mine:
        stop("no arXiv papers here")
    changed, seen, ids = 0, set(), list(mine)
    for i in range(0, len(ids), 100):
        time.sleep(3 if i else 0)
        for entry in arxiv_entries(ids[i:i + 100]):
            old = mine[entry["arxiv"]]
            seen.add(entry["arxiv"])
            if entry["version"] != old["version"] or "withdrawn" in entry["comment"].casefold():
                changed += 1
                print(f"{old['key']}: you have {old['version']}, arXiv has {entry['version']} of {entry['version date']}" + (f". Comment: {entry['comment']}" if entry["comment"] else ""))
    print(f"{changed} of {len(mine)} changed" + (f"; arXiv didn't answer for {', '.join(sorted(set(mine) - seen))}" if set(mine) - seen else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--library", default="library")
    s = p.add_subparsers(dest="do", required=True)
    a = s.add_parser("add"); a.add_argument("source"); a.add_argument("--no-tex", action="store_true")
    for name in ("key", "title", "authors", "date", "link"):
        a.add_argument("--" + name)
    s.add_parser("search").add_argument("words", nargs="+")
    v = s.add_parser("show"); v.add_argument("key"); v.add_argument("where")
    s.add_parser("check").add_argument("file")
    s.add_parser("list"); s.add_parser("newer")
    args = p.parse_args()
    {"add": add, "search": search, "show": show, "check": check, "list": listing, "newer": newer}[args.do](args, pathlib.Path(args.library).expanduser())


if __name__ == "__main__":
    main()
