#!/usr/bin/env python3
"""A library of primary sources, kept as plain files, that a person or an assistant can search and quote from.

  library.py add 2504.00025              an arXiv paper: PDF, text by page, and its TeX where there is any
  library.py add paper.pdf --key noether1918 --title "…" --authors "…" --date 1918
  library.py search "symmetry breaking"  every page or line that has all the words, in every source
  library.py show noether1918 4          the text of page 4 (or lines 80-120 of a source without pages)
  library.py check notes.md              is every quotation really in its source, on the page given, and does every place exist?
  library.py list                        what is here
  library.py newer                       which arXiv papers have a later version than yours
  library.py refs paper.bib              does each reference exist, under that title, and was it retracted? Also .bbl, .tex, .md, .txt

Quotations are written “exact words” [key, p. 4]. Pages are counted from the front of the PDF.
The library is ./library unless you give --library. It needs Python 3.9 or later, and pdftotext or pypdf for PDFs.
The files are other people's work. The library tells git to ignore it; keep it out of anything else that is public.
"""
import argparse, datetime, difflib, functools, gzip, hashlib, html, io, json, os, pathlib, re, shutil, subprocess, sys, tarfile, time, unicodedata
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

ARXIV = re.compile(r"(?:arxiv:|https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/)?(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?(?:\.pdf)?$", re.I)
PAGE = "[[p. %d]]"
CITE = re.compile(r"[“\"]([^“”\"]+?)[”\"]\s*\[([\w.+-]+)(?:,\s*([^\]]*))?\]")
PLACED = re.compile(r"\[([\w.+-]+),\s*([^\]]+)\](?!\()")
PLACE = re.compile(r"pp?\.|lines?\b|l\.|theorem|thm|lemma|prop|corollar|cor\.|def|section|sec\.|§|chapter|ch\.|fig|table|eq|appendix|app\.|algorithm|remark|example|conjecture|abstract", re.I)
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>{}|\\]+)")
ARXIV_IN = re.compile(r"(?:arxiv(?:\.org/(?:abs|pdf|html)/|[:\s]\s*)|eprint\{)(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})|\b((?:hep|astro|cond|quant|math|gr|nucl|cs|physics)[a-z-]*/\d{7})\b", re.I)
SERIOUS = {"retraction": "retracted", "withdrawal": "withdrawn", "removal": "removed", "partial retraction": "partly retracted", "expression of concern": "an expression of concern was published"}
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
    folder = lib / f"{key}.{os.getpid()}.part"           # its own, in case another chat is adding the same source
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
    try:
        folder.rename(lib / key)
    except OSError:
        shutil.rmtree(folder, ignore_errors=True)
        stop(f"{key} was added meanwhile, perhaps by another chat")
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
    text = re.sub(r"(?<=[^\W\d_]{2})-\s*(?=[^\W\d_])|(?<=[^\W\d_])-\s*(?=[^\W\d_]{2})", "", text)      # broken or joined words, but not x-y
    return re.sub(r"\s+", " ", text).strip()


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


def whole(text, start, end, loose=(False, False)):
    """False if the words between start and end were cut out of a longer word or number: 0.1 from 0.15, 5 from -5, stable from unstable."""
    first, last, before, after = text[start], text[end - 1], text[max(0, start - 2):start], text[end:end + 2]
    if first.isdigit() and (re.search(r"\d[.,]?$|\^$|[.]$", before) or re.search(r"(?:^|[^\w)\]])-$", before)):
        return False
    if last.isdigit() and re.match(r"\d|[.,]\d|%", after):
        return False
    if last.isalnum() and after[:1] == "^":
        return False
    return not (first.isalnum() and before[-1:].isalnum() and not (loose[0] and first.isalpha())
                or last.isalnum() and after[:1].isalnum() and not (loose[1] and last.isalpha()))


