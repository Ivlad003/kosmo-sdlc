---
name: status
description: Write Vlad's daily status for the team Slack channel. Use when he says "напиши статус", "скипаю дейлик / мит", pastes a `#status_for_daily_meeting` or `#daily_news` block, or types /status. Arguments are free text - the reason he skips, a note, or the block itself. `/status learn <rule>` saves a new rule.
---

# Daily status for Slack

The goal is a message Vlad pastes into Slack as first drafted. Reply to him in Russian; the message itself is in English.

## 1. Input

- If he gave a block of tasks, use it as the facts. Do not add tickets he did not list.
- If he gave no block, build it yourself: his open tracks in `_/tracks/*.md` (status in the front matter) and his Jira tickets through the Atlassian connector (`assignee = currentUser() AND project = <KEY>`, updated in the last 3 working days). Show nothing of this search, only the result.
- Read the last entry of `examples.md` next to this file. If the previous status promised a date ("done on Monday") and the ticket is not done, the new line says why in a few words.
- A reason he gives for skipping is background for you. It goes into the message only when he says to include it.

## 2. Shape

Opening line, one of:

- He skips the call: `Sorry, unfortunately I can't be at the daily today 🙏 Here's my status:`
- Plain status, first message of the day and no daily happened: `Hi team 👋`
- Otherwise no opening line.

Body: `**Done**`, `**In progress**`, `**Next**`; leave out an empty section.

- One bullet per ticket: `• <bare full Jira URL> — a few words`. No `ABC-NNN` typed next to the URL.
- More than about five tickets: the first few as bare URLs, the rest as `[ABC-NNN](url)` inside the text. Slack unfurls only the first links.
- In progress: an estimate in days or a weekday when he has one.
- Next: when his queue is empty, `I have no more tickets after NNN, so I'm ready for a new one 🙌`. Do not ask for more work otherwise.
- A question for the PM goes last, one sentence, starting `@<PM name>,`.

## 3. Self-check before showing

- At most about ten lines. Each ticket line has no more than eight words after the dash.
- Plain English, no idiom, no filler ("just", "happy to", "I wanted to").
- Nothing that exposes him for no gain: no date that shows lateness, no "not done" without a reason, no promise nobody asked for.
- Every claim is in his block or in Jira / the track.

## 4. Output

- The whole message as rendered text, never in a code block.
- After it, at most one line in Russian, only when needed: for example that an `@mention` must be retyped after pasting.
- No commentary on the draft, no alternatives unless he asks.

## 5. Corrections and learning

- A correction: apply it and print the whole message again.
- "Короче": cut each line to its fact, do not rephrase.
- A question about a line: answer it, do not rewrite.
- When he says "ок", "отправил" or moves on, append the final message with today's date to `examples.md` (keep the last ten).
- `/status learn <rule>`, or a correction he says is permanent: append one line to `rules-learned.md` next to this file (create it if missing) and follow it from then on. Read that file at the start of every run.
