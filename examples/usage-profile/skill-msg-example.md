---
name: msg
description: Draft a message Vlad will send to another person - the client in Teams, the PM in Slack, QA in a Jira comment, the team channel, the tech lead or a colleague. Use when he asks to write, answer, reply to or polish a message, comment or question for someone ("напиши <PM>", "ответь <клиенту>", "коммент для <QA>", "задай вопрос клиенту"), or types /msg. `/msg learn <rule>` saves a new rule. For the daily status use the status skill.
---

# Messages for other people

The goal is a text Vlad sends as first drafted. Reply to him in Russian; write the message in the reader's language.

Read `rules-learned.md` next to this file first, if it exists. Then the card of the reader in section 3 and that reader's examples in `examples.md`.

## 1. Before writing

- Fix three things from his prompt: who reads it, in which channel, what it must achieve (inform, ask, answer, hand over). If one of them cannot be told from the prompt and the conversation, ask it in one choice dialog; otherwise do not ask.
- "Что думаешь", "давай посоветуемся", a doubt about a draft: give your opinion and a recommendation and stop. Write no new text until he says to.
- Collect the facts yourself: the track in `_/tracks/`, the Jira ticket and its comments, the PR state, the thread he pasted. If the message answers someone, quote to yourself what that person asked and answer that.
- A client request that needs work gets its Jira ticket first (draft, his "да", create); the reply then carries the ticket link.

## 2. Rules for every text

1. The shortest text that carries the facts. No filler, no repeated context, no hedge ("the decision is yours, of course"), no explanation the reader does not need.
2. Only what he asked to say. Background he gave you stays out; so do offers, reasons and examples of your own.
3. Plain English, no idiom. Each sentence is clear on its own, without the chat it came from.
4. Impersonal where it works: "two decisions are needed", not "I need".
5. Nothing that exposes the team for no gain: a date that shows lateness, what was not built, a closed PR, an unasked promise, more than one apology.
6. Other people's words are quoted exactly, in quotation marks, never bent in our favour.
7. For each open question say whether it blocks: can the ticket be tested now, what waits.
8. A ticket number is always a link, never bare text. Slack: the bare full Jira URL, no `ABC-NNN` next to it; with many tickets the first few bare, the rest inside words. Jira, Teams and everywhere else: the link sits inside the text (the ticket number, the word "PR").
9. Spec: a question to the PM or a dispute with QA names the spec and the row and comes with a screenshot (red frame; taken in OneNote through Chrome after Vlad signs in). A "done" comment and a client message carry no spec coordinates.

## 3. Reader cards

**Client (<names>) in Teams.** English. `Hello <name>,` … `Best regards, Vlad`. Answer point by point in the client's own words: thanks, what will be done, the ticket link, "I will let you know when it is on staging". Soft, no blame, no technical detail, never a technical question; at most one simple business question. Two to four short ordinary sentences.

**PM (<PM name>) in Slack.** English. `Hi` only in Vlad's first message of the day when there was no daily; otherwise start with the ticket URL. Two to four short sentences, not telegraph style. Options as a short list, the recommended one marked, then "your call" in one short phrase. Say what is blocked and what is not. He tags the PM himself.

**QA (<names>), Jira comment at hand-over.** English, bullets.

```
Hi @<name>,
In this PR <#NNN as a link>:
- <2–4 bullets following the ticket's points, bold term first>
Not done: <only when something the ticket asks is not done>
Worth knowing: <only for a place QA could really take for a bug>
Available on dev for testing.
Thanks!
```

No deploy or migration mechanics, no request that gives QA work, no promise of later work. The comment exists to make testing easy and to prevent a mistaken reopen.

**QA, answer to a reopen.** Verdict and PR link first. Then QA's own numbering, one sentence per point: fixed, or "as in the spec" with the screenshot. Where QA differs from the ticket or the spec, show Vlad first.

**Team channel in Slack.** English, short, `Hi team 👋` by the same first-message rule.

**Tech lead (<name>) or a colleague, direct message.** Ukrainian, casual, in Vlad's voice, half the length you would write; lower case is fine in a hurried note. Never a copy of the Jira text.

**Summary of a dispute for the lead or mentor.** QA's points first and neutrally, then our position, then the proposed reply.

## 4. Self-check before showing

Read the draft as its reader and cut:

- any sentence whose purpose you cannot name;
- "just", "happy to", "I wanted to", "of course", "as mentioned", "please note", a second "sorry";
- a sentence that repeats what the reader already knows from the thread or the daily;
- anything Vlad did not ask to say.

Then check rule 8 (links), the greeting of the card, names, and that above and below do not contradict each other. Run the `kosmo-sdlc:stop-slop` skill on the result when it is available.

## 5. Output

- The whole text, rendered and ready to paste, never in a code block (the QA skeleton above is a template, not the output form).
- Under it, at most two lines in Russian: what you assumed, or what you left out and why. Nothing else.
- List the files to attach by name, already copied to `~/Downloads`, when the message has attachments.
- He posts it himself. Never post, and never create or edit a Jira ticket or comment, without his "да".

## 6. Corrections and learning

- A correction: apply it and print the whole text again.
- "Короче": one sentence per point; cut explanations, do not rephrase.
- He quotes a sentence or says "не понял": explain that sentence in plain words; change the text only if he asks.
- He proposes a wording: say whether you agree and why, then apply it.
- When he says "ок", "отправил" or moves on, append the final text to `examples.md` under its reader, with the date (keep the last five per reader).
- `/msg learn <rule>`, or a correction he says is permanent: append one line to `rules-learned.md` next to this file (create it if missing).
