#!/usr/bin/env python3
"""Turns feedback for the admin into GitHub issues, so it can be read, translated, discussed and handed to a
   coding agent. Run by .github/workflows/inbox.yml after a send from the app was merged.

   python3 tools/make_issues.py [--dry-run] <files of that send ...>

   - notes for the admin (✎ in a lesson → "Something else", or "Feedback" in the helper area) → one issue each
   - "🐙 Make an issue" answers of an admin (a super-helper key with "admin") → an issue for that note,
     with the admin's comment
   - "🐙 Make an issue" answers of an admin on an edit, word or recording a super-helper passed on with 🚩 (#166)
     → one issue per entry, label "passed-on" (quieter, not "feedback": not a helper's note, no "Your notes" state)
   An issue is never made twice: each carries the note's id ("Somo note abc123…") or, for a passed-on entry, the id of
   its oldest suggestion ("Somo passed-on abc123…") and is looked up first.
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

def passed_on(files, root=ROOT):
    """One entry per passed-on edit, word or recording an admin answered "issue" in these files (#166): only while
       that answer is the one that counts (merge_contributions.decide(): it came after a 🚩 of that language)."""
    cands, decs, _, _ = M.read_all(root)
    sugg = {cd['c']: cd for (kind, _), cs in cands.items() if kind != 'note' for cd in cs.values()}
    asked = {}                                       # c -> (the admin's comment, its date)
    for f in files:
        try: d = json.load(open(f, encoding='utf-8-sig'))
        except Exception: continue
        r = d.get('role') if isinstance(d, dict) else None
        if not (isinstance(r, dict) and 'admin' in (r.get('langs') or [])): continue
        for x in d.get('decisions') or []:
            if isinstance(x, dict) and x.get('a') == 'issue' and x.get('c') in sugg:
                v, at = M.txt(x.get('v'), 1000), x.get('at') if isinstance(x.get('at'), int) else 0
                if x['c'] not in asked or (v and not asked[x['c']][0]): asked[x['c']] = (v, at)
    out = {}
    for c, (v, at) in asked.items():
        cd, dec = sugg[c], M.decide(sugg[c], decs)
        if not dec or dec['a'] != 'issue': continue
        e = out.setdefault((cd['kind'], cd['key']), {'kind': cd['kind'], 'key': cd['key'], 'lang': cd['lang'], 'cds': [], 'comment': '', 'at': 0, 'fwd': ''})
        e['cds'].append(cd); e['comment'] = e['comment'] or v; e['at'] = max(e['at'], at)
        fw = [h for h in (decs.get(c) or {}).get('hist') or [] if h['a'] == 'fwd' and cd['lang'] in h['langs']]
        if fw and not e['fwd']: e['fwd'] = M.sh_role(cd['lang'], max(fw, key=lambda h: h['at'])['langs'])
    for e in out.values(): e['cds'].sort(key=lambda cd: (cd['ts'], cd['c'])); e['id'] = e['cds'][0]['c']
    return sorted(out.values(), key=lambda e: (e['kind'], e['key']))

def english(root=ROOT):
    """Entry id → English for words, phrases, sentences and instructions, as app_core.js makes the ids (best effort:
       other ids, e.g. syllables, get none)."""
    slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:44]
    res = {}
    for f, const, en in (('data_words.js', 'WORD_BLOCKS', 1), ('data_talk.js', 'PHRASE_BLOCKS', 0), ('data_talk.js', 'SENT_BLOCKS', 0)):
        try: src = open(os.path.join(root, 'src', f), encoding='utf-8').read()
        except Exception: continue
        m = re.search(r'^const %s = \[(.*?)^\];' % const, src, re.M | re.S)
        for b in re.findall(r'`([^`]*)`', m.group(1) if m else ''):
            lines = b.split('\n'); code = lines[0].split('|')[0]
            for l in lines[1:]:
                x = l.split('|')
                if len(x) <= en or not x[en].strip(): continue
                keep = next((v[1:] for v in x[3:] if v.startswith('#')), '') if en else ''
                res.setdefault(keep or code + '_' + slug(x[en]), x[en])
    try:
        m = re.search(r'^const INS_LINES = `([^`]*)`', open(os.path.join(root, 'src', 'data_ins.js'), encoding='utf-8').read(), re.M)
        for l in (m.group(1) if m else '').split('\n'):
            x = l.split('|')
            if len(x) > 2: res.setdefault('ins_' + x[0], x[2])
    except Exception: pass
    return res

KINDS = {'edit': 'correction', 'word': 'new word', 'audio': 'recording'}
LANGS = {'luo': 'Dholuo', 'en': 'English'}

def day(ms):
    try:
        from datetime import datetime, timezone
        return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime('%Y-%m-%d') if ms else ''
    except Exception: return ''

def passed_issue(e, eng=None):
    """Title and body of the issue for a passed-on entry (#166). No names: "Helper N", "the Dholuo super-helper"."""
    code = lambda t: '`%s`' % str(t).replace('`', "'").replace('\n', ' ')    # untrusted text: no markdown, no @mentions
    kind, cds = e['kind'], e['cds']
    eid = e['key'].split('|')[0]
    plain = lambda t: ' '.join(re.sub(r"[^\w '\-]+", ' ', str(t)).split())     # a title has no code marks: letters, digits, space, ' and - only
    what = KINDS.get(kind, kind) + ' ' + (eid if kind != 'word' else plain(cds[-1]['val'].get('en') or eid) or 'without English')[:80]
    title = 'Passed on as not OK: ' + what + (' (%s)' % LANGS.get(e['lang'], e['lang']) if kind == 'audio' else '')
    en = cds[-1]['val'].get('en') if kind == 'word' else (eng if eng is not None else english()).get(eid)
    body = ['A %s was passed on to the admin as not OK in the Somo app, and the admin made this issue of it. It never goes live.' % KINDS.get(kind, kind), '']
    body.append('- What: %s%s' % (KINDS.get(kind, kind), ' (%s)' % LANGS.get(e['lang'], e['lang']) if kind == 'audio' else ''))
    body.append('- Entry: %s%s' % ('new word, no id yet' if kind == 'word' else code(eid), ' · English: ' + code(en) if en else ''))
    for cd in cds:
        s = ('a recording (not attached; it stays in the public `contributions/%s` file)' % cd['src'].replace(os.sep, '/')) if kind == 'audio' else 'Dholuo ' + code(cd['val'].get('luo', ''))
        body.append('- Suggested: %s · from %s, %s' % (s, cd.get('who') or 'a helper', day(cd['ts']) or '?'))
    body.append('- Passed on by: %s' % (e.get('fwd') or 'the super-helper'))
    if e.get('at'): body.append('- Answered by the admin: %s' % day(e['at']))
    body += ['', '**Admin:** %s' % (e.get('comment') or '(no comment)')]
    # (the footer names the id only: the key of a new word is its English as a helper typed it, and outside code marks
    #  it could mention an account, embed a picture or link itself into another issue)
    body += ['', '<sub>Somo passed-on %s · %s · answer here; the helper does not see GitHub.</sub>' % (e['id'], kind)]
    return title, '\n'.join(body)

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

def main(argv, root=ROOT):
    if '--closed' in argv:
        try: res = closed()
        except Exception: res = {}
        print(json.dumps(res, sort_keys=True)); return res
    dry = '--dry-run' in argv
    files = [f for f in argv if not f.startswith('--') and f.endswith(('.json', '.txt')) and os.path.exists(f)]
    todo, seen = [], set()
    for cd, comment, admin in wanted(files, root):
        if cd['c'] not in seen: seen.add(cd['c']); todo.append(('feedback', 'Somo note ' + cd['c'], issue(cd, comment, admin)))
    passed = passed_on(files, root)
    eng = english(root) if passed else {}
    for e in passed:
        if e['id'] not in seen: seen.add(e['id']); todo.append(('passed-on', 'Somo passed-on ' + e['id'], passed_issue(e, eng)))
    if not todo: print('no issues to make'); return []
    made = []
    if not dry:
        for label in sorted({t[0] for t in todo}):
            gh('label', 'create', label, '--force', *{'feedback': ('--color', '1A8A44', '--description', 'Sent from the Somo app'),
               'passed-on': ('--color', 'C5C5C5', '--description', 'Passed on as not OK in the Somo app (not a helper\'s note)')}[label])
    for label, mark, (title, body) in todo:
        if dry: print('---', '[%s]' % label, title, '\n', body); made.append((title, body, label)); continue
        found = gh('issue', 'list', '--state', 'all', '--search', '"%s" in:body' % mark, '--json', 'number', '--jq', 'length')
        if found.returncode == 0 and found.stdout.strip() not in ('', '0'): print('exists:', mark); continue
        with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False) as t: t.write(body)
        r = gh('issue', 'create', '--title', title, '--body-file', t.name, '--label', label)
        os.unlink(t.name)
        print(r.stdout.strip() or r.stderr.strip()); made.append((title, body, label))
    return made

if __name__ == '__main__':
    main(sys.argv[1:])
