#!/usr/bin/env python3
"""Checks that both editions hold together, and that a chat using one can carry on from the other.  python tests/test_editions.py"""
import csv, pathlib, re, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import build

EDITIONS = {p.stem: build.edition(p) for p in (HERE / "editions").glob("*.md")}


def make(name, to):
    folder = to / name / "ricercar"
    build.build(EDITIONS[name], folder)
    return folder


class Editions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.at = {n: make(n, pathlib.Path(cls.tmp.name)) for n in EDITIONS}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def pages(self, name):
        return {str(f.relative_to(self.at[name])): f.read_text(encoding="utf-8") for f in self.at[name].rglob("*") if f.is_file()}

    def test_differ_only_where_they_should(self):
        """Everything but the model section, the version and the sign before a command is the same, letter for letter."""
        def common(name):
            words, out = EDITIONS[name], {}
            for path, text in self.pages(name).items():
                text = text.replace(words["block"], "MODEL")
                text = text.replace(f"Version {words['version']}, {words['model']} edition", "VERSION")
                out[path] = text.replace(words["call"], "CALL") if path == "SKILL.md" or path.startswith("references/records") else text
            return out
        self.assertEqual(common("opus"), common("astra"))

    def test_no_blanks_left(self):
        for name in self.at:
            for path, text in self.pages(name).items():
                if path.endswith(".md"):
                    self.assertNotRegex(text, r"\{\{\w+\}\}", path)

    def test_every_file_named_exists(self):
        for name, root in self.at.items():
            for path, text in self.pages(name).items():
                for named in re.findall(r"`((?:references|templates|scripts)/[\w./-]+\.\w+)`", text):
                    self.assertTrue((root / named).exists(), f"{path} names {named}")

    def test_version_licence_and_size(self):
        for name, root in self.at.items():
            skill = (root / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(EDITIONS[name]["version"], skill)
            self.assertIn("Jacob H. Thomas", (root / "LICENSE.txt").read_text(encoding="utf-8"))
            self.assertLess(len(skill) / 4, 5000, "Claude Code keeps only the first 5,000 tokens when a long chat is shortened")

    def test_columns_are_explained(self):
        root = self.at["opus"]
        said = (root / "references/records.md").read_text(encoding="utf-8")
        for table in ("links", "tracker", "practice", "ai-log"):
            for column in next(csv.reader([(root / f"templates/{table}.csv").read_text(encoding="utf-8").strip()])):
                self.assertIn(column, said, f"{table}.csv has {column}, which records.md doesn't explain")

    def test_one_carries_on_from_the_other(self):
        """Opus starts a project; Astra adds a run, reads the result, and sees what Opus's claim rests on."""
        with tempfile.TemporaryDirectory() as tmp:
            project = pathlib.Path(tmp) / "projects" / "shared"; project.parent.mkdir()
            def call(name, *words):
                return subprocess.run([sys.executable, str(self.at[name] / "scripts/project.py"), *words], cwd=project if project.exists() else tmp, capture_output=True, text=True).stdout
            call("opus", "new", "projects/shared")
            call("opus", "run", "--question", "a", "--prediction", "below 1", "--confidence", "80", "--by", "Opus 5.6", "--", sys.executable, "-c", "print(0.5)")
            call("astra", "run", "--question", "b", "--by", "GPT-6.3 Astra", "--", sys.executable, "-c", "print(0.6)")
            call("astra", "result", "R1", "0.5", "--came-true", "yes")
            with (project / "claims.csv").open("a", encoding="utf-8") as f:
                f.write("C1,below one,computed,R1; R2,fig 1,JT,2026-12-29,standing,,\n")
            with (project / "runs.csv").open(newline="", encoding="utf-8") as f:
                self.assertEqual([(r["ID"], r["Run by"]) for r in csv.DictReader(f)], [("R1", "Opus 5.6"), ("R2", "GPT-6.3 Astra")])
            self.assertIn("R2 (run, finished): b", call("opus", "trace", "C1"))
            self.assertIn("R2 finished, and its result isn't written down", call("opus", "check"))


if __name__ == "__main__":
    unittest.main()
