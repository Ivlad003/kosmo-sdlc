---
description: Build _/tracks/<TICKET>.md — the single source of truth for one ticket. Verbatim ticket body, verbatim spec slice, acceptance criteria decomposed into testable requirements, YAML frontmatter that every later /kosmo-sdlc:* command queries.
argument-hint: "<ticket-id-or-description> [spec-path-or-url]"
allowed-tools: ["Bash", "Read", "Write", "Edit", "Glob", "Grep", "WebFetch"]
---

# /kosmo-sdlc:intake

Phase 1 of the cycle. Produces a track file an agent can drop into cold and act on without re-fetching the ticket or the spec.

## Arguments

- `$1` (required): ticket ID (`TICKET-1`), ticket URL, or a freeform feature description when `ticketing.system: "none"`.
- `$2` (optional): spec path or URL. If the ticket body references one and `$2` is missing, the user gets prompted.

## Preconditions

1. `_/sdlc-config.md` exists. Run `/kosmo-sdlc:init` if not — fail loudly with that instruction; don't auto-init. Read both the frontmatter and the Notes body; the Notes body shapes how you handle ticket / spec quirks.
2. The directory `_/tracks/` exists. If not, create it.

## Before intake — grill-me is default planning

**`grill-me` is the primary planning skill** (not brainstorming, not open design dumps).

1. If the work is freeform, ACs are thin, trade-offs are open, or the user is still shaping the idea → **run `grill-me` first** (backed by `grilling`). For glossary/ADR capture use `grill-with-docs`.
2. Reach **shared understanding** (one question at a time; recommend an answer each time).
3. Optional: high-stakes or contested design → `/kosmo-sdlc:judge plan` (`ai-judge`) before writing the track.
4. Only then continue this intake workflow so the track captures the resolved decisions as ACs/requirements.

Skip the grill only when the ticket + spec already define testable acceptance criteria clearly enough to decompose (user may still request grill).

## Workflow

### 0. Collect the sources yourself

Before anything is written, gather what the track will quote, so the user does not have to paste it. The ticket id comes from `$1` (§1).

1. **Ticket** — read it through the ticketing connector (`ticketing.mcp`; when that is null, a connector for `ticketing.system` the session already has; for `github`, `gh issue view <id> --json title,body,state,comments`): the body, every comment in order, and the attachment list.
2. **Images and attachments the connector cannot return** — open the ticket in the browser tools, view them in page order, and save them under `_/tracks/<TICKET>/` (or where the project already keeps ticket attachments), named by their order on the page.
3. **Spec** — read it from the spec location in `_/sdlc-config.md` (`spec.default_dir`, or the synced location the Notes body names; refresh that copy first when the Notes body says how). `$2` or a path in the ticket still selects the slice (§3).
4. **Call recording** — when the Notes body names a call-recording source, or the user names one, look for a recording near the ticket's dates (created, reopened, last comment) and read its transcript or summary.
5. Print a short **Collected** digest — what was read, what could not be reached and why — and wait for the user's go before writing the track:

```
Collected for TICKET-1
Ticket: body · 6 comments · 3 attachments (2 images saved to _/tracks/TICKET-1/; 1 .xlsx — the connector returns its name only)
Spec:   <path> (rows 12-40)
Call:   1 recording near the ticket's creation — summary read
Not reached: <source> — <why>
Go?
```

What the user pasted still wins over what was fetched. Anything unreachable is listed under "Not reached", never guessed and never filled from memory. No connector and no browser tools → say so in the digest and ask for a paste (§2).

### 1. Parse arguments

- If `$1` matches `<PREFIX>-<NUMBER>` and `ticketing.system != "none"` → treat as a ticket ID.
- If `$1` is a URL → derive ticket ID from the URL.
- Otherwise → treat `$1` as a freeform description; generate a slug for the track filename (`feat-<slug>.md`).

### 2. Resolve ticket body (verbatim)

In priority order:

1. **Pasted inline** — if the invocation already contains the AC (any "Acceptance Criteria" heading, `Given/When/Then`, or numbered AC list), use it verbatim. Skip all fetching.
2. **Collected in §0** — the body the ticketing connector returned (for `github`, `gh issue view <id> --json title,body,state`).
3. **Otherwise** (nothing could be fetched) — ask the user to paste the body.

Never paraphrase from training data even if you "remember" the ticket. Preserve typos and original formatting.

### 3. Resolve spec slice (verbatim)

If the ticket body references a spec path or URL, and `$2` was not given, use the referenced one. Else use `$2`.

