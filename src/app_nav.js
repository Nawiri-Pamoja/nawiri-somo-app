/* ================= BACK BUTTON · FEEDBACK FROM INSIDE A LESSON =================
   Runs after app_send.js (var/function only at top level).

   Back (Android gesture or button): the app keeps one extra history entry while there is somewhere to go back
   to. Back then closes the ⚙ menu first (#72), then a sheet or bubble, leaves a lesson, goes from a helper page to the Helpers page, from the Helpers,
   Learners and “What things mean” pages (and their gates) to where ⚙ was first tapped (helper mode ends there, #55, #72), from a game to "Play", from a tab to the path, from the path to the profiles. On the profile screen, back closes the app as before. */
var NAVTRAP = false, NAVSKIP = 0;
function backTarget() {
  if ($('amenu')) return adultClose;                   // the ⚙ menu first, before anything else (#72)
  if ($('tip')) return tipClose;
  const m = $('modal'); if (m) return m.dataset.back === 'km' ? () => { closeModal(); kmSheet(); } : closeModal;
  switch (view) {
    case 'who': return null;
    case 'home': case 'newp': return () => go('who');
    case 'ses': return quitSession;
    case 'res': return toPath;                         // after a lesson: as the result screen's way to the path (#247)
    case 'outbox': return ctx.lesson && ses ? () => go('ses') : () => go('helper');
    case 'recorder': if (ctx.sc === 'plan' && ctx.blk != null) return () => go('recorder', {lang: 'luo', sc: 'plan'});   // inside a block: back to the plan (#136)
    // fall through
    case 'check': case 'guide': case 'rev': case 'guestbox': return () => go('helper');
    case 'guest': return adultLeave;                   // the guest door (#314): to where ⚙ was first tapped, never to the Helpers page
    case 'chkres': return learnersGate;
    case 'pin': return pinCancel;
    case 'gate': case 'helper': case 'learners': case 'legend': return adultLeave;   // back to where ⚙ was tapped; ends helper mode (within the Helpers page it stays on)
    case 'dict': return ctx.from === 'helper' ? () => go('helper') : () => go(P() ? 'home' : 'who');
    case 'list': case 'memory': return () => go('games');
    case 'dlg': case 'story': return dlgBack;
    default: return () => go(P() ? 'home' : 'who');
  }
}
function syncBack() {
  const want = !!backTarget();
  if (want && !NAVTRAP) { try { history.pushState({somo: 1}, ''); NAVTRAP = true; } catch (e) {} }
  else if (!want && NAVTRAP) { NAVTRAP = false; NAVSKIP++; try { history.back(); } catch (e) { NAVSKIP--; } }
}
window.addEventListener('popstate', () => {
  if (NAVSKIP) { NAVSKIP--; return; }          // our own history.back() from syncBack
  NAVTRAP = false;                             // the back press used up our extra entry
  const f = backTarget(); if (f) f();
  syncBack();
});
(function () {
  const r0 = render; render = function () { r0(); syncBack(); };
  try { new MutationObserver(syncBack).observe(document.body, {childList: true}); } catch (e) {}   // sheets and bubbles
  syncBack();
})();

/* The contribution menu ("✎ Jokony", top right of every exercise; not in the timed reading check).
   Children who tap it meet the helper sum (or the PIN on a super-helper's device). Helpers then find:
   - everything on the screen: tap it to correct the Dholuo or record a voice (save / cancel → back here);
   - "Something else": mistakes, ideas, problems → for the admin, becomes a GitHub issue (tools/make_issues.py);
   - "Quick edit": shows a ✎ on each exercise that leads straight to the word and back to the lesson;
   - how many things wait to be sent, and a way to look at them.
   Everything goes with the next "Send" and is checked before children see it. */
