"""python3 tests/test_scripts.py: the two scripts, on small made-up sources and projects. Needs no network.
Each check has a case that must pass and one that must be caught."""
import csv, gzip, importlib.util, io, json, pathlib, shlex, shutil, subprocess, sys, tarfile, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIB, PROJ = ROOT / "source/scripts/library.py", ROOT / "source/scripts/project.py"
spec = importlib.util.spec_from_file_location("library", LIB); library = importlib.util.module_from_spec(spec); spec.loader.exec_module(library)

TEX = r"""\documentclass[twocolumn]{article}\usepackage[T1]{fontenc}\begin{document}
\section{Result} We find that the efficient estimator is unbiased for all finite samples, although only when the noise is
Gaussian and the sample is larger than ten. The configuration-dependent offset vanishes in the first-order approximation.
\clearpage\section{Limits} The proof fails for heavy tails; we have no counterexample. It ends with a sentence that runs on
\clearpage over the page break and stops here. $E = mc^2$ \end{document}"""


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.dir)

    def call(self, script, *args, cwd=None):
        done = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True, cwd=cwd or self.dir)
        return done.returncode, done.stdout + done.stderr


class Library(Base):
    def setUp(self):
        super().setUp()
        (self.dir / "essay.txt").write_text("On seeking\nTo seek is to be willing to be wrong.\nTo seek again is to have been.\n", encoding="utf-8")
        self.call(LIB, "add", "essay.txt", "--key", "essay", "--title", "On seeking", "--authors", "A. Person", "--date", "1920")

    def check(self, text):
        (self.dir / "n.md").write_text(text, encoding="utf-8")
        return self.call(LIB, "check", "n.md")

    def test_quotes_in_text(self):
        self.assertEqual(self.check("“willing to be wrong” [essay, line 2]")[0], 0)
        for bad, why in [("“willing to be right” [essay, line 2]", "not found"), ("“willing to be wrong” [other, line 2]", "no such source"),
                         ("“willing to be wrong” [essay]", "no place"), ("> “willing to\n> be wrong” [essay, line 2]\n“no” [essay, line 1]", "not found")]:
            code, said = self.check(bad)
            self.assertEqual((code, why in said), (1, True), (bad, said))

    def test_nothing_checked_is_not_a_pass(self):
        for text, why in [("", "nothing was checked"), ("They say “it cures all people”.", "names no source"), ("> It cured everyone. [essay, line 1]", "without quotation marks"),
                          ("# Distilled: On seeking\n## Findings\n- “willing to be wrong” [essay, line 2]", "What it says")]:
            code, said = self.check(text); self.assertEqual((code, why in said), (1, True), (text, said))
        self.assertEqual(self.check("> Distilled by a model on a date.\n\n“willing to be wrong” [essay, line 2]")[0], 0)

    def test_ellipsis_shows_what_it_hides(self):
        (self.dir / "drug.txt").write_text("It did not lower pressure in people, and we saw this in all twelve trials.\nThe rate was 10² per second.\n", encoding="utf-8")
        self.call(LIB, "add", "drug.txt", "--key", "drug")
        code, said = self.check("“It did … lower pressure in people” [drug, line 1]"); self.assertEqual((code, "“not”" in said), (1, True), said)
        code, said = self.check("“It did not lower pressure … in all twelve trials” [drug, line 1]"); self.assertEqual((code, "in people, and we saw this" in said), (0, True), said)
        self.assertEqual(self.check("“The rate was 102 per second” [drug, line 2]")[0], 1)
        self.assertEqual(self.check("“The rate was 10² per second” [drug, line 2]")[0], 0)

    def test_rest_of_the_sentence_is_always_shown(self):
        (self.dir / "trial.txt").write_text("Results were significant in one of nine tests.\nWe conjecture that the bound holds.\n", encoding="utf-8"); self.call(LIB, "add", "trial.txt", "--key", "t")
        for quote, rest in [("“Results were significant” [t, line 1]", "in one of nine tests"), ("“the bound holds” [t, line 2]", "we conjecture that")]:
            code, said = self.check(quote); self.assertEqual((code, rest in said), (0, True), said)

    def test_a_claim_outside_the_list_is_not_passed_over(self):
        code, said = self.check("# Distilled: x\n## What it says\nIt cured everyone.\n\n- A claim [essay, line 2]\n"); self.assertEqual((code, "It cured everyone" in said), (1, True), said)
        head = (ROOT / "source/templates/distillation.md").read_text(encoding="utf-8").split("- …")[0]
        self.assertEqual(self.check(head + "- A claim that runs\n  over two lines [essay, line 2]\n")[0], 0)

    def test_places_are_checked_or_said_not_to_be(self):
        code, said = self.check("“willing to be wrong” [essay, line 3]"); self.assertEqual((code, "on line 2" in said), (1, True), said)
        code, said = self.check("“willing to be wrong” [essay, Theorem 2]"); self.assertEqual((code, "1 place can't be checked" in said), (0, True), said)

    def test_ellipsis_must_keep_order(self):
        self.assertEqual(self.check("“To seek is … to be wrong” [essay, line 2]")[0], 0)
        self.assertEqual(self.check("“to be wrong … To seek is” [essay, line 2]")[0], 1)

    def test_claims_need_a_place(self):
        self.assertIn("no place given", self.check("## What it says\n- Seeking is hard.\n## What I added\n- A guess.")[1])
        self.assertEqual(self.check("## What it says\n- Seeking is hard [essay, line 2].\n## What I added\n- A guess.")[0], 0)

    def test_the_library_stays_out_of_git(self):
        subprocess.run(["git", "init", "-q", "."], cwd=self.dir); subprocess.run(["git", "add", "-A"], cwd=self.dir)
        names = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=self.dir, capture_output=True, text=True).stdout
        self.assertIn("essay.txt", names); self.assertNotIn("library/", names)

    def test_same_file_twice(self):
        self.assertIn("already here", self.call(LIB, "add", "essay.txt", "--key", "again")[1])

    def test_search_and_show(self):
        self.assertIn("essay, line 3", self.call(LIB, "search", "again")[1])
        self.assertIn("0 places", self.call(LIB, "search", "nowhere")[1])
        self.assertIn("willing", self.call(LIB, "show", "essay", "2")[1])

    @unittest.skipUnless(shutil.which("pdflatex"), "needs pdflatex")
    def test_pdf_pages_hyphens_ligatures(self):
        (self.dir / "p.tex").write_text(TEX); subprocess.run(["pdflatex", "-interaction=batchmode", "p.tex"], cwd=self.dir, capture_output=True)
        self.assertIn("3 pages", self.call(LIB, "add", "p.pdf", "--key", "p2020")[1])
        for good in ["“the efficient estimator is unbiased for all finite samples” [p2020, p. 1]", "“configuration-dependent offset vanishes in the first-order approximation” [p2020, p. 1]",
                     "“a sentence that runs on over the page break” [p2020, p. 2]", "“a sentence that runs on over the page break” [p2020, p. 3]", "“fails for heavy tails” [p2020, pp. 2-3]"]:
            self.assertEqual(self.check(good)[0], 0, (good, self.check(good)[1]))
        code, said = self.check("“fails for heavy tails” [p2020, p. 1]")
        self.assertEqual((code, "on p. 2" in said), (1, True), said)
        self.assertEqual(self.check("“the efficient estimator is unbiased for all samples” [p2020, p. 1]")[0], 1)   # one word dropped

    def feed(self, version="v2", comment=""):
        return (f'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:x="http://arxiv.org/schemas/atom"><entry><id>http://arxiv.org/abs/2501.00001{version}</id>'
                f'<title>A  Title</title><published>2025-01-02T00:00:00Z</published><updated>2025-03-04T00:00:00Z</updated>'
                f'<author><name>Zoë Müller</name></author><x:comment>{comment}</x:comment></entry></feed>').encode()

    def test_arxiv_without_network(self):
        tar = io.BytesIO()
        with tarfile.open(fileobj=tar, mode="w:gz") as t:
            for name, body in [("../../evil.tex", b"\\alpha is unitary"), ("run.sh", b"rm")]:
                info = tarfile.TarInfo(name); info.size = len(body); t.addfile(info, io.BytesIO(body))
        pages = ["first page words here now", "second page"]
        get = lambda url: self.feed() if "api/query" in url else b"%PDF fake" if "/pdf/" in url else tar.getvalue()
        lib = self.dir / "library"
        with mock.patch.object(library, "fetch", get), mock.patch.object(library, "pdf_pages", lambda p: pages), mock.patch.object(library.time, "sleep"), mock.patch("sys.stdout", io.StringIO()):
            for n in (0, 1):
                try:
                    with mock.patch.object(sys, "argv", ["library.py", "--library", str(lib), "add", "https://arxiv.org/abs/2501.00001"]):
                        library.main()
                except SystemExit as e:
                    self.assertEqual((n, "already here" in str(e)), (1, True), str(e))
        meta = json.loads((lib / "muller2025/meta.json").read_text(encoding="utf-8"))
        self.assertEqual((meta["version"], meta["title"], meta["date"], meta["empty pages"]), ("v2", "A Title", "2025-01-02", [2]))
        self.assertNotIn("rm", (lib / "muller2025/tex.txt").read_text())
        self.assertFalse((self.dir.parent / "evil.tex").exists())
        self.assertEqual(library.find_quote("is unitary", lib / "muller2025"), ({"tex"}, [], "", []))
        for version, comment, count in [("v2", "", "0 of 1"), ("v3", "", "1 of 1"), ("v2", "This paper has been withdrawn", "1 of 1")]:
            out = io.StringIO()
            with mock.patch.object(library, "fetch", lambda url: self.feed(version, comment)), mock.patch("sys.stdout", out):
                library.newer(None, lib)
            self.assertIn(count, out.getvalue())

    # Replies as the registries gave them on 29 December 2026, shortened.
    RETRACTED = {"DOI": "10.1021/am300292v", "title": ["Flexible and Microporous Chitosan Hydrogel/Nano ZnO Composite Bandages for Wound Dressing: In Vitro and In Vivo Evaluation"], "subtitle": [],
                 "updated-by": [{"DOI": "10.1021/acsami.9b11759", "type": "retraction", "label": "Retraction", "source": "retraction-watch", "updated": {"date-parts": [[2019, 7, 26]]}}],
                 "author": [{"given": "P. T.", "family": "Sudheesh Kumar", "sequence": "first"}]}
    FOLD = {"DOI": "10.1038/s41586-021-03819-2", "title": ["Highly accurate protein structure prediction with AlphaFold"], "author": [{"given": "John", "family": "Jumper"}]}
    FIXED = {**FOLD, "DOI": "10.1073/pnas.2422633122", "title": ["Generative AI without guardrails can harm learning"], "author": [{"family": "Bastani"}],
             "updated-by": [{"DOI": "10.1073/pnas.2518204122", "type": "correction", "updated": {"date-parts": [[2025, 8, 20]]}}]}
    SHANNON = [{"DOI": "10.1109/9780470544242.ch1", "title": ["A Mathematical Theory of Communication"], "subtitle": None}, {"DOI": "10.4135/9781412959384.n229", "title": ["Mathematical Theory of Communication, The"], "author": [{"family": "Rogers"}]},
               {"DOI": "10.1002/j.1538-7305.1948.tb01338.x", "title": ["A Mathematical Theory of Communication"], "author": [{"given": "C. E.", "family": "Shannon"}]}]

    def raw(self, title, authors, last, doi=""):
        return (f'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><GetRecord><record><metadata><arXivRaw xmlns="http://arxiv.org/OAI/arXivRaw/"><version version="v1"><date>Sun, 20 Oct 2019 16:57:52 GMT</date><size>1847kb</size></version>'
                f'<version version="v2"><date>Thu, 16 Apr 2020 03:01:55 GMT</date>{last}</version><title>{title}</title><authors>{authors}</authors><comments>Withdrawn from ICSA 2026</comments><doi>{doi}</doi></arXivRaw></metadata></record></GetRecord></OAI-PMH>').encode()

    def registries(self, url, pause=0):
        none = (None, "no such number")
        if "oaipmh" in url:
            return {"1910.09022": (self.raw("Diverse Behavior Is What Game AI Needs: Generating Varied Styles", "Ruimin Shen, Yan Zheng", "<size>0kb</size><source_type>I</source_type>"), ""),
                    "1706.03762": (self.raw("Attention Is All You Need", "Ashish Vaswani, Noam Shazeer", "<size>9kb</size><source_type>D</source_type>"), ""),
                    "2001.00001": (self.raw("A preprint whose journal version was retracted", "P. T. Kumar", "<size>9kb</size>", "10.1021/am300292v"), "")}.get(
                        url.rsplit(":", 1)[1], (b"<OAI-PMH xmlns='http://www.openarchives.org/OAI/2.0/'><error code='idDoesNotExist'>Nothing found</error></OAI-PMH>", ""))
        if "works?" in url:
            return json.dumps({"message": {"items": self.SHANNON}}).encode(), ""
        for work in (self.RETRACTED, self.FOLD, self.FIXED):
            if url.endswith(library.urllib.parse.quote(work["DOI"], safe="")):
                return json.dumps({"message": work}).encode(), ""
        return (None, "HTTP 503") if "crossref" in url and "busy" in url else none

    def refs(self, name, text, ask=None):
        (self.dir / name).write_text(text, encoding="utf-8"); out = io.StringIO()
        with mock.patch.object(library, "ask", ask or self.registries), mock.patch.object(sys, "argv", ["library.py", "refs", str(self.dir / name)]), mock.patch("sys.stdout", out):
            with self.assertRaises(SystemExit) as stop:
                library.main()
        return stop.exception.code, out.getvalue()

    def test_references_in_bibtex(self):
        code, said = self.refs("a.bib", """@article{fold, title = {Highly accurate protein structure prediction with {AlphaFold}}, doi = {10.1038/s41586-021-03819-2}, year=2021}
@misc{vaswani, title={Attention Is All You Need}, eprint={1706.03762}, archivePrefix={arXiv}}
@article{chitosan, title="Flexible and Microporous Chitosan Hydrogel/Nano {ZnO} Composite Bandages for Wound Dressing", doi="10.1021/am300292v"}
@article{nowhere, title={A result nobody has seen}, doi={10.1038/s41586-099-99999-9}}
@article{swapped, title={Deep residual learning for image recognition}, doi={10.1038/s41586-021-03819-2}}
@misc{gone, title={Diverse Behavior Is What Game {AI} Needs}, url={https://arxiv.org/abs/1910.09022v6}}
@misc{later, title={A preprint whose journal version was retracted}, eprint={2001.00001}}
@article{bastani, title={Generative {AI} without guardrails can harm learning}, doi={10.1073/pnas.2422633122}}
@article{shannon, title={A Mathematical Theory of Communication}, author={Shannon, C. E.}}
@book{cover, title={Elements of Information Theory}, author={Cover, T. and Thomas, J.}}
@article{late, title={Busy}, doi={10.1000/busy}}
@comment{not a reference}
""")
        for want in ["chitosan: retracted 2019-07-26 10.1021/acsami.9b11759.", "nowhere: no registry has 10.1038/s41586-099-99999-9", "swapped: 10.1038/s41586-021-03819-2 is “Highly accurate", "gone: withdrawn 16 Apr 2020 arXiv.",
                     "later: retracted 2019-07-26", "bastani: has a notice: correction 2025-08-20", "by Shannon, as 10.1002/j.1538-7305.1948.tb01338.x", "no number to look up: cover.", "late: couldn't be asked (HTTP 503)",
                     "4 exist and have no retraction on record, 5 to look at, 1 not found by title, 1 not asked"]:
            self.assertIn(want, said)
        for quiet in ("fold:", "vaswani:", "comment"):                  # vaswani's comment says "Withdrawn from ICSA 2026"; the paper is still there
            self.assertNotIn(quiet, said)
        self.assertEqual(code, 1)

    def test_references_without_titles(self):
        code, said = self.refs("b.bbl", r"""\begin{thebibliography}{9}
\bibitem{J} J.~Jumper {\it et al.}, Nature {\bf 596}, 583 (2021), \href{https://doi.org/10.1038/s41586-021-03819-2}{doi}.
\bibitem{K} A.~Kitaev, Ann.\ Phys.\ {\bf 303}, 2 (2003), doi:10.1038/s41586-021-03819-2.
\bibitem{V} A.~Vaswani, \eprint{1706.03762}.
\end{thebibliography}""")
        self.assertIn("K: 10.1038/s41586-021-03819-2 is “Highly accurate protein structure prediction with AlphaFold”, by Jumper. The line has neither", said)
        self.assertIn("2 exist and have no retraction on record, 1 to look at", said); self.assertEqual(code, 1)

    def test_references_without_network(self):
        code, said = self.refs("c.md", "- Vaswani et al., [Attention Is All You Need](https://arxiv.org/abs/1706.03762)\n- no reference here\n", lambda url, pause=0: (None, "no route"))
        self.assertIn("couldn't be asked (no route), so it hasn't been checked", said); self.assertIn("0 exist", said); self.assertEqual(code, 1)

    def test_numbers_in_text(self):
        for text, want in [("doi:10.1000/part(2).", ("doi", "10.1000/part(2)")), ("(doi:10.1016/S0140-6736(26)00603-3).", ("doi", "10.1016/S0140-6736(26)00603-3")), ("https://doi.org/10.48550/arXiv.1706.03762v2", ("arxiv", "1706.03762")), ("see 10.1007/978-3-642\\_1.", ("doi", "10.1007/978-3-642_1")),
                           ("arXiv:hep-th/9803131 [hep-th]", ("arxiv", "hep-th/9803131")), ("1234.56789 metres", None)]:
            self.assertEqual(library.number_in(text), want, text)

    def test_plain_gzip_source(self):
        self.assertEqual(library.tex_from(gzip.compress(b"\\beta")), "\\beta")
        self.assertEqual(library.tex_from(b"%PDF-1.5"), "")


