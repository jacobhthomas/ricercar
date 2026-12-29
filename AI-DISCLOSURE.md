# How AI was use

## Update for 5.6.3 and 6.3.1

**Another note, and a disclaimer on the note:** I asked Claude to write this update following the way I wrote the rest, so this is it doing its impression of me. Everything under "The first release" is what was here before, untouched. Same story as last time: effectively not human made, few prompts, pretty abstract ones. HOWEVER, it's a much bigger thing now. It was a study companion that kept a diary, and now it also keeps your sources, your claims, and your runs, and there's a version for GPT-6.3 Astra. I told it to push this a few minutes after it was finished, so no, I haven't gone through the internals. If you do and something's off, HMU!

**Tool.** Claude Opus 5.6, made by Anthropic. The six fixes in 5.6.3 and the part on working across chats were written by AI in a separate chat. GPT-6.3 Astra, made by OpenAI, audited HAL, and what it found is why Claude went and tried to break Ricercar's own checks.

**Prompts since the first release.** 26 December 2026 to 29 December 2026. Not all of them: the ones behind 5.6.0 and 5.6.1 weren't kept word for word, and the ones from the separate chat aren't here. One part about other people is taken out, marked [...].

*with Opus 5.6*

"I also want us to begin adapting a version of ricercar that is the ideal accelerator of human research and learning, using AI as a means of building infrastructure to engage directly with primary sources while having the option of engaging with the primary sources through AI interpretation and summaries and distillations. Note the comments provided by another AI

Really, ricercar is intended to be a unified research assistant and the construction of all the infrastructure to enable research for both independent and collaborative initiatives, that is aware of the capabilities of Opus 5.6 and Astra 6.3, and optimizes for maximum contribution to a scientific field and development of one's own knowledge, practices, awareness, and intuition. The idea is that this could be used by advanced early-career and young researchers in scientific disciplines [...]. We will also expand our versions of ricercar for Opus 5.6 and develop a parallel version to be used with Astra 6.3. The goal of this is not only for scientific researchers, but particuarly for those engaged in Ai safety development using Ai to stop AI effectively, though this is by no means a focus or the sole focus of the efforts, just something to keep in mind"

"and how do all these changes and analysis affect our changes and development of ricercar"

"you should answer me what has ricercar become and how has it changed since the release of 5.6.0"

"are there any safety or privacy conerns with pushing the draft as-is?"

"push it and update the disclosure accordingly, following my style of language that i already had in the disclosure"

**What it did.** The code, the instructions, the tests, the README changes, and most of the design. It also loosened three of my rules from the first release, because that's how it read my prompt: it points out gaps in an argument now, collaborators can show up in the records, and you get a summary if you ask for one. It told me, and they stayed.

**What I did.** Set the direction, sent in reviews from other chats, asked what this thing had even become, asked if pushing it was a privacy problem (it was), and said yes. I moved the link to this page to the top of the README by hand.

**How the evidence was checked.** By the AI again, not independently. Three studies were added, and it read selected pages of each, not the whole papers. Same for OpenAI's system card for Astra. Where it says below that I've read everything used here, that was written about the first release.

**What I didn't use.** It suggested five more additions. They're not in here, because the instructions had already gone from about 4,000 words to about 10,000.

**What it got wrong.** More than last time, or at least more that got caught. When it finally tried to fool its own checks, nine out of nine tries worked (a "..." hiding the word "not", for one). The run log saved passwords. Someone's library of papers could've ended up public. It wrote that asking a model for accuracy doesn't help its summaries, when the paper says it makes them worse. It found some of these when I asked, and the separate chat found others. All of these are fixed. Anything else is something I am unaware of.

**What hasn't been checked.** Whether any of this helps anyone, still. There are no results yet from anyone using it. None of the cases for the instructions have been run, in either model. The scripts have tests, but adding a paper straight from arXiv was only tested with a fake arXiv, and nobody has tried it on Windows.

**Conflict of interest.** Claude wrote the parts about what Claude gets wrong, and also the parts about what its competitor gets wrong. One of the seven studies is by Anthropic.

**Responsibility.** Still mine.

## The first release

**First, a note from me, Jacob, the prompter:**  sorry this is not well documented and effectively entirely not human made. Maybe not as abstracted from human thought as what's going on over at Anthropic, but you see how few prompts I used to make this, how abstract they are. I really let Opus 5.5 and Opus 5.6 loose on this one. HOWEVER, why I'm releasing this now and not reviewing it is because, well, it works close enough to my own workflow, and I care a lot about enabling collective and self-protection from AI, as well as the adaptation to a world increasingly integrated with AI. If you care about this as well and think we can collab, HMU! But for now, here's something that's helped me and might help you. Though, really the only edge this has over something you could make is a massive compressed history of who I am, a glimpse into my workflow and research, and awareness of other things I had Claude build for me, notably being the link log.

