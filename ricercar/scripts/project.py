#!/usr/bin/env python3
"""What a project claims, what each claim rests on, and every run behind it, kept as two plain tables.

  project.py new NAME                       a folder with claims.csv, runs.csv, decisions.md and project.md
  project.py run --question "…" --prediction "…" --confidence 70 --claim C3 -- python sweep.py --n 100
                                            runs the command and records it, whether it works or not
  project.py result R4 "gap 0.12" --came-true yes     what a run showed, and whether the prediction held
  project.py predictions                    how the predictions made before runs turned out, in counts
  project.py check                          gaps in the records: what rests on a guess, on a failed run, on nothing
  project.py trace C5                       everything C5 rests on, down to the bottom
  project.py impact C2                      everything that falls if C2 does
  project.py impact noether1918             everything that leans on a source, if it is retracted or corrected

Several runs can start at once, from any chat or assistant: one at a time changes runs.csv, and each gets its own number.
Run it inside the project's folder, or give --project. It states what the tables say. It can't tell whether a claim is true.
Keys and passwords of common shapes are left out of what is written down, and your home folder is written as ~. That can miss some:
keep them out of commands, and read runs/ before you share it. Python 3.9 or later.
"""
import argparse, contextlib, csv, datetime, os, pathlib, platform, re, shlex, shutil, signal, subprocess, sys

TEMPLATES = pathlib.Path(__file__).resolve().parent.parent / "templates" / "project"
KINDS = ("proved", "computed", "measured", "source", "assumed", "guessed")
REF = re.compile(r"\b([CR]\d+)\b")
KEYLIKE = r"(?:api|access|private|secret|signing|encryption|auth)[_-]?key|passw(?:or)?d|passphrase|secret|credentials?"
SHAPES = re.compile(r"""\b(?:sk|pk|rk)-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w{20,}|\bAKIA[0-9A-Z]{16}\b|\bhf_\w{20,}|\bAIza[\w-]{30,}
    |(?<=bearer[ ])[\w.~+/-]{8,}|(?<=://)[^/\s:@'"]+:[^/\s'"]+(?=@)""", re.I | re.X)
NAMED = re.compile(rf"""(?<!\w)(?P<name>--?[\w.-]*(?:{KEYLIKE}|token)(?=["']?[=\s:])|[\w.-]*(?:{KEYLIKE}|token)(?=\\?["']?\s*[=:]))
    (?P<gap>\\?["']?\s*[=:]\s*|\s+)(?P<value>(?P<mark>\\?["'])(?:(?!(?P=mark)).){{3,}}|[^\s"',;)}}\]]{{3,}})""", re.I | re.X)
NOT_SECRET = re.compile(r"none|null|true|false|\[left|\$|os\.|getenv|str\b|<", re.I)
TOKEN_FOR = {"api", "access", "auth", "refresh", "bearer", "session", "id", "hf", "github", "gh", "gitlab", "slack", "personal", "secret", "wandb"}


def secret_name(name, typed):
    """Is this the name of a key or password? In language-model work "token" mostly isn't, so it has to be typed as an option or say what it opens."""
    words = re.split(r"[_.-]+", re.sub(r"(?<=[a-z])(?=[A-Z])", "_", name.strip("-")).lower())
    if words[-1] != "token" or re.search(rf"(?:{KEYLIKE})$", name, re.I):
        return bool(re.search(rf"(?:{KEYLIKE})$", name, re.I))
    return words[-2] in TOKEN_FOR if len(words) > 1 else typed


def without_secrets(text, known=()):
    """The text with keys and passwords taken out, and how many. It knows common shapes only."""
    count = 0
    for value in known:                                  # what was hidden in the command is hidden in its output too
        count += text.count(value); text = text.replace(value, "[left out]")
    def named(m):
        nonlocal count
        value, number = m["value"].strip("\\\"'"), re.fullmatch(r"[-+\d.,eE]+", m["value"])
        token = m["name"].lower().endswith("token")
        looks = len(value) >= 16 and re.search(r"\d", value) and re.search(r"[A-Za-z]", value) and re.fullmatch(r"[\w.~+/=-]+", value)
        if NOT_SECRET.match(value) or not (secret_name(m["name"], m["name"].startswith("-")) or looks) or (token and number):
            return m[0]
        count += 1
        mark = m["mark"] or ""
        return f"{m['name']}{m['gap']}{mark}[left out]"
    text = NAMED.sub(named, text)
    text, n = SHAPES.subn("[left out]", text)
    return text, count + n


