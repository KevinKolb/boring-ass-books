#!/usr/bin/env python3
"""Move the sold eBook files (PDF + EPUB) out of the public repo into the private R2 bucket.

For every book, the file sold is get/<token>/<Name>.pdf|.epub (it carries the Bedtime Edition page and
the cover); a books/<slug>/<Name>.pdf|.epub copy is used only when there is no get/ copy yet.
Each file is copied into R2 by the media Worker (POST /ebooks/import, which fetches it from GitHub at
this commit), then removed from the repo with `git rm`. Buyers download from the Worker instead
(see /mybooks/). The KDP print files (*-kdp.pdf) stay.

Run by the "Move eBooks to private storage" workflow. Usage: python3 tools/move_ebooks.py <commit sha>
Exits 0 without changes while the Worker is still the old one (no /ebooks/import yet)."""
import json, os, re, subprocess, sys, unicodedata, urllib.request, urllib.parse, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
WORKER = os.environ.get('WORKER', 'https://media.boringassbooks.com')
sha = sys.argv[1]
html = open('index.html', encoding='utf-8').read()
BOOKS = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', html, re.S).group(1))
tok = json.load(open('tools/stripe_tokens.json'))
slug = lambda t: re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')
safe = lambda t: re.sub(r'[^A-Za-z0-9]+', '-', unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()).strip('-')


def imp(sl, path):
    q = urllib.parse.urlencode({'slug': sl, 'path': path, 'sha': sha})
    req = urllib.request.Request(f'{WORKER}/ebooks/import?{q}', method='POST', data=b'', headers={'user-agent': 'bab-move-ebooks'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try: body = json.load(e)
        except Exception: body = {}
        return e.code, body


moved, removed = 0, []
for b in BOOKS:
    sl, nm = slug(b['t']), safe(b['t'])
    if sl not in tok: continue
    for ext in ('pdf', 'epub'):
        g, bk = f'get/{tok[sl]}/{nm}.{ext}', f'books/{sl}/{nm}.{ext}'
        src = g if os.path.exists(g) else bk if os.path.exists(bk) else None
        if not src: continue
        st, body = imp(sl, src)
        if st == 404 and body.get('error') == 'not found':
            print('The media Worker has no /ebooks/import yet (not redeployed). Nothing moved.'); sys.exit(0)
        if st != 200:
            print('FAILED', src, st, body); continue
        moved += 1
        for p in (g, bk):
            if os.path.exists(p): removed.append(p)
        print('moved', src, body.get('size'))
if removed:
    subprocess.run(['git', 'rm', '-q', '--', *removed], check=True)
print(f'{moved} files copied to private storage, {len(removed)} removed from the repo')
