#!/usr/bin/env python3
"""What a project claims, what each claim rests on, and every run behind it, kept as two plain tables.

  project.py new NAME                       a folder with claims.csv, runs.csv, decisions.md and project.md
  project.py run --question "…" --prediction "…" --confidence 70 --claim C3 -- python sweep.py --n 100
                                            runs the command and records it, whether it works or not
  project.py check                          gaps in the records: what rests on a guess, on a failed run, on nothing
  project.py trace C5                       everything C5 rests on, down to the bottom
  project.py impact C2                      everything that falls if C2 does

Run it inside the project's folder, or give --project. It states what the tables say. It can't tell whether a claim is true.
Keys and passwords of common shapes are left out of what is written down, and your home folder is written as ~. That can miss some:
keep them out of commands, and read runs/ before you share it. Python 3.9 or later.
"""
import argparse, csv, datetime, os, pathlib, platform, re, shlex, shutil, subprocess, sys

TEMPLATES = pathlib.Path(__file__).resolve().parent.parent / "templates" / "project"
KINDS = ("proved", "computed", "measured", "source", "assumed", "guessed")
REF = re.compile(r"\b([CR]\d+)\b")
SECRET = re.compile(r"""\b(?:sk|pk|rk)-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w{20,}|\bAKIA[0-9A-Z]{16}\b|\bhf_\w{20,}|\bAIza[\w-]{30,}
    |(?<=bearer[ ])[\w.~+/-]{8,}|(?<=://)[^/\s:@'"]+:[^/\s@'"]+(?=@)
    |(?<![\w-])(?P<name>--?[\w-]*(?:api[_-]?key|access[_-]?key|token|password|passwd|secret)(?=[=\s])
              |[\w-]*(?:api[_-]?key|access[_-]?key|token|password|passwd|secret)(?=\s*[=:]))
     (?P<gap>\s*[=:]\s*|\s+)(?!['"]?[-+\d.,eE]+['"]?(?:\s|$))(?P<value>[^\s'"]{3,})""", re.I | re.X)   # a number is a result, not a key


def without_secrets(text):
    """The text with keys and passwords taken out, and how many. It knows common shapes only."""
    out, n = SECRET.subn(lambda m: f"{m['name']}{m['gap']}[left out]" if m["name"] else "[left out]", text)
    return out, n


def stop(message):
    sys.exit("project: " + message)


def read(path):
    if not path.exists():
        stop(f"no {path.name} here. Go to the project's folder, or give --project")
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip(): (v or "").strip() if isinstance(v, str) else "" for k, v in row.items()} for row in csv.DictReader(f)]


def write(path, rows, fields):
    part = path.with_suffix(".part")
    with part.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    os.replace(part, path)


def fields(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return next(csv.reader(f))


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
    path = root / "runs.csv"
    rows, names = read(path), fields(path)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        stop("put the command after --")
    if args.claim and args.claim not in {c["ID"] for c in read(root / "claims.csv")}:
        stop(f"claims.csv has no {args.claim}")
    ident = "R%d" % (1 + max([int(r["ID"][1:]) for r in rows if re.fullmatch(r"R\d+", r["ID"])] or [0]))
    head, changed = git("rev-parse", "--short", "HEAD"), git("status", "--porcelain", "--untracked-files=no")
    version = (head + (", with changes not committed" if changed else "")) if head else "not in git"
    logs = root / "runs"
    logs.mkdir(exist_ok=True)
    typed, hidden = without_secrets(shlex.join(command).replace(str(pathlib.Path.home()), "~"))
    row = {"ID": ident, "Started": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "Question": args.question or "",
           "My prediction": args.prediction or "", "My confidence": args.confidence or "", "Command": typed, "Code version": version,
           "Data": args.data or "", "Seed": args.seed or "", "Machine": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}",
           "Outcome": "started", "Output": f"runs/{ident}.txt", "Claim": args.claim or ""}
    rows.append(row)
    write(path, rows, names)                             # written before it starts, so that a crash leaves a trace
    began, outcome, code = datetime.datetime.now(), "failed", 1
    try:
        with (logs / f"{ident}.txt").open("w", encoding="utf-8") as out:
            child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            for line in child.stdout:
                line_out, n = without_secrets(line)
                hidden += n
                print(line, end=""); out.write(line_out)
            code = child.wait()
        outcome = "finished" if code == 0 else f"failed, exit {code}"
    except KeyboardInterrupt:
        child.terminate(); outcome, code = "stopped by hand", 130
    except OSError as error:
        outcome = f"failed, {error.strerror or error}"
    took = datetime.datetime.now() - began
    rows = read(path)                                    # read again: another run may have been added meanwhile
    for r in rows:
        if r["ID"] == ident:
            r["Outcome"], r["Took"] = outcome, str(took).split(".")[0]
    write(path, rows, names)
    print(f"\n{ident}: {outcome}, {str(took).split('.')[0]}. Recorded in runs.csv; output in runs/{ident}.txt. "
          + (f"{hidden} thing{'s' if hidden != 1 else ''} that looked like a key or password {'were' if hidden != 1 else 'was'} left out. " if hidden else "")
          + ("The result column is still empty." if outcome == "finished" else "It stays in the table."))
    sys.exit(code)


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


