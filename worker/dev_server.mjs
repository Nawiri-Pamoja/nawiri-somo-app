// Runs the real Worker locally for tests: node worker/dev_server.mjs <repo-root> <allowed-origin> <SUPER_KEYS-json>
// GitHub is simulated: an "opened pull request" is written straight into <repo-root>/contributions/inbox/ (as if merged).
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import worker from './somo-inbox.js';
const [root, origin, keys] = process.argv.slice(2);
const env = {REPO: 'local/test', GITHUB_TOKEN: 'x', SUPER_KEYS: keys, ALLOW_ORIGINS: origin, MAX_MB: '12'};
const realFetch = globalThis.fetch; let blob = null, file = null;
globalThis.fetch = async (url, o = {}) => {
  if (!String(url).startsWith('https://api.github.com/')) return realFetch(url, o);
  const ok = j => new Response(JSON.stringify(j), {status: 200});
  if (url.endsWith('/git/blobs')) { blob = Buffer.from(JSON.parse(o.body).content, 'base64'); return ok({sha: 'b'}); }
  if (url.endsWith('/git/trees')) { file = JSON.parse(o.body).tree[0].path; return ok({sha: 't'}); }
  if (url.endsWith('/pulls')) { const p = path.join(root, file); fs.mkdirSync(path.dirname(p), {recursive: true}); fs.writeFileSync(p, blob); return ok({number: 1}); }
  if (url.includes('/git/ref/heads/main')) return ok({object: {sha: 'h'}});
  if (url.includes('/git/commits/')) return ok({tree: {sha: 't0'}});
  return ok({sha: 'x'});
};
const srv = http.createServer(async (req, res) => {
  const chunks = []; for await (const c of req) chunks.push(c);
  const body = chunks.length ? Buffer.concat(chunks) : undefined;
  const r = await worker.fetch(new Request('http://localhost' + req.url, {method: req.method, headers: req.headers, body: ['GET', 'HEAD'].includes(req.method) ? undefined : body}), env, {waitUntil() {}});
  res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(Buffer.from(await r.arrayBuffer()));
});
srv.listen(0, '127.0.0.1', () => console.log('PORT ' + srv.address().port));
