#!/usr/bin/env python3
"""Builds index.html from src/ and the recorded answers in data/raw. Reports anything missing."""
import json, os, sys
from datetime import datetime, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan = json.load(open(os.path.join(ROOT, 'data', 'plan.json')))
raw, args, missing = {}, {}, []
RAW = os.path.join(ROOT, 'data', 'raw')
for c in plan['calls']:
    if c['id'].startswith('planable_refresh'):
        continue
    p = os.path.join(RAW, c['id'] + '.json')
    if os.path.exists(p):
        raw[c['id']] = json.load(open(p)); args[c['id']] = c['args']
    else:
        missing.append(c['id'])
for f in os.listdir(RAW):           # extra pages (e.g. planable_posts@all#100)
    k = f[:-5]
    if '#' in k and k not in raw:
        raw[k] = json.load(open(os.path.join(RAW, f)))
if 'brevo_campaigns@all' in raw:
    raw['brevo_devices@all'] = raw['brevo_campaigns@all']; args['brevo_devices@all'] = args['brevo_campaigns@all']
if missing and '--allow-missing' not in sys.argv:
    sys.exit('Missing answers: ' + ', '.join(missing))
bundle = {'generatedAt': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'presets': plan['presets'], 'raw': raw, 'args': args}
src = lambda n: open(os.path.join(ROOT, 'src', n), encoding='utf-8').read()
page = src('template.html')
data_js = 'window.__AMC_BUNDLE = ' + json.dumps(bundle, separators=(',', ':')).replace('</', '<\\/') + ';'
html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AMC Metrics Dashboard</title>
<meta name="robots" content="noindex">
<style>{src('base.css')}</style>
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
<script>{data_js}</script>
<script>{src('shim.js')}</script>
</head>
<body>
<main class="page">
{page}
<script>{src('overrides.js')}</script>
</main>
</body>
</html>
"""
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html)
print('built index.html (%d KB), %d answers%s' % (len(html) // 1024, len(raw), ', missing: ' + ', '.join(missing) if missing else ''))
