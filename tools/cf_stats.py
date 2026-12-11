#!/usr/bin/env python3
"""Pull website visitor numbers from Cloudflare Web Analytics into stats/website.json, for admin/stats.html.

  python3 tools/cf_stats.py [--out stats/website.json] [--days 30]

The site is served by GitHub Pages with DNS-only records, so Cloudflare's normal zone analytics never see
its visitors. Cloudflare Web Analytics does: a small beacon script on each page reports page views and
visits (no cookies). This reads those through Cloudflare's GraphQL Analytics API: day by day, top pages,
where visitors came from, countries, devices and browsers.

Needs repo secrets:
  CF_API_TOKEN   a Cloudflare API token with Account > Account Analytics > Read
  CF_ACCOUNT_ID  the Cloudflare account id (set in the workflow; a secret of that name overrides it)
Optional CF_SITE_TAG: only count this Web Analytics site (otherwise every site on the account).
Without the token it writes a file that says what is missing, so the page can explain.
"""
import argparse, datetime, json, os, sys, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://api.cloudflare.com/client/v4/graphql'


def gql(token, query, variables):
    req = urllib.request.Request(API, data=json.dumps({'query': query, 'variables': variables}).encode(),
                                 headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError('Cloudflare said %s: %s' % (e.code, e.read().decode()[:300]))
    if j.get('errors'):
        raise RuntimeError('; '.join(x.get('message', '') for x in j['errors'])[:400])
    return j['data']


def rum(token, acct, flt, dims, limit, order='sum_visits_DESC'):
    q = '''query($acct: String!, $f: AccountRumPageloadEventsAdaptiveGroupsFilter_InputObject, $n: Int!) {
      viewer { accounts(filter: {accountTag: $acct}) {
        rumPageloadEventsAdaptiveGroups(limit: $n, filter: $f, orderBy: [%s]) {
          count sum { visits } dimensions { %s } } } } }''' % (order, ' '.join(dims))
    rows = gql(token, q, {'acct': acct, 'f': flt, 'n': limit})['viewer']['accounts'][0]['rumPageloadEventsAdaptiveGroups']
    return [dict(r['dimensions'], views=r['count'], visits=r['sum']['visits']) for r in rows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'stats', 'website.json'))
    ap.add_argument('--days', type=int, default=30)
    a = ap.parse_args()
    now = datetime.datetime.now(datetime.timezone.utc)
    out = {'updated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'days': a.days, 'error': None,
           'daily': [], 'pages': [], 'referrers': [], 'countries': [], 'devices': [], 'browsers': []}
    token, acct = os.environ.get('CF_API_TOKEN', '').strip(), os.environ.get('CF_ACCOUNT_ID', '').strip()
    if not token or not acct:
        out['error'] = 'setup'
    else:
        start = (now - datetime.timedelta(days=a.days)).strftime('%Y-%m-%dT%H:%M:%SZ')
        flt = {'datetime_geq': start, 'datetime_leq': out['updated'], 'bot': 0}
        # The Cloudflare account also holds other sites; count only this one.
        hosts = os.environ.get('CF_HOSTS', 'boringassbooks.com,www.boringassbooks.com')
        hosts = [h.strip() for h in hosts.split(',') if h.strip()]
        if hosts:
            flt['requestHost_in'] = hosts
        if os.environ.get('CF_SITE_TAG', '').strip():
            flt['siteTag'] = os.environ['CF_SITE_TAG'].strip()
        try:
            allf = {k: v for k, v in flt.items() if k != 'requestHost_in'}
            print('hosts on the account:', [(r['requestHost'], r['visits']) for r in rum(token, acct, allf, ['requestHost'], 20)])
            out['daily'] = sorted(rum(token, acct, flt, ['date'], 1000, 'date_ASC'), key=lambda r: r['date'])
            out['pages'] = rum(token, acct, flt, ['requestPath'], 500)
            out['referrers'] = rum(token, acct, flt, ['refererHost'], 50)
            out['countries'] = rum(token, acct, flt, ['countryName'], 60)
            out['devices'] = rum(token, acct, flt, ['deviceType'], 10)
            out['browsers'] = rum(token, acct, flt, ['userAgentBrowser'], 20)
        except Exception as e:
            out['error'] = str(e)[:500]
            print('Cloudflare:', e)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('website stats: %d days, %d pages, error=%s' % (len(out['daily']), len(out['pages']), out['error']))


if __name__ == '__main__':
    main()
