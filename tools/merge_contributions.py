#!/usr/bin/env python3
"""Merges everything helpers sent from the app into the published build – after review.

   Input:  contributions/inbox/**      files sent with "Send" in the app (via the receiving Worker, see worker/).
                                       The Worker adds "role" when the sender used a super-helper key.
           contributions/unreviewed/** exported files from unknown helpers that someone uploaded by hand
           contributions/** (all other places)   files uploaded by the maintainer: trusted, go live directly
           contributions/audio/<lang>/<id>.<ext> optional: recordings made outside the app (trusted, they win)
   Output: src/data_community.js       accepted corrections, new words, thank-you list (read by build.py)
           audio/luo/, audio/en/, audio/manifest.json   accepted recordings, served with the app
           review/queue.json, review/audio/            what still waits for a super-helper (shown in their app)
           review/community-report.md  what came in, by whom, what waits, what was rejected

   Review rules ("always review"):
   - A change goes live only if it comes from a super-helper for that language (Dholuo: text, new words and
     Dholuo recordings; English: English recordings), from a trusted maintainer upload, or a super-helper
     approved it in the app ("decisions" in their sent files).
   - Feedback notes (from the ✎ in a lesson) never change the app; they wait until a super-helper of that language
     (or any super-helper for "other") marked them done or dismissed.
   - Everything else waits in review/queue.json. Super-helpers answer yes / no / "correct is: …" / pick the
     better recording. A super-helper's own work and decisions win over normal helpers.
   - Among accepted versions of the same entry the newest wins. Suggestions older than the live version, or
     equal to it, are dropped as superseded.

   Recordings are polished if ffmpeg is installed: silence at start and end cut off, all at the same loudness,
   saved as small .m4a files (cached in .cache/audio, so later builds are fast). NP_NO_POLISH=1 switches this off.
   Rules: for the same entry the newest correction wins; disagreements are listed in the report.
   build.py runs this automatically. Usage on its own: python3 tools/merge_contributions.py"""
import base64, copy, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDRE = re.compile(r'^[a-z0-9_-]{1,80}$')
EXT = {'audio/webm': 'webm', 'audio/mp4': 'm4a', 'audio/x-m4a': 'm4a', 'audio/aac': 'm4a', 'audio/ogg': 'ogg', 'audio/mpeg': 'mp3', 'audio/wav': 'wav', 'audio/x-wav': 'wav'}
MAX_AUDIO = 3_000_000          # base64 characters per recording (about 2 MB)
FFMPEG = None if os.environ.get('NP_NO_POLISH') else shutil.which('ffmpeg')
TRIM = ('silenceremove=start_periods=1:start_duration=0.04:start_threshold=-40dB,areverse,'
        'silenceremove=start_periods=1:start_duration=0.04:start_threshold=-40dB,areverse')