- Read the whole file when small.
- For large specs, grep for the section name from the ticket's "Sources" line, then read with offset/limit.
- If the ticket points at specific rows ("see last rows 131-132"), capture **those rows in full** — preserve the markdown table structure exactly.
- Compute `sha256` of the captured slice → `frontmatter.spec.hash`. `/kosmo-sdlc:revalidate` uses this to detect drift.

If `spec.convention: "freeform"` or no spec → write `frontmatter.spec: null`, leave §3 as `TBD`.

### 4. Decompose acceptance criteria

For each acceptance criterion, ask: "what testable behaviors does this imply?"

- One AC may produce 1..N `requirements[]`. Aim for the smallest verifiable unit.
- Assign `owner: backend | frontend | shared | infra | docs | mixed` per requirement.
- All `status: not_started` at intake.
- `evidence: null` at intake.
- Use sequential ids: `R1.1`, `R1.2`, `R2.1`, …

Example decomposition for AC: *"I can open a drawer to create a new price grid"*
- `R1.1` (frontend): "Open price-grid drawer from the client page's 'Importer une nouvelle grille' button"
- `R1.2` (frontend): "Drawer renders form fields: name, start date, end date, file upload"
- `R1.3` (backend): "POST /clients/:id/price-grids accepts multipart form-data"
- `R1.4` (frontend): "Drawer closes and table refreshes on successful submit"

If the user can't yet decide on a requirement's owner, mark it `mixed` and surface it in §5 Open questions.

**Every requirement cites its source.** Under §1 Scope keep a `Requirement → source` table: requirement id, where it comes from (ticket, spec, call, QA comment) and the quoted line. Anything with no source line is not a requirement — it goes to §5 Open questions as "to ask". A §5 row says in its Decision column what is done while the question is open (the default taken) or that the work is blocked on it; only a blocking one is put to the user or drafted for the PM.

**Mockup against spec.** Every difference between a mockup and the spec is a question to the user about which of the two is fresher — ask it now (a choice, recommended option first) and record the answer in §5. When the user does not say: labels from the spec, layout from the mockup.

**Out of scope.** A finding outside the ticket is noted in §1 as out of scope. Never turn it into a follow-up ticket proposal.

### 4b. Estimate the ticket size — then confirm with the user

Size tiers tune how much rigor the cycle applies. Propose one from the signals you already have, then **confirm with the user** before writing the track:

| Size | Heuristic (typical) | What the cycle does |
| ---- | ------------------- | ------------------- |
| `s` | 1–2 ACs, ≤ ~3 requirements, single owner, no meaningful UI surface (no `frontend`/`mixed` requirement) or a trivial UI tweak, small spec slice. | No new e2e design, no demo `.webm`, no 3-agent review. The project's quality-gate pipeline rerun (lint/prettier/typecheck/test/build) is the sole verification. |
| `m` | The default. Anything that isn't clearly small or clearly large. | Full cycle: implement → Playwright two-pass + demo → 3-agent review → pr. |
| `l` | Many ACs spanning distinct concerns, or work that naturally splits into independent units. | Mother track + one sub-track **per AC group**; each sub-track runs its own cycle. |

Procedure:

1. Compute the proposal from: AC count, requirement count, distinct `owner`s, whether any requirement is `frontend`/`mixed`, spec-slice size. If `_/sdlc-config.md` has a `sizing` block, apply its thresholds/policy first.
2. **Ask the user to confirm or override** (AskUserQuestion). Show the proposal and the one-line rationale.
3. Safety rule — never silently reduce rigor:
   - Default to `m` when unconfirmed.
   - Resolving to `s` (less rigor) **requires explicit user confirmation**. Do not auto-select `s`.
   - `m` and `l` may be accepted without friction once proposed, but still surface the proposal.
4. Write the resolved value to `frontmatter.size`.

### 4c. Large tickets — split into sub-tracks (size `l` only)

When size resolves to `l`, intake produces a **mother track plus one sub-track per AC group**:

