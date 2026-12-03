#!/usr/bin/env python3
"""Bedtime codes: one per book, printed in the Bedtime Edition and typed at boringassbooks.com/bedtime.

tools/bedtime_codes.json is the only place codes live. The media Worker reads it straight from this repo
(cached a few minutes), so a new or changed code needs no Cloudflare edit: commit it and it works.

    python3 tools/bedtime_codes.py        give every book in index.html a code if it has none (prints new ones)

Hand-picked codes (a minor character's name) are best; a book without one gets a random readable code
like "MOLAVETU" so nothing is ever left without a code. Replace it with a hand-picked one before printing
if you like; once a book is printed, never change its code.
"""
import json, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / 'tools' / 'bedtime_codes.json'


def slug(t):
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', t.lower()))


def load():
    return json.loads(FILE.read_text(encoding='utf-8')) if FILE.exists() else {}


def save(codes):
    FILE.write_text(json.dumps(codes, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def new_code(taken):
    rnd = random.SystemRandom()
    while True:
        c = ''.join(rnd.choice('BDFGKLMNPRSTVZ') + rnd.choice('AEIOU') for _ in range(4))
        if c not in taken:
            return c


def ensure(key, codes=None):
    """Return the book's code, creating and saving one if it has none."""
    codes = load() if codes is None else codes
    if not codes.get(key):
        codes[key] = new_code({v.upper() for v in codes.values()})
        save(codes)
        print(f'new bedtime code for {key}: {codes[key]}')
    return codes[key]


def note_html(title, code):
    """The Bedtime Edition note (owner's wording A), as simple <i>/<b> markup for reportlab and EPUB."""
    t = title.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return (f'This is the Bedtime Edition of <i>{t}</i>. Your copy also comes with the whole book read aloud, '
            f'with soft background sounds and a sleep timer. To listen, go to <b>boringassbooks.com/bedtime</b> '
            f'and enter the code <b>{code}</b>.')


def books():
    s = (ROOT / 'index.html').read_text(encoding='utf-8')
    return [b['t'] for b in json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))]


if __name__ == '__main__':
    codes = load()
    before = dict(codes)
    for t in books():
        ensure(slug(t), codes)
    dup = {c for c in codes.values() if list(codes.values()).count(c) > 1}
    if dup:
        sys.exit(f'duplicate codes: {sorted(dup)}')
    print(f'ok: {len(codes)} books have bedtime codes ({len(codes) - len(before)} new)')
