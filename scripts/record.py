#!/usr/bin/env python3
"""Saves one connector answer for the snapshot.

  python3 scripts/record.py <id> <file>     (file holds the tool's answer: JSON, or Planable's wrapped text)
  python3 scripts/record.py <id> -          (read the answer from standard input)
"""
import json, sys, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw')
if len(sys.argv) != 3:
    sys.exit(__doc__)
cid, src = sys.argv[1], sys.argv[2]
text = sys.stdin.read() if src == '-' else open(src, encoding='utf-8').read()
m = re.search(r'<untrusted-data-[^>]*>([\s\S]*?)</untrusted-data-', text)
body = m.group(1) if m else text
start = min([i for i in (body.find('{'), body.find('[')) if i >= 0] or [0])
try:
    val = json.loads(body[start:].strip())
except json.JSONDecodeError:
    dec = json.JSONDecoder()
    val, _ = dec.raw_decode(body[start:].strip())
if isinstance(val, dict) and val.get('status') == 'pending':
    sys.exit('This Windsor.ai answer is still pending; wait for the finished result, then record it.')
# The page is public: never keep names or email addresses, only what the dashboard counts.
if cid.startswith('brevo_contacts') and isinstance(val, dict):
    keep = []
    for c in val.get('contacts') or []:
        at = c.get('attributes') or {}
        dom = str(c.get('email') or '').split('@')[-1].lower()
        keep.append({'id': c.get('id'), 'email': 'contact@' + dom, 'createdAt': c.get('createdAt'), 'emailBlacklisted': c.get('emailBlacklisted'),
                     'attributes': {k: at[k] for k in ('STAKEHOLDER', 'MEETUP_NIGHTS') if k in at}})
    val = {'contacts': keep, 'count': val.get('count')}
os.makedirs(RAW, exist_ok=True)
json.dump(val, open(os.path.join(RAW, cid.replace('/', '_') + '.json'), 'w'))
size = len(val.get('data') or val.get('items') or val.get('campaigns') or val.get('contacts') or []) if isinstance(val, dict) else len(val)
print('recorded', cid, '(%d rows)' % size)
