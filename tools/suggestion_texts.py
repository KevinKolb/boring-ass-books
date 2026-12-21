#!/usr/bin/env python3
"""Book text for suggested books, so covers can be drawn from the book itself.

Kevin (2026-12-21): a suggested book's text comes in with the suggestion. For every book in
covers/pending.json (suggested, approved or rejected, all of which can get cover art) that has a
"src" text URL, this saves the opening of the book (the Project Gutenberg header and licence
left out) to covers/texts/<slug>.txt, up to LIMIT characters cut at a paragraph end: the first
several chapters of a novel, or the whole of a shorter book. cover_prompts.py then links it from
covers/new.txt (what ChatGPT reads), pending.json ("text") and the admin pages.

Texts of books that have left pending.json (brought into the site, where the full text is in
books/<slug>/read.json) are deleted.

python3 tools/suggestion_texts.py           fetch any missing texts, drop stale ones
python3 tools/suggestion_texts.py --force   fetch them all again
"""
import json, re, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COV = ROOT / 'covers'
OUT = COV / 'texts'
LIMIT = 150_000   # characters, about 25,000 words


def fetch(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'boring-ass-books-texts'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            err = e
            time.sleep(3)
    raise err


def decode(raw):
    for enc in ('utf-8', 'cp1252', 'latin-1'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass


def body(s):
    """The book itself: between Project Gutenberg's START and END lines."""
    s = s.replace('\r\n', '\n').replace('\r', '\n').lstrip('\ufeff')
    m = re.search(r'^\*{3}\s*START OF.*$', s, re.M | re.I)
    if m:
        s = s[m.end():]
    else:   # very old files: header ends with "*END*THE SMALL PRINT!..."
        m = re.search(r'^\*END\*.*$', s, re.M)
        if m:
            s = s[m.end():]
    m = re.search(r'^\*{3}\s*END OF.*$|^End of (the )?Project Gutenberg', s, re.M | re.I)
    if m:
        s = s[:m.start()]
    return s.strip() + '\n'


def opening(s):
    if len(s) <= LIMIT:
        return s, True
    cut = s.rfind('\n\n', 0, LIMIT)
    return s[:cut if cut > LIMIT // 2 else LIMIT].rstrip() + '\n', False


def main():
    force = '--force' in sys.argv
    pend = json.loads((COV / 'pending.json').read_text())
    OUT.mkdir(exist_ok=True)
    keep, failed = set(), []
    for x in pend:
        src, slug = x.get('src', ''), x['slug']
        if not src.startswith('http'):
            continue
        keep.add(slug)
        f = OUT / (slug + '.txt')
        if f.exists() and not force:
            continue
        try:
            text, whole = opening(body(decode(fetch(src))))
        except Exception as e:
            print('could not fetch', slug, src, e)
            failed.append(slug)
            continue
        head = (x['t'] + (' by ' + x['a'] if x.get('a') else '') + '\n'
                + ('Whole book' if whole else 'Opening chapters (the first ' + format(len(text), ',') + ' characters)')
                + '. Source: ' + src + '\n' + '=' * 70 + '\n\n')
        f.write_text(head + text)
        print('saved', f.relative_to(ROOT), len(text), 'characters', '(whole book)' if whole else '')
    for f in OUT.glob('*.txt'):
        if f.stem not in keep:
            f.unlink()
            print('removed', f.relative_to(ROOT))
    if failed:
        print('no text for:', ', '.join(failed))


if __name__ == '__main__':
    main()