def find_quote(quote, folder):
    """Where a quotation is, as a set of pages (lines count as negative; "tex" if only the TeX has it), what its dots leave out,
    the longer word or number it was cut from if that is the only place, and what else its sentence says."""
    cut_at, bits = r"(…|\.\.\.|\[[^\]]*\])", []
    split = re.split(cut_at, quote)
    for i in range(0, len(split), 2):                    # a word may be cut off next to [brackets], where the writer changed it openly
        piece = plain(split[i]).strip(" .,;:")
        if piece:
            bits.append((piece, (i > 0 and split[i - 1][0] == "[", i + 1 < len(split) and split[i + 1][0] == "[")))
    joined, marks = joined_text(folder)
    page_at = lambda at: [place for start, place in marks if start <= at][-1:] or [marks[0][1]]
    found, left_out, cut, around = set(), [], "", []
    def spots(text, piece, loose, since=0):
        nonlocal cut
        at = text.find(piece, since)
        while at >= 0:
            if whole(text, at, at + len(piece), loose):
                yield at
            elif not cut:
                cut = text[max(0, text.rfind(" ", 0, at) + 1):(text.find(" ", at + len(piece)) + 1 or len(text) + 1) - 1]
            at = text.find(piece, at + 1)
    for start in spots(joined, *bits[0]) if bits else ():
        at, gaps = start + len(bits[0][0]), []
        for piece, loose in bits[1:]:
            later = next(spots(joined, piece, loose, at), -1)
            if later < 0 or later - at > 3000:
                break
            gaps.append(joined[at:later].strip())
            at = later + len(piece)
        else:
            if not found:
                left_out = gaps
                earlier = re.split(r"[.;!?] ", joined[max(0, start - 200):start])[-1].strip()
                later = re.match(r"(?:[^.;!?]|[.;!?](?! ))*", joined[at:at + 200])[0].strip()
                around = [x for x in (earlier, later.strip(" .,;:")) if x]        # all of it: no list of words catches every limit
            found |= set(page_at(start)) | set(page_at(at - 1))
    if not found and bits and (folder / "tex.txt").exists():
        tex = plain((folder / "tex.txt").read_text(encoding="utf-8"))
        if all(next(spots(tex, *bit), None) is not None for bit in bits):
            return {"tex"}, [], "", []
    return found, left_out, "" if found else cut, around


TURNS = re.compile(r"\b(not|no|never|none|neither|nor|cannot|without|except|unless|only|fail(?:s|ed)?|if|\w+n't)\b")
LABEL = re.compile(r"(theorem|lemma|proposition|corollary|definition|conjecture|algorithm|table|fig)(?:ure)?s?\.?\s*([a-z]?\d+(?:\.\d+)*)", re.I)


def place_missing(key, where, lib):
    """(what is wrong, what to look at) with a place that a note gives: a source that isn't here, a page past the end, a theorem never mentioned."""
    folder = lib / key
    if not (folder / "meta.json").exists():
        return "no such source in the library", ""
    parts = pages_of(folder)
    paged, last = bool(parts[0][0]), parts[-1][0] or len(parts[0][1].splitlines())
    given = re.search((r"\bpp?\." if paged else r"\b(?:lines?|l\.)") + r"\s*(\d+)(?:\s*[-–]\s*(\d+))?", where)
    if given and not 1 <= int(given[1]) <= int(given[2] or given[1]) <= last:
        return f"the source has {last} {'pages' if paged else 'lines'}", ""
    label = LABEL.search(where)
    if label and not re.search(rf"{label[1].casefold()}(?:ure)?s?\.?\s*{re.escape(label[2].casefold())}(?!\w|\.\d)", joined_text(folder)[0]):
        return "", f"the text never says “{label[0]}”"
    return "", ""