def polish(raw, ext, cache):
    """Cut silence, even out loudness, mono AAC. Falls back to the original if anything goes wrong."""
    if not FFMPEG: return raw, ext
    key = hashlib.sha1(raw).hexdigest(); hit = os.path.join(cache, key + '.m4a')
    if os.path.exists(hit): return open(hit, 'rb').read(), 'm4a'
    run = lambda *a: subprocess.run([FFMPEG, '-hide_banner', '-nostats'] + list(a), capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as t:
        src, mid, dst = os.path.join(t, 'in.' + ext), os.path.join(t, 'mid.wav'), os.path.join(t, 'out.m4a'); open(src, 'wb').write(raw)
        if run('-y', '-i', src, '-af', 'highpass=f=70', '-ac', '1', '-ar', '24000', mid).returncode or not os.path.exists(mid): return raw, ext
        peak = re.search(r'max_volume:\s*(-?[\d.]+)', run('-i', mid, '-af', 'volumedetect', '-f', 'null', '-').stderr)
        gain = min(30.0, -3.0 - float(peak.group(1))) if peak else 0.0              # loudest part at -3 dB: all clips sound equally loud
        af = 'volume=%.1fdB,%s,alimiter=limit=0.89:level=false,adelay=120:all=1,apad=pad_dur=0.15' % (gain, TRIM)
        if run('-y', '-i', mid, '-af', af, '-c:a', 'aac', '-b:a', '48k', '-movflags', '+faststart', dst).returncode or not os.path.exists(dst) or os.path.getsize(dst) < 800: return raw, ext
        data = open(dst, 'rb').read()
    os.makedirs(cache, exist_ok=True); open(hit, 'wb').write(data)
    return data, 'm4a'

def txt(v, n): return str(v or '').strip()[:n]
def ms(iso):
    try: return int(datetime.fromisoformat(str(iso).replace('Z', '+00:00')).timestamp() * 1000)
    except Exception: return 0

def read_all(root=ROOT):
    """Everything in contributions/: candidates per entry and the super-helpers' decisions (also used by make_issues.py)."""
    cdir = os.path.join(root, 'contributions')
    files = sorted(glob.glob(os.path.join(cdir, '**', '*.txt'), recursive=True) + glob.glob(os.path.join(cdir, '**', '*.json'), recursive=True))
    cands, decs, skipped, nfiles = {}, {}, [], 0        # cands: (kind, key) -> {c: candidate}; decs: c -> decision
    def trust(rel, d):
        top = rel.split(os.sep)[0]
        if top == 'unreviewed': return set(), ''
        if top == 'inbox':
            r = d.get('role')
            if isinstance(r, dict) and isinstance(r.get('langs'), list): return {l for l in r['langs'] if l in ('luo', 'en', 'admin')}, txt(r.get('name'), 40)
            return set(), ''
        return {'luo', 'en', 'admin'}, 'maintainer'
    def add(kind, key, lang, ts, by, dev, langs, val, h, src):
        c = hashlib.sha1(('%s|%s|%s|%s|%s' % (kind, key, dev, ts, h)).encode()).hexdigest()[:12]
        trusted = lang in langs or (lang == 'any' and bool(langs))
        cands.setdefault((kind, key), {})[c] = {'c': c, 'kind': kind, 'key': key, 'lang': lang, 'ts': ts, 'by': by, 'trusted': trusted, 'val': val, 'src': src}
    for f in files:
        rel = os.path.relpath(f, cdir)
        if rel.split(os.sep)[0] == 'audio': continue
        try: d = json.load(open(f, encoding='utf-8-sig'))
        except Exception: skipped.append(rel + ' (not readable)'); continue
        app = d.get('app') if isinstance(d, dict) else None
        if app not in ('nawiri-pamoja-contrib', 'nawiri-pamoja-edits', 'nawiri-pamoja-audio'): skipped.append(rel + ' (not from the app)'); continue
        nfiles += 1
        fat, fby, dev = ms(d.get('at')), txt(d.get('by'), 40), txt(d.get('device'), 24) or rel
        langs, sname = trust(rel, d)
        for k, e in (d.get('edits') or {}).items():
            if not IDRE.match(str(k)) or not isinstance(e, dict) or not txt(e.get('luo'), 300): continue
            v = {'luo': txt(e['luo'], 300), 'status': 'corrected' if e.get('status') == 'corrected' else 'confirmed', 'note': txt(e.get('note'), 300)}
            add('edit', k, 'luo', int(e.get('at') or fat or 0), txt(e.get('by'), 40) or fby, dev, langs, v, v['luo'], rel)
        for w in d.get('added') or []:
            if not isinstance(w, dict) or not txt(w.get('en'), 80) or not txt(w.get('luo'), 80): continue
            v = {'en': txt(w['en'], 80), 'luo': txt(w['luo'], 80), 'pic': txt(w.get('pic'), 8)}
            add('word', v['en'].lower(), 'luo', int(w.get('at') or fat or 0), txt(w.get('by'), 40) or fby, dev, langs, v, v['luo'], rel)
        for k, v in (d.get('audio') or {}).items():
            m = re.match(r'^([a-z0-9_-]{1,80})\|(luo|en)$', str(k))
            if not m or not isinstance(v, dict) or not isinstance(v.get('data'), str) or len(v['data']) > MAX_AUDIO: continue
            ext = EXT.get(str(v.get('mime', '')).split(';')[0].strip().lower())
            if not ext: continue
            a = {'id': m.group(1), 'lang': m.group(2), 'ext': ext, 'data': v['data']}
            add('audio', k, m.group(2), int(v.get('ts') or fat or 0), txt(v.get('by'), 40) or fby, dev, langs, a, hashlib.sha1(v['data'].encode()).hexdigest()[:10], rel)
        for n in d.get('notes') or []:              # feedback from inside a lesson: a message for super-helpers
            if not isinstance(n, dict) or not txt(n.get('text'), 1000): continue
            nid = str(n.get('id') or '')
            v = {'text': txt(n['text'], 1000), 'id': nid if IDRE.match(nid) else '', 'unit': txt(n.get('unit'), 60), 'ex': txt(n.get('ex'), 12), 'screen': txt(n.get('screen'), 6), 'ctx': txt(n.get('ctx'), 300)}
            lang = n.get('lang') if n.get('lang') in ('luo', 'en', 'admin') else 'any'
            ts = int(n.get('at') or fat or 0)
            add('note', '%s|%s|%s' % (v['id'] or '-', dev, ts), lang, ts, txt(n.get('by'), 40) or fby, dev, langs, v, v['text'], rel)
        if langs:                                   # answers from a super-helper's review screen
            for x in d.get('decisions') or []:
                if not isinstance(x, dict) or not re.match(r'^[0-9a-f]{12}$', str(x.get('c', ''))) or x.get('a') not in ('ok', 'no', 'fix', 'fwd', 'issue'): continue
                at = int(x.get('at') or fat or 0)
                if x['c'] not in decs or at >= decs[x['c']]['at']:
                    decs[x['c']] = {'a': x['a'], 'v': txt(x.get('v'), 300), 'at': at, 'by': sname or fby, 'langs': langs}
    return cands, decs, skipped, nfiles

def main(root=ROOT, quiet=False):
    say = (lambda *a: None) if quiet else print
    cdir = os.path.join(root, 'contributions')
    cands, decs, skipped, nfiles = read_all(root)
    # decide what is live, what waits, what was rejected
    live, queue, rejected, superseded, people, done_notes = {}, [], [], 0, {}, []
    def credit(name, what):
        name = txt(name, 40)
        if name and name != 'maintainer': people.setdefault(name, {'edits': 0, 'words': 0, 'voices': 0, 'reviews': 0})[what] += 1
    for x in decs.values(): credit(x['by'], 'reviews')
    for (kind, key), cs in sorted(cands.items()):
        if kind == 'note':
            # Notes never change the app. "admin" notes (✎ → something else) become GitHub issues (make_issues.py).
            # Others wait for a super-helper of their language; "↪ to admin" moves them to the admin's list,
            # where the admin marks them done, dismisses them or makes an issue.
            for cd in cs.values():
                dec = decs.get(cd['c'])
                if dec and not (cd['lang'] in dec['langs'] or cd['lang'] == 'any' or 'admin' in dec['langs']): dec = None
                if cd['lang'] == 'admin': done_notes.append((cd, 'GitHub issue', 'issue')); continue
                if dec and dec['a'] in ('ok', 'no', 'issue'): done_notes.append((cd, dec['by'], dec['a'])); continue
                if cd['trusted'] and not dec: done_notes.append((cd, 'own note', 'ok')); continue
                lang = 'admin' if dec and dec['a'] == 'fwd' else cd['lang']
                o = {'c': cd['c'], 'by': cd['by'], 'at': cd['ts']}; o.update({k: v for k, v in cd['val'].items() if v})
                if lang == 'admin' and dec: o['fwd'] = dec['by']
                queue.append({'q': 'note:' + key, 'kind': 'note', 'lang': lang, 'id': cd['val']['id'], 'opts': [o]})
            continue
        acc, wait = [], []
        for cd in cs.values():
            dec = decs.get(cd['c'])
            if dec and (cd['lang'] not in dec['langs'] or dec['a'] not in ('ok', 'no', 'fix')): dec = None
            if cd['trusted'] or (dec and dec['a'] == 'ok'): acc.append(cd)
            elif dec and dec['a'] == 'fix' and kind != 'audio' and dec['v']:
                f2 = copy.deepcopy(cd); f2['val']['luo'] = dec['v']; f2['ts'] = max(cd['ts'], dec['at']); f2['fixed'] = dec['by']
                if kind == 'edit': f2['val']['status'] = 'corrected'
                acc.append(f2)
            elif dec: rejected.append((cd, dec['by']))
            else: wait.append(cd)
        best = max(acc, key=lambda x: x['ts']) if acc else None
        if best:
            live[(kind, key)] = best
            for cd in acc: credit(cd['by'], {'edit': 'edits', 'word': 'words', 'audio': 'voices'}[kind])
        keep = [cd for cd in wait if not best or (cd['ts'] > best['ts'] and (kind == 'audio' or cd['val']['luo'] != best['val']['luo']))]
        superseded += len(wait) - len(keep)
        if keep:
            keep.sort(key=lambda x: x['ts'])
            item = {'q': kind + ':' + key, 'kind': kind, 'lang': keep[0]['lang'], 'id': key.split('|')[0] if kind != 'word' else '', 'opts': []}
            if kind == 'edit': item['now'] = best['val']['luo'] if best else ''
            if kind == 'audio': item['now'] = bool(best)
            for cd in keep:
                o = {'c': cd['c'], 'by': cd['by'], 'at': cd['ts']}
                if kind == 'audio': o['url'] = 'review/audio/%s.%s' % (cd['c'], cd['val']['ext'])
                else: o.update({k: v for k, v in cd['val'].items() if v})
                item['opts'].append(o)
            queue.append(item)
    # recordings: live ones into audio/, waiting ones into review/audio/ (generated folders are rebuilt every time)
    manifest = {'luo': {}, 'en': {}}
    for sub in ('audio/luo', 'audio/en', 'review/audio'):
        d = os.path.join(root, sub); os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f != '.keep': os.remove(os.path.join(d, f))
    jobs = []
    def job(dest, name, a):
        try: jobs.append((dest, name, base64.b64decode(a['data'], validate=True), a['ext']))
        except Exception: skipped.append('recording %s|%s (damaged)' % (a['id'], a['lang']))
    for (kind, key), cd in live.items():
        if kind == 'audio': job(cd['val']['lang'], cd['val']['id'], cd['val'])
    for item in queue:
        if item['kind'] == 'audio':
            for o in item['opts']: job('review', o['c'], cands[('audio', item['q'][6:])][o['c']]['val'])
    for lang in ('luo', 'en'):                   # recordings made outside the app win over app recordings
        for f in sorted(glob.glob(os.path.join(cdir, 'audio', lang, '*'))):
            base, ext = os.path.splitext(os.path.basename(f)); ext = ext.lstrip('.').lower()
            if IDRE.match(base) and ext in ('webm', 'm4a', 'ogg', 'mp3', 'wav'):
                jobs = [j for j in jobs if not (j[0] == lang and j[1] == base)] + [(lang, base, open(f, 'rb').read(), ext)]
    cache = os.path.join(root, '.cache', 'audio')
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        done = list(pool.map(lambda j: (j[0], j[1]) + polish(j[2], j[3], cache), jobs))
    for dest, name, data, ext in done:
        if dest == 'review':
            open(os.path.join(root, 'review', 'audio', name + '.' + ext), 'wb').write(data)
            for item in queue:
                for o in item['opts']:
                    if o['c'] == name: o['url'] = 'review/audio/%s.%s?v=%s' % (name, ext, hashlib.sha1(data).hexdigest()[:8])
            continue
        open(os.path.join(root, 'audio', dest, name + '.' + ext), 'wb').write(data)
        manifest[dest][name] = ext + ':' + hashlib.sha1(data).hexdigest()[:8]    # fingerprint: devices fetch a file again only when it changed
    for lang in manifest: manifest[lang] = dict(sorted(manifest[lang].items()))
    open(os.path.join(root, 'audio', 'manifest.json'), 'w').write(json.dumps(manifest, indent=1) + '\n')
    order = {'note': 0, 'edit': 1, 'word': 2, 'audio': 3}
    queue.sort(key=lambda i: (order[i['kind']], i['q']))
    open(os.path.join(root, 'review', 'queue.json'), 'w', encoding='utf-8').write(json.dumps({'v': 1, 'at': datetime.now(timezone.utc).isoformat()[:19] + 'Z', 'items': queue}, ensure_ascii=False, indent=0) + '\n')
    # the data file read by the app
    names = sorted(people, key=lambda n: (-sum(people[n].values()), n.lower()))
    E = {k: {x: cd['val'][x] for x in ('luo', 'status', 'note') if cd['val'].get(x)} for (kind, k), cd in sorted(live.items()) if kind == 'edit'}
    A = [{x: cd['val'][x] for x in ('en', 'luo', 'pic') if cd['val'].get(x)} for (kind, k), cd in sorted(live.items()) if kind == 'word']
    js = lambda o: json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
    lines = ['/* GENERATED by tools/merge_contributions.py from contributions/ – do not edit by hand.',
             '   Reviewed corrections, new words and the thank-you list from native speakers. Licence: CC BY-SA 4.0. */',
             'const COMMUNITY = {', ' edits: {'] + ['  %s: %s,' % (js(k), js(v)) for k, v in E.items()] + \
            [' },', ' added: ['] + ['  %s,' % js(w) for w in A] + [' ],', ' by: %s' % js(names), '};', '']
    open(os.path.join(root, 'src', 'data_community.js'), 'w', encoding='utf-8').write('\n'.join(lines))
    # report for the team
    nq = {l: sum(len(i['opts']) for i in queue if i['lang'] == l) for l in ('luo', 'en', 'admin', 'any')}
    rep = ['# Community contributions', '', 'Generated by `tools/merge_contributions.py` from `contributions/` – do not edit by hand.', '',
           '- Files read: %d' % nfiles, '- Live: %d checked or corrected entries, %d new words, %d Dholuo and %d English recordings' % (len(E), len(A), len(manifest['luo']), len(manifest['en'])),
           '- Waiting for a super-helper: %d Dholuo, %d English, %d for the admin' % (nq['luo'], nq['en'], nq['admin'] + nq['any']), '- Rejected by super-helpers: %d · superseded: %d' % (len(rejected), superseded), '']
    if names:
        rep += ['## Erokamano – thank you', '', '| Name | checked/corrected | words | recordings | reviews |', '|---|---|---|---|---|']
        rep += ['| %s | %d | %d | %d | %d |' % (n, people[n]['edits'], people[n]['words'], people[n]['voices'], people[n]['reviews']) for n in names] + ['']
    if queue:
        rep += ['## Waiting for review', '', '| Entry | Suggestions (oldest first) |', '|---|---|']
        for i in queue:
            rep.append('| `%s` | %s |' % (i['q'].split('|')[0] if i['kind'] == 'note' else i['q'], ' · '.join(('%s (%s)' % ('💬 ' + o['text'] if i['kind'] == 'note' else o.get('luo', '🎙️'), o['by'] or '?')).replace('|', '/') for o in i['opts'])))
        rep.append('')
    notes = [(k, cd) for (kind, k), cd in sorted(live.items()) if kind == 'edit' and cd['val'].get('note')]
    if notes:
        rep += ['## Notes from helpers', '', '| Entry | Dholuo | Note | By |', '|---|---|---|---|']
        rep += ['| `%s` | %s | %s | %s |' % (k, cd['val']['luo'].replace('|', '/'), cd['val']['note'].replace('|', '/'), cd['by']) for k, cd in notes] + ['']
    if done_notes:
        rep += ['## Feedback notes dealt with', '', '| Entry | Note | By | Done by |', '|---|---|---|---|']
        rep += ['| `%s` | %s | %s | %s |' % (cd['val']['id'] or '-', cd['val']['text'].replace('|', '/'), cd['by'], who + {'no': ' (dismissed)', 'issue': ' → GitHub issue'}.get(a, '')) for cd, who, a in done_notes] + ['']
    if rejected:
        rep += ['## Rejected', '', '| Entry | Suggestion | By | Rejected by |', '|---|---|---|---|']
        rep += ['| `%s:%s` | %s | %s | %s |' % (cd['kind'], cd['key'], ('🎙️' if cd['kind'] == 'audio' else cd['val']['luo']).replace('|', '/'), cd['by'], who) for cd, who in rejected] + ['']
    if skipped: rep += ['## Skipped', ''] + ['- ' + s for s in skipped] + ['']
    open(os.path.join(root, 'review', 'community-report.md'), 'w', encoding='utf-8').write('\n'.join(rep))
    say('contributions: %d files, live %d entries / %d words / %d recordings (%s), waiting %d, rejected %d, %d people' % (nfiles, len(E), len(A), len(manifest['luo']) + len(manifest['en']), 'polished' if FFMPEG else 'not polished: no ffmpeg', sum(nq.values()), len(rejected), len(names)))
    return {'live': live, 'queue': queue, 'rejected': rejected}

if __name__ == '__main__':
    main()
