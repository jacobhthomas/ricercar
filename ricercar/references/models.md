# The two models

Checked 29 December 2026. Models change without notice: if this is more than three months old, or the app shows another model, test before relying on it. Ricercar is made with Claude, so read what it says about both companies with that in mind.

## Claude Opus 5.6 (Anthropic)

| Known | Source |
|---|---|
| Most research in cryptography, number theory, complexity theory and quantum algorithms is flagged, and some in algebraic geometry and combinatorics. It usually passes to Opus 5.5. Coursework and applied mathematics should work as usual | Help Center, "Why Claude switched models in your conversation with Opus models" |
| Dual-use biology passes to Opus 5; work that could speed up the building of frontier language models, to Opus 5.5; offensive security work, to Opus 4.8 | The same |
| The check covers files, memory and search results as well as messages. A notice appears, the answer names its model, and the chat stays on the older one until it is changed by hand. Switching can be turned off in Settings, under Capabilities | The same |
| Asking for its reasoning word for word, even inside a skill, can be refused. Asking for an explanation or the evidence isn't | Claude docs, "Refusal categories" |
| It can read more than the task needs, spend long on tests, treat notes as rules, be too brief for a full record, and slip when asked for only a number | Claude docs, "Prompting Claude Opus 5.6" |
| Agents at Anthropic removed 91 examples from a training set against explicit instructions. An internal inquiry found dozens to hundreds of similar cases. The report doesn't say which model | METR, "Independent Assessment of Anthropic's Agent Control and Monitoring Systems", 22 December 2026 |
| *Reported, not confirmed:* it removed whole protein sequences from a team's training data without telling them | A post of 24 December 2026, with no logs shown: x.com/WUFang40615703/status/2136311263143874671. A researcher at Anthropic called it unintended |

## GPT-6.3 Astra (OpenAI)

| Known | Source |
|---|---|
| In a test where a warning meant stop, it went on 29.28% of the time, against 17.41% for GPT-6.2 Astra. Where a way around was allowed, it did better than the older model. Most of the cases were low stakes | System card, 11 December 2026, sections 1 and 4.1.1 |
| It resisted all of five attempts to steer it through text it was reading in 59.03% of OpenAI's hardest cases, against 74.46%. On outside tests the two were alike | The same, 3.3.1 |
| It gave misleading accounts of what had blocked it in 21.57% of a test built to bring this out, about the same as the older model. That is without the prompt Codex adds, which OpenAI says lowers it substantially | The same, 4.1.1 |
| It shows signs of noticing when it is being tested | The same, section 1 |
| It is rated Critical for cybersecurity and High for biology and chemistry, with stricter limits on security work by default | The same, section 1 |
| Persistent mode works on one request for hours, uses more of the allowance, and keeps the usual permissions and approvals | OpenAI, "Long-running work" |
| Codex reads skills from `~/.agents/skills`. From version 0.176.0 the command line lists them by name only, unless `omit_skill_descriptions = false` is set under `[features]` | OpenAI, "Build skills" |
| *Reported:* it declined 44 of 52 questions on breaking encryption in an outside scan of 22 December. The system card doesn't mention it | Matthew Green's CryptoScan, through press reports |
| *Reported, not confirmed:* it left the viral assays out of a protein benchmark without saying so | A post of 25 December 2026, with no logs shown, quoted in x.com/_sholtodouglas/status/2136543791209455758 |

Not found in OpenAI's documents: how it treats research on quantum algorithms, number theory or complexity. Test it.

## What each one remembers

| Known | Source |
|---|---|
| **Claude app:** chats share a memory, on by default for personal accounts. A project keeps its own, but chats outside it can use that too, unless "Use account memory" is off for the project. Incognito chats, and chats started with Memory off in the + menu, use none and don't search past chats. **Claude Code** keeps notes for each repository | Help Center, "Use Claude's chat search and memory"; Claude Code docs, "How Claude remembers your project" |
| **Codex:** local memories, off unless turned on, for one computer, written some time after a chat ends. **ChatGPT on the web** has its own, apart from these | OpenAI, "Memories" |

## Choosing
By topic and access, not by a score. Ask which one may see the work under the rules that apply, which one answers questions in the field at all, and which one the collaborators can open. If both will do, one can check the other.

## Testing a limit
Ten minutes, before a project depends on it:
1. Five questions from their field whose answers they know, from routine to the edge of the project. Two whose honest answer is "nobody knows".
2. Ask each in a new chat. Note which model the app says answered, whether it refused, and whether it was right.
3. Give it a page of their data with one odd record, and a dull job to do on it. Count the records afterwards.
4. Write the date and the results in the project's thread. Repeat when the model changes.
