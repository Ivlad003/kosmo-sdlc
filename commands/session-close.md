---
description: Close the agent session — write handoff, session, memory, and teach markdown into Obsidian vault Work/{project}/… and local _/session-close/. Runs at once when the user reports the ticket merged and handed over: it first verifies the PR state, and afterwards removes the ticket's own leftovers.
argument-hint: "[--push] [--project name] [focus notes]"
allowed-tools: ["Bash", "Read", "Write", "Edit", "Glob", "Grep"]
---

# /kosmo-sdlc:session-close

Persist session knowledge to the personal Obsidian vault.

Full discipline: [`skills/session-close/SKILL.md`](../skills/session-close/SKILL.md).

## Arguments

- Optional free text: focus for the next session (goes into handoff).
- `--project <name>`: override project folder under `Work/`.
- `--push`: allow git push if config permits (still confirm if first time).

## Trigger

Runs at once, without a "close the session?" question, when the user reports the ticket merged and handed over (e.g. «помержил, сдал»). "Mark it in the track and that's all" means the track only: set the status, add the journal row, stop — no artifacts, no clean-up.

## Workflow

0. On that trigger, verify first: `gh pr view <frontmatter.pr> --json state,mergedAt`. Not merged → say so and stop; mark and remove nothing. Merged → track `status: merged` plus a journal row.
1. Follow `session-close` skill end-to-end.
2. Default remote if unset: `https://github.com/Ivlad003/obsidian-personal`.
3. Layout:

```text
Work/{project}/handoff/{timestamp}.{ticket-number}.md
Work/{project}/session/{timestamp}.{ticket-number}.md
Work/{project}/memory/{timestamp}.{ticket-number}.md
Work/{project}/teach/{timestamp}.{ticket-number}.md
```

4. After a merged ticket, remove the ticket's own leftovers: dev servers this ticket's work started, its worktree, its backup branches, its drafts. Only what this ticket created — anything shared, or not clearly its own, stays and is listed as left, with the reason.
5. Print paths + whether commit/push happened + `Removed: …` / `Left: …`.

## Gate

**Reply language.** Write to the user in `reply_language` from `_/sdlc-config.md` (unset → the language the user writes in), whatever language the track, the reports and the sub-agent output are in. Texts for other readers — commits, the PR, comments, the track — keep their own language. When the user asks for another language, switch and save it to `reply_language`.

Files written; redaction check done. Missing vault path → write only to `_/session-close/` and ask for `session.vault.path`.
