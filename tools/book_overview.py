#!/usr/bin/env python3
"""Save Kevin's own wording of a book's overview (the line under the title on the site).

python3 tools/book_overview.py <slug> "<new overview>"

Run by the "Book overview" workflow, which the Edit button on /admin/ starts.
Changes only that book's "h" in the BOOKS line of index.html.
"""
import json, re, sys
from pathlib import Path

INDEX = Path(__file__).resolve().parent.parent / 'index.html'
MAX = 400   # same limit as the box on /admin/


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    slug, text = sys.argv[1].strip(), ' '.join(sys.argv[2].split())
    if not text:
        sys.exit('Empty overview')
    if len(text) > MAX:
        sys.exit(f'Overview is {len(text)} characters, the limit is {MAX}')
    s = INDEX.read_text(encoding='utf-8')
    m = re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S)
    books = json.loads(m.group(1))
    hit = [b for b in books if b.get('cover', '').startswith(f'books/{slug}/')]
    if len(hit) != 1:
        sys.exit('No such book: ' + slug)
    if hit[0]['h'] == text:
        print('No change')
        return
    hit[0]['h'] = text
    # "<" is escaped so the text can never close the page's <script>.
    out = json.dumps(books, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    INDEX.write_text(s[:m.start(1)] + out + s[m.end(1):], encoding='utf-8')
    print('Overview saved:', slug)


if __name__ == '__main__':
    main()
