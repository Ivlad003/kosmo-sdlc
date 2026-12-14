---
ticket: {{TICKET}}
title: {{TITLE}}
status: planned
size: {{SIZE}}
parent: {{PARENT_OR_NULL}}
children: {{CHILDREN_OR_NULL}}
created: {{TODAY}}
updated: {{TODAY}}
branch: null
spec:
  path: {{SPEC_PATH_OR_NULL}}
  url: {{SPEC_URL_OR_NULL}}
  hash: {{SPEC_HASH_OR_NULL}}
  rows: {{SPEC_ROWS_OR_NULL}}
figma: {{FIGMA_OR_NULL}}
pr: null
demo:
  scenario: null
  recording: null
  report: null
  applicable: true
acs:
  - id: AC1
    text: "{{AC1_TEXT}}"
    requirements:
      - id: R1.1
        text: "{{R1_1_TEXT}}"
        owner: frontend
        status: not_started
        evidence: null
phase_log:
  - phase: intake
    at: {{NOW_ISO}}
    note: "Track created from {{SOURCE}}."
    outcome: pass
---

# Where we at on this track

Intake just completed. 0 of N requirements started. Next step: run `/kosmo-sdlc:implement {{TICKET}}`.

## §1 Scope

**In:**
- {{AC_BULLETS}}

**Out:**
- {{OUT_OF_SCOPE_BULLETS_OR_TBD}}

## §2 Ticket (verbatim)

```
{{TICKET_BODY_VERBATIM}}
```

> Verbatim from the ticketing system. Typos and dangling phrases preserved on purpose; never edited.

## §3 Spec slice (verbatim)

```
{{SPEC_SLICE_VERBATIM_OR_TBD}}
```

### What this means in plain language

{{SPEC_PLAIN_LANGUAGE_OR_TBD}}

## §4 UI layout reference

```
{{ASCII_SKETCH_OR_TBD}}
```

Open visual questions:
- {{VISUAL_QUESTIONS_OR_TBD}}

## §5 Open questions

| # | Status | Owner | Question | Decision |
| - | ------ | ----- | -------- | -------- |
| 1 | DECIDE | TBD   | {{Q_OR_TBD}} | — |

Statuses: `DECIDE` · `✅ RESOLVED` · `DEFERRED`. A `DECIDE` row names in Decision the default taken meanwhile, or says "blocking".

## §6 Implementation plan

### Backend
- [ ] {{BACKEND_TASKS_OR_TBD}}

### Shared contracts
- [ ] {{SHARED_TASKS_OR_TBD}}

### Frontend
- [ ] {{FRONTEND_TASKS_OR_TBD}}

### Tests
- [ ] Unit tests for each requirement
- [ ] Playwright assertions report for UI requirements
- [ ] Stakeholder demo recording

## §7 Journal (append-only)

| Date | Phase | Author | Note |
| ---- | ----- | ------ | ---- |
| {{TODAY}} | intake | {{AUTHOR}} | Track created. |

## §8 Hand-over

_Empty until `/kosmo-sdlc:pr`. Holds the last hand-over block as printed (readiness verdict, QA comment, attachments, post-merge operations), first line `As of <short SHA> · <date>`. Replaced, never appended, by `pr`, `pr-comments` and `revalidate`._
