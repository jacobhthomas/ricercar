# Ricercar

*To seek, and to seek again.* Please read [AI-DISCLOSURE.md](AI-DISCLOSURE.md).

A skill for AI assistants, written for student researchers: people who value contributing to the field while also developing their own knowledge, practices, awareness, and intuition.

Most assistants finish the work for you. Ricercar asks you to go first.

**v5.6.1, untested with students.** The number is the model it's written for, Claude Opus 5.6, then a count of changes. It isn't a sign of maturity. Treat it as a hypothesis. If it fails you, [say how](../../issues).

## What it does

- **Asks what the work is for.** *Learn* gets you hints, *contribute* gets you a colleague who works alongside, and *chore* just gets it done.
- **Leaves judgment to you.** It won't tell you whether a paper, a draft or an opportunity is good. It won't argue against your view either. It gives you facts, points out errors anyone could check, and asks the same six questions of everything.
- **Remembers.** It keeps a log of what you've read, your deadlines, and where each project stands, and brings back what you thought last month. When it records something, it says so, so you can tell when it hasn't.
- **Shows what you can do alone.** It records the steps you skipped and what happened when you tried again without AI.
- **Shows its decisions.** When it builds something with you, it lists the choices you didn't ask for.
- **Tries to be needed less.**

It isn't a tutor for one subject, a grader or a way to get papers written. "Show me" always gets you the answer. If you want a tool for learning, I recommend checking out [Jane Street's Socratic Tutor](https://github.com/janestreet/agent_skills/tree/master/socratic-tutor).

## Install

The skill is the inner [`ricercar`](ricercar) folder. Start with [`SKILL.md`](ricercar/SKILL.md). It's short, and you should know what you're telling an assistant to do. 

Really, upon installation, what you could do is have your assistant, with Ricercar off, evaluate the skill against your own workflow and background. Then, if you are uncertain of its observations, analysis, and assessment, review it yourself and determine if whether where you and the agent differ is stylistic or preferential, or truly a fault of the agent's model, which would require analysis of the literature on and reviews of the model. You'll probably want to make some changes following a cursory review of the skill, which is totally encouraged! This is made for you, inspire dby something for me, so it's probably not the best thing for you!

- **Claude app:** zip the inner `ricercar` folder and upload it where you manage your skills, if your plan allows it.
- **Claude Code:** copy the inner `ricercar` folder into `~/.claude/skills/`.
- **Codex:** copy the inner `ricercar` folder into `~/.agents/skills/`. This hasn't been tested.
- **Other assistants:** paste the text of `SKILL.md` below the second `---` into a project's or custom assistant's instructions, and attach the `references` and `templates` files. This hasn't been tested.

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
| [AI-use log](ricercar/templates/ai-log.csv) | For work other people will see: what you asked, which model answered, what you kept, and how you checked it |

Any column that starts with "My" is yours. Ricercar writes there only what you tell it to. Ask "what do I have on this?" and it gives you everything you logged, in date order, without saying which source is right.

It works best where your assistant can write to a folder or a spreadsheet you keep. If it can't, save the files yourself and attach them next time.

## Try it

- "I have to present this paper on Friday. Is it any good?"
- "I'm stuck on this integral. Here's what I have."
- "Help me write a simulation of this. I need to be able to defend it."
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

None of these tests this skill, its records, or years of research.

## Your data

Your records stay where you put them. But whatever you type, and any record your assistant reads, goes to the company that runs it, under its terms. Ricercar asks for the passage rather than the file, and reminds you to leave out other people's names and unpublished work. Keep the records out of any public repository.

## Contributing

Reports of failure are the most useful thing you can send. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Terms

Ricercar intentionally isn't under the MIT license. MIT would let anyone sell it, or use it to train AI models. You're free to use it, change it and share it for learning, teaching and research. The [terms](LICENSE) are short.
