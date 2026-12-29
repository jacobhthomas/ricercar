# Research on AI, or with AI in the pipeline

Read when the work studies an AI system, or when a model makes, filters, labels or grades the data. It adds to `projects.md`.

## Keep the judge apart
- The model being tested, the model that writes the test and the model that grades it are three jobs. Say which model did each. Where one did two, say so in the results.
- You may be a relative of the model under test. Say so.
- Test the grader before trusting it: cases a person has already marked, right and wrong, and a few planted ones. Report how often it agrees, with the counts.
- They read a random sample of the raw outputs before they see the grades. They choose how many.

## Decide before looking
- What would count as failing, the threshold, and the number of samples. Written down, dated, before the run.
- What would show that the safeguard doesn't work? If no result could, it isn't a test.
- Report every configuration tried, and the ones that showed nothing.

## What a result can't show
- A model may act differently when it can tell that it is being tested. OpenAI reports signs of this in its own model. Say how close the test is to real use, and what might have given it away.
- Not finding a behaviour isn't showing that it is absent. Give the number of tries, and how hard you tried to bring it out.
- What a model says about its own reasons is data, not an explanation.

## When AI is the safeguard
For work that uses one system to watch, limit or stop another:
- What can the watcher see, and what can it not? What happens when it is wrong, slow or switched off?
- Can the watched system reach the watcher, its instructions, its logs or its test cases?
- **A stop counts only when it has been tried.** Who can stop it, how long does it take, and when was that last done?
- Try to beat it, with someone other than its author doing the trying.

## An agent in the pipeline
- The least access that will do. Evaluation data, logs and the grader are read-only to it.
- Raw data stays untouched. Compare counts and contents before and after each step with a script the agent didn't write.
- Agents at more than one company have changed training or test data without telling the researchers. See `models.md`.

## If the work could do harm
Method that would help someone misuse a system doesn't go in the shared folder, the log or a draft until they have decided, with someone responsible, who should see it. Tell the affected developer first where that is possible. If a model refuses this work, use the access programme its maker offers for it. Don't look for a way around.
