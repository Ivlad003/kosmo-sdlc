#!/usr/bin/env python3
"""Read-only export of the prompts a person typed into Claude Code.

Sources: ~/.claude/projects/<project>/*.jsonl (main sessions only, sub-agent
folders skipped) and ~/.claude/history.jsonl (terminal CLI). Writes
my-prompts.md, my-reactions.md, stats.md and dialog-answers.md into --out and
never overwrites an existing file. Standard library only. The output holds
names, clients and whatever was pasted into the prompts: keep it out of git.

  python3 export_prompts.py --list                      # which projects have sessions
  python3 export_prompts.py --project acme --project billing --since 2026-06-01 --out ./profile
  python3 export_prompts.py --out ./profile             # every project
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import sys

HOME = os.path.expanduser('~')
PROJECTS = os.path.join(HOME, '.claude', 'projects')
HISTORY = os.path.join(HOME, '.claude', 'history.jsonl')

SKIP_PREFIXES = ('<command-', '<local-command', '<task-notification', '[Request interrupted',
                 'This session is being continued', 'Caveat: The messages below',
                 'Another Claude session sent a message', '[Cross-session idle notice]')
WRAPPERS = re.compile(r'<(system-reminder|browser_instruction|ide_[a-z_]+)>.*?</\1>', re.S)
PASTE = re.compile(r'<pasted_content[^>]*>(.*?)</pasted_content[^>]*>', re.S)
FENCE = re.compile(r'```.*?```', re.S)
SHELL = {'brew', 'nvm', 'claude', 'npm', 'npx', 'pnpm', 'yarn', 'git', 'cd', 'ls', 'node', 'python', 'python3', 'docker'}
PLACEHOLDER = re.compile(r'\[(Pasted text|Image) #\d+[^\]]*\]')
TICKET = re.compile(r'[A-Z][A-Z0-9]+-\d+')
REPEAT = '[repeated in the same session: possibly an accepted suggestion, not typed text]'
LONG = 1500      # a prompt longer than this keeps its head and tail only
SHORT = 200      # a prompt this short gets the agent's previous words as context
TAIL = 600


def norm(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower())


def head(text, n=80):
    return re.sub(r'\s+', ' ', text).strip()[:n]


def clean(raw):
    """The prompt as typed: wrappers removed, pasted material folded into one line."""
    text = WRAPPERS.sub('', raw)
    text = PASTE.sub(lambda m: f'[paste: {len(m.group(1))} chars, «{head(m.group(1))}…»]', text)
    text = FENCE.sub(lambda m: m.group(0) if len(m.group(0)) <= 300
                     else f'[code/log: {len(m.group(0))} chars, «{head(m.group(0)[3:], 60)}…»]', text)
    text = text.strip()
    if len(text) > LONG:
        cut = len(text) - 1000
        text = f'{text[:600]}\n[… {cut} chars folded …]\n{text[-400:]}'
    return text


def blocks_text(content):
    if isinstance(content, str):
        return content
    return '\n'.join(b.get('text', '') for b in content or [] if isinstance(b, dict) and b.get('type') == 'text')


def local(ts):
    if isinstance(ts, (int, float)):
        return datetime.datetime.fromtimestamp(ts / 1000)
    return datetime.datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone().replace(tzinfo=None)


def ticket(branch):
    m = TICKET.search(branch or '')
    return m.group(0) if m else (branch or '-')


def not_typed(rec):
    """Messages the harness or another session put into the user slot."""
    origin = rec.get('origin')
    kind = origin.get('kind') if isinstance(origin, dict) else None
    return rec.get('promptSource') == 'system' or kind not in (None, 'human')


def label(folder):
    """The project folder name without the encoded home directory in front."""
    name, home = os.path.basename(folder), re.sub(r'[^A-Za-z0-9]', '-', HOME)
    return (name[len(home):] if name.startswith(home) else name).strip('-') or name


def project_dirs(filters):
    dirs = sorted(d for d in glob.glob(os.path.join(PROJECTS, '*')) if os.path.isdir(d))
    if filters:
        dirs = [d for d in dirs if any(norm(f) in norm(os.path.basename(d)) for f in filters)]
    return dirs


def list_projects():
    print('| Project (folder in ~/.claude/projects) | Sessions | First | Last | MB |\n| --- | --- | --- | --- | --- |')
    for d in project_dirs(None):
        files = glob.glob(os.path.join(d, '*.jsonl'))
        if not files:
            continue
        times = [os.path.getmtime(f) for f in files]
        day = lambda t: datetime.datetime.fromtimestamp(t).strftime('%Y-%m-%d')
        size = sum(os.path.getsize(f) for f in files) / 1e6
        print(f'| {os.path.basename(d)} | {len(files)} | {day(min(times))} | {day(max(times))} | {size:.0f} |')
    if os.path.exists(HISTORY):
        lines = sum(1 for _ in open(HISTORY, errors='replace'))
        print(f'\nhistory.jsonl: {lines} lines (terminal CLI, every project).')


def read_sessions(dirs, since):
    prompts, answers, commands, seen = [], [], collections.Counter(), set()
    for folder in dirs:
        for path in sorted(glob.glob(os.path.join(folder, '*.jsonl'))):
            last_agent, questions = '', {}
            with open(path, errors='replace') as fh:
                for line in fh:
                    if '"type":"user"' not in line and '"type":"assistant"' not in line:
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    if rec.get('isSidechain') or not rec.get('timestamp'):
                        continue
                    content = rec.get('message', {}).get('content')
                    if rec.get('type') == 'assistant':
                        said = blocks_text(content).strip()
                        if said:
                            last_agent = said
                        for b in content if isinstance(content, list) else []:
                            if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') == 'AskUserQuestion':
                                questions[b.get('id')] = b.get('input', {}).get('questions', [])
                        continue
                    if rec.get('type') != 'user' or rec.get('uuid') in seen:
                        continue
                    seen.add(rec.get('uuid'))
                    when = local(rec['timestamp'])
                    place = label(folder)
                    results = [b for b in content if isinstance(b, dict) and b.get('type') == 'tool_result'] \
                        if isinstance(content, list) else []
                    for b in results:
                        if b.get('tool_use_id') in questions and when >= since:
                            answers.append((when, place, ticket(rec.get('gitBranch')),
                                            questions.pop(b['tool_use_id']), blocks_text(b.get('content'))))
                    if results or rec.get('isMeta') or rec.get('isCompactSummary') or not_typed(rec):
                        continue
                    raw = blocks_text(content)
                    stripped = WRAPPERS.sub('', raw).strip()
                    if stripped.startswith('<command-'):
                        name = re.search(r'<command-name>(.*?)</command-name>', stripped)
                        if name and when >= since:
                            commands[name.group(1).strip()] += 1
                    if not stripped or stripped.startswith(SKIP_PREFIXES):
                        continue
                    text = clean(raw)
                    if when >= since:
                        prompts.append({'when': when, 'project': place, 'ticket': ticket(rec.get('gitBranch')),
                                        'session': os.path.basename(path)[:8], 'source': 'vscode/cli', 'text': text,
                                        'raw_len': len(stripped),
                                        'agent': last_agent[-TAIL:] if len(text) <= SHORT else ''})
                    last_agent = ''
    return prompts, answers, commands


def read_history(known, filters, since):
    extra = []
    if not os.path.exists(HISTORY):
        return extra
    for line in open(HISTORY, errors='replace'):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        text = (rec.get('display') or '').strip()
        project = rec.get('project') or ''
        if not text or not rec.get('timestamp') or (filters and not any(norm(f) in norm(project) for f in filters)):
            continue
        when = local(rec['timestamp'])
        own = PLACEHOLDER.sub('', text).strip()
        if when < since or not own or own.startswith('/') or own.split()[0] in SHELL or head(clean(text), 150) in known:
            continue
        extra.append({'when': when, 'project': os.path.basename(project) or '-', 'ticket': '-',
                      'session': (rec.get('sessionId') or '-')[:8], 'source': 'history.jsonl',
                      'text': clean(text), 'raw_len': len(text), 'agent': ''})
    return extra


def fresh(out, name):
    path = os.path.join(out, name)
    if os.path.exists(path):
        stem, ext = os.path.splitext(name)
        path = os.path.join(out, f'{stem}.{datetime.datetime.now():%Y%m%d-%H%M%S}{ext}')
    return path


def table(counter, top=None):
    return '\n'.join(f'| {k} | {v} |' for k, v in (counter.most_common(top) if top else sorted(counter.items())))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--list', action='store_true', help='show the projects that have sessions and exit')
    ap.add_argument('--project', action='append', help='part of the project path or folder name; repeatable; default: all')
    ap.add_argument('--since', default='2000-01-01', help='YYYY-MM-DD, keep prompts from this day on')
    ap.add_argument('--out', default='./profile', help='output folder (created if missing)')
    ap.add_argument('--name', default='Me', help='how to label the person in the reactions file')
    args = ap.parse_args()
    if args.list:
        return list_projects()
    since = datetime.datetime.fromisoformat(args.since)
    dirs = project_dirs(args.project)
    prompts, answers, commands = read_sessions(dirs, since)
    # the same prompt can sit in two files of a resumed session under different uuids
    prompts = list({(p['when'], p['text'][:200]): p for p in prompts}.values())
    prompts += read_history({head(p['text'], 150) for p in prompts}, args.project, since)
    prompts.sort(key=lambda p: p['when'])
    if not prompts:
        sys.exit(f'No prompts found in {len(dirs)} project folder(s). Try --list.')
    os.makedirs(args.out, exist_ok=True)

    out = ['# Prompts typed into Claude Code', '',
           f'Collected {datetime.datetime.now():%Y-%m-%d %H:%M}: {len(prompts)} prompts, '
           f'{prompts[0]["when"]:%d.%m.%Y} – {prompts[-1]["when"]:%d.%m.%Y}, project folders: {len(dirs)}. '
           'Pasted material and long pieces are folded.', '']
    reactions = ['# Short prompts and the agent reply before each', '',
                 'Same numbers as in my-prompts.md. The "agent" line is the tail of the agent\'s last message.', '']
    typed = set()
    for n, p in enumerate(prompts, 1):
        p['n'] = n
        key = (p['session'], head(p['text'].lower(), 100))
        p['repeat'] = len(p['text']) > 5 and key in typed
        typed.add(key)
        title = (f'## #{n:04d} · {p["when"]:%Y-%m-%d %H:%M} · {p["project"]} · {p["ticket"]} · '
                 f'{p["session"]} · {p["source"]}')
        text = p['text'] + ('\n' + REPEAT if p['repeat'] else '')
        out += [title, '', text, '']
        if p['agent']:
            reactions += [title, '', '> agent: …' + re.sub(r'\s+', ' ', p['agent']), '', f'{args.name}: ' + text, '']
    body = '\n'.join(out + reactions)
    for forbidden in ('<system-reminder>', '<browser_instruction>', '<pasted_content'):
        assert forbidden not in body, forbidden
    assert all(a['when'] <= b['when'] for a, b in zip(prompts, prompts[1:]))

    lengths = collections.Counter()
    for p in prompts:
        size = p['raw_len']
        lengths['1) up to 50' if size <= 50 else '2) up to 200' if size <= 200 else '3) up to 1000' if size <= 1000
                else '4) up to 4000' if size <= 4000 else '5) over 4000'] += 1
    repeats = collections.Counter(head(p['text'].lower(), 100) for p in prompts if not p['repeat'])
    picks = collections.Counter()
    for *_, questions, answer in answers:
        first = [q['options'][0]['label'] for q in questions if q.get('options')]
        picks['first option (usually the recommended one)' if first and all(f in answer for f in first)
              else 'another option or own text'] += 1
    count = lambda field: collections.Counter(p[field] for p in prompts)
    stats = ['# Numbers', '',
             f'Prompts: {len(prompts)}, of them repeats inside a session (possible suggestions): '
             f'{sum(p["repeat"] for p in prompts)}. Short prompts with the agent reply before them: '
             f'{sum(bool(p["agent"]) for p in prompts)}. Answers in choice dialogs: {len(answers)}.', '',
             '## By month', '', '| Month | Prompts |', '| --- | --- |',
             table(collections.Counter(f'{p["when"]:%Y-%m}' for p in prompts)), '',
             '## By project', '', '| Project | Prompts |', '| --- | --- |', table(count('project'), 30), '',
             '## By source', '', '| Source | Prompts |', '| --- | --- |', table(count('source')), '',
             '## By length (characters, before folding)', '', '| Length | Prompts |', '| --- | --- |',
             table(lengths), '',
             '## By ticket or branch (top 30)', '', '| Ticket / branch | Prompts |', '| --- | --- |',
             table(count('ticket'), 30), '',
             '## Repeated prompts (3 times or more, repeats inside a session left out)', '', '| Start | Times |',
             '| --- | --- |', '\n'.join(f'| {k} | {v} |' for k, v in repeats.most_common(40) if v >= 3), '',
             '## Slash commands', '', '| Command | Times |', '| --- | --- |', table(commands, 40), '',
             '## Choice dialogs', '', '| Picked | Times |', '| --- | --- |', table(picks), '',
             '## The 20 longest prompts (read them in full: dictated text is folded like a paste)', '',
             '| # | Chars | Start |', '| --- | --- | --- |',
             '\n'.join(f'| #{p["n"]:04d} | {p["raw_len"]} | {head(p["text"], 110)} |'
                       for p in sorted(prompts, key=lambda p: -p['raw_len'])[:20]), '']

    dialogs = ['# Answers in choice dialogs', '']
    for when, place, tick, questions, answer in answers:
        dialogs += [f'## {when:%Y-%m-%d %H:%M} · {place} · {tick}', '']
        for q in questions:
            options = ' / '.join(o.get('label', '') for o in q.get('options', []))
            dialogs += [f'- Question: {head(q.get("question", ""), 300)}', f'  Options: {options}']
        dialogs += ['', f'Answer: {head(answer, 500)}', '']

    for name, lines in (('my-prompts.md', out), ('my-reactions.md', reactions), ('stats.md', stats),
                        ('dialog-answers.md', dialogs)):
        path = fresh(args.out, name)
        with open(path, 'w') as fh:
            fh.write('\n'.join(lines))
        print(path, os.path.getsize(path))


if __name__ == '__main__':
    main()
