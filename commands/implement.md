---
description: Implement the requirements in _/tracks/<TICKET>.md. Code, tests, mocks, seeds — and update the track's requirement statuses and journal as each lands.
argument-hint: "<ticket-id> [--requirement R1.1] [--no-pipeline]"
allowed-tools: ["Bash", "Read", "Write", "Edit", "Glob", "Grep", "Agent"]
---

# /kosmo-sdlc:implement

Phase 2 of the cycle. Reads the track, plans against §6, implements requirements one by one, runs the pipeline gate, and updates frontmatter as it goes. Refuses to mark a requirement `done` without test evidence when the project has a test script configured.

## Arguments

- `$1` (required): ticket ID matching an existing `_/tracks/<TICKET>.md`.
- `--requirement <id>` (optional): implement only this requirement (e.g. `R1.1`). Otherwise loops through all `not_started` / `in_progress`.
- `--no-pipeline` (optional): skip the per-requirement pipeline run. Use only when debugging the implement command itself.
- `--parallel` (optional): fan out independent requirements to sub-agents. See §4a. Off by default — sequential is safer and easier to debug.

## Preconditions

1. `_/sdlc-config.md` exists. If not → fail with "run /kosmo-sdlc:init first". Read both the frontmatter and the Notes body — the Notes body often carries workspace-specific commands and gotchas that affect how requirements get implemented.
2. `_/tracks/<TICKET>.md` exists and validates against `schemas/track.schema.json`. If not → fail with "run /kosmo-sdlc:intake <TICKET> first".
3. Git working tree is clean. If not → ask whether to stash or proceed. (A new ticket never asks: §2 puts its branch in a worktree instead.)

## Workflow

### 1. Read the track

- Parse frontmatter. Extract `acs[].requirements[]`.
- Filter to `status: not_started | in_progress`. Skip `done | blocked | na`.
- Read "Where we at on this track" and §6 Implementation plan to ground next steps.

### 2. Branch hygiene

