# The receiving point for “📤 Send” (Cloudflare Worker)

The app is a public web page, so it cannot hold passwords. This small Worker receives what helpers send,
checks super-helper keys, and stores each send in the repository as a pull request
(`contributions/inbox/…`). `.github/workflows/inbox.yml` then checks, tests, merges and deploys.
Cloudflare's free plan is enough. No server to look after.

## One-time setup (about 20 minutes)

1. **GitHub token** – github.com → Settings → Developer settings → *Fine-grained tokens* → Generate new token
   - Repository access: *Only select repositories* → `Nawiri-Pamoja/nawiri-somo-app`
   - Permissions: **Contents: Read and write**, **Pull requests: Read and write** (nothing else)
   - Expiration: up to a year; put a reminder in your calendar to renew it.
2. **Cloudflare** – create a free account at dash.cloudflare.com → *Compute* → *Workers & Pages* → *Create application* →
   **Start with Hello World!** (not “Continue to Pages”) → Worker name `somo-inbox` → *Deploy*.
   Cloudflare picks an address like `somo-inbox.tight-flower-ff79.workers.dev`; that is fine (only the app uses it).
   Leave “Protect with Cloudflare Access” **off**, otherwise the app cannot reach it.
   Then *Edit code* → replace everything with the content of `somo-inbox.js` → *Deploy*.
3. Worker → *Settings* → *Variables and secrets* → *Add*:
   | Name | Type | Value |
   |---|---|---|
   | `REPO` | Text | `Nawiri-Pamoja/nawiri-somo-app` |
   | `ALLOW_ORIGINS` | Text | `https://somo.nawiri-pamoja.org` |
   | `GITHUB_TOKEN` | **Secret** | the token from step 1 |
   | `SUPER_KEYS` | Text | `{}` for now, see below |

   `SUPER_KEYS` is a plain **Text** variable on purpose: it holds only fingerprints, never the keys, so it may be
   readable – and you can open it later and add a line. (A Secret cannot be read back.) Save / deploy after changes.
4. Copy the Worker's address (e.g. `https://somo-inbox.<your-name>.workers.dev`), put it into `config.json` as
   `"sendUrl"` and commit. After the deploy the app shows **📤 Send** instead of only “Save as a file”.
5. Test: open `https://somo-inbox.<your-name>.workers.dev/` – it answers `{"ok":true,"service":"somo-inbox"}`.
   Then send one correction from the app: a pull request “From the app: a helper” (or
   “… a super-helper (luo)”) appears and is merged a few minutes later. Pull requests and commits name a role, never the
   name typed in the app (#170); the file in `contributions/inbox/` keeps it.

## Super-helpers

```
python3 tools/make_key.py "Achieng" luo        # Dholuo super-helper
python3 tools/make_key.py "Philipp" en,admin   # English super-helper + admin (feedback, GitHub issues)
```
Each call prints a link (send it privately; they open it once on their device with internet and choose a PIN) and a
line for `SUPER_KEYS`. To add someone later: Worker → *Settings* → *Variables and secrets* → `SUPER_KEYS` → edit →
add the new line inside the braces, separated from the others by a comma → save.
`SUPER_KEYS` is one JSON object with all lines, e.g.
`{"3f2a…": {"name": "Achieng", "langs": ["luo"]}, "9c1b…": {"name": "Philipp", "langs": ["en", "admin"]}}`.
To make an existing key admin too, just add `"admin"` to its `langs` – no new key needed.
Only fingerprints are stored; the keys themselves are nowhere. To switch a key off, delete its line.

## When `somo-inbox.js` changes

Cloudflare does not update itself from the repository. After a change to `worker/somo-inbox.js` (v5.5: feedback
notes, v5.6: the `admin` role), open the Worker → *Edit code* → replace everything with the new file → *Deploy*. Variables stay as they are.

## Optional

- **Archive copy on Hetzner Storage Share / Nextcloud:** create an app password for a user `somo` and a folder
  `inbox`, then add `NEXTCLOUD_URL` (`https://<box>.your-storageshare.de/remote.php/dav/files/somo/inbox`),
  `NEXTCLOUD_USER` and `NEXTCLOUD_PASS` (secret). Every send is also stored there.
- **Emergency switch** against spam: there is no `PAUSED` variable until you need it. Then: *Settings* → *Variables
  and secrets* → *Add* → name `PAUSED`, type Text, value `1` → save. The app then says “Sending is paused”.
  Delete the variable (or set it to `0`) to accept sends again.
- **Size limit:** `MAX_MB` (default 12). The app splits bigger sends into parts of about 6 MB.
- Deploying from the command line instead of the dashboard: `npx wrangler deploy` in this folder (`wrangler.toml`,
  with `keep_vars = true`, so it never removes what you set in the dashboard).
- Cloudflare's yellow hint “Update your Wrangler configuration …” after changing variables only matters for
  command-line deploys. With the dashboard you can close it (×). Do not copy `SUPER_KEYS` into `wrangler.toml`.

## Repository settings that must allow this

- Settings → Actions → General → *Workflow permissions*: the workflows ask for what they need; nothing to change
  unless an organisation policy restricts it to read-only.
- If you ever add branch protection to `main` that requires reviews, the automatic merge of sends stops.

## Tests

`node test_worker.mjs` (also part of `pytest tests`). `dev_server.mjs` runs the real Worker locally with a
simulated GitHub; `tests/test_send.py` uses it for the full path: send → review → live.
