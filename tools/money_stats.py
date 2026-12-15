#!/usr/bin/env python3
"""Pulls money numbers for the admin page into stats/money.json.

Stripe (env STRIPE_STATS_KEY, a restricted key with Read on Charges and Subscriptions):
  sales   = every successful charge, all time (count and dollars, refunds taken off)
  members = subscriptions that are active or trialing
Amazon Associates has no API for commissions, so "amazon" is kept from the previous file
(type it in by hand: {"amazon": {"usd": 12.34, "as_of": "2026-12-15"}}).
With no key the script keeps the old numbers and exits quietly.
"""
import base64, json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timezone

out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'stats/money.json'
prev_path = sys.argv[sys.argv.index('--prev') + 1] if '--prev' in sys.argv else out
try:
    prev = json.load(open(prev_path))
except Exception:
    prev = {}
key = os.environ.get('STRIPE_STATS_KEY', '').strip()
data = {'updated': None, 'sales': prev.get('sales'), 'members': prev.get('members'),
        'amazon': prev.get('amazon'), 'error': None}

def stripe(path, params):
    url = 'https://api.stripe.com/v1/' + path + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'Authorization': 'Basic ' + base64.b64encode((key + ':').encode()).decode()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def every(path, params):
    after = None
    while True:
        p = dict(params, limit=100)
        if after:
            p['starting_after'] = after
        page = stripe(path, p)
        for x in page['data']:
            yield x
        if not page.get('has_more') or not page['data']:
            return
        after = page['data'][-1]['id']

if key:
    try:
        n = cents = 0
        for c in every('charges', {}):
            if c.get('status') == 'succeeded' and c.get('paid'):
                n += 1
                cents += c.get('amount', 0) - c.get('amount_refunded', 0)
        data['sales'] = {'count': n, 'usd': round(cents / 100, 2)}
        m = 0
        for st in ('active', 'trialing'):
            m += sum(1 for _ in every('subscriptions', {'status': st}))
        data['members'] = m
        data['updated'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except Exception as e:
        data['error'] = 'Stripe: ' + str(e)[:200]
else:
    data['error'] = 'no Stripe key yet'
    data['updated'] = prev.get('updated')

os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
json.dump(data, open(out, 'w'), indent=1)
print(json.dumps(data))
