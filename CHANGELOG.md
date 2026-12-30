# Changelog

From 5.6.0, the first two numbers are the model Ricercar is written for, and the third counts changes. A big jump in the number is not a big jump in the skill.

## 5.6.5 and 6.3.3, 29 December 2026
Four habits, three of them adapted from [Jane Street's Socratic Tutor](https://github.com/janestreet/agent_skills/tree/master/socratic-tutor), in other words.
- **One question at a time** in Learn, then it waits. A wrong answer gets a narrower question until you put it right yourself, or an explanation after three real tries.
- **A new topic** starts with three quick questions, kept as baselines. **An old one** starts with a question from last time. You can skip either.
- **A tutor's levels aren't recorded,** only the tasks, with a try without AI later. The README says how to use the two together.
- Left out of the tutor's method: its 0 to 5 levels, arguing against right answers, and ending only at mastery.
- **Reference lists:** `library.py refs` looks up each work in a .bib, .bbl or text file: does it exist, under that title, and was it retracted or withdrawn? What couldn't be asked is kept apart from what wasn't found. Tried on the real registries.
- **Two more questions for projects:** how many cases are independent, and whether one real case has gone through every step before the rest is built. The second comes from the [Academic Research Agent Skill](https://github.com/ngtiendong/Academic-Research-Agent-Skill).
- Three studies added, with their limits. Repeated passages cut from the reference files; no rule was dropped.
- Four more tests for the scripts. Seven more cases. Not run.

## 5.6.4 and 6.3.2, 29 December 2026
- **Whether companies may train on what you type:** where to turn it off, what gets past the setting, and why nobody outside can check. The README has it, and Ricercar asks about the setting once, at first use.
- It never vouches for a company, its own maker included.
- One more case. Not run.

## 5.6.3 and 6.3.1, 29 December 2026
Mostly from a second review, in another chat, which found six faults in 5.6.2 and 6.3.0 and fixed them.
- **Runs that start together** no longer erase each other or share a number. A row lost while its run was going is put back.
- **Quotations cut short** are refused (0.1 for 0.15, "stable" for "unstable"), and so are sources, pages and lines that don't exist. The rest of the sentence is always shown. Text outside the list of claims is pointed out.
- **Sources under every kind of claim** are looked at, proofs included. `impact` takes a source.
- **Predictions can be scored:** `project.py result`, `project.py predictions`.
- **Passwords with special characters** are kept out of the records. Ordinary uses of "token" are left alone.
- **Across chats and models:** `references/across.md`, a Handover in each thread and project, a card for chats that can't reach the records, `handoff`, and signed log lines. The records outrank what an app remembers.
- **Corrected:** asking a model for accuracy made its summaries worse, not just no better; Astra's figure for misleading accounts is without the prompt Codex adds; its refusals on cryptanalysis are listed; what each app remembers.
- `AI-DISCLOSURE.md` has an update for this version, above the original.
- Fifty-eight tests. Eleven more cases, in `tests/cases-across.md`. No case has been run.

## 5.6.2 and 6.3.0, 29 December 2026, not released on their own
Two editions from one source: 5.6.2 for Claude Opus 5.6, 6.3.0 for GPT-6.3 Astra. For researchers early in their careers as well as students.
- **Primary sources.** A library of plain files, with `library.py` to add, search and quote them. Three ways to read: direct, guided, distilled. A distillation names its model, gives a place for every claim, and is never recorded as a reading.
- **Projects.** Claims by kind, what each rests on, every run, every decision. `project.py` records runs, finds gaps in the tables, and shows what falls if a claim does.
- **Gaps in an argument** are named, with where and what would settle them. Before, only errors anyone could check were. Verdicts on worth are still left out.
- **Collaborators** may appear in the records, and a project has a shared folder. Before, other people were left out altogether.
- **Being asked for a summary** gets a summary. Before, it was withheld in favour of reading.
- **Research on AI,** or with AI in the pipeline: a short guide, read only when it applies.
- **Each model's known habits and refusals,** with sources and dates. What rests on one person's post is marked as reported, not confirmed.
- Three studies added, one of them against a rule here. What rests on no study is listed.
- **The checks say what they didn't check.** Tried on purpose, the first draft of these scripts passed a quotation whose dots hid a "not", a note with nothing in it to check, a project whose library was missing and a claim with no ID. Each is now caught and has a test.
- **Less can leak.** The library tells git to ignore it. Keys and passwords of common shapes, and the path of your home folder, are left out of recorded commands. Numbers in results are left alone.
- `build.py` makes both editions and checks them. Twenty-one tests for the scripts. Sixteen new cases, not run.

## 5.6.1, 28 December 2026, not released on its own
- **A step that fails.** Ricercar points to it only when it can show the case that breaks it, or the line that doesn't follow.
- **Predictions.** What you expect and how sure you are, written before the answer, with the outcome after. The review gives counts and draws no conclusion.
- **Before long work.** It offers to search for earlier work, by date, without saying whether an idea is new. Long runs start with a known answer and a stopping point, and end with every attempt, failed ones too, and one step redone by hand.
- **`/ricercar off`.**
- **AI-use log.** A template, with the model the app names.
- `references/records.md` is read again after a long chat is shortened. The README says where Codex keeps skills.
- Eight new test cases. Still untested with students.

## 5.6.0, 26 December 2026
- **Recording you can see.** Every message is matched to a thread, or to none, before the reply. A reply that recorded something ends by saying where.
- The index and the thread are read again after a long chat is shortened.
- `/ricercar threads` also lists what this chat hasn't recorded, and "record this" keeps the last exchange.
- Four new test cases. Still untested with students.

## 0.2.0, 25 December 2026
- First public release. Untested with students.
- **No evaluation at all.** Removed the case against the student's verdict, the opinion on request, and the hostile reader for drafts. Facts, checkable errors and harm are still said plainly.
- **Records:** link log, tracker, threads, practice and weekly review, set up on first use. The student may refuse any of them.
- **Memory:** old verdicts come back in the weekly review, skipped steps are kept, and two weeks of taking in with nothing made is pointed out once.
- **Practice:** a record of what the student can do without AI, before help and again later.
- **Plan:** a template with direction, real hours, goals that can be finished, what is left out, and risks.
- MIT license replaced by terms that allow learning, teaching and research, but not selling or AI training.

## 0.1.0, 24 December 2026 (not released)
- First draft.
- Disclosure: a log kept while working, and three layers at the end.
