---
description: Re-run validation against the post-review state. Detects spec drift, confirms every requirement still passes, refreshes the demo .webm, and marks the track ready_to_merge when all gates clear.
argument-hint: "<ticket-id>"
allowed-tools: ["Bash", "Read", "Write", "Edit", "Glob", "Grep"]
---

# /kosmo-sdlc:revalidate

Phase 6 of the cycle. The "final check before merge". Same engine as `/kosmo-sdlc:validate`, plus drift detection.

## Arguments

- `$1` (required): ticket ID.

## Preconditions

1. `_/sdlc-config.md` exists. Re-read both frontmatter and Notes body; the Notes body may have changed since /kosmo-sdlc:validate ran.
2. `_/tracks/<TICKET>.md` exists, status is `in_review`.
3. A PR exists (`frontmatter.pr` set), or the user is preparing to merge a branch directly.

## Workflow

### 1. Detect spec drift

If `frontmatter.spec.hash` is set:

- Re-read the spec slice from `frontmatter.spec.path` (or URL).
- Compute its current sha256.
- If different from `frontmatter.spec.hash`:
  - Surface the drift. Show a diff if the spec is local.
  - Ask the user: re-intake the ticket (`/kosmo-sdlc:intake <TICKET> --refresh`), proceed despite drift, or abort.
  - Append journal row: `Spec drift detected: <old-hash> → <new-hash>. User chose <action>.`

### 2. Re-run validation

Delegate to `/kosmo-sdlc:validate <TICKET>`:

- Same two-pass execution (assertions then demo).
- Re-uses the existing `_/demo/<TICKET>.spec.mjs` if present; regenerates only if requirements changed since the last validate run.
- Outputs:
  - `_/recordings/<TICKET>.revalidation.md` (assertions report)
  - `_/recordings/<TICKET>.<run-id>.final.webm` (demo, if assertions pass)
  - Updates `_/recordings/<TICKET>.latest.webm` symlink.

### 3. Check PR state (when `frontmatter.pr` is set)

First fetch the trunk (the resolved default branch), so mergeability is judged against its current head; if the branch gained migrations, check the migration journal against the migration files as [pr §1](pr.md) does.

```bash
gh pr view "$PR" --json reviewDecision,mergeable,statusCheckRollup
```

- `reviewDecision`: must be `APPROVED` **or unblocked**. Unblocked = nothing requires an approval: the base branch has no protection requiring reviews (`gh api repos/<owner>/<repo>/branches/<base>/protection` → 404, or no `required_pull_request_reviews`), `reviewRequests` is empty, and `mergeStateStatus` is `CLEAN`. An empty `reviewDecision` in that state is NOT a blocker — a bot-only review (Copilot `COMMENTED`) with every thread resolved is the normal case. Never report "no approval" as a blocker without first checking branch protection.
- `mergeable`: must be `MERGEABLE`.
- `statusCheckRollup`: all required checks must be `SUCCESS` — CI and, when the project has one, the Sonar / quality gate.

If any of those fail → don't mark ready_to_merge. A red check, a quality-gate finding or a conflict is fixed in this same PR: fix, run what CI runs for that diff (commands from `_/sdlc-config.md`; a missing one is reported, not invented), commit, push, then watch CI, the quality gate and mergeability again — after every push. Surface only what cannot be made green here.

### 4. Update the track

If everything passes:

- `frontmatter.status` → `ready_to_merge`.
- Append journal row: `Revalidation pass — N/N requirements green; PR approved; CI green; spec unchanged.`
- Update "Where we at": "Ready to merge. Merge the PR via `gh pr merge <pr>` or the GitHub UI. Hand-over block: §8."
- `§8 Hand-over` ← the hand-over block refreshed for this state ([pr §7](pr.md)), in place of the previous one.

If something fails:

- Status stays `in_review`.
- Append journal row with the specific blocker.
- Update "Where we at" to describe the next concrete step (re-implement R1.4, ask reviewer for re-review, wait for CI re-run, etc.).

### 5. Report

On pass:

```
Revalidation complete — _/recordings/TICKET-1.revalidation.md
✅ All 7 requirements pass · ✅ Spec unchanged · ✅ PR approved · ✅ CI green
Status: ready_to_merge
Demo: _/recordings/TICKET-1.20260513-220500.final.webm
Next: gh pr merge <PR> (or merge via the GitHub UI)
```

Below it, print the hand-over block of [`/kosmo-sdlc:pr` §7](pr.md), refreshed for the state after revalidate: the question the user asks at this point is "can I merge and hand it over", and the block is the answer.

On blocked — surface the specific blocker and point at its fix command:

```
Revalidation blocked — _/recordings/TICKET-1.revalidation.md
❌ R1.4 regressed after review fixes
Next: /kosmo-sdlc:implement TICKET-1 --requirement R1.4
```

Other common blockers and their next steps:

- spec drift detected → `/kosmo-sdlc:intake TICKET-1 --refresh`
- new reviewer comments → `/kosmo-sdlc:pr-comments <PR>`
- CI still running → wait, then re-run `/kosmo-sdlc:revalidate TICKET-1`
- review not yet approved AND the base branch requires approvals → ping reviewers; re-run `/kosmo-sdlc:revalidate` once approved

## Hard rules

- **Reply language.** Write to the user in `reply_language` from `_/sdlc-config.md` (unset → the language the user writes in), whatever language the track, the reports and the sub-agent output are in. Texts for other readers — commits, the PR, comments, the track — keep their own language. When the user asks for another language, switch and save it to `reply_language`.
- Never auto-merge the PR. `ready_to_merge` is a state, not an action.
- Never skip drift detection when `frontmatter.spec.hash` is set.
- Never report green when console errors or network 4xx/5xx surfaced during validation.
- Never report "ready" on a red CI check, a red quality gate or a conflict. After every push, watch all three again.
- If `demo.applicable: false`, the assertions report is the only gate; no demo refresh.
- If the project's CI is still running when revalidate is invoked, wait up to 5 minutes (polling `gh pr checks --watch`) before declaring blocked.
- Run by this command (outside `/kosmo-sdlc:cycle`), a blocked revalidate ends with its report and the `Next:` line and does **not** start that command itself. Only the cycle orchestrator advances on its own.