def without_secret_words(words):
    """The same for a command, word by word, before the shell's quoting is put back. Gives the values it hid as well."""
    out, hidden, inside, name = [], set(), 0, None
    for word in words:
        pair = re.fullmatch(r"(-{0,2}[\w.-]+)=(.+)", word, re.S)
        if name and not word.startswith("--") and not (name.lower().endswith("token") and re.fullmatch(r"[-+\d.,eE]+", word)):
            hidden.add(word); out.append("[left out]")
        elif pair and secret_name(pair[1], pair[1].startswith("-")) and not NOT_SECRET.match(pair[2]):
            hidden.add(pair[2]); out.append(pair[1] + "=[left out]")
        else:
            kept, n = without_secrets(word)
            out.append(kept); inside += n
        name = word if word.startswith("-") and "=" not in word and secret_name(word, True) else None
    return out, hidden, inside + len(hidden)


def stop(message):
    sys.exit("project: " + message)


def read(path):
    if not path.exists():
        stop(f"no {path.name} here. Go to the project's folder, or give --project")
    with path.open(newline="", encoding="utf-8-sig") as f:      # cells beyond the last column are kept under None, so that nothing typed is lost
        return [{k if k is None else k.strip(): v if k is None else (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def write(path, rows, fields):
    part = path.with_suffix(".part")
    with part.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields); w.writerows([r.get(n, "") for n in fields] + (r.get(None) or []) for r in rows)
    os.replace(part, path)


def fields(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        names = [n.strip() for n in next(csv.reader(f))]
    return names + [n for n in ("Came true", "Run by") if n not in names]        # tables from before 5.6.3 and 6.3.1 get them at the end


@contextlib.contextmanager
def alone(root):
    """One process at a time changes runs.csv. The system lets go of the lock if the process dies."""
    (root / "runs").mkdir(exist_ok=True)
    with (root / "runs" / ".lock").open("a+") as f:
        try:
            if os.name == "nt":
                import msvcrt
                while True:
                    try:
                        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1); break
                    except OSError as error:
                        if error.errno not in (13, 36):  # anything but "someone else has it"
                            raise
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX)
        except OSError as error:
            print(f"project: this disk can't lock files ({error.strerror}). Start runs one at a time here, or records can be lost.", file=sys.stderr)
        yield


def new(args, root):
    folder = pathlib.Path(args.name)
    if folder.exists():
        stop(f"{folder} is already there")
    shutil.copytree(TEMPLATES, folder)
    note = folder / "project.md"
    note.write_text(note.read_text(encoding="utf-8").replace("[Name]", folder.name).replace("[date]", datetime.date.today().isoformat(), 1), encoding="utf-8")
    print(f"Made {folder}: " + ", ".join(sorted(p.name for p in folder.iterdir())))


def git(*words):
    try:
        done = subprocess.run(["git", *words], capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else None
    except OSError:
        return None


def run(args, root):
    path, logs = root / "runs.csv", root / "runs"
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        stop("put the command after --")
    if args.claim and args.claim not in {c["ID"] for c in read(root / "claims.csv")}:
        stop(f"claims.csv has no {args.claim}")
    head, changed = git("rev-parse", "--short", "HEAD"), git("status", "--porcelain", "--untracked-files=no")
    version = (head + (", with changes not committed" if changed else "")) if head else "not in git"
    words, known, hidden = without_secret_words(command)
    known = sorted((k for k in known if len(k) > 5), key=len, reverse=True)
    typed = shlex.join(words).replace(str(pathlib.Path.home()), "~").replace("'[left out]'", "[left out]")
    row = {"Started": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "Question": args.question or "",
           "My prediction": args.prediction or "", "My confidence": args.confidence or "", "Command": typed, "Code version": version,
           "Data": args.data or "", "Seed": args.seed or "", "Machine": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}",
           "Outcome": "started", "Claim": args.claim or "", "Run by": args.by or ""}
    with alone(root):                                    # written before it starts, so that a crash leaves a trace
        rows = read(path)
        taken = [r["ID"] for r in rows] + [p.stem for p in logs.glob("R*.txt")]      # a number is never used twice, even if its row is gone
        ident = "R%d" % (1 + max([int(i[1:]) for i in taken if re.fullmatch(r"R\d+", i)] or [0]))
        row.update({"ID": ident, "Output": f"runs/{ident}.txt"})
        (logs / f"{ident}.txt").touch()
        write(path, rows + [row], fields(path))
    def halt(*_):
        nonlocal by
        by = "from outside"
        raise KeyboardInterrupt
    by, child = "by hand", None
    signal.signal(signal.SIGTERM, halt)                  # what a scheduler sends when time is up
    began, outcome, code = datetime.datetime.now(), "failed", 1
    try:
        with (logs / f"{ident}.txt").open("w", encoding="utf-8", buffering=1) as out:       # line by line, so that a killed job leaves what it had
            child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
            for line in child.stdout:
                kept, n = without_secrets(line, known)
                hidden += n
                print(line, end="", flush=True); out.write(kept)
            code = child.wait()
        outcome = "finished" if code == 0 else f"failed, exit {code}"
    except KeyboardInterrupt:
        outcome, code = f"stopped {by}", 130
        if child:
            child.terminate()
    except OSError as error:
        outcome = f"failed, {error.strerror or error}"
    row.update({"Outcome": outcome, "Took": str(datetime.datetime.now() - began).split(".")[0]})
    with alone(root):                                    # read again: others may have written meanwhile
        rows, back = read(path), ""
        mine = next((r for r in rows if r["ID"] == ident), None)
        if mine:
            mine.update({k: row[k] for k in ("Outcome", "Took")})
        else:
            rows.append(row); back = "Its row had gone from runs.csv while it ran, so it was put back. "
        write(path, rows, fields(path))
    print(f"\n{ident}: {outcome}, {row['Took']}. Recorded in runs.csv; output in runs/{ident}.txt. " + back
          + (f"Left out {hidden} thing{'s' if hidden != 1 else ''} that looked like a key or password. Others may remain, so read both before sharing. " if hidden else "")
          + (f"The result is still empty: project.py result {ident} \"…\"" + (" --came-true yes, no or unclear" if args.prediction else "") if outcome == "finished" else "It stays in the table."))
    sys.exit(code)


def result(args, root):
    path = root / "runs.csv"
    with alone(root):
        rows = read(path)
        r = next((r for r in rows if r["ID"] == args.id), None)
        if r is None:
            stop(f"runs.csv has no {args.id}")
        if args.came_true and not r["My prediction"]:
            stop(f"{args.id} had no prediction before it ran, so none can have come true")
        if (r["Result"] or r.get("Came true")) and not args.replace:
            stop(f"{args.id} already says “{r['Result']}”. If that was wrong, note why in decisions.md and give --replace")
        r["Result"] = args.text
        r["Came true"] = args.came_true or ""
        write(path, rows, fields(path))
    print(f"{args.id}: {args.text}" + (f" · predicted “{r['My prediction']}”, came true: {args.came_true or 'not said yet'}" if r["My prediction"] else ""))


def predictions(args, root):
    """Counts, and nothing about what they mean."""
    asked = [r for r in read(root / "runs.csv") if r["My prediction"]]
    known = [r for r in asked if r.get("Came true")]
    held = lambda rows: sum(r["Came true"].casefold() == "yes" for r in rows)
    sure = [r for r in known if re.fullmatch(r"\d+(?:\.\d+)?\s*%?", r["My confidence"]) and float(r["My confidence"].strip(" %")) >= 80]
    if len(known) < 5:
        for r in known:
            print(f"{r['ID']}: “{r['My prediction']}”, {r['My confidence'] or 'no confidence given'}. {r['Result']}. Came true: {r['Came true']}")
    else:
        print(f"Of {len(known)}, {held(known)} came true and {sum(r['Came true'].casefold() == 'unclear' for r in known)} are unclear."
              + (f" Of the {len(sure)} at least 80 sure, {held(sure)} did." if sure else ""))
    print(f"{len(asked) - len(known)} still without an answer." if asked else "No run here had a prediction.")


def graph(root):
    claims, runs = read(root / "claims.csv"), read(root / "runs.csv")
    nodes = {}
    for row in claims + runs:
        if row["ID"]:
            if row["ID"] in nodes:
                stop(f"two rows are called {row['ID']}")
            nodes[row["ID"]] = row
    links = {i: [x for x in REF.findall(r.get("Rests on", "")) if x != i] for i, r in nodes.items()}
    for r in runs:                                       # a run that names its claim supports it
        if r["Claim"] in links and r["ID"] not in links[r["Claim"]]:
            links[r["Claim"]].append(r["ID"])
    return claims, runs, nodes, links


def below(ident, links, seen=None):
    seen = set() if seen is None else seen
    for x in links.get(ident, []):
        if x not in seen:
            seen.add(x); below(x, links, seen)
    return seen


def label(ident, nodes):
    r = nodes.get(ident)
    if r is None:
        return f"{ident}: not in the tables"
    if ident[0] == "R":
        return f"{ident} (run, {r['Outcome'] or 'no outcome'}): {r['Question'] or r['Command']}"
    return f"{ident} ({r['Kind'] or 'no kind'}{', withdrawn' if r['State'].casefold() == 'withdrawn' else ''}): {r['Claim']}"


PLACE = r"(?:pp?\.|lines?\b|theorem|thm|lemma|prop|cor|def|section|sec\b|§|ch|fig|table|eq|appendix)"


def sources_in(row, keys=()):
    """What "Rests on" names besides claims and runs: library keys, and words that aren't a key."""
    named, other = [], []
    for part in re.split(r"[;\n]", REF.sub(" ", row.get("Rests on", ""))):
        found = [w.rstrip(".") for w in re.findall(r"[\w][\w.+-]*", part)]
        found = [w for w in found if w in keys or re.fullmatch(r"[A-Za-z][\w.+-]*\d{4}[a-z]?|\d{4}\.\d{4,5}(?:v\d+)?", w)]
        first = re.match(rf"\s*([A-Za-z][\w.+-]*),?\s+{PLACE}", part, re.I)
        found = found or ([first[1]] if first else [])
        rest = re.sub(r"\b(?:and|with|by|from|see)\b|[\s,.]+", " ", part).strip()
        named += found
        other += [rest] if rest and not found else []
    return list(dict.fromkeys(named)), other


def check(args, root):
    claims, runs, nodes, links = graph(root)
    lib, log = pathlib.Path(args.library).expanduser(), pathlib.Path(args.links).expanduser()
    keys = {p.parent.name for p in lib.glob("*/meta.json")} if lib.is_dir() else None
    live = [c for c in claims if c["ID"] and c["State"].casefold() != "withdrawn"]
    sourced = [c for c in live if c["Kind"].casefold() == "source" or sources_in(c, keys or ())[0]]
    how = {r["Library key"]: r.get("How it was read", "").casefold() for r in read(log) if r.get("Library key")} if log.exists() else {}
    out = []
    if sourced and keys is None:                         # what wasn't looked at is said, or it would read as a pass
        out.append(f"Not checked: whether the sources under {', '.join(c['ID'] for c in sourced)} are real ones. There is no library at {lib}")
    elif sourced and not how:
        out.append(f"Not checked: how the sources were read. There is no link log with that column at {log}")
    out += [f"a row in {name}.csv has no ID: {next(v for v in r.values() if v)[:60]}" for name, rows in (("claims", claims), ("runs", runs)) for r in rows if not r["ID"] and any(r.values())]
    out += [f"{r['ID'] or 'a row'} in {name}.csv has more cells than there are columns: probably a comma without quotation marks round it" for name, rows in (("claims", claims), ("runs", runs)) for r in rows if any(r.get(None) or [])]
    for c in live:
        i, kind = c["ID"], c["Kind"].casefold()
        under = below(i, links)
        if kind not in KINDS:
            out.append(f"{i} has no kind that is one of: {', '.join(KINDS)}")
        out += [f"{i} rests on {x}, which isn't in the tables" for x in links[i] if x not in nodes]
        if i in under:
            out.append(f"{i} rests on itself, through {', '.join(sorted(under - {i})) or 'nothing else'}")
        for x in sorted(under - {i}, key=lambda x: (x[0], int(x[1:]))):
            r = nodes.get(x)
            if r is None:
                continue
            if x[0] == "C" and r["State"].casefold() == "withdrawn":
                out.append(f"{i} rests on {x}, which was withdrawn")
            elif x[0] == "C" and kind == "proved" and r["Kind"].casefold() in ("guessed", "assumed", "computed", "measured"):
                out.append(f"{i} is called proved and rests on {x}, which is {r['Kind'].casefold()}")
            elif x[0] == "C" and kind in ("computed", "measured", "source") and r["Kind"].casefold() == "guessed":
                out.append(f"{i} rests on {x}, which is guessed")
        if kind in ("computed", "measured"):
            mine = [nodes[x] for x in links[i] if x[0] == "R" and x in nodes]
            if not mine:
                out.append(f"{i} is {kind}, and no run is named for it")
            elif not any(r["Outcome"].startswith("finished") for r in mine):
                out.append(f"{i} is {kind}, and none of its runs finished")
        if kind == "proved" and not c["Shown in"]:
            out.append(f"{i} is called proved, and nothing says where the proof is")
        named, other = sources_in(c, keys or ())
        if kind == "source" and not named:
            out.append(f"{i} comes from a source, and names none")
        for k in named if keys is not None else []:      # whatever kind of claim leans on it: a proof can rest on a paper too
            if k not in keys:
                out.append(f"{i} rests on {k}, which isn't in the library")
            elif how.get(k, "").startswith("distilled"):
                out.append(f"{i} rests on {k}, which has only been read as a distillation")
            elif how.get(k, "").startswith("not yet"):
                out.append(f"{i} rests on {k}, which hasn't been read yet")
            elif how and not how.get(k):
                out.append(f"{i} rests on {k}, and the link log doesn't say how it was read")
        out += [f"{i} rests on “{o}”, which isn't a claim, a run or a source, so it wasn't checked" for o in other]
        if kind not in ("assumed", "guessed"):
            who = c["Checked by"]
            if not who:
                out.append(f"{i} hasn't been checked by anyone")
            elif all(re.match(r"\s*(ai|an ai|a model|claude|gpt|codex|chatgpt|astra|opus|sonnet|haiku|fable|gemini|grok|llama|mistral|deepseek|qwen|copilot|llm)\b", w, re.I) for w in re.split(r"[;,]", who) if w.strip()):
                out.append(f"{i} has been checked only by AI ({who})")
    for r in runs:
        if r["Outcome"] in ("", "started"):
            out.append(f"{r['ID']} has no outcome: still going, or cut off")
        elif r["Outcome"].startswith("finished") and not r["Result"]:
            out.append(f"{r['ID']} finished, and its result isn't written down")
        elif r["Outcome"].startswith("finished") and r["My prediction"] and not r.get("Came true"):
            out.append(f"{r['ID']} had a prediction, and nobody has said whether it came true")
    print("\n".join(out) or "No gaps found in the tables.")
    count = lambda word: sum(r["Outcome"].startswith(word) for r in runs)
    print(f"\n{sum(c['State'].casefold() != 'withdrawn' for c in claims)} claims standing or open, {sum(c['State'].casefold() == 'withdrawn' for c in claims)} withdrawn. "
          f"{len(runs)} run{'' if len(runs) == 1 else 's'}: {count('finished')} finished, {count('failed')} failed, {count('stopped')} stopped. "
          f"{sum(bool(r['My prediction']) for r in runs)} had a prediction. This checks the records, not the claims.")
    sys.exit(bool(out))


def trace(args, root):
    _, _, nodes, links = graph(root)
    if args.id not in nodes:
        stop(f"no {args.id} in the tables")
    def walk(ident, depth, path):
        rest = nodes.get(ident, {}).get("Rests on", "")
        words = " ".join(REF.sub("", rest).replace(";", " ").replace(",", " ").split())
        print("  " * depth + label(ident, nodes) + (f"  [also: {words}]" if words else ""))
        for x in links.get(ident, []):
            if x in path:
                print("  " * (depth + 1) + f"{x}: already above, so this goes in a circle")
            else:
                walk(x, depth + 1, path | {x})
    walk(args.id, 0, {args.id})


def impact(args, root):
    claims, _, nodes, links = graph(root)
    if args.id in nodes:
        near = {i for i in links if args.id in links[i]}
    else:
        near = {c["ID"] for c in claims if args.id in sources_in(c, {args.id})[0]}
        if not near:
            stop(f"{args.id} isn't in the tables, and no claim names it as a source")
    hit = [i for i in links if i != args.id and (i in near or near & below(i, links))]
    print(f"If {args.id} falls, {len(hit)} other{'' if len(hit) == 1 else 's'} lose{'s' if len(hit) == 1 else ''} support:")
    for i in hit:
        print("  " + label(i, nodes) + ("" if i in near else "  [indirectly]"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default=".")
    s = p.add_subparsers(dest="do", required=True)
    s.add_parser("new").add_argument("name")
    r = s.add_parser("run")
    for name in ("question", "prediction", "confidence", "claim", "seed", "data", "by"):
        r.add_argument("--" + name)
    r.add_argument("command", nargs=argparse.REMAINDER)
    t = s.add_parser("result"); t.add_argument("id"); t.add_argument("text")
    t.add_argument("--came-true", choices=("yes", "no", "unclear")); t.add_argument("--replace", action="store_true")
    s.add_parser("predictions")
    c = s.add_parser("check")
    c.add_argument("--library", default="../../library"); c.add_argument("--links", default="../../links.csv")
    s.add_parser("trace").add_argument("id"); s.add_parser("impact").add_argument("id")
    args = p.parse_args()
    root = pathlib.Path(args.project).expanduser()
    if args.do == "check":
        args.library, args.links = (str(root / x) if not pathlib.Path(x).expanduser().is_absolute() else x for x in (args.library, args.links))
    {"new": new, "run": run, "result": result, "predictions": predictions, "check": check, "trace": trace, "impact": impact}[args.do](args, root)


if __name__ == "__main__":
    main()
