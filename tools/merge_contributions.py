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
           review/community-report.md  what came in, what waits, what was rejected (names only in the thank-you table)
           .cache/closed-notes.json    optional: {c: done|seen} of closed GitHub issues labelled "feedback"
                                       (tools/make_issues.py --closed, written by the deploy workflow)

   Review rules ("always review"):
   - A change goes live only if it comes from a super-helper for that language (Dholuo: text, new words and
     Dholuo recordings; English: English recordings), from a trusted maintainer upload, or a super-helper
     approved it in the app ("decisions" in their sent files).
   - Feedback notes (from the ✎ in a lesson) never change the app; they wait until a super-helper of that language
     (or any super-helper for "other") marked them done or dismissed.
   - What became of each note goes into review/queue.json as "done": {c: "done" | "seen"} (ids and states only,
     never texts or names), so the helper's app can show "✓ Done, thanks!" (issue #79): a super-helper's ✓ Done →
     done, ✗ Dismiss → seen; notes that became GitHub issues: closed as completed → done, as not planned → seen;
     a super-helper's own note in her language (and a maintainer upload) → seen, as nobody else decides it.
   - Everything else waits in review/queue.json. Super-helpers answer yes / no / "correct is: …" / pick the
     better recording, or pass it on with 🚩 "Not OK – to the admin" (fwd). A super-helper's own work and decisions win over normal helpers.
   - A passed-on edit, word or recording never goes live: it waits in the admin's list, and the admin can only remove
     it (no) or make a GitHub issue of it (issue, removed the same way, #166); an admin's ok or fix there is ignored (issue #148).
   - Among accepted versions of the same entry the newest wins. Suggestions older than the live version, or
     equal to it, are dropped as superseded.
   - Dholuo that arrives (the luo of an edit or a new word, a super-helper's "Correct is:") has the typographic
     apostrophes ’ ‘ ʼ ` ´ turned into ' (APOS, like the app with #226), so ng' stays one letter and texts that differ
     only in the kind of apostrophe are the same text (#231). Change ids are made from the text as sent.

   Nobody is named in public except in the thank-you list (issue #149, decided by Philipp, 6 Dec 2026): in
   review/queue.json, the report and feedback issues a normal helper is "Helper N" (one number per device, helper()),
   a super-helper a role ("a super-helper", "the Dholuo super-helper"), a maintainer upload "Nawiri Pamoja".

   Recordings are polished if ffmpeg is installed: silence at start and end cut off, all at the same loudness,
   saved as small .m4a files (cached in .cache/audio, so later builds are fast). NP_NO_POLISH=1 switches this off.
   They are also checked (issue #78, thresholds in tools/check.json): very quiet, cut off, very long, distorted. A flag is shown to
   the reviewer (queue "warn"); a super-helper's flagged recording waits for a super-helper's listen instead of going
   live. A normal helper's text with a link or digits is flagged too. Without ffmpeg there are no recording checks.
   Rules: for the same entry the newest correction wins; disagreements are listed in the report.
   build.py runs this automatically. Usage on its own: python3 tools/merge_contributions.py"""
import array, base64, copy, glob, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile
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

# Automatic checks (issue #78): a hint for whoever listens, never a decision about the content. All numbers are in
# tools/check.json, the one source the app reads too (build.py injects it as CHECK, #136), so app and server never disagree.
CHECK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check.json'), encoding='utf-8'))
WARN_TEXT = {'quiet': 'very quiet', 'short': 'cut off?', 'long': 'very long', 'clipped': 'distorted (too loud)', 'text': 'link or digits in the text'}
TEXT_FLAG = re.compile(r'https?:|www\.|\d', re.I)   # a normal helper's text with a link or digits
LETTER_IDS = tuple(CHECK['letterIds'])               # syllables, Dholuo letters, English letters
WORD_IDS = set(CHECK['wordIds'])                      # + every topic code of WORD_BLOCKS in src/data_words.js

def measure(raw, ext, cache):
    """Loudest moment (dB), share of full-scale samples and seconds of voice after trimming like polish(). Cached."""
    key = hashlib.sha1(raw).hexdigest(); hit = os.path.join(cache, key + '.chk1.json')
    if os.path.exists(hit):
        try: return json.load(open(hit))
        except Exception: pass
    pcm = lambda *a: subprocess.run([FFMPEG, '-hide_banner', '-nostats', '-i', src] + list(a) + ['-ac', '1', '-f', 's16le', '-acodec', 'pcm_s16le', '-'], capture_output=True)
    with tempfile.TemporaryDirectory() as t:
        src = os.path.join(t, 'in.' + ext); open(src, 'wb').write(raw)
        r = pcm('-ar', '48000')
        a = array.array('h', r.stdout[:len(r.stdout) // 2 * 2])
        if sys.byteorder == 'big': a.byteswap()
        if r.returncode or not a: m = {'peak': -99.0, 'clip': 0.0, 'dur': 0.0}
        else:
            top = max(max(a), -min(a)); full = CHECK['full']
            peak = 20 * math.log10(top / 32768) if top else -99.0
            gain = min(30.0, -3.0 - peak)                                       # the same gain and trimming as polish()
            r2 = pcm('-af', 'highpass=f=70,volume=%.1fdB,%s' % (gain, TRIM), '-ar', '8000')
            m = {'peak': round(peak, 1), 'clip': round(sum(1 for x in a if x >= full or x <= -full) / len(a), 5),
                 'dur': round(len(r2.stdout) / 2 / 8000, 2) if not r2.returncode else 0.0}
    os.makedirs(cache, exist_ok=True); open(hit, 'w').write(json.dumps(m))
    return m

def word_codes(root):
    try: return WORD_IDS | set(re.findall(r'^`([a-z0-9]+)\|', open(os.path.join(root, 'src', 'data_words.js'), encoding='utf-8').read(), re.M))
    except Exception: return set(WORD_IDS)

def audio_flags(m, item, words):
    """quiet / short / long / clipped for one measured recording of the entry `item`."""
    if not m: return []
    if m['peak'] < CHECK['quiet']: return ['quiet']                         # nothing else matters then
    pre = item.split('_')[0]
    f = ['short'] if m['dur'] < CHECK['short'] else []
    if m['dur'] > CHECK['long']['letter' if pre in LETTER_IDS else 'word' if pre in words else 'other']: f.append('long')
    if m['clip'] >= CHECK['clipped']: f.append('clipped')
    return f

def txt(v, n): return str(v or '').strip()[:n]
# Dholuo needs the apostrophe for the letter ng'. Some keyboards write a typographic one instead (#226): the app turns
# these five characters into ' before a helper's Dholuo is compared or stored (apos() in src/). Texts from an older app or
# a backup file may still hold them, so the check does the same for Dholuo that arrives (#231): the luo of an edit and of
# a new word and a super-helper's "Correct is:" (fix). Notes, English, names and the admin's comment stay as typed.
# tests/test_apostrophe_server.py compares this list with the app's.
APOS = '\u2019\u2018\u02bc\u0060\u00b4'            # ’ ‘ ʼ ` ´
APOS_MAP = str.maketrans({ch: "'" for ch in APOS})
def luo_txt(v, n): return txt(v, n).translate(APOS_MAP)
def ms(iso):
    try: return int(datetime.fromisoformat(str(iso).replace('Z', '+00:00')).timestamp() * 1000)
    except Exception: return 0

LANG_SH = {'luo': 'the Dholuo super-helper', 'en': 'the English super-helper'}

def helper(dev, nums):
    """The public name of a normal helper (#149): "Helper N", one number per device in the order devices first appear
       in contributions/ (files in file-name order, only ever added, so a number never changes)."""
    if dev not in nums: nums[dev] = len(nums) + 1
    return 'Helper %d' % nums[dev]

def sh_role(lang, langs):
    """A super-helper who passed something on, as a role, never a name (#149)."""
    for l in ([lang] if lang in LANG_SH else []) + ['luo', 'en']:
        if l in langs: return LANG_SH[l]
    return 'a super-helper'

def read_all(root=ROOT):
    """Everything in contributions/: candidates per entry and the super-helpers' decisions (also used by make_issues.py)."""
    cdir = os.path.join(root, 'contributions')
    files = sorted(glob.glob(os.path.join(cdir, '**', '*.txt'), recursive=True) + glob.glob(os.path.join(cdir, '**', '*.json'), recursive=True))
    cands, decs, skipped, nfiles = {}, {}, [], 0        # cands: (kind, key) -> {c: candidate}; decs: c -> decision
    nums = {}                                           # device -> number of "Helper N" (#149)
    def trust(rel, d):
        top = rel.split(os.sep)[0]
        if top == 'unreviewed': return set(), ''
        if top == 'inbox':
            r = d.get('role')
            if isinstance(r, dict) and isinstance(r.get('langs'), list): return {l for l in r['langs'] if l in ('luo', 'en', 'admin')}, txt(r.get('name'), 40)
            return set(), ''
        return {'luo', 'en', 'admin'}, 'maintainer'
    def add(kind, key, lang, ts, by, dev, langs, val, h, src):     # by: the name (thank-you list only); who (per file, below): what is public
        c = hashlib.sha1(('%s|%s|%s|%s|%s' % (kind, key, dev, ts, h)).encode()).hexdigest()[:12]
        trusted = lang in langs or (lang == 'any' and bool(langs))
        cands.setdefault((kind, key), {})[c] = {'c': c, 'kind': kind, 'key': key, 'lang': lang, 'ts': ts, 'by': by, 'who': who, 'trusted': trusted, 'val': val, 'src': src}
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
        who = 'Nawiri Pamoja' if sname == 'maintainer' else 'a super-helper' if langs else helper(dev, nums)
        for k, e in (d.get('edits') or {}).items():
            if not IDRE.match(str(k)) or not isinstance(e, dict) or not txt(e.get('luo'), 300): continue
            v = {'luo': luo_txt(e['luo'], 300), 'status': 'corrected' if e.get('status') == 'corrected' else 'confirmed', 'note': txt(e.get('note'), 300)}
            add('edit', k, 'luo', int(e.get('at') or fat or 0), txt(e.get('by'), 40) or fby, dev, langs, v, txt(e['luo'], 300), rel)   # c from the text as sent: ids never change (#231)
        for w in d.get('added') or []:
            if not isinstance(w, dict) or not txt(w.get('en'), 80) or not txt(w.get('luo'), 80): continue
            v = {'en': txt(w['en'], 80), 'luo': luo_txt(w['luo'], 80), 'pic': txt(w.get('pic'), 8)}
            add('word', v['en'].lower(), 'luo', int(w.get('at') or fat or 0), txt(w.get('by'), 40) or fby, dev, langs, v, txt(w['luo'], 80), rel)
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
                new = {'a': x['a'], 'v': (luo_txt if x['a'] == 'fix' else txt)(x.get('v'), 300), 'at': at, 'by': sname or fby, 'langs': langs}   # fix = "Correct is:" (Dholuo)
                hist = decs[x['c']]['hist'] if x['c'] in decs else []
                hist.append(new)                    # every answer to this suggestion (#148: an admin's ✗ counts only after a 🚩)
                if x['c'] not in decs or at >= decs[x['c']]['at']:
                    decs[x['c']] = dict(new, hist=hist)
    return cands, decs, skipped, nfiles

def decide(cd, decs):
    """The answer that counts for an edit, word or recording: the newest of the super-helpers of its language (ok, no,
       fix, or fwd = 🚩 not OK, to the admin), or an admin's ✗ (no) or 🐙 (issue: removed like ✗, and a GitHub issue,
       #166) once it was passed on to the admin (#148).
       An admin never makes another language's suggestion live: an admin's ok or fix is ignored."""
    hist = (decs.get(cd['c']) or {}).get('hist') or []
    mine = [d for d in hist if cd['lang'] in d['langs'] and d['a'] in ('ok', 'no', 'fix', 'fwd')]
    if any(d['a'] == 'fwd' for d in mine): mine += [d for d in hist if 'admin' in d['langs'] and (d['a'] == 'issue' or (d['a'] == 'no' and cd['lang'] not in d['langs']))]
    return max(mine, key=lambda d: d['at']) if mine else None

def closed_notes(root=ROOT):
    """{c: 'done' | 'seen'} for notes whose GitHub issue is closed (written by make_issues.py --closed; missing = none)."""
    try: d = json.load(open(os.path.join(root, '.cache', 'closed-notes.json'), encoding='utf-8'))
    except Exception: return {}
    if not isinstance(d, dict): return {}
    return {c: v for c, v in d.items() if re.match(r'^[0-9a-f]{12}$', str(c)) and v in ('done', 'seen')}

def main(root=ROOT, quiet=False):
    say = (lambda *a: None) if quiet else print
    cdir = os.path.join(root, 'contributions')
    cands, decs, skipped, nfiles = read_all(root)
    closed, finished = closed_notes(root), {}       # finished: what became of each note, for the helper's app (#79)
    # decide what is live, what waits, what was rejected
    live, queue, rejected, superseded, people, done_notes = {}, [], [], 0, {}, []
    def credit(name, what):
        name = txt(name, 40)
        if name and name != 'maintainer': people.setdefault(name, {'edits': 0, 'words': 0, 'voices': 0, 'reviews': 0})[what] += 1
    for x in decs.values(): credit(x['by'], 'reviews')
    # automatic checks (issue #78): flags shown to the reviewer; a super-helper's flagged recording waits for a listen
    cache, words = os.path.join(root, '.cache', 'audio'), word_codes(root)
    def check(cd):
        try: raw = base64.b64decode(cd['val']['data'], validate=True)
        except Exception: return
        cd['warn'] = audio_flags(measure(raw, cd['val']['ext'], cache), cd['val']['id'], words)
    if FFMPEG:
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
            list(pool.map(check, [cd for (kind, key), cs in cands.items() if kind == 'audio' for cd in cs.values()]))
    for (kind, key), cs in cands.items():
        for cd in cs.values():
            if kind in ('edit', 'word') and not cd['trusted'] and any(TEXT_FLAG.search(cd['val'].get(x) or '') for x in ('luo', 'en', 'note')): cd['warn'] = ['text']
    for (kind, key), cs in sorted(cands.items()):
        if kind == 'note':
            # Notes never change the app. "admin" notes (✎ → something else) become GitHub issues (make_issues.py).
            # Others wait for a super-helper of their language; "↪ to admin" moves them to the admin's list,
            # where the admin marks them done, dismisses them or makes an issue.
            for cd in cs.values():
                dec = decs.get(cd['c'])
                if dec and not (cd['lang'] in dec['langs'] or cd['lang'] == 'any' or 'admin' in dec['langs']): dec = None
                if cd['lang'] == 'admin' or (dec and dec['a'] == 'issue'):
                    if cd['c'] in closed: finished[cd['c']] = closed[cd['c']]      # its GitHub issue is closed
                if cd['lang'] == 'admin': done_notes.append((cd, '→ GitHub issue')); continue
                if dec and dec['a'] in ('ok', 'no'): finished[cd['c']] = 'done' if dec['a'] == 'ok' else 'seen'
                if dec and dec['a'] in ('ok', 'no', 'issue'): done_notes.append((cd, {'ok': 'done', 'no': 'dismissed', 'issue': '→ GitHub issue'}[dec['a']])); continue
                if cd['trusted'] and not dec:                # a super-helper's note in her own language, or a maintainer upload:
                    finished[cd['c']] = 'seen'; done_notes.append((cd, 'seen (own note)')); continue   # nobody else decides it; never ⏳ for ever
                lang = 'admin' if dec and dec['a'] == 'fwd' else cd['lang']
                o = {'c': cd['c'], 'by': cd['who'], 'at': cd['ts']}; o.update({k: v for k, v in cd['val'].items() if v})
                if lang == 'admin' and dec: o['fwd'] = sh_role(cd['lang'], dec['langs'])
                queue.append({'q': 'note:' + key, 'kind': 'note', 'lang': lang, 'id': cd['val']['id'], 'opts': [o]})
            continue
        acc, wait, fwd = [], [], []
        for cd in cs.values():
            dec = decide(cd, decs)
            hold = kind == 'audio' and cd.get('warn') and cd['src'].split(os.sep)[0] == 'inbox'   # a super-helper's flagged recording
            if (cd['trusted'] and not hold) or (dec and dec['a'] == 'ok'): acc.append(cd)
            elif dec and dec['a'] == 'fix' and kind != 'audio' and dec['v']:
                f2 = copy.deepcopy(cd); f2['val']['luo'] = dec['v']; f2['ts'] = max(cd['ts'], dec['at']); f2['fixed'] = dec['by']
                if kind == 'edit': f2['val']['status'] = 'corrected'
                acc.append(f2)
            elif dec and dec['a'] == 'fwd': cd['fwd'] = sh_role(cd['lang'], dec['langs']); fwd.append(cd)   # 🚩 never live; waits in the admin's list (#148)
            elif dec: rejected.append((cd, 'the admin (→ GitHub issue)' if dec['a'] == 'issue' else 'a super-helper' if cd['lang'] in dec['langs'] else 'the admin'))   # a role, never a name (#149)
            else: wait.append(cd)
        best = max(acc, key=lambda x: x['ts']) if acc else None
        if best:
            live[(kind, key)] = best
            for cd in acc: credit(cd['by'], {'edit': 'edits', 'word': 'words', 'audio': 'voices'}[kind])
        keep = [cd for cd in wait if not best or (cd['ts'] > best['ts'] and (kind == 'audio' or cd['val']['luo'] != best['val']['luo']))]
        superseded += len(wait) - len(keep)
        for lang, some in ((None, keep), ('admin', fwd)):      # passed on with 🚩: the same q, in the admin's list (never superseded)
            if not some: continue
            some.sort(key=lambda x: x['ts'])
            item = {'q': kind + ':' + key, 'kind': kind, 'lang': lang or some[0]['lang'], 'id': key.split('|')[0] if kind != 'word' else '', 'opts': []}
            if kind == 'edit': item['now'] = best['val']['luo'] if best else ''
            if kind == 'audio': item['now'] = bool(best)
            for cd in some:
                o = {'c': cd['c'], 'by': cd['who'], 'at': cd['ts']}
                if cd.get('warn'): o['warn'] = cd['warn']
                if cd.get('fwd'): o['fwd'] = cd['fwd']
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
    open(os.path.join(root, 'review', 'queue.json'), 'w', encoding='utf-8').write(json.dumps({'v': 1, 'at': datetime.now(timezone.utc).isoformat()[:19] + 'Z', 'items': queue, 'done': dict(sorted(finished.items()))}, ensure_ascii=False, indent=0) + '\n')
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
    # report for the team (public in the workflow summaries): names only in the thank-you table (#149)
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
        rep += ['| `%s` | %s | %s | %s |' % (k, cd['val']['luo'].replace('|', '/'), cd['val']['note'].replace('|', '/'), cd['who']) for k, cd in notes] + ['']
    if done_notes:
        rep += ['## Feedback notes dealt with', '', '| Entry | Note | Result |', '|---|---|---|']
        rep += ['| `%s` | %s | %s |' % (cd['val']['id'] or '-', cd['val']['text'].replace('|', '/'), res) for cd, res in done_notes] + ['']
    if rejected:
        rep += ['## Rejected', '', '| Entry | Suggestion | Rejected by |', '|---|---|---|']
        rep += ['| `%s:%s` | %s | %s |' % (cd['kind'], cd['key'], ('🎙️' if cd['kind'] == 'audio' else cd['val']['luo']).replace('|', '/'), who) for cd, who in rejected] + ['']
    qc = {o['c'] for i in queue for o in i['opts']}
    flagged = sorted(((cd, 'waiting' if cd['c'] in qc else 'live') for (kind, key), cs in cands.items() for cd in cs.values()
                      if cd.get('warn') and (cd['c'] in qc or (live.get((kind, key)) or {}).get('c') == cd['c'])), key=lambda x: (x[0]['src'], x[0]['kind'], x[0]['key']))
    if flagged:
        rep += ['## Automatic checks', '', 'Flags are hints for whoever listens (issue #78); a flagged recording of a super-helper waits for her or his listen.', '',
                '| Send | Entry | Language | Flag | Now |', '|---|---|---|---|---|']
        rep += ['| %s | `%s:%s` | %s | ⚠ %s | %s |' % (os.path.basename(cd['src']), cd['kind'], cd['key'].split('|')[0], cd['lang'], ', '.join(WARN_TEXT[w] for w in cd['warn']), st) for cd, st in flagged] + ['']
    if skipped: rep += ['## Skipped', ''] + ['- ' + s for s in skipped] + ['']
    open(os.path.join(root, 'review', 'community-report.md'), 'w', encoding='utf-8').write('\n'.join(rep))
    say('contributions: %d files, live %d entries / %d words / %d recordings (%s), waiting %d (%d flagged), rejected %d, %d people' % (nfiles, len(E), len(A), len(manifest['luo']) + len(manifest['en']), 'polished' if FFMPEG else 'not polished: no ffmpeg', sum(nq.values()), sum(st == 'waiting' for _, st in flagged), len(rejected), len(names)))
    return {'live': live, 'queue': queue, 'rejected': rejected, 'done': finished}

if __name__ == '__main__':
    main()