def check(args, lib):
    """Says what it looked at as well as what it found: a check that looked at nothing must not read as a pass."""
    text = pathlib.Path(args.file).read_text(encoding="utf-8")
    good, bad, look, unplaced, cited, line_at = 0, [], [], 0, {}, lambda at: text.count("\n", 0, at) + 1
    for m in CITE.finditer(text):
        cited[m.start()] = m.end()
        quote, key, where = re.sub(r"\n[ \t]*>", "\n", m[1]), m[2], m[3] or ""
        folder = lib / key
        name = f"line {line_at(m.start())}: “{' '.join(quote.split())[:70]}” [{key}{', ' + where if where else ''}]: "
        if not (folder / "meta.json").exists():
            bad.append(name + "no such source in the library")
            continue
        (found, left_out, cut, around), paged = find_quote(quote, folder), bool(pages_of(folder)[0][0])
        place = re.search((r"\bpp?\." if paged else r"\b(?:lines?|l\.)") + r"\s*(\d+)(?:\s*[-–]\s*(\d+))?", where)
        asked = {n if paged else -n for n in range(int(place[1]), int(place[2] or place[1]) + 1)} if place else set()
        turned = [w for gap in left_out for w in TURNS.findall(gap)]
        if cut:
            bad.append(name + f"cut out of a longer word or number. The source has “{cut}”")
        elif not found:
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
            look += [name + f"the sentence also says “{x[:160]}”" for x in around]
    for m in re.finditer(r"[“\"]([^“”\"]+)[”\"]", text):
        if m.start() not in cited and len(m[1].split()) > 2:
            bad.append(f"line {line_at(m.start())}: “{' '.join(m[1].split())[:70]}”: names no source")
    for m in re.finditer(r"(?:^[ \t]*>.*\n?)+", text, re.M):
        if not re.search("[“\"]", m[0]) and not re.match(r"\s*>\s*Distilled by", m[0]):
            bad.append(f"line {line_at(m.start())}: set as a quotation without quotation marks, so it wasn't checked")
    wrong, seen = set(), set()                           # every other place the note gives, whether or not there is a quotation
    for m in PLACED.finditer(text):
        key, quoted = m[1], m.end() in cited.values()
        for n, part in enumerate(m[2].split(";")):
            other = re.match(r"\s*([\w.+-]+),\s*(.+)", part)
            key, where = (other[1], other[2]) if other and PLACE.match(other[2]) else (key, part.strip())
            if not PLACE.match(where) and not (lib / key / "meta.json").exists() and not re.search(r"[A-Za-z].*\d", key):
                continue                                 # [0, 1] is an interval, not a place
            seen.add(m.start())
            fault, doubt = place_missing(key, where, lib)
            if fault and not (quoted and n == 0):
                bad.append(f"line {line_at(m.start())}: [{key}, {where}]: {fault}")
            if fault:
                wrong.add(m.start())
            if doubt:
                look.append(f"line {line_at(m.start())}: [{key}, {where}]: {doubt}")
    section, claims, heads, at = "", [], [], 0
    for line in text.splitlines(keepends=True):
        if line.startswith("#"):
            section = line.strip("# \n").casefold(); heads.append(section)
        elif section.startswith("what it says") and re.match(r"\s*(?:[-*]|\d+[.)])\s+\S", line):
            claims.append([at, line])
        elif section.startswith("what it says") and line.strip() and claims and claims[-1][0] + len(claims[-1][1]) == at:
            claims[-1][1] += line                        # a claim can run over several lines
        elif section.startswith("what it says") and line.strip() and not line.startswith("Every line gives its place."):
            bad.append(f"line {line_at(at)}: outside the list, so its place wasn't checked: {line.strip()[:80]}")
        at += len(line)
    placed = 0
    for start, words in claims:
        given = [start + m.start() for m in PLACED.finditer(words) if start + m.start() in seen]
        if not given:
            bad.append(f"line {line_at(start)}: no place given: {' '.join(words.split())[:80]}")
        placed += bool(given) and not wrong & set(given)
    if heads and heads[0].startswith("distilled") and not claims:
        bad.append("there are no claims under “What it says”, so none were looked at")
    if not cited and not claims and not bad and not PLACED.search(text):
        bad.append("nothing was checked: no quotation here names a source")
    print("\n".join(bad + [f"look: {x}" for x in look]), end="\n" if bad or look else "")
    print(f"{good} of {len(cited)} quotations found where the note says."
          + (f" {unplaced} place{'' if unplaced == 1 else 's'} can't be checked here, such as a theorem or a section." if unplaced else "")
          + (f" {placed} of {len(claims)} claims give a place that exists." if claims else "")
          + " This compares words. It doesn't check that a paraphrase is fair.")
    sys.exit(bool(bad))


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


def ask(url, pause=0.3):
    """(reply, ""), (None, "no such number"), or (None, why it couldn't be asked)."""
    why = ""
    for wait in (0, 5, 20):
        time.sleep(wait or pause)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ricercar-library/1.0 (personal research use)"}), timeout=60) as reply:
                return reply.read(), ""
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None, "no such number"
            why = f"HTTP {error.code}"
        except OSError as error:
            why = str(getattr(error, "reason", error))
            break                                       # no network: trying again won't help
    return None, why


def title_words(title):
    title = re.sub(r"[’'‘]", "", re.sub(r"<[^>]+>|\\[a-zA-Z]+|[${}^_]", " ", html.unescape(title or "")))
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().casefold())