1. Group the ACs into cohesive units (one group per AC by default; cluster tightly-coupled ACs only when they can't be delivered independently).
2. Render the **mother track** from `templates/track.mother.template.md`: `size: l`, `parent: null`, `children: [<sub-track ids>]`, the full AC list, and the §0 Sub-tracks table.
3. For each AC group, render a **sub-track** from `templates/track.template.md`: a derived ticket id (`<TICKET>-a`, `<TICKET>-b`, … or `<slug>-<group>` for freeform), `parent: <mother ticket>`, `children: null`, that group's ACs + requirements, and its own proposed size (`s` or `m`, confirmed per §4b). Re-number requirement ids within each sub-track (`R1.1`, `R1.2`, …).
4. The verbatim ticket body (§2) lives on the mother; sub-tracks quote only their AC slice and link back to the mother for the full body.
5. Report the mother + every sub-track path.

### 5. Render the track file

- Filename: `_/tracks/<TICKET>.md` (or `_/tracks/feat-<slug>.md` for freeform).
- Build frontmatter against `schemas/track.schema.json`. Validate before writing. Set `size` to the value resolved in §4b; set `parent`/`children` only for `l` tracks (see §4c) — both stay `null` otherwise.
- Use `templates/track.template.md` as the body scaffold (`templates/track.mother.template.md` for an `l` mother track).
- For a `size: s` track, drop the "Playwright assertions report" and "Stakeholder demo recording" lines from §6 Tests — they don't apply; leave a one-line note that verification is the quality-gate pipeline rerun.
- "Where we at on this track": one short paragraph — `Intake done. <N> requirements identified. Next: /kosmo-sdlc:implement <TICKET>.`
- §2 contains the ticket body **verbatim** in a fenced block. Add a one-line `> Note:` gloss below only if needed; never edit the original.
- §3 contains the spec slice **verbatim**, plus a "What this means in plain language" subsection.
- §6 Implementation plan starts empty — `/kosmo-sdlc:implement` fills it.
- §7 Journal: append the intake row with today's date.

### 6. Update existing track (re-run)

If `_/tracks/<TICKET>.md` already exists:

1. Read it. Parse frontmatter.
2. Diff new inputs against current state:
   - **add**: new ACs, new spec rows.
   - **update**: spec hash changed (drift), title changed.
   - **leave**: requirements already started, journal entries.
3. Show the user the three buckets and ask for confirmation before writing.
4. Never delete journal rows. Append-only.
5. Append a new journal row recording the re-intake.

### 7. Report

```
Track created: _/tracks/TICKET-1.md
Status: planned · size m · 4 requirements (3 frontend, 1 backend)
Spec: /Users/.../Client - Grille tariffaires.md (rows 1-21) · sha256 a7f3…
Next: /kosmo-sdlc:implement TICKET-1
```

For a `size: s` ticket, name the lighter flow so the user knows what's skipped:

```
Track created: _/tracks/TICKET-7.md
Status: planned · size s · 2 requirements (1 backend, 1 shared)
Verification: quality-gate pipeline rerun (no e2e/demo, no 3-agent review) — confirmed with you
Next: /kosmo-sdlc:implement TICKET-7
```

For a `size: l` ticket, report the mother and every sub-track:

```
Mother track: _/tracks/TICKET-9.md (size l · 3 sub-tracks)
  └ _/tracks/TICKET-9-a.md  (size m · AC1)
  └ _/tracks/TICKET-9-b.md  (size m · AC2)
  └ _/tracks/TICKET-9-c.md  (size s · AC3)
Next: /kosmo-sdlc:cycle TICKET-9
```

## Hard rules

- **Reply language.** Write to the user in `reply_language` from `_/sdlc-config.md` (unset → the language the user writes in), whatever language the track, the reports and the sub-agent output are in. Texts for other readers — commits, the PR, comments, the track — keep their own language. When the user asks for another language, switch and save it to `reply_language`.
- Ticket body and spec slice are **verbatim**. Typos preserved.
- Never invent ticket IDs, spec paths, Figma URLs, or commit hashes.
- Collect the sources yourself (§0) and wait for the user's go on the "Collected" digest before writing the track. A pasted source wins over a fetched one; an unreachable one is listed, never guessed.
- No requirement without a cited source line; what has none goes to §5 as "to ask". Every mockup/spec difference is asked, not decided. No follow-up ticket proposals.
- Every required section exists in the output — even if its body is `TBD`. A missing section is a silent lie about state.
- Frontmatter must validate against `schemas/track.schema.json` before write.
- Size is **proposed by you, confirmed by the user.** Never auto-resolve to `s` (the lighter flow) without explicit user confirmation — that's the issue-#11 safety rule. When unconfirmed, default to `m`.
- Never auto-stage or commit the track (it lives under gitignored `_/`).
- File paths inside the body must be repo-relative markdown links so VSCode renders them clickable.
- Run by this command (outside `/kosmo-sdlc:cycle`), the phase ends with its report and the `Next: /kosmo-sdlc:<phase> <TICKET>` line and does **not** start the next phase — the user may want to run it in a new chat to keep the context small. Only the cycle orchestrator advances on its own.
