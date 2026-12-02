#!/usr/bin/env python3
"""5.5 x 8.5 in paperback interior + cover wrap for every book: python3 tools/make_paperback.py [slug ...]
-> books/<slug>/<Title>-interior-kdp.pdf and <Title>-cover-kdp.pdf  (Frankenstein keeps its hand-written blurb in make_kdp.py)"""
import sys, re, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import make_kdp as K
from blurbs import BLURBS
s = open(K.ROOT / 'index.html', encoding='utf-8').read()
books = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))
for b in books:
    slug = re.sub(r'[^a-z0-9]+', '-', b['t'].lower()).strip('-')
    if len(sys.argv) > 1 and slug not in sys.argv[1:]: continue
    if slug == 'frankenstein' and len(sys.argv) == 1: continue
    if slug not in K.BOOKS:
        K.BOOKS[slug] = dict(title=b['t'], subtitle='', author=b['a'], json=slug + '.json', hook=b['h'],
                             blurb=list(BLURBS[slug]) + ['This edition sets the text for comfortable reading, with notes on the world the book came from.'])
    m = K.BOOKS[slug]
    out = K.ROOT / 'books' / slug; out.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r'[^A-Za-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', b['t']).encode('ascii', 'ignore').decode()).strip('-')
    ip = out / f'{safe}-interior-kdp.pdf'
    n = K.interior(slug, ip)
    if n % 2: n = K.interior(slug, ip, pad_to_even=True)
    K.cover(slug, n, out / f'{safe}-cover-kdp.pdf')
    print(f'{b["t"]}: {n} pages', flush=True)
