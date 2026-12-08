#!/usr/bin/env python3
"""Cover prompts: builds the files ChatGPT reads and the Book covers admin page uses.

  covers/prompts.json   one scene per book (slug -> t, a, scene, src, date); edit this
  covers/new.txt        what needs making now: site books with "needsCover", plus the
                        newest daily suggestions in covers/suggestions/ (last 3 days)
  covers/all.txt        every book's single-cover prompt

python3 tools/cover_prompts.py          rebuild new.txt and all.txt
python3 tools/cover_prompts.py --check  list BOOKS entries with no prompt yet (exit 1 if any)
"""
import datetime, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COV = ROOT / 'covers'
SITE = 'https://boringassbooks.com/'
RAW = 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/'


def books():
    s = (ROOT / 'index.html').read_text()
    B = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))
    for b in B:
        b['slug'] = b['cover'].split('/')[1]
    return B


def prompt(data, slug):
    p = data['books'][slug]
    return data['header'] + '\n\nBook: ' + p['t'] + ' by ' + p['a'] + '.\nScene: ' + p['scene']


def main():
    data = json.loads((COV / 'prompts.json').read_text())
    B = books()
    missing = [b for b in B if b['slug'] not in data['books']]
    if '--check' in sys.argv:
        for b in missing:
            print(b['slug'], '|', b['t'], '|', b['a'])
        sys.exit(1 if missing else 0)
    for b in missing:
        print('no prompt yet:', b['slug'])
    today = datetime.date.today()
    all_parts = ['BORING ASS BOOKS: every cover prompt (one image per book). Rules: ' + RAW + 'covers/RULES.txt\n']
    for b in B:
        if b['slug'] in data['books']:
            all_parts.append('=' * 70 + '\n' + prompt(data, b['slug']) + '\n')
    (COV / 'all.txt').write_text('\n'.join(all_parts))

    out = ['BORING ASS BOOKS: COVERS TO MAKE NOW',
           'Updated ' + today.isoformat() + '. Rules every cover follows: ' + RAW + 'covers/RULES.txt',
           'To ChatGPT: make each cover below as its own separate image, one at a time, '
           '2:3 portrait 1024x1536. Never put two covers in one image.', '']
    need = [b for b in B if b.get('needsCover') and b['slug'] in data['books']]
    out.append('PART 1: BOOKS ON THE SITE WAITING FOR A COVER (' + str(len(need)) + ')')
    if not need:
        out.append('None right now.')
    for i, b in enumerate(need, 1):
        out += ['', '--- Cover ' + str(i) + ' of ' + str(len(need)) + ' ---', prompt(data, b['slug'])]
    sug = sorted((COV / 'suggestions').glob('20??-??-??*.md'))
    out += ['', '']
    recent = [f for f in sug if (today - datetime.date.fromisoformat(f.name[:10])).days <= 3]
    if recent:
        f = recent[-1]
        m = re.search(r'```\n(.*?)```', f.read_text(), re.S)
        out.append('PART 2: NEWEST SUGGESTED BOOKS (' + f.name[:10] + '), 5 SEPARATE COVERS')
        out.append(m.group(1).strip() if m else f.read_text())
    else:
        out.append('PART 2: NEWEST SUGGESTED BOOKS: none in the last 3 days.')
    (COV / 'new.txt').write_text('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
