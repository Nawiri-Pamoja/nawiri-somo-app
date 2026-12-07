#!/usr/bin/env python3
"""Turns feedback for the admin into GitHub issues, so it can be read, translated, discussed and handed to a
   coding agent. Run by .github/workflows/inbox.yml after a send from the app was merged.

   python3 tools/make_issues.py [--dry-run] <files of that send ...>

   - notes for the admin (✎ in a lesson → "Something else", or "Feedback" in the helper area) → one issue each
   - "🐙 Make an issue" answers of an admin (a super-helper key with "admin") → an issue for that note,
     with the admin's comment
   An issue is never made twice: each carries the note's id ("Somo note abc123…") and is looked up first.
   Issues are public like the repository: the note's text, never a name (issue #149): "From: Helper N" (one number
   per device, merge_contributions.helper()), "From: a super-helper", and the admin's comment as "Admin".

   python3 tools/make_issues.py --closed > .cache/closed-notes.json
   - closed issues labelled "feedback" → {note id: "done" (completed) | "seen" (not planned)}, read by
     merge_contributions.py, so the helper's app shows "✓ Done, thanks!" (issue #79). Prints {} if gh fails."""
import json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import merge_contributions as M

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def wanted(files, root=ROOT):
    """(note candidate, admin comment) for every issue these files ask for."""
    cands, decs, _, _ = M.read_all(root)
    notes = {cd['c']: cd for (kind, _), cs in cands.items() if kind == 'note' for cd in cs.values()}
    rels = {os.path.relpath(os.path.abspath(f), os.path.join(root, 'contributions')) for f in files}
    out = [(cd, '', '') for cd in notes.values() if cd['src'] in rels and cd['lang'] == 'admin']
    for f in files:
        try: d = json.load(open(f, encoding='utf-8-sig'))
        except Exception: continue
        r = d.get('role') if isinstance(d, dict) else None
        if not (isinstance(r, dict) and 'admin' in (r.get('langs') or [])): continue
        for x in d.get('decisions') or []:
            if isinstance(x, dict) and x.get('a') == 'issue' and x.get('c') in notes:
                out.append((notes[x['c']], M.txt(x.get('v'), 1000), 'Admin'))
    return out

def issue(cd, comment, admin=''):
    v, when = cd['val'], ''
    try:
        from datetime import datetime, timezone
        when = datetime.fromtimestamp(cd['ts'] / 1000, timezone.utc).strftime('%Y-%m-%d')
    except Exception: pass
    first = v['text'].replace('\n', ' ')
    title = 'Feedback from the app: ' + (first[:70] + '…' if len(first) > 70 else first)
    body = ['> ' + line for line in v['text'].splitlines()] + ['']
    body.append('- From: %s (sent with the Somo app%s)' % (cd.get('who') or 'a helper', ', ' + when if when else ''))
    if v.get('ctx'): body.append('- Where: %s' % v['ctx'])
    if v.get('id') or v.get('unit'): body.append('- Entry: `%s` · lesson: `%s`%s · exercise: `%s`' % (v.get('id') or '-', v.get('unit') or '-', ' · screen ' + v['screen'] if v.get('screen') and v['screen'] != '0' else '', v.get('ex') or '-'))
    if cd['lang'] != 'admin': body.append('- Sent to the %s super-helper first, passed on to the admin' % {'luo': 'Dholuo', 'en': 'English'}.get(cd['lang'], ''))
    if comment or admin: body += ['', '**Admin:** %s' % (comment or '(no comment)')]
    body += ['', '<sub>Somo note %s · may be in Dholuo · answer here; the helper does not see GitHub.</sub>' % cd['c']]
    return title, '\n'.join(body)

def gh(*a):
    return subprocess.run(['gh'] + list(a), capture_output=True, text=True)

NOTE_ID = re.compile(r'Somo note ([0-9a-f]{12}) ·')     # the footer issue() writes; the last one counts (a quote could contain one)

def parse_closed(out):
    """Output of `gh issue list --json body,stateReason` → {c: 'done' | 'seen'}."""
    try: rows = json.loads(out or '[]')
    except Exception: return {}
    res = {}
    for r in rows if isinstance(rows, list) else []:
        ids = NOTE_ID.findall(str(r.get('body') or '')) if isinstance(r, dict) else []
        if ids: res[ids[-1]] = 'seen' if str(r.get('stateReason') or '').upper() in ('NOT_PLANNED', 'DUPLICATE') else 'done'
    return res

def closed(run=None):
    r = (run or gh)('issue', 'list', '--state', 'closed', '--label', 'feedback', '--limit', '1000', '--json', 'body,stateReason')
    return parse_closed(r.stdout) if r.returncode == 0 else {}

def main(argv):
    if '--closed' in argv:
        try: res = closed()
        except Exception: res = {}
        print(json.dumps(res, sort_keys=True)); return res
    dry = '--dry-run' in argv
    files = [f for f in argv if not f.startswith('--') and f.endswith(('.json', '.txt')) and os.path.exists(f)]
    todo = wanted(files)
    if not todo: print('no issues to make'); return []
    made = []
    if not dry: gh('label', 'create', 'feedback', '--color', '1A8A44', '--description', 'Sent from the Somo app', '--force')
    for cd, comment, admin in todo:
        title, body = issue(cd, comment, admin)
        if dry: print('---', title, '\n', body); made.append((title, body)); continue
        found = gh('issue', 'list', '--state', 'all', '--search', '"Somo note %s" in:body' % cd['c'], '--json', 'number', '--jq', 'length')
        if found.returncode == 0 and found.stdout.strip() not in ('', '0'): print('exists:', cd['c']); continue
        with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False) as t: t.write(body)
        r = gh('issue', 'create', '--title', title, '--body-file', t.name, '--label', 'feedback')
        os.unlink(t.name)
        print(r.stdout.strip() or r.stderr.strip()); made.append((title, body))
    return made

if __name__ == '__main__':
    main(sys.argv[1:])
