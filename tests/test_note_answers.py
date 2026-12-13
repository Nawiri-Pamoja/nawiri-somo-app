"""Issue #79: helpers see what happened to their notes ("✓ Done, thanks!" in the helper area).
   The app is served over http (the queue is only fetched there); the queue and the Worker are faked, no network."""
import functools, hashlib, http.server, json, threading, pytest
from conftest import ROOT, open_page

@pytest.fixture
def served(app_url):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    H.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield 'http://127.0.0.1:%d/index.html' % s.server_address[1]
    s.shutdown()

def py_c(dev, n):
    """the change id tools/merge_contributions.py gives a note (read_all)"""
    key = '%s|%s|%s' % (n['id'] or '-', dev, n['at'])
    return hashlib.sha1(('note|%s|%s|%s|%s' % (key, dev, n['at'], n['text'].strip()[:1000])).encode()).hexdigest()[:12]

def test_sent_notes_show_what_became_of_them(browser, served):
    c, pg = open_page(browser, served, service_workers='block')
    asked, queue = [], {'v': 1, 'items': [], 'done': {}}
    pg.on('request', lambda r: 'queue.json' in r.url and asked.append(r.url))
    pg.route('**/review/queue.json*', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(queue)))
    pg.route('**/send', lambda r: r.fulfill(status=200, content_type='application/json', body='{"ok":true}'))
    # “Your notes” is under “More ⋯” of the Helpers page (#312): every visit here opens it with go('helper', {more: 1})
    pg.evaluate("()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.helper={name:'Mary',ok:true};delete S.sentNotes;save();helper=true;go('helper',{more:1})}")
    pg.wait_for_timeout(600)
    assert asked == [] and 'Your notes' not in pg.inner_text('#app')         # a normal helper without sent notes: no request
    # two notes are sent
    pg.evaluate("""()=>{window.toasts=[];const t=toast;toast=m=>{toasts.push(m);t(m)};
      S.notes.push({id:'ani_dog',lang:'luo',text:'  we say guok here, not the other word, in Boro  ',ctx:'x',at:1764900000000,by:'Mary'});
      S.notes.push({id:'',lang:'admin',text:'Can we have more stories? 🙂',ctx:'helper area',at:1764900000500,by:'Mary'});save();sendAll()}""")
    pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Sent. Erokamano')", timeout=10000)
    # no queueAt reset here: closing the sheet may already render the helper area and fetch; a second fetch within 30 s must not happen
    pg.evaluate("()=>{closeModal();go('helper',{more:1})}"); pg.wait_for_timeout(600)
    sent = pg.evaluate("()=>S.sentNotes"); dev = pg.evaluate("()=>S.dev")
    assert pg.evaluate("()=>S.notes.length") == 0 and [n['text'] for n in sent] == ['we say guok here, not the other word, in Boro', 'Can we have more stories? 🙂']
    notes = [{'id': 'ani_dog', 'at': 1764900000000, 'text': '  we say guok here, not the other word, in Boro  '}, {'id': '', 'at': 1764900000500, 'text': 'Can we have more stories? 🙂'}]
    assert [n['c'] for n in sent] == [py_c(dev, n) for n in notes]          # the same id the build gives the note
    assert len(asked) == 1
    t = pg.inner_text('.mynotes'); assert t.count('⏳ waiting') == 2 and t.index('more stories') < t.index('guok')   # newest first
    # the Dholuo super-helper marks hers done
    queue['done'] = {sent[0]['c']: 'done', 'ffffffffffff': 'seen'}
    pg.evaluate("()=>{queueAt=0;go('helper',{more:1})}"); pg.wait_for_timeout(600)
    t = pg.inner_text('.mynotes'); assert '✓ Done, thanks!' in t and t.count('⏳ waiting') == 1
    assert pg.evaluate("()=>toasts") == ['✓ Erokamano! 1 of your notes is done.']
    pg.evaluate("()=>{queueAt=0;go('helper',{more:1})}"); pg.wait_for_timeout(600)
    assert pg.evaluate("()=>toasts.length") == 1                            # the toast shows once
    # the admin closes the issue as not planned
    queue['done'][sent[1]['c']] = 'seen'
    pg.evaluate("()=>{queueAt=0;go('helper',{more:1})}"); pg.wait_for_timeout(600)
    t = pg.inner_text('.mynotes'); assert '👀 Seen, thanks!' in t and '✓ Done, thanks!' in t and '⏳' not in t
    assert pg.evaluate("()=>toasts.at(-1)") == '👀 Erokamano! 1 of your notes was seen.'
    n = len(asked); pg.evaluate("()=>{queueAt=0;go('helper',{more:1})}"); pg.wait_for_timeout(600)
    assert len(asked) == n                                                   # nothing waits any more: no request
    pg.reload(); pg.wait_for_timeout(500)
    assert pg.evaluate("()=>S.sentNotes.map(n=>n.st)") == ['done', 'seen']
    assert pg.errors == [], pg.errors
    c.close()
