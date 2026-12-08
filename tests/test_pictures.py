"""#59 step 2: learning pictures are files (pics/noto/, Noto emoji; pics/own/<item id>.svg, the illustrator's pictures),
   the same on every device. emo() turns a picture into <img class="emo">; an own picture wins; a picture without a file
   stays text; the service worker keeps the files, so they also show offline after the first visit."""
import hashlib, json, re
from conftest import ROOT, copy_repo, build, open_page
from test_contributions import Server

# every word picture a child meets in stages A and B (lessons of the path), rendered by emo()
STAGE_AB = """()=>{const ids=[...new Set([].concat(...PATH.filter(u=>['A','B'].includes(u.stage)).map(u=>u.ids||[])))];
  const its=ids.map(I).filter(it=>it&&it.kind==='w'&&it.picOk&&/\\p{Extended_Pictographic}/u.test(it.pic));   // not the digits (text, or dots: #26)
  return its.map(it=>{const d=document.createElement('div');d.innerHTML=emo(it.pic,it);
    const imgs=[...d.querySelectorAll('img.emo')];
    return {id:it.id,pic:it.pic,text:d.textContent,src:imgs.map(i=>i.getAttribute('src')),e:imgs.map(i=>i.dataset.e),alt:imgs.map(i=>i.alt),
      mod:/[\\u{1F3FB}-\\u{1F3FF}]/u.test(it.pic)}});}"""
PICT = re.compile('[\U0001F000-\U0001FAFF☀-➿⬀-⯿←-⇿⌀-⏿]')


def test_stage_a_and_b_word_pictures_are_files(page):
    r = page.evaluate(STAGE_AB)
    assert len(r) > 60
    for x in r:
        assert x['src'], x                                                      # an <img>, not the emoji text
        assert not PICT.search(x['text']), x                                    # nothing left over as emoji text
        assert ''.join(x['e']).replace('️', '') == x['pic'].replace('️', ''), x
        assert x['alt'][0] == page.evaluate("(id)=>I(id).en", x['id']) and all(a == '' for a in x['alt'][1:]), x
        for s in x['src']:
            assert s.startswith('pics/noto/') and re.search(r'\.svg\?v=[0-9a-f]{8}$', s), s
            assert (ROOT / s.split('?')[0]).is_file(), s
        # people and hands: the file with the darkest skin tone (tone() is applied before the picture is chosen)
        if x['mod']: assert any('_1f3ff' in s for s in x['src']) and not re.search('1f3f[b-e]', ' '.join(x['src'])), x
    assert sum(x['mod'] for x in r) > 10
    # and beyond stages A/B: no item picture and no profile animal is left as emoji text (vendor_pics.py found them all)
    left = page.evaluate("""()=>{const pict=/\\p{Extended_Pictographic}/u, t=s=>{const d=document.createElement('div');d.innerHTML=s;return d.textContent};
      return Object.values(ITEMS).filter(it=>pict.test(t(emo(it.pic,it)))).map(it=>it.id).concat(AVS.filter(a=>pict.test(t(emo(a)))))}""")
    assert left == []
    father = page.evaluate("()=>emo(I('fam_father').pic, I('fam_father'))")
    assert 'pics/noto/1f468_1f3ff_200d_1f37c.svg?v=' in father
    # the files really load (file:// in the tests, http on the site)
    page.evaluate("(r)=>document.body.insertAdjacentHTML('beforeend','<div id=\"all\">'+r.map(x=>x.src.map(s=>`<img class='emo' src='${s}'>`).join('')).join('')+'</div>')", r)
    page.wait_for_timeout(1500)
    assert page.evaluate("()=>[...document.querySelectorAll('#all img.emo')].filter(i=>!(i.complete&&i.naturalWidth>0)).map(i=>i.src)") == []


