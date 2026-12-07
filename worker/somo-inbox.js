/* Somo inbox – the receiving point for "Send" in the app (a Cloudflare Worker, free plan is enough).

   POST /send     one contribution (the same JSON as an exported file). Stored as a new file in
                  contributions/inbox/ on its own branch, with a pull request. The workflow
                  .github/workflows/inbox.yml checks it and merges it; nothing goes live without review.
   GET  /whoami   with header X-Somo-Key: tells the app whether the key belongs to a super-helper.

   The app is public, so it cannot hold secrets. Secrets live only here:
     GITHUB_TOKEN   fine-grained token for ONE repository: Contents read/write, Pull requests read/write
   Variables (not secret):
     SUPER_KEYS     JSON: {"<sha256 of key>": {"name": "Achieng", "langs": ["luo"]}, ...}  (tools/make_key.py)
                    langs: "luo" (Dholuo), "en" (English), "admin" (feedback notes, GitHub issues)
                    Only fingerprints of the keys, so it is a plain (readable, editable) Text variable.
     REPO           e.g. Nawiri-Pamoja/nawiri-somo-app
     ALLOW_ORIGINS  e.g. https://somo.nawiri-pamoja.org  (comma-separated)
     MAX_MB         largest accepted request, default 12 (the app splits bigger sends)
     PAUSED         "1" = accept nothing (emergency switch, e.g. against spam)
   Optional archive copy on a Nextcloud / Hetzner Storage Share (server to server, so no browser limits):
     NEXTCLOUD_URL  e.g. https://nx12345.your-storageshare.de/remote.php/dav/files/somo/inbox
     NEXTCLOUD_USER, NEXTCLOUD_PASS (secret; use an app password)

   A super-helper's key is checked here and written into the file as "role". A "role" sent by the app itself
   is always removed, and only super-helpers' files may contain review decisions. */

const enc = new TextEncoder();
const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
const sha256 = async s => hex(await crypto.subtle.digest('SHA-256', enc.encode(s)));
const b64 = s => { const u = enc.encode(s); let out = ''; for (let i = 0; i < u.length; i += 0x8000) out += String.fromCharCode(...u.subarray(i, i + 0x8000)); return btoa(out); };

async function roleOf(req, env) {
  const key = (req.headers.get('X-Somo-Key') || '').trim();
  if (!key || key.length < 16 || key.length > 100) return null;
  let keys = {}; try { keys = typeof env.SUPER_KEYS === 'object' && env.SUPER_KEYS ? env.SUPER_KEYS : JSON.parse(env.SUPER_KEYS || '{}'); } catch (e) {}
  const r = keys[await sha256(key)];
  if (!r || !Array.isArray(r.langs)) return null;
  return {name: String(r.name || '').slice(0, 40), langs: r.langs.filter(l => l === 'luo' || l === 'en' || l === 'admin')};
}

function check(d) {
  if (!d || typeof d !== 'object' || Array.isArray(d)) return 'not JSON';
  if (d.app !== 'nawiri-pamoja-contrib') return 'not from the app';
  if (d.consent !== true) return 'no consent';
  if (d.edits && (typeof d.edits !== 'object' || Array.isArray(d.edits) || Object.keys(d.edits).length > 5000)) return 'bad edits';
  if (d.added && (!Array.isArray(d.added) || d.added.length > 1000)) return 'bad words';
  if (d.audio && (typeof d.audio !== 'object' || Array.isArray(d.audio) || Object.keys(d.audio).length > 2000)) return 'bad audio';
  if (d.decisions && (!Array.isArray(d.decisions) || d.decisions.length > 5000)) return 'bad decisions';
  if (d.notes && (!Array.isArray(d.notes) || d.notes.length > 1000)) return 'bad notes';
  const n = Object.keys(d.edits || {}).length + (d.added || []).length + Object.keys(d.audio || {}).length + (d.decisions || []).length + (d.notes || []).length;
  return n ? '' : 'empty';
}

async function gh(env, path, method = 'GET', body) {
  const r = await fetch('https://api.github.com/repos/' + env.REPO + path, {method,
    headers: {'Authorization': 'Bearer ' + env.GITHUB_TOKEN, 'Accept': 'application/vnd.github+json', 'User-Agent': 'somo-inbox', 'X-GitHub-Api-Version': '2022-11-28', 'Content-Type': 'application/json'},
    body: body ? JSON.stringify(body) : undefined});
  const t = await r.text(); let j = null; try { j = JSON.parse(t); } catch (e) {}
  if (!r.ok) throw new Error('GitHub ' + method + ' ' + path + ': ' + r.status + ' ' + t.slice(0, 200));
  return j;
}

