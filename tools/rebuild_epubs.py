#!/usr/bin/env python3
"""Rebuild books/<slug>/<Title>.epub for every book from books/<slug>/read.json (the same text the on-site reader uses),
using epub_lib.write_epub, and update the eBook sizes in index.html.
Usage: python3 tools/rebuild_epubs.py [Title ...]   (no args = all books)"""
import sys, re, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from epub_lib import write_epub

html = (ROOT / 'index.html').read_text(encoding='utf-8')
i = html.find('const BOOKS=['); j = html.find('\n', i)
BOOKS = json.loads(html[i + len('const BOOKS='):j].rstrip(';'))
src = (ROOT / 'tools' / 'build_books.py').read_text(encoding='utf-8')
SUB = {t: s for t, s in re.findall(r"title=['\"](.+?)['\"], subtitle='(.+?)'", src)}
SUB.setdefault('Frankenstein', 'or, The Modern Prometheus')
slug = lambda t: re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')
only = set(sys.argv[1:])
for b in BOOKS:
    if only and b['t'] not in only: continue
    d = json.load(open(ROOT / 'books' / slug(b['t']) / 'read.json', encoding='utf-8'))
    out = ROOT / 'books' / slug(b['t']) / (re.sub(r'[^A-Za-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', b['t']).encode('ascii', 'ignore').decode()).strip('-') + '.epub')
    write_epub(out, b['t'], b['a'], d['items'], d.get('ctx', []), ROOT / 'books' / slug(b['t']) / (re.sub(r'[^A-Za-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', b['t']).encode('ascii', 'ignore').decode()).strip('-') + '-cover-with-words.jpg'), SUB.get(b['t']), b['h'])
    n = out.stat().st_size
    size = f'{n/1048576:.1f} MB' if n >= 1048576 else f'{round(n/1024)} KB'
    k = html.find('"t": ' + json.dumps(b['t'], ensure_ascii=False))
    m = re.compile(r'"epub": "[^"]*"').search(html, k)
    html = html[:m.start()] + f'"epub": "{size}"' + html[m.end():]
    print(b['t'], size)
open(ROOT / 'index.html', 'w', encoding='utf-8').write(html)
