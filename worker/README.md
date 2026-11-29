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
2. **Cloudflare** – create a free account at dash.cloudflare.com → *Workers & Pages* → *Create* → *Worker* →
   name it `somo-inbox` → *Deploy* → *Edit code* → replace everything with the content of `somo-inbox.js` → *Deploy*.
3. Worker → *Settings* → *Variables and secrets*:
   | Name | Type | Value |
   |---|---|---|
   | `REPO` | Text | `Nawiri-Pamoja/nawiri-somo-app` |
   | `ALLOW_ORIGINS` | Text | `https://somo.nawiri-pamoja.org` |
   | `GITHUB_TOKEN` | Secret | the token from step 1 |
   | `SUPER_KEYS` | Secret | `{}` for now, see below |
4. Copy the Worker's address (e.g. `https://somo-inbox.<your-name>.workers.dev`), put it into `config.json` as
   `"sendUrl"` and commit. After the deploy the app shows **📤 Send** instead of only “Save as a file”.
5. Test: open `https://somo-inbox.<your-name>.workers.dev/` – it answers `{"ok":true,"service":"somo-inbox"}`.
   Then send one correction from the app: a pull request “From the app: …” appears and is merged a few minutes later.

## Super-helpers

```
python3 tools/make_key.py "Achieng" luo        # Dholuo super-helper
python3 tools/make_key.py "Philipp" en         # English super-helper
```
Each call prints a link (send it privately; opening it once on their device is enough) and a line for `SUPER_KEYS`.
`SUPER_KEYS` is one JSON object with all lines, e.g.
`{"3f2a…": {"name": "Achieng", "langs": ["luo"]}, "9c1b…": {"name": "Philipp", "langs": ["en"]}}`.
Only fingerprints are stored; the keys themselves are nowhere. To switch a key off, delete its line.

## Optional

- **Archive copy on Hetzner Storage Share / Nextcloud:** create an app password for a user `somo` and a folder
  `inbox`, then add `NEXTCLOUD_URL` (`https://<box>.your-storageshare.de/remote.php/dav/files/somo/inbox`),
  `NEXTCLOUD_USER` and `NEXTCLOUD_PASS` (secret). Every send is also stored there.
- **Emergency switch** against spam: variable `PAUSED` = `1`. The app then says “Sending is paused”.
- **Size limit:** `MAX_MB` (default 12). The app splits bigger sends into parts of about 6 MB.
- Deploying from the command line instead of the dashboard: `npx wrangler deploy` in this folder (`wrangler.toml`).

## Repository settings that must allow this

- Settings → Actions → General → *Workflow permissions*: the workflows ask for what they need; nothing to change
  unless an organisation policy restricts it to read-only.
- If you ever add branch protection to `main` that requires reviews, the automatic merge of sends stops.

## Tests

`node test_worker.mjs` (also part of `pytest tests`). `dev_server.mjs` runs the real Worker locally with a
simulated GitHub; `tests/test_send.py` uses it for the full path: send → review → live.