def same_title(a, b):
    """One title, allowing for a missing subtitle, a formula or a small difference in spelling?"""
    x, y = (" ".join(w) for w in sorted((title_words(a), title_words(b)), key=len))
    return bool(x) and ((x.count(" ") >= 2 and x in y) or difflib.SequenceMatcher(None, x, y).ratio() >= 0.8)


def crossref(message):
    title = " ".join([*(message.get("title") or [""])[:1], *(message.get("subtitle") or [])[:1]])
    found = {(u.get("type", "").replace("_", " "), "-".join(f"{n:02d}" for n in (u.get("updated", {}).get("date-parts") or [[]])[0] if n), u.get("DOI", "")) for u in message.get("updated-by", [])}
    marked = re.match(r"\W*(retracted|withdrawn)\b( article)?\s*:?\s*", title, re.I)
    if marked and not any(kind in SERIOUS for kind, *_ in found):
        found.add(("retraction", "", ""))
    return {"title": title[marked.end():] if marked else title, "notices": sorted(found), "doi": message.get("DOI", ""),
            "who": (message.get("author") or [{}])[0].get("family", "")}


def by_doi(doi):
    """What the registries say of a DOI: a record, None if there is no such number, or a string if they couldn't be asked."""
    at = urllib.parse.quote(doi, safe="")
    got, why = ask("https://api.crossref.org/works/" + at)
    if got:
        return crossref(json.loads(got)["message"])
    if why != "no such number":
        return why
    got, why = ask("https://api.datacite.org/dois/" + at)           # data sets, Zenodo
    if got:
        return {"title": (json.loads(got)["data"]["attributes"].get("titles") or [{}])[0].get("title", ""), "notices": []}
    if why != "no such number":
        return why
    got, why = ask("https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="/"))      # other agencies issue DOIs too
    return {"title": "", "notices": []} if got else None if why == "no such number" else why


def by_arxiv(number):
    """The same for arXiv. A withdrawn paper's latest version is empty, which arXiv marks with an I; the word
    "withdrawn" won't do, since it is also in the comments of papers that are still there."""
    got, why = ask("https://oaipmh.arxiv.org/oai?verb=GetRecord&metadataPrefix=arXivRaw&identifier=oai:arXiv.org:" + number, 3)
    if not got:
        return why
    at = {e.tag.split("}")[1]: e for e in ET.fromstring(got).iter()}                        # the last of each kind, so the latest version
    if "error" in at:
        return None if at["error"].get("code") == "idDoesNotExist" else at["error"].get("code")
    text = lambda tag: " ".join((at[tag].text or "").split()) if tag in at else ""
    gone = [e.text for e in at["version"] if e.tag.endswith("source_type")] == ["I"]
    return {"title": text("title"), "notices": [("withdrawal", " ".join(text("date").split()[1:4]), "arXiv")] if gone else [],
            "journal": text("doi").split(" ")[0], "who": (re.split(r",| and | \(", text("authors"))[0].split() or [""])[-1]}


def bib_entries(text):
    """The entries of a .bib file, as (key, fields)."""
    for start in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        if start[1].lower() in ("comment", "string", "preamble"):
            continue
        depth, end = 1, start.end()
        while end < len(text) and depth:
            depth += {"{": 1, "}": -1}.get(text[end], 0); end += 1
        body, fields = text[start.end():end - 1], {}
        for f in re.finditer(r"(\w+)\s*=\s*", body):
            rest = body[f.end():]
            if rest[:1] == "{":
                depth, i = 1, 1
                while i < len(rest) and depth:
                    depth += {"{": 1, "}": -1}.get(rest[i], 0); i += 1
                value = rest[1:i - 1]
            else:
                value = (re.match(r'"([^"]*)"|([^,\s}]+)', rest) or [""])[0].strip('"')
            fields.setdefault(f[1].lower(), " ".join(value.split()))
        yield start[2], fields


def number_in(text):
    text = urllib.parse.unquote(text.replace("\\_", "_"))
    doi, arxiv = DOI.search(text), ARXIV_IN.search(text)
    if doi:
        doi = doi[1].rstrip(".,;")
        if doi.count(")") > doi.count("("):
            doi = doi.rstrip(").,;")
        return ("arxiv", re.sub(r"v\d+$", "", doi[15:])) if doi.lower().startswith("10.48550/arxiv.") else ("doi", doi)
    return ("arxiv", arxiv[1] or arxiv[2]) if arxiv else None


def references(path):
    """(name, what the list says, number or None, authors) for each reference. From a .bib file what it says is the title; from any other, the whole line."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".bib":
        for key, f in bib_entries(text):
            yield key, f.get("title", ""), number_in(" ".join([f.get("doi", ""), "arXiv:" + f["eprint"] if f.get("eprint") else "", f.get("url", ""), f.get("note", ""), f.get("journal", "")])), f.get("author", "")
    elif "\\bibitem" in text:
        for part in re.split(r"\\bibitem\s*(?:\[[^\]]*\])?\s*", text)[1:]:
            key = re.match(r"\{([^}]*)\}", part)
            yield key[1] if key else "?", " ".join(part[key.end() if key else 0:].split()), number_in(part), ""
    else:
        for n, line in enumerate(text.splitlines(), 1):
            if number_in(line):
                yield f"line {n}", line.strip(), number_in(line), ""


def refs(args, lib):
    path = pathlib.Path(args.file).expanduser()
    if not path.is_file():
        stop(f"{args.file} isn't here")
    whole_line, seen, counts, bare, unasked = path.suffix.lower() != ".bib", {}, [0, 0], [], []

    def look(kind, n):
        if (kind, n) not in seen:
            seen[kind, n] = by_arxiv(n) if kind == "arxiv" else by_doi(n)
        return seen[kind, n]

    def named(who, text):
        return bool(title_words(who)) and set(title_words(who)) <= set(title_words(text))

    def titled(title, said):
        if whole_line:
            return len(title_words(title)) >= 3 and " ".join(title_words(title)) in " ".join(title_words(said))
        return same_title(title, said)

    for name, said, number, authors in references(path):
        say, wrong = [], False
        if number:
            got = look(*number)
        else:
            reply, got = ask("https://api.crossref.org/works?" + urllib.parse.urlencode({"query.bibliographic": f"{said} {authors}"[:300], "rows": 10}))
            if reply:
                near = [crossref(m) for m in json.loads(reply)["message"]["items"]]
                got = next((m for m in near if titled(m["title"], said) and named(m["who"], authors or said)), None)      # the title alone also fits reviews and encyclopedias
                if not got:
                    bare.append(name)
                    continue
                say.append(f"has no number in your list. Crossref has that title, by {got['who']}, as {got['doi']}.")
        if isinstance(got, str):
            unasked.append(name)
            print(f"{name}: couldn't be asked ({got}), so it hasn't been checked.")
            continue
        if got is None:
            say, wrong = [f"no registry has {number[1]}. Check the number first, then whether the source exists."], True
        else:
            journal = look("doi", got["journal"]) if got.get("journal") else None                  # a journal can retract what arXiv still has
            for kind, date, doi in got["notices"] + (journal["notices"] if isinstance(journal, dict) else []):
                wrong |= kind in SERIOUS
                say.append(" ".join(filter(None, [SERIOUS.get(kind) or f"has a notice: {kind or 'update'}", date, doi])) + ".")
            who = got.get("who", "")
            if number and got["title"] and said and not titled(got["title"], said) and not (whole_line and named(who, said)):     # many journals print no titles; then the author will do
                wrong = True
                say.append(f"{number[1]} is “{got['title']}”" + (f", by {who}" if who else "") + (". The line has neither that title nor that author." if whole_line else ". Your list gives another title."))
        counts[wrong] += 1
        for line in say:
            print(f"{name}: {line}")
    if bare:
        print("Not found by title and author, and no number to look up: " + ", ".join(bare) + ". Books, theses and web pages are often missing from Crossref, so this says nothing against them. Open them yourself.")
    print(f"{counts[0]} exist and have no retraction on record, {counts[1]} to look at, {len(bare)} not found by title, {len(unasked)} not asked. None of this says that a source supports what you cite it for.")
    sys.exit(bool(counts[1] or unasked))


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
    s.add_parser("refs").add_argument("file")
    args = p.parse_args()
    {"add": add, "search": search, "show": show, "check": check, "list": listing, "newer": newer, "refs": refs}[args.do](args, pathlib.Path(args.library).expanduser())


if __name__ == "__main__":
    main()
