// node worker/test_worker.mjs – tests the Worker with a fake GitHub (no network needed)
import assert from 'node:assert/strict';
import worker from './somo-inbox.js';
const crypto2 = globalThis.crypto;
const h = async s => [...new Uint8Array(await crypto2.subtle.digest('SHA-256', new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');
const KEY = 'achieng-test-key-0123456789';
const ADMIN = 'philipp-admin-key-0123456789';
const env = {REPO: 'o/r', GITHUB_TOKEN: 't', SUPER_KEYS: JSON.stringify({[await h(KEY)]: {name: 'Achieng', langs: ['luo']}, [await h(ADMIN)]: {name: 'Philipp', langs: ['en', 'admin', 'xx']}}), ALLOW_ORIGINS: 'https://somo.nawiri-pamoja.org', MAX_MB: '1'};
const calls = []; let blob = null, commit = null, pull = null;
globalThis.fetch = async (url, o = {}) => {
  calls.push([o.method || 'GET', url]);
  const ok = j => new Response(JSON.stringify(j), {status: 200});
  if (url.endsWith('/git/ref/heads/main')) return ok({object: {sha: 'h1'}});
  if (url.endsWith('/git/commits/h1')) return ok({tree: {sha: 't1'}});
  if (url.endsWith('/git/blobs')) { blob = JSON.parse(o.body); return ok({sha: 'b1'}); }
  if (url.endsWith('/git/trees')) { assert.match(JSON.parse(o.body).tree[0].path, /^contributions\/inbox\/\d{4}-\d\d\/.+\.json$/); return ok({sha: 't2'}); }
  if (url.endsWith('/git/commits')) { commit = JSON.parse(o.body); return ok({sha: 'c1'}); }
  if (url.endsWith('/git/refs')) return ok({});
  if (url.endsWith('/pulls')) { pull = JSON.parse(o.body); return ok({number: 7}); }
  return new Response('no', {status: 404});
};
const O = 'https://somo.nawiri-pamoja.org';
const req = (path, method = 'GET', body, headers = {}) => new Request('https://w.example' + path, {method, body, headers: {Origin: O, ...headers}});
const send = async (d, key) => { const r = await worker.fetch(req('/send', 'POST', JSON.stringify(d), key ? {'X-Somo-Key': key} : {}), env, null); return [r.status, await r.json(), r]; };
const decode = () => JSON.parse(Buffer.from(blob.content, 'base64').toString('utf8'));
const base = {app: 'nawiri-pamoja-contrib', v: 1, by: 'Mary Akinyi', device: 'dev1', consent: true, edits: {ani_dog: {luo: 'guok', at: 1}}, added: [], audio: {}};

// a normal helper: stored, role and decisions removed even if the app sends them
let [st, j, r] = await send({...base, role: {name: 'Fake', langs: ['luo', 'en']}, decisions: [{c: 'abcdefabcdef', a: 'ok'}]});
assert.equal(st, 200); assert.equal(j.pr, 7); assert.deepEqual(j.role, []);
assert.equal(r.headers.get('Access-Control-Allow-Origin'), O);
let f = decode(); assert.equal(f.role, undefined); assert.equal(f.decisions, undefined); assert.ok(f.received); assert.equal(f.edits.ani_dog.luo, 'guok');
// unicode survives (Dholuo apostrophes, emoji)
[st] = await send({...base, edits: {ani_dog: {luo: "ng'ato 🐕", at: 2}}}); assert.equal(st, 200); assert.equal(decode().edits.ani_dog.luo, "ng'ato 🐕");
// a super-helper: role written by the worker, decisions kept
[st, j] = await send({...base, decisions: [{c: 'abcdefabcdef', a: 'ok'}]}, KEY);
assert.equal(st, 200); assert.deepEqual(j.role, ['luo']); f = decode(); assert.deepEqual(f.role, {name: 'Achieng', langs: ['luo']}); assert.equal(f.decisions.length, 1);
// pull request title, body and commit message name a role, never the helper (#170); the stored file keeps by and role
const pub = () => [commit.message, pull.title, pull.body].join('\n');
[st] = await send({...base, by: 'Some Name'}); assert.equal(st, 200);
assert.ok(!pub().includes('Some Name'), pub()); assert.equal(pull.title, 'From the app: a helper'); assert.equal(commit.message, pull.title);
assert.match(pull.body, /^- from: a helper$/m); assert.match(pull.body, /^- corrections: 1$/m); assert.equal(decode().by, 'Some Name');
assert.match(pull.head, /^inbox\//);
[st] = await send({...base, by: 'Some Name', decisions: [{c: 'abcdefabcdef', a: 'ok'}]}, KEY); assert.equal(st, 200);
assert.ok(!/Some Name|Achieng/.test(pub()), pub()); assert.equal(pull.title, 'From the app: a super-helper (luo)'); assert.equal(commit.message, pull.title);
assert.match(pull.body, /^- from: a super-helper for luo$/m); assert.match(pull.body, /^- review answers: 1$/m);
f = decode(); assert.equal(f.by, 'Some Name'); assert.deepEqual(f.role, {name: 'Achieng', langs: ['luo']});
[st] = await send({...base, by: 'Some Name'}, ADMIN); assert.equal(st, 200);
assert.ok(!/Some Name|Philipp/.test(pub()), pub()); assert.equal(pull.title, 'From the app: a super-helper (en+admin)');
assert.match(pull.body, /^- from: a super-helper for en, admin$/m);
// whoami
r = await worker.fetch(req('/whoami', 'GET', undefined, {'X-Somo-Key': KEY}), env); assert.equal(r.status, 200); assert.equal((await r.json()).name, 'Achieng');
r = await worker.fetch(req('/whoami', 'GET', undefined, {'X-Somo-Key': 'wrong-key-wrong-key-123'}), env); assert.equal(r.status, 401);
r = await worker.fetch(req('/whoami', 'GET', undefined, {'X-Somo-Key': ADMIN}), env); assert.deepEqual((await r.json()).langs, ['en', 'admin']);
// feedback notes alone are a valid send
[st] = await send({...base, edits: {}, notes: [{id: 'ani_dog', lang: 'luo', text: 'the voice is too quiet', at: 5}]}); assert.equal(st, 200); assert.equal(decode().notes[0].text, 'the voice is too quiet');
// rejected: no consent, not from the app, empty, too big, foreign website, paused
assert.equal((await send({...base, consent: false}))[0], 400);
assert.equal((await send({...base, app: 'x'}))[0], 400);
assert.equal((await send({...base, edits: {}}))[0], 400);
assert.equal((await send({...base, audio: {'a|luo': {data: 'x'.repeat(1100000)}}}))[0], 413);
r = await worker.fetch(new Request('https://w.example/send', {method: 'POST', body: JSON.stringify(base), headers: {Origin: 'https://evil.example'}}), env); assert.equal(r.status, 403);
r = await worker.fetch(req('/send', 'POST', JSON.stringify(base)), {...env, PAUSED: '1'}); assert.equal(r.status, 503);
// preflight
r = await worker.fetch(req('/send', 'OPTIONS'), env); assert.equal(r.status, 204); assert.match(r.headers.get('Access-Control-Allow-Headers'), /X-Somo-Key/);
// GitHub down → 502, app keeps the data and tries again later
globalThis.fetch = async () => new Response('down', {status: 500});
assert.equal((await send(base))[0], 502);
// SUPER_KEYS given as a JSON-type variable (an object, not a string) works too
globalThis.fetch = async () => new Response('{}');
r = await worker.fetch(req('/whoami', 'GET', undefined, {'X-Somo-Key': KEY}), {...env, SUPER_KEYS: JSON.parse(env.SUPER_KEYS)}); assert.equal(r.status, 200);
console.log('worker tests passed');
