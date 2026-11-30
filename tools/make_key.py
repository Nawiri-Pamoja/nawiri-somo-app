#!/usr/bin/env python3
"""Makes a super-helper key.  Usage:  python3 tools/make_key.py "Achieng" luo      (roles: luo, en, admin – several with commas)

   Prints three things:
   1. the link for the super-helper (send it privately, e.g. WhatsApp; opening it once on their device saves the key)
   2. the line to add to the Worker variable SUPER_KEYS (only the fingerprint is stored there, never the key)
   3. the key itself, in case they want to type it into Helpers → "Super-helper key"
   To take a key away, delete its line from SUPER_KEYS. Keep SUPER_KEYS as one JSON object, e.g.
   {"3f2a…": {"name": "Achieng", "langs": ["luo"]}, "9c1b…": {"name": "Philipp", "langs": ["en"]}}"""
import hashlib, json, secrets, sys

APP = 'https://somo.nawiri-pamoja.org/'
if len(sys.argv) < 3: sys.exit(__doc__)
name, langs = sys.argv[1][:40], [l for l in sys.argv[2].split(',') if l in ('luo', 'en', 'admin')]
if not langs: sys.exit('roles must be luo, en and/or admin, e.g. en,admin')
key = secrets.token_urlsafe(24)
print('1. Link for %s:\n   %s#superkey=%s\n' % (name, APP, key))
print('2. Add to the variable SUPER_KEYS (Cloudflare → Worker → Settings → Variables and secrets → SUPER_KEYS → edit):')
print('   "%s": %s\n' % (hashlib.sha256(key.encode()).hexdigest(), json.dumps({'name': name, 'langs': langs}, ensure_ascii=False)))
print('3. Key: %s' % key)
