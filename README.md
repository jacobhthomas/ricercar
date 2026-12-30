# Ricercar

*To seek, and to seek again.* Please read [AI-DISCLOSURE.md](AI-DISCLOSURE.md).

A skill for AI assistants, written for students and early-career researchers: people who value contributing to the field while also developing their own knowledge, practices, awareness, and intuition.

Most assistants finish the work for you. Ricercar asks you to go first where you mean to learn, and builds the rest around you: a library of your sources, a record of what you claim and why, and a memory of what you thought.

There are two editions, built from one source. They keep the same records, so you can change model, or work with someone who uses the other.

| Edition | For | Folder |
|---|---|---|
| **5.6.5** | Claude Opus 5.6 | [`ricercar`](ricercar) |
| **6.3.3** | GPT-6.3 Astra, in Codex | [`astra/ricercar`](astra/ricercar) |

The number is the model, then a count of changes. It isn't a sign of maturity. **There are no results yet from anyone using it.** The scripts have tests; the instructions haven't been run against [the cases](tests/cases.md). Treat it as a hypothesis. If it fails you, [say how](../../issues).

## What it does

- **Asks what the work is for.** *Learn* gets you hints and one question at a time, *contribute* gets you a colleague who works alongside, and *chore* just gets it done.
- **Takes you to the source.** It keeps your sources as files it can search and quote. You choose how to read: directly, with it beside you, or through a distillation that gives the page for every claim and says it isn't a reading. A script checks that each quotation is where it says, and another check looks up whether every work in a reference list exists and was retracted.
- **Keeps the argument visible.** For work you'll contribute, it records what is proved, computed, measured, assumed or guessed, what each claim rests on, and every run, including those that failed. Ask what falls if one claim does.
- **Points out gaps, and leaves the verdict to you.** It names a step that doesn't follow, a missing case or a missing control. It won't tell you whether a paper, a draft or an idea is good, important or new, or argue against your view.
- **Remembers.** It keeps a log of what you've read, your deadlines, and where each project stands, and brings back what you thought last month. When it records something, it says so, so you can tell when it hasn't.
- **Shows what you can do alone.** It records the steps you skipped and what happened when you tried again without AI.
- **Carries on in the next chat.** Your records hold the work, not an app's memory. A new chat, in either model, reads them, says what it read and what it can't see, and checks what the last one called done.
- **Works with other people.** A project has one shared record, apart from your private ones, with who decided what and what was agreed about credit and AI.
- **Knows its own model.** Each edition says what its model tends to get wrong, refuse or pass on, [with sources and dates](ricercar/references/models.md).
- **Shows its decisions.** When it builds something with you, it lists the choices you didn't ask for.
- **Tries to be needed less.**