class Project(Base):
    def setUp(self):
        super().setUp(); self.call(PROJ, "new", "noise"); self.at = self.dir / "noise"

    def table(self, name, rows):
        path = self.at / f"{name}.csv"; names = path.read_text().splitlines()[0].split(',')
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, names, restval=""); w.writeheader(); w.writerows(rows)

    def rows(self, name):
        return list(csv.DictReader(io.StringIO((self.at / f"{name}.csv").read_text())))

    def p(self, *args):
        return self.call(PROJ, *args, cwd=self.at)

    def claim(self, i, kind, rests="", **more):
        return {"ID": i, "Claim": f"claim {i}", "Kind": kind, "Rests on": rests, "Shown in": "note.tex", "Checked by": "second method", "State": "standing", **more}

    def test_clean_project(self):
        self.table("claims", [self.claim("C1", "assumed"), self.claim("C2", "computed", "C1; R1")])
        self.table("runs", [{"ID": "R1", "Outcome": "finished", "Result": "0.3"}])
        code, said = self.p("check"); self.assertEqual((code, "No gaps" in said), (0, True), said)

    def test_each_gap_is_caught(self):
        ok = {"ID": "R1", "Outcome": "finished", "Result": "1"}
        for claims, runs, why in [
                ([self.claim("C1", "guessed"), self.claim("C2", "source", "C1"), self.claim("C3", "proved", "C2")], [], "C3 is called proved and rests on C1, which is guessed"),
                ([self.claim("C1", "assumed", State="withdrawn"), self.claim("C2", "proved", "C1")], [], "which was withdrawn"),
                ([self.claim("C1", "proved", "C2"), self.claim("C2", "proved", "C1")], [], "rests on itself"),
                ([self.claim("C1", "proved", "C9")], [], "isn't in the tables"),
                ([self.claim("C1", "computed")], [], "no run is named"),
                ([self.claim("C1", "computed", "R1")], [{"ID": "R1", "Outcome": "failed, exit 1"}], "none of its runs finished"),
                ([self.claim("C1", "computed", "R1", **{"Checked by": "AI: any model"})], [ok], "only by AI"),
                ([self.claim("C1", "computed", "R1", **{"Checked by": ""})], [ok], "hasn't been checked"),
                ([self.claim("C1", "proved", **{"Shown in": ""})], [], "where the proof is"),
                ([self.claim("C1", "certain")], [], "has no kind"),
                ([], [{"ID": "R1", "Outcome": "started"}], "no outcome"),
                ([], [{"ID": "R1", "Outcome": "finished"}], "isn't written down")]:
            self.table("claims", claims); self.table("runs", runs)
            code, said = self.p("check"); self.assertEqual((code, why in said), (1, True), (why, said))

    def test_what_was_not_checked_is_said(self):
        self.table("claims", [self.claim("C1", "source", "noether1918 p. 4")])
        code, said = self.p("check", "--library", "../nowhere", "--links", "../nowhere.csv"); self.assertEqual((code, "Not checked" in said, "No gaps" in said), (1, True, False), said)
        (self.dir / "lib/noether1918").mkdir(parents=True); (self.dir / "lib/noether1918/meta.json").write_text("{}")
        code, said = self.p("check", "--library", "../lib", "--links", "../nowhere.csv"); self.assertEqual((code, "how the sources were read" in said), (1, True), said)
        self.table("claims", [self.claim("", "proved")]); code, said = self.p("check"); self.assertEqual((code, "has no ID" in said), (1, True), said)
        self.table("claims", [self.claim("C1", "proved", **{"Checked by": "Gemini 4"})]); self.assertIn("only by AI", self.p("check")[1])

    def test_ai_and_a_person_is_not_only_ai(self):
        self.table("claims", [self.claim("C1", "proved", **{"Checked by": "AI: any model; a coauthor"})])
        self.assertEqual(self.p("check")[0], 0)

    def test_source_read_only_as_distillation(self):
        (self.dir / "lib/noether1918").mkdir(parents=True); (self.dir / "lib/noether1918/meta.json").write_text("{}")
        self.table("claims", [self.claim("C1", "source", "noether1918 p. 4")])
        for how, code in [("distilled only", 1), ("direct, pp. 1-6", 0)]:
            (self.dir / "links.csv").write_text(f"Title,Library key,How it was read\nX,noether1918,\"{how}\"\n")
            self.assertEqual(self.p("check", "--library", "../lib", "--links", "../links.csv")[0], code)
        self.table("claims", [self.claim("C1", "source", "hilbert1900")])
        self.assertIn("isn't in the library", self.p("check", "--library", "../lib", "--links", "../links.csv")[1])

    def test_runs_are_kept_whatever_happens(self):
        self.table("claims", [self.claim("C1", "computed")])
        self.assertEqual(self.p("run", "--question", "q", "--prediction", "4", "--confidence", "70", "--claim", "C1", "--", sys.executable, "-c", "print(2 + 2)")[0], 0)
        self.assertEqual(self.p("run", "--", sys.executable, "-c", "import sys; print('no'); sys.exit(3)")[0], 3)
        self.assertNotEqual(self.p("run", "--", "no-such-program-here")[0], 0)
        got = self.rows("runs")
        self.assertEqual([r["ID"] for r in got], ["R1", "R2", "R3"])
        self.assertEqual([r["Outcome"].split(",")[0] for r in got], ["finished", "failed", "failed"])
        self.assertEqual(shlex.split(got[0]["Command"]), [sys.executable, "-c", "print(2 + 2)"])   # can be run again as written
        self.assertEqual((got[0]["My prediction"], got[0]["My confidence"]), ("4", "70"))
        self.assertEqual((self.at / "runs/R1.txt").read_text().strip(), "4")
        self.assertIn("no C9", self.p("run", "--claim", "C9", "--", "true")[1])

    def test_secrets_are_not_written_down(self):
        home = str(pathlib.Path.home()); key = "sk-test1234567890abcdefghijkl"
        code, said = self.p("run", "--", sys.executable, "-c", f"print('token: {key} and 0.30')", f"--api-key={key}", "--password", "hunter22", "https://me:hunter22@example.org/x", "postgresql://me:p@ss!w0rd@db.example.org/x", home + "/data.csv", "--seed", "7", "--tokens", "512")
        row, out = self.rows("runs")[0], (self.at / "runs/R1.txt").read_text()
        for secret in (key, "hunter22", "ss!w0rd"): self.assertNotIn(secret, " ".join(row.values()) + out)
        self.assertNotIn(home + "/data.csv", row["Command"]); self.assertIn("and 0.30", out)
        for kept in ("--seed 7", "--tokens 512", "/data.csv"): self.assertIn(kept, row["Command"])
        self.assertIn("Left out", said)

    def test_results_are_not_mistaken_for_secrets(self):
        lines = ["loss_per_token=0.345678", "token 0.345678 ok", "the secret ingredient", "token: 1,234,567", "password_strength: 12.5e-10", "tokens=512000", "tasks-and-more-words"]
        self.p("run", "--", sys.executable, "-c", f"print({chr(10).join(lines)!r})")
        self.assertEqual((self.at / "runs/R1.txt").read_text().splitlines(), lines)

    def test_trace_and_impact(self):
        self.table("claims", [self.claim("C1", "assumed"), self.claim("C2", "proved", "C1"), self.claim("C3", "proved", "C2"), self.claim("C4", "assumed")])
        self.assertIn("    C1", self.p("trace", "C3")[1])
        said = self.p("impact", "C1")[1]; self.assertIn("2 others", said); self.assertIn("C3", said); self.assertNotIn("C4", said)
        self.table("claims", [self.claim("C1", "proved", "C2"), self.claim("C2", "proved", "C1")])
        self.assertIn("in a circle", self.p("trace", "C1")[1])


if __name__ == "__main__":
    unittest.main(verbosity=1)
