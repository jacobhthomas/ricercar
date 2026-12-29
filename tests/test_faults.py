#!/usr/bin/env python3
"""The faults found in 5.6.2 and 6.3.0 by a second review, one class each. Standard library only.

  python tests/test_faults.py                    tests source/
  python tests/test_faults.py path/to/ricercar   tests another copy, such as an installed one

Each class is one of the six faults found in 5.6.2 and 6.3.0, then the smaller ones. Run it on those versions to see them fail.
"""
import csv, pathlib, subprocess, sys, tempfile, time, unittest

PACKAGE = pathlib.Path(sys.argv.pop(1) if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else pathlib.Path(__file__).parent.parent / "source").resolve()
PY = sys.executable


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.records = pathlib.Path(self.tmp.name)
        self.project = self.records / "projects" / "demo"
        self.project.parent.mkdir()
        self.call("project", "new", self.project, at=self.records)

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, script, *words, at=None):
        done = subprocess.run([PY, str(PACKAGE / "scripts" / f"{script}.py"), *map(str, words)], cwd=at or (self.project if script == "project" else self.records),
                              capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def rows(self, name="runs.csv"):
        with (self.project / name).open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def source(self, key, text, how=None):
        (self.records / "in.txt").write_text(text, encoding="utf-8")
        self.call("library", "add", "in.txt", "--key", key, "--title", key, "--authors", "A. Toy", "--date", "2026")
        if how is not None:
            log = self.records / "links.csv"
            if not log.exists():
                log.write_text((PACKAGE / "templates" / "links.csv").read_text(encoding="utf-8").strip() + "\n", encoding="utf-8")
            with log.open(newline="", encoding="utf-8") as f:
                names = next(csv.reader(f))
            with log.open("a", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, names).writerow({"Title": key, "Library key": key, "How it was read": how})

    def note(self, text):
        (self.records / "n.md").write_text(text, encoding="utf-8")
        return self.call("library", "check", "n.md")

    def claims(self, *rows):
        names = "ID,Claim,Kind,Rests on,Shown in,Checked by,Checked on,State,My confidence,My notes".split(",")
        with (self.project / "claims.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(names)
            for i, kind, rests in rows:
                w.writerow([i, f"claim {i}", kind, rests, "s. 1", "JT", "2026-12-29", "standing", "", ""])


class T1_RunsTogether(Case):
    def together(self, n):
        script = str(PACKAGE / "scripts" / "project.py")
        going = [subprocess.Popen([PY, script, "run", "--question", f"q{i}", "--", PY, "-c", f"import time; time.sleep(.2); print('out{i}')"], cwd=self.project,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) for i in range(n)]
        for p in going:
            p.communicate()
        rows = self.rows()
        self.assertEqual(sorted(r["Question"] for r in rows), sorted(f"q{i}" for i in range(n)), "a run is missing")
        self.assertEqual(len({r["ID"] for r in rows}), n)
        for r in rows:
            self.assertEqual((self.project / r["Output"]).read_text().strip(), r["Question"].replace("q", "out"), "a row points to another run's output")
            self.assertEqual(r["Outcome"], "finished")

    def test_two(self):
        self.together(2)

    def test_sixteen(self):
        self.together(16)

    def test_number_not_used_again(self):
        self.call("project", "run", "--", PY, "-c", "print(1)")
        table = self.project / "runs.csv"
        table.write_text(table.read_text().splitlines()[0] + "\n")          # an assistant writes an old copy back
        self.call("project", "run", "--", PY, "-c", "print(2)")
        self.assertEqual(self.rows()[0]["ID"], "R2")
        self.assertEqual((self.project / "runs/R1.txt").read_text().strip(), "1")

    def test_row_lost_meanwhile_is_put_back(self):
        script = str(PACKAGE / "scripts" / "project.py")
        table = self.project / "runs.csv"
        empty = table.read_text()
        p = subprocess.Popen([PY, script, "run", "--question", "long", "--", PY, "-c", "import time; time.sleep(1.2)"], cwd=self.project, stdout=subprocess.PIPE)
        time.sleep(.6); table.write_text(empty); p.communicate()
        self.assertEqual([(r["Question"], r["Outcome"]) for r in self.rows()], [("long", "finished")])


class T2_Secrets(Case):
    def saved(self, *command):
        _, said = self.call("project", "run", "--", *command)
        r = self.rows()[-1]
        return r["Command"], (self.project / r["Output"]).read_text(), said

    def test_special_characters(self):
        for option, value in (("--password", "hunter2!xyz"), ("--api-key", "abc$def&ghi"), ("--client-secret", "two words here"), ("--token", "plainvalue123"), ("--password", "12345678")):
            command, output, _ = self.saved("echo", option, value)
            self.assertNotIn(value, command); self.assertNotIn(value, output)
            self.assertIn("[left out]", command)

    def test_joined_with_equals(self):
        command, output, _ = self.saved("echo", "--password=a b!c d", "WANDB_API_KEY=q!w@e#r$")
        for text in (command, output):
            self.assertNotIn("a b!c d", text); self.assertNotIn("q!w@e#r$", text)

    def test_value_repeated_in_output(self):
        _, output, _ = self.saved(PY, "-c", "import sys; print('logging in with', sys.argv[2])", "--password", "hunter2!xyz")
        self.assertNotIn("hunter2!xyz", output)

    def test_quoted_in_output(self):
        _, output, _ = self.saved(PY, "-c", """print('{"api_key": "qwertyuiop12345"}'); print("password: 'qwe rty'")""")
        self.assertNotIn("qwertyuiop12345", output); self.assertNotIn("qwe rty", output)

    def test_language_model_output_is_kept(self):
        lines = "next token: hello\ntop token = Paris  prob 0.91\ntoken: world\nmax_tokens=4096\nloss 0.12\n"
        command, output, _ = self.saved(PY, "-c", f"print({lines!r}, end='')", "--eos-token", "</s>", "--pad-token", "PAD")
        self.assertEqual(output, lines)
        self.assertIn("PAD", command)

    def test_known_shapes_and_honest_message(self):
        _, output, said = self.saved(PY, "-c", "print('key sk-abcdefghijklmnop1234 access_token=zzz999yyy')")
        self.assertNotIn("sk-abcdefghijklmnop1234", output); self.assertNotIn("zzz999yyy", output)
        self.assertIn("Others may remain", said)


TOY = """We report a small study.
The bound is tight only when n is even.
The measured error was 0.15 in all cases.
It is not true that the method converges for all inputs.
We observed an improvement in 12 of 40 patients.
The gap closes at n = 10 and stays closed.
The shift was -5 units and the state is unstable under noise.
We use x-y as the difference, and Theorem 2.1 follows.
"""


class T3_CutNumbers(Case):
    def setUp(self):
        super().setUp(); self.source("toy2026", TOY)

    def test_right_quotations_pass(self):
        for q in ("“The gap closes at n = 10” [toy2026, line 6]", "“The measured error was 0.15” [toy2026, line 3]", "“12 of 40 patients.” [toy2026, line 5]",
                  "“improve[ment] in 12 of 40” [toy2026, line 5]", "“The gap closes ... and stays closed” [toy2026, line 6]"):
            code, said = self.note(q)
            self.assertEqual(code, 0, q + "\n" + said)

    def test_cut_ones_fail(self):
        for q in ("“The measured error was 0.1” [toy2026, line 3]", "“The gap closes at n = 1” [toy2026, line 6]", "“5 units” [toy2026, line 7]",
                  "“stable under noise” [toy2026, line 7]", "“We use xy as the difference” [toy2026, line 8]", "“The gap ... n = 1” [toy2026, line 6]"):
            code, said = self.note(q)
            self.assertEqual(code, 1, q + "\n" + said)

    def test_says_what_the_source_has(self):
        self.assertIn("0.15", self.note("“The measured error was 0.1” [toy2026, line 3]")[1])

    def test_rest_of_the_sentence_is_shown(self):
        self.assertIn("only when n is even", self.note("“The bound is tight” [toy2026, line 2]")[1])
        self.assertIn("it is not true that", self.note("“the method converges for all inputs” [toy2026, line 4]")[1])


class T4_InventedPlaces(Case):
    HEAD = "# Distilled: Toy\n\n## What it says\n"

    def setUp(self):
        super().setUp(); self.source("toy2026", TOY)

    def test_missing_source_and_line(self):
        code, said = self.note(self.HEAD + "- It works [nosuch2020, p. 3]\n- Small error [toy2026, line 900]\n- Patients improved [toy2026, line 5]\n")
        self.assertEqual(code, 1)
        self.assertIn("nosuch2020", said); self.assertIn("line 900", said); self.assertIn("1 of 3 claims", said)

    def test_second_place_in_one_bracket(self):
        self.assertEqual(self.note(self.HEAD + "- Both say so [toy2026, line 5; nosuch2020, p. 3]\n")[0], 1)

    def test_theorem_never_mentioned_is_pointed_out(self):
        self.assertIn("never says", self.note(self.HEAD + "- So [toy2026, Theorem 9]\n")[1])
        self.assertNotIn("never says", self.note(self.HEAD + "- So [toy2026, Theorem 2.1]\n")[1])

    def test_claim_over_two_lines(self):
        code, said = self.note(self.HEAD + "- It was tried on forty people and it helped\n  twelve of them [toy2026, line 5]\n")
        self.assertEqual(code, 0, said)

    def test_intervals_and_links_are_not_places(self):
        code, said = self.note(self.HEAD + "- For x in [0, 1] it holds, see [a, b](http://x.y) [toy2026, line 5]\n")
        self.assertEqual(code, 0, said)


class T5_SourcesUnderProofs(Case):
    def test_distilled_and_missing(self):
        self.source("lem2020", "Theorem 9. It holds.", "distilled only"); self.source("read2021", "Lemma 1.", "direct, all")
        self.claims(("C1", "source", "lem2020 Theorem 9"), ("C2", "proved", "C1; lem2020 Theorem 9"), ("C3", "proved", "nosuch2020 Theorem 4"),
                    ("C4", "proved", "read2021 Lemma 1"), ("C5", "assumed", "folklore"))
        _, said = self.call("project", "check")
        for line in ("C1 rests on lem2020, which has only been read as a distillation", "C2 rests on lem2020, which has only been read as a distillation",
                     "C3 rests on nosuch2020, which isn't in the library", "C5 rests on “folklore”"):
            self.assertIn(line, said)
        self.assertNotIn("C4", said)

    def test_no_library_is_said(self):
        self.claims(("C1", "proved", "gone2020 p. 4"))
        self.assertIn("Not checked: whether the sources under C1", self.call("project", "check")[1])

    def test_impact_of_a_source(self):
        self.source("lem2020", "Theorem 9.", "direct, all")
        self.claims(("C1", "source", "lem2020 p. 1"), ("C2", "proved", "C1"), ("C3", "proved", ""))
        code, said = self.call("project", "impact", "lem2020")
        self.assertEqual(code, 0); self.assertIn("2 others", said); self.assertIn("C2 (proved): claim C2  [indirectly]", said)


class T6_Predictions(Case):
    def run_one(self, n, prediction=None, confidence=None):
        more = (["--prediction", prediction] if prediction else []) + (["--confidence", str(confidence)] if confidence else [])
        self.call("project", "run", "--question", f"q{n}", "--by", "Opus 5.6", *more, "--", PY, "-c", "print(1)")

    def test_counts(self):
        for n, (sure, true) in enumerate([(90, "yes"), (85, "no"), (80, "yes"), (60, "yes"), (50, "unclear")], 1):
            self.run_one(n, "below 1", sure); self.assertEqual(self.call("project", "result", f"R{n}", "0.5", "--came-true", true)[0], 0)
        self.run_one(6, "below 1", 70)
        said = self.call("project", "predictions")[1]
        self.assertIn("Of 5, 3 came true and 1 are unclear", said); self.assertIn("Of the 3 at least 80 sure, 2 did", said); self.assertIn("1 still without", said)

    def test_unscored_is_a_gap(self):
        self.run_one(1, "below 1", 70); self.call("project", "result", "R1", "0.5")
        self.assertIn("nobody has said whether it came true", self.call("project", "check")[1])

    def test_no_prediction_after_the_fact_and_no_overwriting(self):
        self.run_one(1)
        self.assertEqual(self.call("project", "result", "R1", "0.5", "--came-true", "yes")[0], 1)
        self.call("project", "result", "R1", "0.5")
        self.assertEqual(self.call("project", "result", "R1", "0.7")[0], 1)
        self.assertEqual(self.rows()[0]["Result"], "0.5")

    def test_table_from_an_earlier_version(self):
        table = self.project / "runs.csv"
        old = "ID,Started,Question,My prediction,My confidence,Command,Code version,Data,Seed,Machine,Outcome,Took,Result,Output,Claim,My notes"
        table.write_text(old + "\nR1,2026-12-29,old,below 1,90,x,y,,,m,finished,0:00:01,,runs/R1.txt,,KEEP\n")
        self.assertEqual(self.call("project", "result", "R1", "0.5", "--came-true", "yes")[0], 0)
        self.assertEqual((self.rows()[0]["My notes"], self.rows()[0]["Came true"]), ("KEEP", "yes"))


class T7_Smaller(Case):
    def test_killed_job_keeps_its_output(self):
        script = str(PACKAGE / "scripts" / "project.py")
        p = subprocess.Popen([PY, script, "run", "--", PY, "-u", "-c", "import time\nfor i in range(50): print('step', i); time.sleep(.1)"], cwd=self.project, stdout=subprocess.DEVNULL)
        time.sleep(1.5); p.terminate(); p.wait()
        self.assertIn("step 3", (self.project / "runs/R1.txt").read_text())
        self.assertEqual(self.rows()[0]["Outcome"], "stopped from outside")

    def test_stray_comma_loses_nothing(self):
        with (self.project / "runs.csv").open("a") as f:
            f.write("R1,2026-12-29,by hand,,,sbatch job.sh,abc,,,cluster,finished,2:00:00,gap 0.12, converged,runs/R1.txt,,,,NOTE-TO-KEEP\n")
        self.call("project", "run", "--", PY, "-c", "print(1)")
        self.assertIn("NOTE-TO-KEEP", (self.project / "runs.csv").read_text())
        self.assertIn("more cells", self.call("project", "check")[1])

    def test_ordinary_use(self):
        self.assertEqual(self.call("project", "run", "--question", "q", "--", PY, "-c", "print('ok')")[0], 0)
        self.assertEqual(self.call("project", "run", "--", PY, "-c", "raise SystemExit(3)")[0], 3)
        self.assertEqual([r["Outcome"] for r in self.rows()], ["finished", "failed, exit 3"])
        self.claims(("C1", "guessed", ""), ("C2", "proved", "C1"), ("C3", "proved", "C2"))
        self.assertIn("C3 is called proved and rests on C1, which is guessed", self.call("project", "check")[1])
        self.assertIn("C1 (guessed)", self.call("project", "trace", "C3")[1])


if __name__ == "__main__":
    print(f"Testing {PACKAGE}", file=sys.stderr)
    unittest.main()
