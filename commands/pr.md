---
description: Create the GitHub PR for the current ticket. Re-runs the pipeline gate, builds the PR body from the track frontmatter (AC checklist + links to validation + review reports), pushes the branch, and writes the PR URL back to the track.
argument-hint: "<ticket-id> [--reviewers user1,user2] [--style concise|standard]"
allowed-tools: ["Bash", "Read", "Write", "Edit", "Glob", "Grep"]
---

# /kosmo-sdlc:pr

Phase 5 of the cycle. Turns the track + branch into a PR with a body the reviewer doesn't need to ask questions about.

## Arguments

- `$1` (required): ticket ID.
- The PR is always opened as a **draft**; the user moves it to ready. (`--draft` is still accepted and changes nothing.)
- `--reviewers <list>` (optional): comma-separated GitHub usernames to request review from.
- `--style <concise|standard>` (optional): override `pr.body_style` from `_/sdlc-config.md` for this run. Defaults to the config value, which itself defaults to `standard` when unset.

## Preconditions

1. `_/sdlc-config.md` exists (frontmatter + Notes body).
2. `_/tracks/<TICKET>.md` exists, status is `in_review`.
3. `_/recordings/<TICKET>.review.md` exists; has no unaddressed CRITICAL findings.
4. `_/recordings/<TICKET>.validation.md` exists OR the track has `demo.applicable: false`.
5. `gh auth status` is logged in.
6. The current branch matches `frontmatter.branch` (or no branch is set, in which case create from `conventions.branch_pattern` in `_/sdlc-config.md`).

## Workflow

### 1. Preflight, then re-run the pipeline gate

Before anything is pushed:

- Fetch the trunk (the resolved default branch) and check the branch against `origin/<default_branch>`: conflicts or a stale base are fixed now, not found by CI.
- If the project keeps a migration journal (an index of the migration files), check it against the files: one entry per file and one file per entry, new entries at the tail. The Notes body's own migration checklist wins where it has one.
- Run what the project's CI runs. Take the commands from `_/sdlc-config.md` (`overrides.pipeline_command`, plus the pre-PR checks the Notes body names — uncached lint, dead-code, duplication, …). If the config does not say what CI runs, say so in the report; do not invent a command.

**Scope and split are chosen, not asked.** Do not offer check scopes or a commit split and wait for an answer. Run every check CI runs that this diff can break (when unsure, run it); a check the diff cannot affect goes under "not run" with the reason. Split the commits logically. Print both in the report (`Checks run: …; not run: …`, `Commits: …`) and go on.

