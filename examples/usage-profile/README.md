# Usage profile kit

The phase changes on this branch came out of one exercise: export every prompt typed into Claude Code on a project, find the corrections that keep coming back although a rule about them is already written down, and move those rules from memory text into a mechanism (a command step, a skill, a hook).

This folder holds what is needed to repeat it on another machine or project.

| File | What it is |
| --- | --- |
| `PROMPT.md` | The task for Claude, in Russian: inventory, export, parallel readers, candidate rules, yes/no dialogs, profile, improvements with a rollback each, a re-run after a week |
| `export_prompts.py` | Read-only exporter of the prompts from `~/.claude/projects` and `~/.claude/history.jsonl`; standard library only |
| `skill-status-example.md` | A project-local skill that replaced a prompt typed 37 times (the daily status) |
| `skill-msg-example.md` | A project-local skill for messages to other people: one card per reader, a self-check, a `learn` command |

## Run it

```bash
python3 export_prompts.py --list
python3 export_prompts.py --project <part of the project path> --since 2026-06-01 --out ./profile
```

Then open Claude Code and say: read `PROMPT.md` in this folder and follow it.

The export holds names, clients and everything that was pasted into the prompts. Keep the output folder out of git.

The two skills are examples of the result, not something to install as is: the reader cards and the wording rules are one person's. Names are replaced by placeholders.
