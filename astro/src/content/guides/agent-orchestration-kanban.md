---
title: "How a kanban board runs a team of agents"
description: "A kanban board where the workers are AI agents. What it is, how the board drains itself, and why a board beats wiring up a framework."
pubDate: 2026-09-07
category: "AI"
level: "Beginner"
readingTime: "4 min read"
draft: false
---

I gave my AI agents a to-do list. It worked fine until there were two of them.

Then it broke, and not for the reason I expected. A to-do list only works because one person holds everything the list leaves out. The line says "fix the newsletter footer" and you know what that means, what you already tried, and what you decided last Tuesday. You hold the context. The list holds the reminder.

My workers hold nothing. Every one is a fresh session with no memory of the one before it, and they die constantly.

So I stopped keeping a list and built a board.

## What it is

A [kanban board](https://en.wikipedia.org/wiki/Kanban_(development)) is the oldest piece of furniture in project management. Columns on a wall, cards moving left to right. To Do, Doing, Waiting On Me, Done. Your team probably has one already.

Mine has those four columns. The difference is who moves the cards.

A scheduled job wakes up, asks the board what needs doing, picks exactly one card, does the work, writes on the card what it did, and goes away. Then it does it again. Nobody is watching. The board drains itself.

The AI world calls this **agent orchestration**: getting several AI workers to finish a job together instead of asking one to do everything. Underneath it sits a newer phrase worth knowing, **harness engineering**. The model is the engine. The harness is everything you build around it. What it reads before it starts. Which tools it can touch. Who checks its work. Where it writes down what it did so the next one can pick up.

That is where the leverage is, not in the model. Anthropic says much the same in its guide to [building effective agents](https://www.anthropic.com/engineering/building-effective-agents) and in its writing on [context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), the craft of deciding what a model sees before it starts.

A kanban board is a harness. It just happens to be one you already know how to read.

## How it works

Four ideas carry almost all of the weight.

**The card is the work, and it is also the message.** Every card carries a goal in one sentence and a test that says what finished looks like: this file exists in this place, this command gives this answer. When a job runs longer than one sitting it does not split into more cards. The worker writes down what it finished, what must never be repeated, and the one next thing to do. Then it quits. The next worker reads that and carries on. They cannot talk to each other. They leave notes on the card, and the card is the only thing that survives. That is context engineering with the mystique taken out: what has to outlive a dead worker lives in plain words, where the next one will look.

**Waiting is a real link, not a comment.** A card can name the cards it needs finished first. While any of them is still open, the card cannot be picked up. Machines wait quietly. A column is a thing a person has to read, and waiting is not a person's problem.

**Five roles split the labour.** A card can say which kind of worker it wants. One gathers information. One writes the plan. One builds. One judges. One files things where they belong. Two rules I would put on a wall: whoever plans never builds the plan, and whoever builds never grades the build. A worker marking its own homework will pass itself. Every time.

**Something that did not do the work decides when it is done.** This is what makes the rest trustworthy. When a card looks finished, a separate worker with no memory of the build opens it, runs the test command itself, and reads the real output instead of the last worker's summary. Then it returns one of three words: accept, accept with something it could not confirm, or send it back. "I could not check this" counts as a good answer. An exit code cannot be flattered, and that is the only line in the system no amount of confident writing can bend.

Five things still reach me: a secret, something that cannot be undone, something going out under my name, something expensive, or a change of goal that spends my hours instead of the machine's. Those land in the third column as one plain question, and I tap an answer on my phone. Everything else the board settles itself.

## Why a board and not a framework

Real orchestration frameworks exist, and they work. I did not use one, and I would tell you not to start with one either.

You can read a board. When something goes sideways at ten at night, I open a card and read English. No graph to picture, no trace viewer, no library version to reason about. The cards are the log.

A board is already a shared surface. A framework coordinates by keeping workers connected to each other. A board gives them one place to write, so a worker dying mid sentence costs you that sentence and nothing else.

And almost everything you want an agent to do fits inside a single card anyway, where one worker and one honest judge are already enough. The board only says which card comes next.

## What surprised me

I expected the interesting part to be the shape of it. The columns, the roles, the fan out. It was none of those.

The two things holding it up are embarrassingly plain. Write down what you did, in words, where the next one will find it. And never let whoever did the work decide whether it worked.

Most of the talk about agents is about topology. Fan out, fan in, supervisors, graphs. The harder question is quieter. What survives when a worker dies mid sentence, and who gets to say the work is finished.

Answer those two and you can run a team of agents off a wall of index cards.