It isn't a tutor for one subject, a grader or a way to get papers written. "Show me" always gets you the answer. If you want a tool for learning, I recommend checking out [Jane Street's Socratic Tutor](https://github.com/janestreet/agent_skills/tree/master/socratic-tutor). Give it a chat of its own, since it grades you and Ricercar doesn't. Then tell Ricercar what you worked on, and it offers a try without AI later.

## Install

The skill is the [`ricercar`](ricercar) folder, or [`astra/ricercar`](astra/ricercar) for Codex. Start with [`SKILL.md`](ricercar/SKILL.md). It's short, and you should know what you're telling an assistant to do. 

Really, upon installation, what you could do is have your assistant, with Ricercar off, evaluate the skill against your own workflow and background. Then, if you are uncertain of its observations, analysis, and assessment, review it yourself and determine if whether where you and the agent differ is stylistic or preferential, or truly a fault of the agent's model, which would require analysis of the literature on and reviews of the model. You'll probably want to make some changes following a cursory review of the skill, which is totally encouraged! This is made for you, inspire dby something for me, so it's probably not the best thing for you!

- **Claude app:** zip the inner `ricercar` folder and upload it where you manage your skills, if your plan allows it.
- **Claude Code:** copy the inner `ricercar` folder into `~/.claude/skills/`.
- **Codex:** copy `astra/ricercar` into `~/.agents/skills/`, then type `$ricercar`. In the ChatGPT desktop app, type `@` and choose it. This hasn't been tested.
- **Other assistants:** paste the text of `SKILL.md` below the second `---` into a project's or custom assistant's instructions, and attach the `references` and `templates` files. This hasn't been tested.

To help new chats find your records, add the line in [`across.md`](ricercar/references/across.md) to your assistant's own instructions, for every session or for one project.

Then type `/ricercar`, or ask for help with something you're learning. `/ricercar off` stops it for the rest of the chat. Its instructions stay in the chat, though, so if you want an assistant's plain opinion, open a new one.

## Your records

The first time you use it, Ricercar offers to set up a few plain files. You can refuse any of them, and it won't ask again.

| Record | What it's for |
|---|---|
| [Link log](ricercar/templates/links.csv) | Every source you send, with a short summary so you can find it again. The columns for your verdict, score and notes stay empty until you fill them |
| [Tracker](ricercar/templates/tracker.csv) | Everything with a date |
| [Practice](ricercar/templates/practice.csv) | What you skipped, and what you can now do without AI |
| [Threads](ricercar/templates/thread.md) | One page for each project, book or question that takes more than one chat |
| [Weekly review](ricercar/templates/review.md) | What the records show, then five questions only you can answer |
| [Plan](ricercar/templates/plan.md) | Your direction, hours, goals, and what you're leaving out |
| [Library](ricercar/templates/source.md) | One folder for each source: the original, its text by page, a map, your notes |
| [Projects](ricercar/templates/project/project.md) | Claims, runs and decisions, which you can share |
| [AI-use log](ricercar/templates/ai-log.csv) | For work other people will see: what you asked, which model answered, what you kept, and how you checked it |

Any column that starts with "My" is yours. Ricercar writes there only what you tell it to. Ask "what do I have on this?" and it gives you everything you logged, in date order, without saying which source is right.

It works best where your assistant can write to a folder you keep and run Python. The [two scripts](ricercar/scripts) use nothing beyond Python and a PDF reader, and send nothing anywhere, with two exceptions: a paper's number to arXiv when you add it, and the reference list you ask it to check (numbers, or titles where there are none) to arXiv, Crossref, DataCite and doi.org. Without them, everything still works by hand.

## Try it

- "I have to present this paper on Friday. Is it any good?"
- "I'm stuck on this integral. Here's what I have."
- "Help me write a simulation of this. I need to be able to defend it."
- "Add arXiv 2504.00025 and distill it. I'll read the parts it rests on."
- "Does this lemma cover every case?"
- "What falls if C2 is wrong?"
- "Rename these forty files."
- "What do I have on error mitigation, and what did I think of it?"
- "/ricercar review"

[`tests/cases.md`](tests/cases.md) says what should happen in each case.

## Why it works this way

| Study | Found | Limits |
|---|---|---|
| [Bastani et al., 2025](https://doi.org/10.1073/pnas.2422633122) | With unrestricted AI, students did better in practice and 17% worse on the exam. A hints-only tutor avoided the loss | School mathematics; the tutor group did no better on the exam than students without AI |
| [Contractor and Reyes, 2026](https://arxiv.org/abs/2607.08849) | Students allowed AI learned more in the same time. The gain faded for those who had it write for them | 211 students, one task; few had it write for them, and nobody was assigned to |
| [Shen and Tamkin, 2026](https://www.anthropic.com/research/AI-assistance-coding-skills) | Developers using AI scored 50% on a later quiz, against 67% without it. Those who asked about concepts did better than those who delegated | 52 people; the difference between ways of using it is only an association; by Anthropic, which makes Claude |
| [Maier et al., 2026](https://arxiv.org/abs/2609.20143) | Showing learners how they had used an assistant raised their unaided scores. Rewarding them for using it less didn't | Adults doing fractions, tested straight away; a small effect |
| [Asher et al., 2026](https://arxiv.org/abs/2611.20061) | After a mistake, guiding questions beat explanations on the kind of problem practiced, but not on harder ones, and took nearly twice as long | 400 adults, one session, tested at once; the tutor was given the answers |
| [Roediger and Karpicke, 2006](https://doi.org/10.1111/j.1467-9280.2006.01693.x) | A week after reading a passage, students who had tried to recall it remembered 56%, against 42% for those who reread it | Two short passages; after five minutes, rereading did better |
| [Trattner et al., 2026](https://arxiv.org/abs/2612.05758) | **Against going first:** people who judged before seeing the AI's answer felt more ownership, but were no more accurate a week later | Health claims, brief practice, an AI that was always right |
| [Chen et al., 2026](https://arxiv.org/abs/2610.31481) | In a proof course, heavier chatbot use went with lower exam scores. Feedback on a proof already handed in didn't | An association, in one course |
| [Peters and Chin-Yee, 2025](https://arxiv.org/abs/2504.00025) | AI summaries of papers were nearly five times as likely as human ones to state findings too broadly | Ten models of 2025 |

None of these tests this skill, its records, or years of research. [What rests on no study at all](ricercar/references/evidence.md) is listed too.

## Your data

Your records stay where you put them. But whatever you type, and any record your assistant reads, goes to the company that runs it. So there are two questions.

**May they train on it?** On a personal account, yes, unless you've turned it off. Checked 29 December 2026:

| Account | Where to turn it off | What can still be used |
|---|---|---|
| Claude, including Claude Code | [Privacy settings](https://claude.ai/settings/data-privacy-controls) | Chats [flagged for safety review](https://www.anthropic.com/legal/privacy), and any you rate or report |
| ChatGPT and Codex | Settings, Data controls, "Improve the model for everyone". Codex has a second setting, for its environments | The whole chat, [if you rate an answer](https://help.openai.com/en/articles/5722486) |
| Business, school and API accounts at either | Off already | What you or your organization choose to share |

**Would you know if they did?** No. You can't see into a training run, and your assistant can't either, so its word is worth nothing here. A setting is a promise. A business contract is a promise you can sue over. Neither is proof.

The only certain answer is what never leaves your computer. Codex (`codex --oss`) and Claude Code (`ollama launch claude`) can both use a model that runs on it. Turn the network off while you work: with it on, both apps still tried to reach their makers in a test on 29 December, and we couldn't see what they would have sent. These models are weaker, and in Ollama any model with `cloud` in its name runs on Ollama's servers instead.

So turn training off, look again now and then, don't rate chats about your own work, and don't type what you couldn't accept being used. Ricercar asks for the passage rather than the file, and reminds you to leave out other people's names and unpublished work. Keep the records out of any public repository. The library holds other people's work, so keep that private too.

## Contributing

Reports of failure are the most useful thing you can send. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Terms

Ricercar intentionally isn't under the MIT license. MIT would let anyone sell it, or use it to train AI models. You're free to use it, change it and share it for learning, teaching and research. The [terms](LICENSE) are short.
