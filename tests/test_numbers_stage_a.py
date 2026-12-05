"""Issue #26: digits are taught in the NUM lessons of stage B. Before a child has reached the NUM lesson of a number's
   digits, the number words 1–10 show that many dots instead of the digit – in the stage-A lessons “Kwan”, in the
   review 🔁 and in the two-player game. Children who know digits still see them."""

# every exercise of both stage-A number lessons, built 10 times and rendered: no digit, and the dots match the number
STAGE_A = """(reps)=>{ctx={av:'🦁',name:'T'};mkP('en','A'); const bad=[], wrong=[]; let cards=0, kinds=new Set();
  PATH.filter(u=>u.stage==='A'&&u.ids.some(id=>id.startsWith('num_'))).forEach(u=>{
    for(let r=0;r<reps;r++){ const q=sessionFor(u); startSession(u,q);
      q.forEach((ex,i)=>{ ses.i=i; render(); kinds.add(ex.t);
        document.querySelectorAll('#app .pic').forEach(el=>{ if(/[0-9]/.test(el.textContent)) bad.push(u.id+' '+ex.t+': '+el.textContent); });
        const its=ex.t==='pick'?ex.st.opts:[ex.it], els=[...document.querySelectorAll(ex.t==='pick'?'#app .opts .pic':'#app .card .pic')];
        its.forEach((it,k)=>{ cards++; const n=els[k]?els[k].querySelectorAll('circle').length:-1; if(n!==+it.pic) wrong.push(it.id+' '+n); }); }); } });
  view='home'; return {bad, wrong, cards, kinds:[...kinds].sort()}}"""


def test_stage_a_number_lessons_show_dots_not_digits(page):
    r = page.evaluate(STAGE_A, 10)
    assert r['kinds'] == ['meet', 'pick', 'say'] and r['cards'] > 300, r
    assert r['bad'] == [], r['bad'][:5]
    assert r['wrong'] == [], r['wrong'][:5]


def test_digits_come_with_the_num_lessons(page):
    r = page.evaluate("""()=>{const show=id=>{const d=document.createElement('div'); d.innerHTML=picH(I(id),'xl');
        const el=d.firstChild; return el.classList.contains('qty')?el.querySelectorAll('circle').length:el.textContent;};
      const ids=['num_two','num_seven','num_ten','num_zero','num_eleven'], all=()=>ids.map(show), out={};
      ctx={av:'🦁',name:'A'};mkP('en','A'); out.A=all();
      const p=P(), n0=PATH.find(u=>u.id==='B_num0'), n1=PATH.find(u=>u.id==='B_num1');
      p.stars[n0.id]=1; out.num0once=all();                     // a NUM lesson needs 2 stars (or 3 tries), like every stage-B lesson
      p.stars[n0.id]=2; out.num0=all();
      p.stars[n1.id]=3; out.num1=all();
      ctx={av:'🐘',name:'C'};mkP('en','C'); out.C=all();
      ctx={av:'🐒',name:'L'};mkP('luo','C'); out.luo=all();
      S.cur=null; out.none=all(); return out}""")
    assert r['A'] == [2, 7, 10, '0', '11'], r            # 0 and numbers above 10 are not in stage A: unchanged
    assert r['num0once'] == r['A']
    assert r['num0'] == ['2', 7, '10', '0', '11'], r     # B_num0 teaches 0–4: 2 and 10 are digits now, 7 not yet
    assert r['num1'] == ['2', '7', '10', '0', '11'], r
    assert r['C'] == r['num1'] and r['luo'] == r['num1'] and r['none'] == r['num1'], r


def test_review_and_two_players_show_dots_before_digits(page):
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'T'};mkP('en','A'); const p=P(), nums=['num_one','num_two','num_three','num_four','num_five'];
      nums.forEach(id=>p.prog[id]={b:0,d:0}); save(); const bad=[]; let n=0;
      for(let i=0;i<10;i++){ const q=reviewSession(p); startSession({id:null},q);
        q.forEach((ex,k)=>{ ses.i=k; render(); document.querySelectorAll('#app .pic').forEach(el=>{ n++; if(/[0-9]/.test(el.textContent)) bad.push(ex.mode+' '+el.textContent); }); }); }
      view='home'; go('duel',{}); const duel=[...document.querySelectorAll('#app .opts .pic')].map(el=>el.querySelectorAll('circle').length+(el.textContent||''));
      return {bad, n, lv:ctx.lv, duel}}""")
    assert r['n'] > 50 and r['bad'] == [], r
    assert r['lv'] == 'hear' and len(r['duel']) >= 4 and all(x in '12345' for x in r['duel']), r


def test_dots_fit_the_cards_on_a_small_phone(browser, app_url):
    from conftest import open_page
    c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    try:
        r = pg.evaluate("""()=>{ctx={av:'🦁',name:'T'};mkP('en','A'); const u=PATH.find(x=>x.stage==='A'&&x.ids.includes('num_ten'));
          const q=sessionFor(u), i=q.findIndex(ex=>ex.t==='pick'&&ex.n===4); startSession(u,q); ses.i=i; render();
          const out=[]; document.querySelectorAll('#app .opt').forEach(b=>{ const s=b.querySelector('svg').getBoundingClientRect(), o=b.getBoundingClientRect();
            out.push({w:Math.round(s.width), inside:s.left>=o.left&&s.right<=o.right}); });
          return {out, page:document.documentElement.scrollWidth}}""")
        assert len(r['out']) == 4 and all(x['inside'] and x['w'] >= 80 for x in r['out']), r
        assert len({x['w'] for x in r['out']}) == 1, r      # every card of a task has dots of the same size
        assert r['page'] <= 320, r
        assert pg.errors == [], pg.errors
    finally:
        c.close()
