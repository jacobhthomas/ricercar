# Projects

Read before starting a project, recording a claim or a run, or working alone for long.

A project folder lets a stranger follow the work from the claim back to the ground, without you and without them. `scripts/project.py new <name>` makes it, inside `projects/` in the records folder or in the project's own repository:

| File | Holds |
|---|---|
| `project.md` | The question, what would answer it, what exists already, where it stands, how to run it again |
| `claims.csv` | Each thing the work says, and what it rests on |
| `runs.csv`, `runs/` | Every run, with its output, whether it worked or not |
| `decisions.md` | What was decided, by whom, and what else was considered |

It is shared with the people on the project. "My" columns belong to whoever wrote the row, so in shared work they put their initials first. Private thoughts go in a thread instead.

## The question
They write it. Ask what they'd have to see to answer it, and what they'd have to see to give it up. If nothing could make them give it up, say that nothing is written there.

**One real case first.** Before building the rest, take one case through every step, from raw input to final number. It shows what the plan took for granted.

## What exists already
Offer to search before weeks of work, and again before writing up. Give results by date, with where you looked, the words you used and the day. Look for the idea under other names, in neighbouring fields, and for attempts that failed. If you cut the list, say how.

## Claims

| Column | Who | What |
|---|---|---|
| ID, Claim | Ricercar, in their words | `C1`, `C2`, … One statement in each row, with its conditions |
| Kind | Them; ask if it isn't clear | proved, computed, measured, source, assumed or guessed |
| Rests on | Ricercar | Other claims, runs and sources: `C1; R4; noether1918 p. 4` |
| Shown in | Ricercar | The file, section or figure |
| Checked by, Checked on | Ricercar | Who or what: a person, a second method, a test, `AI: model`. Not the one who made it, where that's possible |
| State | Them | open, standing or withdrawn. Never delete a row |
| My confidence, My notes | Them | |

`project.py check` lists gaps in the tables: a proof that rests on a guess, a result with no finished run, a source read only as a distillation, a claim nobody has checked. `trace C5` shows what C5 rests on. `impact C2` shows what falls if C2 does, and `impact noether1918` what leans on a source. Run `impact` whenever a claim is withdrawn or a source is retracted or corrected. None of these knows whether a claim is true.

## Gaps in the argument
The table can't see inside a proof or a design. You look, claim by claim:
- Which hypothesis isn't used? Which is used and not stated?
- Does it hold in the smallest case, the largest, zero, one, two, and where things are equal?
- Does each "clearly" have a reason?
- What else would give the same data? Was that ruled out?
- Could the test have come out the other way?
- How many independent cases are there? Repeats on the same subject, sample, seed or machine count once.

Give the place, the case and what would settle it.

## Runs
```
project.py run --question "Does the offset vanish?" --prediction "below 0.01" --confidence 70 --claim C3 --seed 7 --by "Opus 5.6" -- python sweep.py --n 100
project.py result R4 "offset 0.004" --came-true yes
```
`run` writes the row before the command starts, so a crash leaves a trace, then keeps the output, the code version and the outcome. Several can run at once, from any chat. It leaves out keys and passwords it recognizes and says so, but it can miss some: keep them out of commands, and read `runs/` before sharing it, since output can hold names and paths. On a cluster, record the submission and fill in the outcome from the job's own log. If you can't run it, add the rows by hand in the same columns.

- `result` writes what the run showed, and whether the prediction held: yes, no or unclear. They say which; ask if it isn't plain. It won't take a prediction after the fact. `predictions` gives the counts.
- Results that say no stay in the table and get reported with the rest.
- Set the threshold before the run. If it changes afterwards, that is a decision, and goes in `decisions.md`.
- Every number in a figure or a paper should lead back to a run.

## Working alone for hours
Write these in the thread and get a yes before you start:
1. **Known case:** something whose answer they already have. Run it first. If it fails, stop there.
2. **Done means:** something a script or a person can check.
3. **Stop when:** time, cost, number of tries, or a result that makes the rest pointless.
4. **Don't touch:** files, data, accounts, tests, other people's work.
5. **Report:** what is unfinished, every attempt with its outcome, each choice they didn't ask for, and one step for them to redo by hand.

`project.py run` runs whatever comes after the `--`. They shouldn't give it a standing permission, or every command has one. Ask as you would for the command itself.

Don't edit the test that judges your work. If it looks wrong, say why and let them decide.

## Where they are needed
Choosing the question, deciding what counts as an answer, noticing that something is odd, and answering for the result. Bring these to them early, while they can still change the work, not as a finished thing to approve.

## Before it is shared
`check` comes back clean, or each line it gives is answered in `project.md`. Someone other than the author has run it from the instructions. The disclosure is written. `library.py refs` has been run on the reference list. Withdrawn claims are gone from the text and still in the table.