/* one new file on its own branch + a pull request (Git data API: works for files up to 100 MB) */
async function toGitHub(env, path, text, title, body) {
  const branch = 'inbox/' + path.split('/').pop().replace(/\.json$/, '');
  const head = await gh(env, '/git/ref/heads/main');
  const base = await gh(env, '/git/commits/' + head.object.sha);
  const blob = await gh(env, '/git/blobs', 'POST', {content: b64(text), encoding: 'base64'});
  const tree = await gh(env, '/git/trees', 'POST', {base_tree: base.tree.sha, tree: [{path, mode: '100644', type: 'blob', sha: blob.sha}]});
  const commit = await gh(env, '/git/commits', 'POST', {message: title, tree: tree.sha, parents: [head.object.sha]});
  await gh(env, '/git/refs', 'POST', {ref: 'refs/heads/' + branch, sha: commit.sha});
  const pr = await gh(env, '/pulls', 'POST', {title, head: branch, base: 'main', body});
  return pr.number;
}

async function archive(env, name, text) {
  if (!env.NEXTCLOUD_URL) return;
  try { await fetch(env.NEXTCLOUD_URL.replace(/\/$/, '') + '/' + name, {method: 'PUT', body: text,
    headers: {'Authorization': 'Basic ' + btoa(env.NEXTCLOUD_USER + ':' + env.NEXTCLOUD_PASS), 'Content-Type': 'application/json'}}); } catch (e) {}
}

export default {
  async fetch(req, env, ctx) {
    const origin = req.headers.get('Origin') || '';
    const allowed = (env.ALLOW_ORIGINS || 'https://somo.nawiri-pamoja.org').split(',').map(s => s.trim()).filter(Boolean);
    const cors = {'Access-Control-Allow-Origin': allowed.includes(origin) ? origin : allowed[0], 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, X-Somo-Key', 'Access-Control-Max-Age': '86400', 'Vary': 'Origin'};
    const out = (o, status = 200) => new Response(JSON.stringify(o), {status, headers: {...cors, 'Content-Type': 'application/json'}});
    const url = new URL(req.url);
    if (req.method === 'OPTIONS') return new Response(null, {status: 204, headers: cors});
    if (env.PAUSED === '1') return out({ok: false, error: 'paused'}, 503);
    if (req.method === 'GET' && url.pathname === '/whoami') {
      const role = await roleOf(req, env);
      return role ? out({ok: true, ...role}) : out({ok: false, error: 'unknown key'}, 401);
    }
    if (req.method === 'GET' && url.pathname === '/') return out({ok: true, service: 'somo-inbox'});
    if (req.method !== 'POST' || url.pathname !== '/send') return out({ok: false, error: 'not found'}, 404);
    if (origin && !allowed.includes(origin)) return out({ok: false, error: 'origin'}, 403);
    const max = (+env.MAX_MB || 12) * 1048576;
    if (+(req.headers.get('Content-Length') || 0) > max) return out({ok: false, error: 'too big'}, 413);
    const text = await req.text();
    if (text.length > max) return out({ok: false, error: 'too big'}, 413);
    let d = null; try { d = JSON.parse(text); } catch (e) {}
    const bad = check(d); if (bad) return out({ok: false, error: bad}, 400);
    const role = await roleOf(req, env);
    delete d.role;
    if (role) d.role = role; else delete d.decisions;
    d.received = new Date().toISOString();
    const dev = String(d.device || 'x').replace(/[^a-z0-9]/gi, '').slice(0, 16) || 'x';
    const stamp = d.received.replace(/[-:]/g, '').replace('T', '-').slice(0, 15);
    const name = stamp + '-' + dev + '-' + Math.random().toString(36).slice(2, 6) + '.json';
    const path = 'contributions/inbox/' + d.received.slice(0, 7) + '/' + name;
    const n = k => Array.isArray(d[k]) ? d[k].length : Object.keys(d[k] || {}).length;
    /* a role, never the name a helper typed (#170): pull requests and commits are public, senders are often children */
    const title = 'From the app: ' + (role ? 'a super-helper (' + role.langs.join('+') + ')' : 'a helper');
    const body = `Sent with the Somo app.\n\n- from: ${role ? 'a super-helper for ' + role.langs.join(', ') : 'a helper'}\n- corrections: ${n('edits')}\n- new words: ${n('added')}\n- recordings: ${n('audio')}\n- notes: ${n('notes')}\n- review answers: ${n('decisions')}\n\nChecked and merged automatically by .github/workflows/inbox.yml. Only super-helpers' work goes live without review.`;
    const json = JSON.stringify(d);
    try {
      const pr = await toGitHub(env, path, json, title, body);
      if (ctx && ctx.waitUntil) ctx.waitUntil(archive(env, name, json)); else await archive(env, name, json);
      return out({ok: true, pr, role: role ? role.langs : []});
    } catch (e) {
      return out({ok: false, error: 'could not store, please try again later'}, 502);
    }
  }
};
