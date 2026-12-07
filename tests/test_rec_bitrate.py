"""#153: helpers' raw recordings are made at a fixed 128 kbit/s, not each phone's default. A browser that refuses the
   option still records, without it. MediaRecorder is wrapped (init script) so the test sees the options startRec() gives;
   the recording itself is real (Chrome's fake microphone)."""
import pytest
from conftest import open_page

# wraps the real MediaRecorder: MR.opts = the options of each `new`, MR.refuse = throw when audioBitsPerSecond is given,
# MR.nomime = no mime type is supported (the branch without one)
WRAP = """window.MR={opts:[], refuse:false, nomime:false};
(()=>{const R=window.MediaRecorder; if(!R) return; const sup=R.isTypeSupported.bind(R);
  window.MediaRecorder=class extends R{
    constructor(s,o){MR.opts.push(o===undefined?null:JSON.parse(JSON.stringify(o)));
      if(MR.refuse&&o&&'audioBitsPerSecond' in o) throw new DOMException('not supported','NotSupportedError');
      super(s,o)}
    static isTypeSupported(m){return !MR.nomime&&sup(m)}}})();"""

def recorded(pg, refuse=False, nomime=False):
    pg.evaluate("([r,n])=>{MR.refuse=r;MR.nomime=n;MR.opts=[]}", [refuse, nomime])
    pg.evaluate("()=>startRec('syl_ma','luo')"); pg.wait_for_timeout(900)
    assert pg.evaluate("()=>rec&&rec.state") == 'recording'                  # never blocked
    pg.evaluate("()=>stopRec()"); pg.wait_for_timeout(600)
    st = pg.evaluate("()=>[rec.state, rec.blob.size, rec.blob.type]")
    pg.evaluate("()=>cancelRec()")
    assert st[0] == 'pending' and st[1] > 0, st                             # a real clip, as before
    return pg.evaluate("()=>MR.opts"), st[2]

@pytest.mark.parametrize('nomime', [False, True])
def test_fixed_bitrate_and_fallback(browser, app_url, nomime):
    c, pg = open_page(browser, app_url); c.add_init_script(WRAP); pg.reload(); pg.wait_for_timeout(600)
    try:
        assert pg.evaluate("()=>REC_BPS") == 128000
        opts, typ = recorded(pg, nomime=nomime)
        if nomime: assert opts == [{'audioBitsPerSecond': 128000}]
        else:
            assert opts == [{'audioBitsPerSecond': 128000, 'mimeType': 'audio/webm;codecs=opus'}]   # the mime order is unchanged
            assert typ.startswith('audio/webm')
        # a browser that refuses the option: the same recording without it
        opts, typ = recorded(pg, refuse=True, nomime=nomime)
        assert opts == ([{'audioBitsPerSecond': 128000}, None] if nomime
                        else [{'audioBitsPerSecond': 128000, 'mimeType': 'audio/webm;codecs=opus'}, {'mimeType': 'audio/webm;codecs=opus'}])
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_real_recorder_takes_the_bitrate(page):
    page.evaluate("()=>startRec('syl_ma','luo')"); page.wait_for_timeout(500)
    bps = page.evaluate("()=>rec.mr.audioBitsPerSecond")
    page.evaluate("()=>cancelRec()")
    assert bps == 128000
