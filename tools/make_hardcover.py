#!/usr/bin/env python3
"""6 x 9 in interior PDFs (for hardcover) for every book: python3 tools/make_hardcover.py [slug ...]  -> books/<slug>/<Title>-6x9-kdp.pdf"""
import sys, re, json
from pathlib import Path
from reportlab.lib.units import inch
sys.path.insert(0, str(Path(__file__).parent))
import make_kdp as K
K.TRIM_W, K.TRIM_H = 6 * inch, 9 * inch
K.INSIDE, K.OUTSIDE, K.TOP, K.BOTTOM = 0.85 * inch, 0.65 * inch, 0.8 * inch, 0.85 * inch
K.body.fontSize, K.body.leading = 11.6, 15.2
K.first.fontSize, K.first.leading = 11.6, 15.2
s = open(K.ROOT / 'index.html', encoding='utf-8').read()
books = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))
for b in books:
    slug = re.sub(r'[^a-z0-9]+', '-', b['t'].lower()).strip('-')
    if len(sys.argv) > 1 and slug not in sys.argv[1:]: continue
    sub = K.BOOKS.get(slug, {}).get('subtitle', '')
    K.BOOKS[slug] = dict(title=b['t'], subtitle=sub, author=b['a'], json=slug + '.json')
    safe = re.sub(r'[^A-Za-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', b['t']).encode('ascii', 'ignore').decode()).strip('-')
    out = K.ROOT / 'books' / slug; out.mkdir(parents=True, exist_ok=True)
    f = out / f'{safe}-6x9-kdp.pdf'
    n = K.interior(slug, f)
    if n % 2: n = K.interior(slug, f, pad_to_even=True)
    print(f'{b["t"]}: {n} pages', 'WARNING under 75 pages (hardcover minimum)' if n < 75 else '', flush=True)