Resolve the pipeline command (same order as `/kosmo-sdlc:implement`: `overrides.pipeline_command` → `package.json:scripts.pipeline|ci|check` → chained `lint && typecheck && test && build`). Apply the **lint-coverage guarantee** (see [init-detection.md](../docs/init-detection.md#pipeline-command)): if the resolved command doesn't already lint, append the detected lint step so the gate can't open a PR that CI will reject on style. Run it at the scope chosen above. On failure → abort with the output. The user fixes and re-runs.

**Record the result as evidence, then gate on it.** Capture the exact command(s) run, the exit code, and the summary/last line of output; record what was not run and why. Append a journal row: `Pre-PR gate: <command> — exit 0 (<one-line summary>)`. If lint was unavailable, record `lint: none (no lint capability detected)` so the skip is visible rather than silent. Do **not** proceed to `gh pr create` without a recorded exit-0 gate row — "the pipeline passed" is only credible when the green output is in the journal.

### 2. Stage and commit if there are unstaged changes

- If `git status` shows changes → apply the commit strategy from `conventions.commit` in `_/sdlc-config.md` (missing block → `via: skill, skill: commit-work`). For `via: skill`, the skill handles staging and messaging. For `via: command`, draft a Conventional Commits message from the remaining changed files and run the command. For `via: prompt`, apply the prompt instructions to whatever remains uncommitted.
- Never `git add -A` blindly. Patch-stage when changes are mixed.
- Don't include the `_/` directory (it's gitignored, but double-check).

### 3. Push the branch

```bash
git push -u origin "$BRANCH"
```

If the branch already exists upstream, push without `-u`.

### 4. Build the PR body

Resolve the body style: `--style` flag → `pr.body_style` in `_/sdlc-config.md` → default `standard`. Pick the template:

- `standard` → `templates/pr-body.template.md` (full tables, test plan, reviewer notes).
- `concise` → `templates/pr-body.concise.template.md` (one-liners + AC checklist only).

**Inline** all reviewer-facing content — never reference paths under `_/` (track files, recordings, scenarios, demos). Those artifacts are local-only by design; reviewers cannot open them and even mentioning the paths leaks the working directory layout.

#### Standard (default)

- **Summary**: derived from track's "Where we at on this track" paragraph + a one-line "what this PR does" generated from the title + commits. Do not quote the file path of the track.
- **Ticket link**: built from `_/sdlc-config.md:ticketing` (Jira URL pattern, Linear URL, GitHub issue, or `None`).
- **Local gate**: render the recorded pre-PR gate outcome from step 1 as a one-liner — `✅ lint · typecheck · test · build` (list the steps the resolved command actually ran). Append `⚠️ lint not configured` when no lint capability exists. This tells the reviewer the basics passed locally before CI; it never references `_/` paths.
- **AC checklist**: for each `requirement` in `acs[].requirements[]`:
  - `[x] <text>` if `status: done`
  - `[ ] <text>` (with `_(blocked)_` suffix) if `status: blocked`
  - `[~] <text> (n/a)` if `status: na`
- **Validation**: inline the outcome line ("✅ N passed · M failed · K skipped") and the per-requirement table from the local validation report. Inline the console/network defects table if non-empty, else write `_No console errors or network 4xx/5xx detected._`. **Never** link to `_/recordings/<TICKET>.validation.md`. The demo .webm is not referenced in the body; if the user wants to share it, attach via `gh pr comment` after the PR is open — and even then, upload the file as a GitHub attachment, don't quote the local path.
- **Review**: inline the consolidated severity table (CRITICAL/HIGH/MEDIUM/LOW counts per sub-agent) and one line stating resolution ("1 CRITICAL applied · 2 HIGH applied · 1 HIGH deferred to <follow-up>"). **Never** link to `_/recordings/<TICKET>.review.md`.
- **Test plan**: bulleted list reviewers can check. Derived from the requirements + any open §5 questions tagged `DEFERRED`.
- **Notes for reviewers**: §5 `DECIDE` items still open. Things the user wants the reviewer to weigh in on.

#### Concise

Same data sources as standard, stripped to one screen:

- **One-line summary**: a single "what this PR does" sentence built from title + commits. **No** standalone "Summary" heading — the line sits at the top of the body.
- **Local gate**: a bold-prefixed line — `**Local gate:** ✅ lint · typecheck · test · build` (steps the resolved command actually ran; append `⚠️ lint not configured` when applicable).
- **Ticket / Validation / Review**: rendered as three bold-prefixed lines under the summary. Validation = outcome line only ("✅ 7 passed · 0 failed"); append " · _N console error(s)_" or " · _N network 4xx/5xx_" only when non-zero. Review = the resolution line only ("1 CRITICAL applied · 2 HIGH applied · 1 HIGH deferred to <follow-up>"), or "✅ No findings" when clean.
- **AC checklist**: same rules as standard. The contract stays visible.
- **Notes for reviewers**: include the section only when there are open §5 `DECIDE` items. Otherwise omit `{{REVIEWER_NOTES_SECTION_OR_OMIT}}` entirely — don't leave an empty heading.
- **Omitted vs. standard**: the per-requirement validation table, the console/network defects table, the review severity breakdown table, and the test plan. They're inferrable from green status + the AC checklist; reviewers who want them can ask.

### 5. Create the PR

```bash
gh pr create \
  --title "<type>(<TICKET>): <title>" \
  --body "$(cat <pr-body>)" \
  --draft \
  ${REVIEWERS:+--reviewer "$REVIEWERS"}
```

Title format derives from the track's commit type (feat / fix / refactor / chore / docs) and the ticket id. If `ticketing.system: "none"` in `_/sdlc-config.md` → omit the `(<TICKET>)` scope.

### 5a. Watch the PR after the push

After this push — and after every later push to the PR — watch, yourself:

- CI: `gh pr checks <PR> --watch`.
- The Sonar / quality gate, when the project has one (it shows among the PR checks, or the Notes body names it).
- Mergeability: `gh pr view <PR> --json mergeable,mergeStateStatus`.

A red check, a quality-gate finding or a conflict is fixed in this same PR (fix → checks → commit → push → watch again). Never report "ready" on a red gate; if it cannot be made green here, the report says what is red and why.

### 6. Update the track

- `frontmatter.pr` → the PR URL.
- `frontmatter.status` → `in_review`.
- Append journal row: `PR opened: <url>. Awaiting review.`
- Update "Where we at": "PR open; waiting for review. Run `/kosmo-sdlc:pr-comments <PR>` to walk reviewer threads. Hand-over block: §8."
- `§8 Hand-over` ← the hand-over block of step 7, as printed, under a first line `As of <short SHA> · <date>`. It replaces the previous block. A track made before this section existed gets the section added at its end.

### 7. Report

```
PR opened (draft): https://github.com/<org>/<repo>/pull/123
Title: feat(TICKET-1): Add prices grid to customer page
Status: draft · 7/7 requirements done · 0 CRITICAL findings · CI ✅ · quality gate ✅ · mergeable ✅
Checks run: lint, typecheck, backend tests, build; not run: e2e (not in CI, diff cannot affect it)
Commits: feat(TICKET-1): … · test(TICKET-1): …
Next:
  - /kosmo-sdlc:pr-comments 123 — when reviewers (human or bot) comment
  - /kosmo-sdlc:revalidate TICKET-1 — once the PR is approved and CI is green, before merge
```

Then, in the same message, the **hand-over block**. Four fixed slots; the phase is **not done while a slot is empty** (a slot may say "none", with the reason). It is a draft for the user to post — this command never posts it anywhere.

**Language.** Everything addressed to the user — the summary lines, the slot labels, the verdict, the notes around the drafts — is in the language the user writes in. Only a text someone else will read (the QA comment, the PR body, a commit message) keeps the language of its destination. English reports, tracks and sub-agent output do not set the language of the reply: a block that comes back from a sub-agent in another language is rewritten in the user's language, with the texts to post left word for word.

**Questions in a text to post.** A question to the PM, QA or the client goes into a comment only when the work is blocked on it and it is not already asked (the ticket body, an earlier comment, §5). A point whose default is already taken is not repeated as a question: it is one `Worth knowing` line when the reader could take the behaviour for a bug, and nothing otherwise.

**Kept in the track.** The block is written to the track's `§8 Hand-over` (step 6), so it does not live in one chat. When the user asks in any chat whether the ticket is ready, what to send QA or what to attach: read §8, compare its `As of` SHA with the branch head. Same → print §8 as it is. Moved → refresh the block, write it back, print it. Never rebuild it from what the chat remembers, and never send the user to the chat that produced it.

1. **Readiness verdict** — three answers, each on its own line, none merged into a bare "ready":
   - **Done as asked** — is everything the ticket and the spec ask done; name what was compared (the ticket's points, the spec slice, the mock-up) and what is not done.
   - **Spec and ticket since intake** — changed or not (re-hash the slice against `frontmatter.spec.hash`, re-read the ticket and its comments); a change is named.
   - **What could be reopened** — by QA and by the client, each named with the reason: an accepted risk, an open question, a behaviour left as it was, a case not covered by a test. "Nothing" is allowed only with the reason it is nothing.
2. **QA comment** — the full text as plain rendered text under the bold label: never in a code fence and never as a quote (`>`), so it can be copied with its formatting. The shape, between the two rules below:

---

Hi @<QA>, in this PR <link>:

- 2–4 bullets following the ticket's or QA's points

Not done: … *(only when something the ticket asks is not done)*

Worth knowing: … *(only for a place QA could really take for a bug)*

Available on dev for testing.

Thanks.

---

   `<QA>` is the tester the Notes body or the ticket names. No deploy mechanics, no requests to QA.

   **The project's own message rules win.** When the project has a skill for messages to people (one in `.claude/skills/`, such as `msg`, or one the Notes body names), write the QA comment through it: its card for QA, its sent examples and its learned rules decide the greeting, the sign-off and the wording, and the shape above is only the fallback for a project without one. On a reopened ticket the bullets answer QA's points under QA's own numbers (`1. Fixed: …`), never a new list of ours.
3. **Attachments** — the validation evidence (film, Before | After sheets, response diff, QA guide), already copied to `~/Downloads` and listed by file name.
4. **Post-merge operations** — the user's own steps, in order, with the exact migration command (and any other command the Notes body gives for this kind of change), or "none". A command the Notes body does not give is named as missing, not invented.

## Hard rules

- The pre-PR checks must pass before opening the PR. No exceptions. They must include lint (lint-coverage guarantee) and every CI check this diff can break; the exit-0 results must be recorded in the journal before `gh pr create` — a remembered "it passed" is not evidence.
- Never wait for an answer on check scope or commit split: choose, print `Checks run / not run` and `Commits`, go on.
- Always a draft PR. Moving it to ready is the user's action.
- After every push watch CI, the quality gate and mergeability; fix findings in the same PR; never say "ready" on a red gate.
- The hand-over block (§7) has no empty slot, is never posted by this command, and is stored in the track's §8 each time it is printed.
- The reply to the user, the hand-over block's labels included, is in the user's language; only the texts to post keep theirs. The QA comment is never shown as a quote or in a code fence.
- Never open a PR with unaddressed CRITICAL review findings.
- Never `--force` push; never push to the resolved default branch.
- The PR body must be derived from the track — don't paraphrase the AC table; quote it. Reviewers need to see the same text the implementer worked from.
- **Never expose the existence of `_/` artifacts on any github-visible surface** — no `_/tracks/...`, `_/recordings/...`, `_/demo/...`, `_/sdlc-config.md`, or any other path under `_/` in the PR title, PR body, commit messages, or PR comments. Inline the content (tables, summaries) instead of linking to local files. The working directory is a private contract between the user and these commands; reviewers must never see it referenced.
- Don't auto-add `[skip ci]` to commits.
- Don't assign reviewers without explicit `--reviewers` flag — different teams have different ownership conventions.
- If the GitHub repo lacks a PR template at `.github/pull_request_template.md`, just use the `templates/pr-body.template.md` render. Don't try to create one for the user.
- The body style is a rendering choice, not a content choice. Whichever template you pick, the AC checklist must be quoted verbatim from the track — concise drops sections, never paraphrases them.
- Run by this command (outside `/kosmo-sdlc:cycle`), the phase ends with its report and the `Next: /kosmo-sdlc:<phase> <TICKET>` line and does **not** start the next phase — the user may want to run it in a new chat to keep the context small. Only the cycle orchestrator advances on its own.