def cited(row, keys):
    """Library keys named under "Rests on"."""
    return [k for k in re.findall(r"[A-Za-z][\w.+-]*", REF.sub("", row.get("Rests on", ""))) if k in keys]


def check(args, root):
    claims, runs, nodes, links = graph(root)
    lib, log = pathlib.Path(args.library).expanduser(), pathlib.Path(args.links).expanduser()
    keys = {p.parent.name for p in lib.glob("*/meta.json")} if lib.is_dir() else None
    sourced = [c for c in claims if c["Kind"].casefold() == "source" and c["State"].casefold() != "withdrawn"]
    how = {r["Library key"]: r.get("How it was read", "").casefold() for r in read(log) if r.get("Library key")} if log.exists() else {}
    out = []
    if sourced and keys is None:                         # what wasn't looked at is said, or it would read as a pass
        out.append(f"Not checked: whether claims from sources ({len(sourced)}) name real ones. There is no library at {lib}")
    elif sourced and not how:
        out.append(f"Not checked: how the sources were read. There is no link log with that column at {log}")
    out += [f"a row in {name}.csv has no ID: {next(v for v in r.values() if v)[:60]}" for name, rows in (("claims", claims), ("runs", runs)) for r in rows if not r["ID"] and any(r.values())]
    for c in claims:
        i, kind, gone = c["ID"], c["Kind"].casefold(), c["State"].casefold() == "withdrawn"
        if gone or not i:
            continue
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
        if kind == "source":
            named = cited(c, keys) if keys is not None else []
            if keys is not None and not named:
                out.append(f"{i} comes from a source, and names none that is in the library")
            out += [f"{i} rests on {k}, which has only been read as a distillation" for k in named if how.get(k, "").startswith("distilled")]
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
    _, _, nodes, links = graph(root)
    if args.id not in nodes:
        stop(f"no {args.id} in the tables")
    hit = [i for i in links if i != args.id and args.id in below(i, links)]
    print(f"If {args.id} falls, {len(hit)} other{'' if len(hit) == 1 else 's'} lose{'s' if len(hit) == 1 else ''} support:")
    for i in hit:
        print("  " + label(i, nodes) + ("" if args.id in links[i] else "  [indirectly]"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default=".")
    s = p.add_subparsers(dest="do", required=True)
    s.add_parser("new").add_argument("name")
    r = s.add_parser("run")
    for name in ("question", "prediction", "confidence", "claim", "seed", "data"):
        r.add_argument("--" + name)
    r.add_argument("command", nargs=argparse.REMAINDER)
    c = s.add_parser("check")
    c.add_argument("--library", default="../../library"); c.add_argument("--links", default="../../links.csv")
    s.add_parser("trace").add_argument("id"); s.add_parser("impact").add_argument("id")
    args = p.parse_args()
    root = pathlib.Path(args.project).expanduser()
    if args.do == "check":
        args.library, args.links = (str(root / x) if not pathlib.Path(x).expanduser().is_absolute() else x for x in (args.library, args.links))
    {"new": new, "run": run, "check": check, "trace": trace, "impact": impact}[args.do](args, root)


if __name__ == "__main__":
    main()