var KMG = null, QUICK = false;
S.notes = S.notes || [];
function fbItems() {
  const ex = ses && ses.q[ses.i]; if (!ex) return [];
  const out = [], add = x => { if (x && x.id && ITEMS[x.id] && !out.includes(ITEMS[x.id])) out.push(ITEMS[x.id]); };
  add(ex.it); add(ex.sayIt);
  if (ex.t === 'book' && ex.u && ex.u.ids) ex.u.ids.forEach(id => add(I(id)));
  [ex.items, ex.st && ex.st.opts].forEach(a => Array.isArray(a) && a.forEach(add));
  return out.slice(0, 12);
}
function exDesc(ex) {        // what the exercise on the screen is, in words
  if (!ex) return '';
  if (ex.t === 'write') return 'write' + (ex.shape ? ' a shape' : ex.text ? ' “' + ex.text + '”' : '') + ' – ' + ({0: 'watch', 1: 'guided tracing', 2: 'on dots', 3: 'free on the lines', copy: 'copy'}[ex.lvl] || 'level ' + ex.lvl);
  if (ex.t === 'pick' && ex.mode) return 'choose (' + ex.mode + ')';
  return {meet: 'new word', arr: 'build', match: 'match', say: 'speak', type: 'type', lintro: 'new letter', eintro: 'new English letter', ch: 'choose', find: 'find the letter', blend: 'join sounds', kb: 'keyboard', tf: 'true or false', book: 'reading booklet'}[ex.t] || ex.t;
}
function itemCtx(it) {      // where exactly a note was written: lesson, screen, exercise – for the people who read it later
  const ex = view === 'ses' && ses && ses.q[ses.i];
  return [it ? [it.pic, it.en, luoOf(it)].filter(Boolean).join(' ') : '', ex && ses.u && ses.u.en ? 'lesson “' + ses.u.en + '”' : '',
    ex ? 'screen ' + (ses.i + 1) + ' of ' + ses.q.length : '', ex ? exDesc(ex) : ''].filter(Boolean).join(' · ').slice(0, 300);
}
function kmOpen() {
  if (helper) return kmSheet();
  if (S.sup && S.sup.pin) return sheet(`<div class="pic lg">🔒</div><div class="tt">Super-helper PIN</div>
    <input id="kmpin" class="tin pin" type="password" inputmode="numeric" maxlength="4" autocomplete="off" oninput="this.value=this.value.replace(/\D/g,'');if(this.value.length===4)kmPin(this.value)">`, [['Close', 'closeModal()', 'alt']]);
  KMG = [6 + Math.floor(Math.random() * 4), 6 + Math.floor(Math.random() * 4)];
  sheet(`<p class="note">For helpers. Type the answer:</p><div class="tt">${KMG[0]} × ${KMG[1]} = ?</div>
    <input id="kmsum" class="tin" inputmode="numeric" autocomplete="off" onkeydown="if(event.key==='Enter')kmSum()">`, [['OK', 'kmSum()'], ['Close', 'closeModal()', 'alt']]);
}
function kmSum() { if (+$('kmsum').value === KMG[0] * KMG[1]) { helper = true; kmSheet(); } else toast('✗'); }
function kmPin(v) {           // wrong tries count here too (5 → 1 minute wait)
  if (pinOk(v)) { helper = true; helperTouch = Date.now(); kmSheet(); return; }
  if (pinLocked()) toast('Too many tries. Please wait a minute.'); $('kmpin').value = '';
}
function unsentSum() {                    // everything not sent yet; needs RECS (newCount() reads it first). Also the end of a block (#177)
  const since = S.lastSend || 0;          // not sent = newer than the last confirmed send (#174)
  return Object.keys(S.edits).filter(k => (S.edits[k].at || 1) > since).length + S.added.filter(w => (w.at || 1) > since).length + (S.notes || []).filter(x => x.at > since).length + unsentAnswers().length + recsUnsent();
}
async function newCount() { if (!RECS) await recScan(); return unsentSum(); }
function kmSheet() {
  const its = fbItems();
  sheet(`<div class="tt">Help make Somo better</div><p class="note">Thank you! You cannot break anything – everything is checked first.</p>
    ${its.map((it, n) => `${n === 1 ? '<p class="kmh">Also on this screen:</p>' : ''}<button class="btn alt wide kmw fbit ${n ? 'kmw2' : ''}" onclick="openEdit('${it.id}','km')"><span class="pic sm">${emo(it.pic, it)}</span><span class="kmt"><b>${esc(it.en || sayText(it, 'en') || '')}</b>${luoOf(it) ? `<span class="luo">${esc(luoOf(it))}</span>` : ''}${n ? '' : '<small>record · correct · add a note</small>'}</span><span class="kmpen">✎</span></button>`).join('')}
    <button class="btn alt wide kmb" onclick="kmOther('km')">💬 Something else<small>a mistake, an idea, a problem …</small></button>
    <div class="kmq"><button class="chip ${QUICK ? 'on' : ''}" onclick="QUICK=!QUICK;kmSheet();render()">✎ Quick edit: ${QUICK ? 'on' : 'off'}</button><button class="qhelp" onclick="kmQuickHelp()" aria-label="What is quick edit?">?</button></div>
    <div class="kmsend"><span>It goes with the next “Send”.<br>A super-helper looks at it.</span><button class="chip" onclick="closeModal();go('outbox',{lesson:true})"><span id="kmn">…</span> ›</button></div>`,
    [['Back to the lesson', 'closeModal()', 'alt']]);
  newCount().then(n => { if ($('kmn')) $('kmn').textContent = n ? n + ' to send' : 'Nothing to send yet'; });
}
function kmQuickHelp() {
  tipClose(); const d = document.createElement('div'); d.id = 'tip'; d.className = 'tip'; d.onclick = tipClose;
  d.innerHTML = `<span class="ti">✎</span><span class="tx">Quick edit puts a ✎ on every exercise. Tap it to go straight to the word – record, correct or add a note – and right back to the lesson. Handy for going through many lessons.<small>Tap here to close.</small></span>`;
  document.body.appendChild(d);
}
function kmOther(from) {          // from: 'km' (inside a lesson) or 'helper' (helper area)
  sheet(`<div class="tt">Something else</div>
    <p class="note">A mistake in a lesson, an idea, something hard to understand, a technical problem – write it here. Dholuo or English is fine.</p>
    <textarea id="kmt" rows="5" maxlength="1000"></textarea>
    ${from === 'helper' && CONFIG.feedbackMail ? `<p class="note">Pictures or something longer?<br>E-mail <a href="mailto:${esc(CONFIG.feedbackMail)}?subject=Somo">${esc(CONFIG.feedbackMail)}</a></p>` : ''}
    <p class="note">It goes to the Nawiri Pamoja team with the next “Send”.</p>`,
    [['✓ Save', `kmOtherSave('${from}')`], ['Cancel', from === 'km' ? 'kmSheet()' : 'closeModal()', 'alt']]);
  $('modal').dataset.back = from === 'km' ? 'km' : '';
  setTimeout(() => { try { $('kmt').focus(); } catch (e) {} }, 50);
}
function kmOtherSave(from) {
  const text = ($('kmt').value || '').trim().slice(0, 1000); if (!text) { toast('Please write something'); return; }
  const its = from === 'km' ? fbItems() : [], ex = from === 'km' && ses && ses.q[ses.i];
  S.notes = S.notes || [];
  S.notes.push({id: its[0] ? its[0].id : '', unit: ex && ses.u ? ses.u.id || '' : '', ex: ex ? ex.t : '', screen: ex ? ses.i + 1 : 0, lang: 'admin', ctx: from === 'km' ? itemCtx(its[0]) : 'helper area', text, at: stamp(), by: helperBy()});
  save(); savedToast('Saved 💬 Erokamano!');
  if (from === 'km') kmSheet(); else { closeModal(); render(); }
}

/* The app open twice (installed app and a browser tab, or two windows) must not overwrite each other: every change
   is saved at once, so a copy takes over what another copy saved, and reads the newest state when it comes back. */
function adoptStored(v) {
  if (!v || typeof v !== 'object') return false;
  if (JSON.stringify(v) === JSON.stringify(S)) return false;
  Object.keys(S).forEach(k => { if (!(k in v)) delete S[k]; });
  Object.assign(S, v); S.rev = S.rev || {ans: {}, sent: {}}; S.notes = S.notes || []; RECS = null;   // the other copy may have kept recordings: read them again when needed
  return true;
}
window.addEventListener('storage', e => { if (e.key === 'np2' && e.newValue) { try { if (adoptStored(JSON.parse(e.newValue)) && !$('modal')) render(); } catch (x) {} } });
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && adoptStored(LS.get('np2', null)) && !$('modal')) render(); });