def test_a_picture_without_a_file_stays_text(page):
    r = page.evaluate("""async()=>{const t=s=>{const d=document.createElement('div');d.innerHTML=s;return [d.querySelectorAll('img').length,d.textContent]};
      const cat=I('ani_cat'), k=cat.pic.replace(/\\uFE0F/g,''), keep=PICS[k]; delete PICS[k]; const gone=t(picH(cat)); PICS[k]=keep;
      document.body.insertAdjacentHTML('beforeend','<div id="bad">'+emoImg('pics/noto/not-there.svg','🐕','dog')+'</div>'); await wait(1500);
      return {gone, back:t(picH(cat))[0], digits:t(emo('12')), half:t(emo('½')), word:t(emo('ma')), mixed:t(emo('🐕 12')),
        broken:[$('bad').querySelectorAll('img').length, $('bad').textContent]}}""")
    assert r['gone'][0] == 0 and r['gone'][1] == page.evaluate("()=>I('ani_cat').pic")      # no file: the emoji text as before
    assert r['back'] == 1
    assert r['digits'] == [0, '12'] and r['half'] == [0, '½'] and r['word'] == [0, 'ma']
    assert r['mixed'] == [1, ' 12']
    assert r['broken'] == [0, '🐕']                     # a file that cannot load turns back into the emoji, never a broken image


def test_profile_animals_are_pictures(page):
    page.evaluate("""()=>{S.profiles=[{id:'p1',av:'🦒',name:'Achieng',dir:'en',start:'A',seeds:3,stars:{},prog:{},last:dayN(),today:0},
      {id:'p2',av:'🐘',ring:1,name:'Otieno',dir:'luo',start:'C',seeds:12,stars:{},prog:{}}];S.cur=null;save();helper=false;go('who')}""")
    page.wait_for_timeout(200)
    srcs = page.evaluate("()=>[...document.querySelectorAll('#app .av img.emo')].map(i=>i.getAttribute('src'))")
    assert len(srcs) == 2 and srcs[0].startswith('pics/noto/1f992.svg?v=') and srcs[1].startswith('pics/noto/1f418.svg?v=')
    assert page.locator('#app .av .ring img.emo').count() == 1                 # the coloured ring keeps the picture
    page.evaluate("()=>pickP('p1')"); page.wait_for_timeout(200)
    assert page.evaluate("()=>$('hme').querySelector('img.emo').getAttribute('src')").startswith('pics/noto/1f992.svg?v=')
    assert page.inner_text('#hme') == ''                                     # no emoji text left in the header
    assert page.locator('#nav img.emo[data-e="🦒"]').count() == 1               # "Me" in the bottom bar
    page.evaluate("()=>go('me')"); page.wait_for_timeout(200)
    assert page.locator('#app .pic.xl img.emo[data-e="🦒"]').count() == 1


def test_build_writes_maps_and_manifest_not_the_files(app_url):
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    idx = json.loads((ROOT / 'pics/noto/index.json').read_text(encoding='utf-8'))
    pics = json.loads(re.search(r'^const PICS = (\{.*\});$', html, re.M).group(1))
    assert set(pics) == {k.replace('️', '') for k in idx}
    man = json.loads((ROOT / 'pics/manifest.json').read_text(encoding='utf-8'))
    assert len(man) == len(idx) + len([f for f in (ROOT / 'pics/own').glob('*.svg')])
    for u in man:
        f, v = u.split('?v=')
        assert hashlib.sha1((ROOT / f).read_bytes()).hexdigest()[:8] == v, u
    # the pictures stay files: not inlined into the page. The size is a second guard against inlining (the picture files
    # are 4 MB, as data URIs more), not a limit for the app's own code: that reached the first bound of 400,000 bytes on
    # 8 Dec 2026, when three pull requests that each passed alone would have failed this test together on main.
    assert '<svg xmlns' not in html and len(html.encode()) < 600_000