- If `frontmatter.branch` is null (a new ticket): fetch the trunk (the resolved default branch), then decide where the branch lives — by rule, without asking:
  - the main checkout is clean and the track of the branch it stands on is closed (`merged` / `abandoned`, or it stands on the trunk) → create the branch there from `origin/<default_branch>`;
  - another track is still open there (its track not closed, its PR open, or uncommitted work) → create the branch in a new git worktree from `origin/<default_branch>` (the Notes body's worktree recipe, if it has one) and work there;
  - say which in one line, e.g. `Branch feat/TICKET-2 in the main checkout` or `Branch feat/TICKET-2 in a worktree — TICKET-1 is still open in the main checkout`.
- Name the branch with `conventions.branch_pattern` from `_/sdlc-config.md` (default `<type>/<TICKET>`), checkout, push `-u`. Write back to frontmatter. Substitute `<author>` from `git config user.name` if the pattern uses it.
- If `frontmatter.branch` is set: confirm we're on it. If not, ask user before switching.

### 3. Plan against §6

If §6 is empty or stale (no file paths, no checkbox items):

- Survey the codebase for the closest precedent (similar feature, similar mount point).
- Draft §6 as four sub-lists: Backend / Shared / Frontend / Tests, each with concrete file paths the change will touch.
- Ask the user to confirm the plan before any edits.

If §6 is populated: proceed.

### 4. Implement requirement by requirement

For each requirement in order:

1. Set `status: in_progress`, write track. Append journal row: `Started R1.1 — <text>`.
2. Make the code change. Prefer editing existing files. Add tests in the same commit-able unit.
   - Optional discipline: use the **`tdd`** skill (red → green at pre-agreed seams) for non-trivial behaviour. Do **not** switch to any generic implement skill — this command owns track status, evidence, and gates.
3. Run targeted verification:
   - Backend requirement → service unit test, controller test if applicable.
   - Frontend requirement → component test (Vitest), and a Playwright assertion will land in `/kosmo-sdlc:validate`.
   - Shared requirement → typecheck + unit test.
   - Infra/docs requirement → manual check + commit.
4. Run the pipeline gate (unless `--no-pipeline`). Resolve the pipeline command in this order:
   - `overrides.pipeline_command` from `_/sdlc-config.md` if set.
   - Else read root `package.json` and use `scripts.pipeline` → `scripts.ci` → `scripts.check` (first match).
   - Else chain `lint && typecheck && test && build`, each resolved from `package.json` scripts (typecheck falls back to `tsc --noEmit` when `tsconfig.json` exists).
   - **Lint-coverage guarantee:** if the resolved command came from `scripts.pipeline|ci|check` or a pinned `overrides.pipeline_command` and it does not already run lint (no `lint`/`format` script and no `eslint`/`biome`/`prettier` in its body), append the detected lint step (`<pm> run lint`, else `biome check .` / `eslint .` / `prettier --check .` per config). The gate must lint — see [init-detection.md](../docs/init-detection.md#pipeline-command). If no lint capability exists at all, proceed but note it; `/kosmo-sdlc:init` already warned.
   - Prefix each command with the detected package manager (`npm run`, `pnpm`, `yarn`, `bun run`) per lockfile / `packageManager` field.
   - On failure → keep requirement at `in_progress`, surface the failure, ask user how to proceed.
5. On pipeline pass:
   - Set `status: done`.
   - Invoke the commit strategy from `conventions.commit` in `_/sdlc-config.md`. Resolve as follows (missing block → treat as `via: skill, skill: commit-work`):
     - `via: skill` → invoke the named skill (default `commit-work`), scoped to the files touched by this requirement. Pass context: ticket id, requirement id, and drafted message (e.g. `feat(TICKET-1): implement R1.1 — <requirement text>`).
     - `via: command` → stage the requirement's touched files, draft a commit message, then run the configured command (substituting `{{MESSAGE}}` with the message if the placeholder is present).
     - `via: prompt` → read `commit.prompt` verbatim as the commit instructions; apply them (grouping, sign-off, language, exclusion rules, etc.) when staging and messaging. Multiple commits for a single requirement are allowed when the prompt calls for it.
     - In every case: do **not** `git add -A` blindly — stage only files changed for this requirement. Skip if there are no changes (nothing to commit).
   - Set `evidence` to the short commit SHA from the commit just made (or a `file:line` reference when no commit was created).
   - Append journal row: `Done R1.1 — <evidence>`.

Don't mark `done` if:

- Tests are missing and a `test` script exists in the project's `package.json`.
- Pipeline failed and the user didn't explicitly override.
- The edit is partial (TODO comments, stubbed handlers).

### 4a. Parallel mode (optional, `--parallel`)

Only when explicitly enabled. The goal is to overlap independent work, not to skip the safety rails.

1. **Group requirements into disjoint batches.** Two requirements may share a batch only if:
   - Their `owner` differs **or** their planned file paths in §6 are disjoint.
   - Neither lists the other as a dependency in §6.
   - Both have `status: not_started`.
   Everything else stays sequential.
2. **Dispatch one sub-agent per requirement in a batch**, in a single message with multiple `Agent` calls so they run concurrently. Use `subagent_type: kosmo-sdlc:sdlc-impl-agent`. The prompt must scope the agent to **one requirement id only** (`--requirement R1.x --no-pipeline`) and forbid frontmatter writes — those are the coordinator's job.
3. **Coordinator serializes the writes.** After all sub-agents in a batch return, the coordinator: applies any code patches the sub-agents staged, updates frontmatter (`status`, `evidence`) one requirement at a time, appends journal rows in id order, then runs the pipeline gate **once** for the whole batch.
4. **On pipeline failure**: leave the batch's requirements at `in_progress`, surface which sub-agent's diff likely caused it, and fall back to sequential for the next batch.
5. **Never parallelize** requirements that touch the same file, share migrations/schema, or are flagged `mixed` owner. When in doubt, run sequentially.

Pipeline runs serially even in parallel mode — the dev server, ports, and build artifacts are repo-global.

### 5. Update "Where we at"

After each requirement transitions to `done`, rewrite the paragraph:

```
Implementation in progress. 3 of 7 requirements done (R1.1, R1.2, R2.1).
Next: R1.3 (backend) — POST /clients/:id/price-grids endpoint.
```

### 6. Mocks, seeds, fixtures

Per the project's conventions (detected at init):

- If the project has a seed script → ensure new entities have seed coverage before declaring a requirement done.
- If the project uses fixtures → place new ones beside their tests, not in a global directory unless that's the convention.
- Never commit credentials, real customer data, or production-shaped secrets. Use the `_/demo/credentials.json` accounts only.

### 7. Finalize

When all in-scope requirements are `done`:

- If `git status` shows any uncommitted changes (e.g. track file updates, seed files added late), apply the commit strategy once more to capture them. For `via: skill/command`, draft `chore(TICKET-1): finalize implementation — track + fixture updates` (or equivalent per commit style). For `via: prompt`, apply the prompt instructions to whatever remains.
- Set `frontmatter.status: in_review` (the act of finishing implementation moves us toward review).
- Append journal row: `Implementation complete. <N> requirements done. Next: /kosmo-sdlc:validate <TICKET>.`
- Print:

```
TICKET-1 — implementation complete
Done: R1.1, R1.2, R1.3, R1.4, R2.1, R2.2, R3.1
Branch: feat/TICKET-1 (12 commits ahead of trunk)
Next: /kosmo-sdlc:validate TICKET-1
```

## Hard rules

- **Reply language.** Write to the user in `reply_language` from `_/sdlc-config.md` (unset → the language the user writes in), whatever language the track, the reports and the sub-agent output are in. Texts for other readers — commits, the PR, comments, the track — keep their own language. When the user asks for another language, switch and save it to `reply_language`.
- Frontmatter must stay schema-valid after every write.
- Never mark a requirement `done` without `evidence` set.
- Never disable the pipeline silently. `--no-pipeline` requires the user to type it.
- Never commit `.env` files, real credentials, or files outside the project working tree.
- Always use existing patterns over new abstractions. Three similar lines are better than a premature abstraction.
- Commit after each requirement (§4 step 5) using the strategy in `conventions.commit` (default `via: skill, skill: commit-work`). Never `git add -A`; stage only the files for that requirement.
- Don't auto-push every commit. Push the branch once at branch-creation time; subsequent pushes are the user's call.
- Don't stop to ask which checks to run or how to split the commits. Pick the narrowest check scope that covers what the diff can break and a logical commit split, go on, and name both in the report (`Checks run: …; not run: …`, `Commits: …`).
- Run by this command (outside `/kosmo-sdlc:cycle`), the phase ends with its report and the `Next: /kosmo-sdlc:<phase> <TICKET>` line and does **not** start the next phase — the user may want to run it in a new chat to keep the context small. Only the cycle orchestrator advances on its own.
