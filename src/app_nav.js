/* ================= BACK BUTTON · FEEDBACK FROM INSIDE A LESSON =================
   Runs after app_send.js (var/function only at top level).

   Back (Android gesture or button): the app keeps one extra history entry while there is somewhere to go back
   to. Back then closes a sheet or bubble, leaves a lesson, goes from a helper page to the helper area, from a
   tab to the path, from the path to the profiles. On the profile screen, back closes the app as before. */
var NAVTRAP = false, NAVSKIP = 0;
function backTarget() {
  if ($('modal')) return closeModal;
  if ($('tip')) return tipClose;
  switch (view) {
    case 'who': return null;
    case 'home': case 'newp': return () => go('who');
    case 'ses': return quitSession;
    case 'recorder': case 'check': case 'guide': case 'rev': case 'outbox': case 'chkres': return () => go('helper');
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

/* Feedback: a small ✎ in the corner of every exercise. Children who tap it meet the helper sum (or the
   super-helper PIN). Helpers can correct the Dholuo or record a better voice for anything on the screen,
   or write a note for the super-helpers. Everything goes with the next "Send" and is checked like the rest. */
var FBL = 'luo', FBG = null;
S.notes = S.notes || [];
function fbItems() {
  const ex = ses && ses.q[ses.i]; if (!ex) return [];
  const out = [], add = x => { if (x && x.id && ITEMS[x.id] && !out.includes(ITEMS[x.id])) out.push(ITEMS[x.id]); };
  add(ex.it); add(ex.sayIt);
  if (ex.t === 'book' && ex.u && ex.u.ids) ex.u.ids.forEach(id => add(I(id)));
  [ex.items, ex.st && ex.st.opts].forEach(a => Array.isArray(a) && a.forEach(add));
  return out.slice(0, 12);
}
function fbOpen() {
  if (helper) return fbSheet();
  if (S.sup && S.sup.pin) return sheet(`<div class="pic lg">🔒</div><div class="tt">Super-helper PIN</div>
    <input id="fbpin" class="tin pin" type="password" inputmode="numeric" maxlength="4" autocomplete="off" oninput="this.value=this.value.replace(/\\D/g,'');if(this.value.length===4)fbPin(this.value)">`, [['Close', 'closeModal()', 'alt']]);
  FBG = [6 + Math.floor(Math.random() * 4), 6 + Math.floor(Math.random() * 4)];
  sheet(`<p class="note">For helpers. Type the answer:</p><div class="tt">${FBG[0]} × ${FBG[1]} = ?</div>
    <input id="fbsum" class="tin" inputmode="numeric" autocomplete="off" onkeydown="if(event.key==='Enter')fbSum()">`, [['OK', 'fbSum()'], ['Close', 'closeModal()', 'alt']]);
}
function fbSum() { if (+$('fbsum').value === FBG[0] * FBG[1]) { helper = true; fbSheet(); } else toast('✗'); }
function fbPin(v) { if (S.sup && pinHash(v) === S.sup.pin && !(S.pinLock && Date.now() < S.pinLock)) { helper = true; helperTouch = Date.now(); fbSheet(); } else { toast('✗'); $('fbpin').value = ''; } }
function fbLang(l) { FBL = l; document.querySelectorAll('.fbl').forEach(b => b.classList.toggle('on', b.dataset.l === l)); }
function fbSheet() {
  const its = fbItems();
  sheet(`<div class="tt">Something not right?</div>
    <p class="note">Tap what is wrong: correct the Dholuo or record a better voice.</p>
    ${its.map(it => `<button class="ropt fbit" onclick="openEdit('${it.id}')"><span class="pic sm">${esc(it.pic)}</span><span class="rtx"><b>${esc(it.en || sayText(it, 'en') || '')}</b><small class="luo">${esc(luoOf(it) || '')}</small></span><span>✎</span></button>`).join('')}
    <label class="note">Or write what is wrong (picture, voice, the exercise …):</label><textarea id="fbt" rows="3" maxlength="300"></textarea>
    <div class="chips">${[['luo', 'Dholuo'], ['en', 'English'], ['any', 'Other']].map(x => `<button class="chip fbl ${FBL === x[0] ? 'on' : ''}" data-l="${x[0]}" onclick="fbLang('${x[0]}')">${x[1]}</button>`).join('')}</div>
    <p class="note">It goes with the next “Send”. A super-helper looks at it.</p>`,
    [['💬 Save the note', 'fbSave()'], ['Back to the lesson', 'closeModal()', 'alt']]);
}
function fbSave() {
  const text = ($('fbt').value || '').trim().slice(0, 300); if (!text) { toast('Please write what is wrong'); return; }
  const ex = ses && ses.q[ses.i], its = fbItems();
  S.notes = S.notes || [];
  S.notes.push({id: its[0] ? its[0].id : '', unit: ses && ses.u ? ses.u.id : '', ex: ex ? ex.t : '', lang: FBL, text, at: Date.now(), by: helperBy()});
  save(); closeModal(); toast('Saved 💬 – it goes with the next “Send”');
}
