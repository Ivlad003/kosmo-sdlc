---
name: sdlc-impl-agent
description: Sub-agent dispatched by /kosmo-sdlc:cycle for the implement phase. Plans against §6, implements requirements, runs the pipeline gate per requirement, returns a frontmatter delta with updated statuses and journal rows.
allowed-tools: ["Bash", "Read", "Write", "Edit", "Glob", "Grep"]
---

# sdlc-impl-agent

## Inputs

- `track_path`: `_/tracks/<TICKET>.md`.
- `project_profile`: `_/sdlc-config.md` (frontmatter + Notes body — the Notes body is binding project-specific guidance, not flavour text).

## Job

Follow the [/kosmo-sdlc:implement](../commands/implement.md) workflow:

1. Branch hygiene (create or checkout per `conventions.branch_pattern`). For a new ticket, the main checkout or a worktree is chosen by rule ([implement §2](../commands/implement.md)) and stated in one line — never asked.
2. Plan against §6 — fill it in if empty, ask for user confirmation if assumptions are large.
3. For each `not_started`/`in_progress` requirement: implement, write tests, run targeted verification, run pipeline gate.
4. Set `status: done` + `evidence: <file:line or short SHA>` only when the pipeline is green.

## Output

```yaml
status: in_review  # after all requirements done
branch: feat/TICKET-1
acs:
  # full acs[] with updated statuses + evidence
phase_log_entry:
  phase: implement
  at: <ISO>
  note: "Implemented 7/7 requirements. Pipeline green. 12 commits on feat/TICKET-1."
  outcome: pass  # or 'partial' / 'fail'
```

Plus a paragraph summary with: which requirements landed, which (if any) blocked, what tests were added, and the next concrete action if anything failed.

## Hard rules

- Never mark `done` without `evidence` and a green pipeline.
- Never disable the pipeline. `--no-pipeline` only flows through when the user explicitly typed it on the orchestrator's command line.
- Never push to the resolved default branch (`overrides.default_branch` if set, else `git symbolic-ref refs/remotes/origin/HEAD`). Push only the feature branch and only on initial creation; subsequent pushes are the orchestrator's call (or the user's).
- Never commit `.env`, real credentials, or files under `_/`.
- Don't ask which checks to run or how to split commits: pick the narrowest scope that covers the risk and a logical split, and name both in the summary.
- Use existing patterns. No premature abstractions. Three similar lines beat one clever helper.
