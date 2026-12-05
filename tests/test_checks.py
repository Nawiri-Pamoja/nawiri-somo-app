"""Automatic checks of recordings and texts (issue #78, tools/merge_contributions.py): quiet, cut off, very long,
   distorted, links or digits. A super-helper's flagged recording waits for a listen; the review screen shows ⚠.
   The recording checks need ffmpeg (the deploy workflow installs it); without it they are skipped, as in the build."""
import base64, json, shutil, subprocess, pytest
from test_review import M, contrib, setup

FF = shutil.which('ffmpeg')
need_ff = pytest.mark.skipif(not FF, reason='ffmpeg is not installed')
ROLE = {'name': 'Achieng', 'langs': ['luo']}

def clip(tmp, name, src, af=None):
    """A synthetic recording like the app sends (WebM/Opus, or WAV if this ffmpeg has no Opus). lavfi sine = -18 dB."""
    out = tmp / (name + '.webm'); a = [FF, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', src] + (['-af', af] if af else [])
    if subprocess.run(a + ['-c:a', 'libopus', str(out)]).returncode:
        out = tmp / (name + '.wav'); subprocess.run(a + ['-c:a', 'pcm_s16le', str(out)], check=True)
    return out

def sent(path, ts):
    return {'mime': 'audio/webm' if path.suffix == '.webm' else 'audio/wav', 'ts': ts, 'data': base64.b64encode(path.read_bytes()).decode()}

@need_ff
def test_synthetic_clips_get_the_right_flag(tmp_path, monkeypatch):
    monkeypatch.setattr(M, 'FFMPEG', FF)
    words, cache = M.word_codes(M.ROOT), str(tmp_path / 'cache')
    cases = {
        'silence': (clip(tmp_path, 'silence', 'anullsrc=r=48000:cl=mono', 'atrim=duration=1.5'), 'syl_ma', ['quiet']),
        'short':   (clip(tmp_path, 'short', 'sine=f=220:d=0.1', 'volume=6dB,apad=pad_dur=0.4'), 'syl_ma', ['short']),
        'long':    (clip(tmp_path, 'long', 'sine=f=220:d=30', 'volume=6dB'), 'bk_b01_0', ['long']),
        'clipped': (clip(tmp_path, 'clipped', 'sine=f=220:d=1', 'volume=24dB'), 'ani_dog', ['clipped']),
        'normal':  (clip(tmp_path, 'normal', 'sine=f=220:d=1', 'volume=6dB,adelay=300,apad=pad_dur=0.4'), 'syl_ma', []),
    }
    for name, (path, item, want) in cases.items():
        m = M.measure(path.read_bytes(), path.suffix[1:], cache)
        assert M.audio_flags(m, item, words) == want, (name, m)
        assert M.measure(path.read_bytes(), path.suffix[1:], cache) == m          # cached
    m = M.measure(cases['normal'][0].read_bytes(), cases['normal'][0].suffix[1:], cache)
    # the same 5 s of voice: fine for a sentence, too long for a syllable or a word
    five = dict(m, dur=5.0)
    assert (M.audio_flags(five, 'syl_ma', words), M.audio_flags(five, 'ani_dog', words), M.audio_flags(five, 'bk_b01_0', words)) == (['long'], [], [])
    assert M.audio_flags(dict(m, dur=9.0), 'ani_dog', words) == ['long'] and M.audio_flags(dict(m, dur=9.0), 'd1_0', words) == []

@need_ff
def test_super_helpers_flagged_recording_waits_her_normal_one_is_live(tmp_path, monkeypatch):
    monkeypatch.setattr(M, 'FFMPEG', FF)
    r = setup(tmp_path / 'r'); syn = tmp_path / 'syn'; syn.mkdir()
    silent = clip(syn, 'silence', 'anullsrc=r=48000:cl=mono', 'atrim=duration=1.5')
    good = clip(syn, 'normal', 'sine=f=220:d=1', 'volume=6dB,adelay=300,apad=pad_dur=0.4')
    contrib(r, 'inbox', 'a.json', 'Achieng', 'd1', role=ROLE, audio={'syl_ma|luo': sent(silent, 100), 'syl_mo|luo': sent(good, 100)})
    contrib(r, 'inbox', 'b.json', 'Mary', 'd2', edits={'ani_dog': {'luo': 'see www.example.com', 'at': 100}},
            added=[{'en': 'cow 2', 'luo': 'dhiang', 'at': 100}, {'en': 'calf', 'luo': 'nyarwath', 'at': 100}],
            audio={'syl_mi|luo': sent(silent, 100)})
    out = M.main(str(r), quiet=True)
    man = json.load(open(r / 'audio' / 'manifest.json'))
    assert 'syl_mo' in man['luo'] and 'syl_ma' not in man['luo'] and 'syl_mi' not in man['luo']
    q = {i['q']: i for i in json.load(open(r / 'review' / 'queue.json'))['items']}
    assert q['audio:syl_ma|luo']['lang'] == 'luo' and q['audio:syl_ma|luo']['opts'][0]['warn'] == ['quiet']
    assert q['audio:syl_mi|luo']['opts'][0]['warn'] == ['quiet']                  # a normal helper's clip: waits as always, now with the hint
    assert q['edit:ani_dog']['opts'][0]['warn'] == ['text'] and q['word:cow 2']['opts'][0]['warn'] == ['text'] and 'warn' not in q['word:calf']['opts'][0]
    rep = (r / 'review' / 'community-report.md').read_text()
    assert '## Automatic checks' in rep and '| a.json | `audio:syl_ma` | luo | ⚠ very quiet | waiting |' in rep and 'link or digits' in rep
    assert 'syl_mo' not in rep.split('## Automatic checks')[1]
    # she listens again and keeps it: then it goes live
    c = q['audio:syl_ma|luo']['opts'][0]['c']
    contrib(r, 'inbox', 'c.json', 'Achieng', 'd1', role=ROLE, decisions=[{'c': c, 'a': 'ok', 'at': 300}])
    M.main(str(r), quiet=True)
    assert 'syl_ma' in json.load(open(r / 'audio' / 'manifest.json'))['luo']
    assert 'audio:syl_ma|luo' not in {i['q'] for i in json.load(open(r / 'review' / 'queue.json'))['items']}

def test_text_flags_need_no_ffmpeg_and_trusted_text_is_never_flagged(tmp_path):
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Achieng', 'd1', role=ROLE, edits={'ani_cat': {'luo': 'paka 2', 'at': 100}})
    contrib(r, 'inbox', 'b.json', 'Mary', 'd2', edits={'ani_dog': {'luo': 'guok', 'note': 'http://x.y', 'at': 100}})
    M.main(str(r), quiet=True)
    q = {i['q']: i for i in json.load(open(r / 'review' / 'queue.json'))['items']}
    assert set(q) == {'edit:ani_dog'} and q['edit:ani_dog']['opts'][0]['warn'] == ['text']
    assert '"paka 2"' in (r / 'src' / 'data_community.js').read_text()

def test_review_screen_shows_the_warning(page):
    page.evaluate("""()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};S.rev.ans={};
      REVQ=[{q:'audio:syl_ma|luo',kind:'audio',lang:'luo',id:'syl_ma',now:false,opts:[{c:'aaaaaaaaaaaa',by:'Achieng',at:5,url:'review/audio/x.m4a',warn:['quiet']},{c:'bbbbbbbbbbbb',by:'Mary',at:6,url:'review/audio/y.m4a'}]},
            {q:'edit:ani_dog',kind:'edit',lang:'luo',id:'ani_dog',now:'',opts:[{c:'cccccccccccc',by:'Mary',at:5,luo:'guok 2',warn:['text','nonsense']}]}];go('rev',{})}""")
    page.wait_for_timeout(300); t = page.inner_text('#app')
    assert t.count('⚠') == 1 and '⚠ very quiet – listen carefully' in t and '✓ This one' in t and 'None of them' in t
    page.click('.ropt >> nth=0 >> text=✓ This one'); page.wait_for_timeout(200)
    t = page.inner_text('#app'); assert t.count('⚠') == 1 and '⚠ link or digits in the text' in t and '✓ Right' in t