def test_an_own_picture_wins(browser, tmp_path):
    root = copy_repo(tmp_path / 'repo')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><circle cx="48" cy="48" r="40" fill="#e8a33d" stroke="#1d2b24" stroke-width="4"/></svg>'
    (root / 'pics/own/ani_dog.svg').write_text(svg)
    build(root)
    v = hashlib.sha1(svg.encode()).hexdigest()[:8]
    assert 'pics/own/ani_dog.svg?v=' + v in json.loads((root / 'pics/manifest.json').read_text())
    c, pg = open_page(browser, (root / 'index.html').as_uri())
    r = pg.evaluate("""async()=>{ctx={av:'🦁'};mkP('en','A');startSession(PATH[0],[{t:'meet',it:I('ani_dog')}]);await wait(300);
      const card=[...document.querySelectorAll('#exb img.emo')].map(i=>i.getAttribute('src'));
      const d=document.createElement('div');d.innerHTML=emo(I('pat_this_ani_dog').pic,I('pat_this_ani_dog'))+'|'+picH(I('ani_cat'));
      return {own:OWN.ani_dog, card, alt:document.querySelector('#exb img.emo').alt, pat:[...d.querySelectorAll('img')].map(i=>i.getAttribute('src')),
        loaded:[...document.querySelectorAll('#exb img.emo')].every(i=>i.complete&&i.naturalWidth>0)}}""")
    assert r['own'] == v and r['card'] == ['pics/own/ani_dog.svg?v=' + v] and r['alt'] == 'dog' and r['loaded']
    assert r['pat'][0] == 'pics/own/ani_dog.svg?v=' + v and r['pat'][1].startswith('pics/noto/')   # built sentences show it too; other words keep Noto
    assert pg.errors == [], pg.errors
    c.close()


def test_pictures_work_offline_after_the_first_visit(browser, app_url):
    srv = Server(ROOT)
    c, pg = open_page(browser, srv.url)
    n = pg.evaluate("""async()=>{await navigator.serviceWorker.ready;const m=await (await fetch('pics/manifest.json')).json();
      for(let k=0;k<100;k++){let n=0;for(const u of m) if(await caches.match(u)) n++; if(n===m.length) return n; await wait(200);} return -1}""")
    assert n > 400
    c.set_offline(True); pg.reload(); pg.wait_for_timeout(1500)                    # airplane mode
    pg.evaluate("""()=>{S.profiles=[{id:'p1',av:'🦒',name:'A',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];save();pickP('p1');go('dict',{topic:'ani'})}""")
    pg.wait_for_timeout(1000)
    r = pg.evaluate("()=>{const im=[...document.querySelectorAll('img.emo')];return [im.length, im.filter(i=>!(i.complete&&i.naturalWidth>0)).length, $('hme').querySelectorAll('img').length]}")
    assert r[0] > 20 and r[1] == 0 and r[2] == 1                                    # all pictures (and the animal in the header) shown
    c.set_offline(False)
    assert pg.errors == [], pg.errors
    c.close(); srv.httpd.shutdown()


# the same screens with the emoji text (PICS emptied) and with the files: no card may grow (320 px)
SCREENS = {
    'who': "()=>go('who')",
    'me': "()=>{pickP('p1');go('me')}",
    'dict': "()=>{pickP('p1');go('dict',{topic:'ani'})}",
    'meet': "()=>{pickP('p1');startSession(PATH[0],[{t:'meet',it:I('fam_father')}])}",
    'true/false': "()=>{pickP('p1');startSession(PATH[0],[{t:'tf',text:'dog',pic:'🐕',truth:true,lang:'en',sayIt:I('ani_dog')}])}",
}
BOXES = "()=>[...document.querySelectorAll('#hdr, #nav, .card, .dr, .av, .pic, .tfb')].map(b=>b.className+' '+Math.round(b.getBoundingClientRect().height))"


def test_no_card_grows_at_320_px(browser, app_url):
    got = {}
    for mode in ('text', 'files'):
        c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 740})
        pg.evaluate("""(text)=>{if(text) Object.keys(PICS).forEach(k=>delete PICS[k]);
          S.profiles=[{id:'p1',av:'🦒',name:'Achieng',dir:'en',start:'A',seeds:3000,stars:{},prog:{},last:dayN(),today:2},
            {id:'p2',av:'🐘',ring:1,name:'Otieno',dir:'luo',start:'C',seeds:12,stars:{},prog:{}}];S.cur=null;save();helper=false}""", mode == 'text')
        for name, js in SCREENS.items():
            pg.evaluate(js); pg.wait_for_timeout(300)
            got[mode, name] = (pg.evaluate(BOXES), pg.locator('img.emo').count())
        assert pg.errors == [], pg.errors
        c.close()
    for name in SCREENS:
        assert got['text', name][1] == 0 and got['files', name][1] > 0, name
        assert got['files', name][0] == got['text', name][0], name