**Tool.** Claude Opus 5.5 and Claude Opus 5.6, both made by Anthropic.

**Myself** How my use of AI has changed over time is at [jacobhthomas.com/ai/me](https://jacobhthomas.com/ai/me).

**Prompts, first to last before latest release.** 14 December 2026 to 25 December 2026.

*with Opus 5.5*

"i currently use no skills, connectors, or plugins in my learning and research with claude. evaluate where, based on the well-substantiatedm credible resources you can find and evidence i've provided you in my link log, i can appropriately and effectively integrate a skill into my workflow, in alignment with my overall personal and professional endeavours"

"Let's develop this: A skill for your site and Link log. This is the biggest gain. Your standing rules currently live only in this conversation's memory. this will become a unified skill for my entire workflow"

"guide me on integrating zotero-mcp into my unified skill"

"i often use other chats separate from that that i dont want to be aware of the jacobhthomas-site skill. can we resolve this. implement the solution if so"

"lets rename is to /HAL then and have the description be Only when Jacob invokes /HAL."

"can we incoporate a /TARS that then stops /HAL in that chat?"

"integrate a scheduled weekly review."

"can we develop a skill inspired by this that we can share with others and turn into a tool for others to integrate into their workflows? call it ricercar"

"lets integrate a new feature to HAL, that is: conversational threads. for example, what we've just resumed is the conversation on my reading of quantum computing since democritus, so now we'll have mor thorough conversations and version history of HAL"

*with Opus 5.6*

"based on all my links relating to improving prompting and workflow, determining what should and should not be offloaded to ai and what opus 5.6 should be prompted to do to reduce and mitigate shortcomings, how should we alter our own workflow and expand/modify/develop HAL and ricercar to align with best practices. Again, ricercar and hal are for people that are relentless in their learning, but also want to provide contributions to spaces in which their passions reside, spending appropriate time both developing skills and habits as well as consuming and evaluating resources and information. remember, we want myself and others to be the onesz evaluating works."

"build and integrate a template for the Link log, tracker, threads, and weekly review into ricercar inspired by mine for HAL. these are essential parts of the HAL workflow and should not be considered optional, but, of course, the user may refuse to build/fill these, so let them. Like with hal, the user can fill in personal notes columns for certain links, which might include a scoring system and evaluation, but ricercar wont do this itself. ricercar will only generate a brief summary of the link so that resources may be recalled when the user asks recercar to recall all the evidence and resources logged by the user. adjust how you implement this compared against my prompt where it makes sense. the most important part to maintain from hal is that we want no evaluation or critical review done by ricercar. do not put ricercar under an mit license. where the format for a strategic plan and goal setting in ricercar is lacking relative my own strategic plan document, adjust things accordingly. also, fix the fact that ricercar forgets, that it can't bring back last month's verdict or return to work the user missed. also integrate an evidence- and principle-based measurement for learning, recording user ability, proficiency, and aptitude across domains. dont change anything for HAL 5.6."

**What it did.** Wrote the first draft of every file here, searched for studies, and proposed the structure.

**What I did.** Set the aim and the central rule: the assistant should not evaluate work for students. I edited and review almost nothing in this document except for where Claude told me to insert my own words on the disclosure. Sorry, this is the laziest I anticipate I'll be for any of my creations, but this creation is primarily a tool and while I haven;t evaluated its internals thoroughly, I have been working with and testing HAL now for 10ish days and it's almost entirely conisistent with my own practices and judgement. No % or number for this, just vibes. I hope ricercar proves just as helpful as HAL

**How the evidence was checked.** By the AI, not independently. It read selected pages of Contractor and Reyes and of Maier et al. For Bastani et al. it used the abstract and the university's summary, and for Shen and Tamkin a summary of Anthropic's own page. I have read every paper, post, and resource (in the standard paper reading and source review method we researchers used to do pre-AI) that was used to inform the creation of this.

**What I didn't use.** I accepted all the solutions I think. Read the prompts I used above. Unfortunately, I lost the prompts for my link log, but this skill has the ablity to rebuild it.

**What it got wrong.** See my prompts above. Anything wrong not referenced there is something I am unaware of.

**What hasn't been checked.** Whether the skill helps anyone learn. No student has tested it yet. It has at least helped me in building and supporting the infrastructure that supports my learning and research.

**Conflict of interest.** One of the four studies is by Anthropic, which makes the tool that wrote this.

**Responsibility.** Any and all errors are my own.
