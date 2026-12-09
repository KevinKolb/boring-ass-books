#!/usr/bin/env python3
"""Cover prompts: builds the files ChatGPT reads and the Book covers admin page uses.

  covers/prompts.json   one scene per book (slug -> t, a, scene, src, date); edit this
  covers/new.txt        what needs making now, each with its SAVE AS path in covers/inbox/:
                        site books with "needsCover", then suggested books not on the site yet
  covers/existing.txt   thumbnail URLs of every finished cover (so new people don't repeat)
  covers/all.txt        every book's single-cover prompt
  covers/pending.json   suggested books (covers/suggestions/, last 14 days) not on the site yet,
                        so they have no cover: [{t, a, scene, date}], newest first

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


def slugify(t):
    import unicodedata
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def prompt(data, slug):
    p = data['books'][slug]
    return data['header'] + '\n\nBook: ' + p['t'] + ' by ' + p['a'] + '.\nScene: ' + p['scene']


def save_as(slug):
    return 'SAVE AS: covers/inbox/' + slug + '.png'


def norm(t):
    import unicodedata
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


def pending(B, today):
    """Suggested books from recent covers/suggestions/*.md that aren't in BOOKS yet."""
    have = {norm(b['t']) for b in B}
    out, seen = [], set()
    for f in sorted((COV / 'suggestions').glob('20??-??-??*.md'), reverse=True):
        date = f.name[:10]
        if (today - datetime.date.fromisoformat(date)).days > 14:
            continue
        s = f.read_text()
        authors = {}
        for m in re.finditer(r'^\d+\.\s+\*\*(.+?)\*\*(?:,| by)\s+(.+?)\s+\(', s, re.M):
            authors[norm(m.group(1))] = m.group(2).strip().rstrip(',')
        for m in re.finditer(r'Image \d of 5 \(([^)]+)\): (.*?)(?=\n\s*\n|\n```)', s, re.S):
            t = m.group(1).strip(); k = norm(t)
            if k in have or k in seen or any(k.startswith(h) or h.startswith(k) for h in have if len(h) > 8):
                continue
            seen.add(k)
            a = authors.get(k) or next((v for kk, v in authors.items() if kk.startswith(k) or k.startswith(kk)), '')
            out.append({'t': t, 'a': a, 'scene': ' '.join(m.group(2).split()), 'date': date})
    return out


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
    (COV / 'pending.json').write_text(json.dumps(pending(B, today), ensure_ascii=False, indent=1) + '\n')
    all_parts = ['BORING ASS BOOKS: every cover prompt (one image per book). Rules: ' + RAW + 'covers/RULES.txt\n']
    for b in B:
        if b['slug'] in data['books']:
            all_parts.append('=' * 70 + '\n' + prompt(data, b['slug']) + '\n')
    (COV / 'all.txt').write_text('\n'.join(all_parts))
    ex = ['BORING ASS BOOKS: EXISTING COVERS (look before drawing new people, so nobody repeats a face)',
          'Each line: title | cover with words | original art', '']
    for b in B:
        if b.get('needsCover'):
            continue
        art = b['cover'].replace('-cover-with-words.jpg', '-art-thumb.jpg')
        ex.append(b['t'] + ' | ' + RAW + b['cover'].replace('-cover-with-words.jpg', '-thumb.jpg') + ' | ' + RAW + art)
    (COV / 'existing.txt').write_text('\n'.join(ex) + '\n')

    out = ['BORING ASS BOOKS: COVERS TO MAKE NOW',
           'Updated ' + today.isoformat() + '. Rules every cover follows: ' + RAW + 'covers/RULES.txt',
           'To ChatGPT: make each cover below as its own separate image, one at a time, '
           '2:3 portrait 1024x1536. Never put two covers in one image.', '']
    need = [b for b in B if b.get('needsCover') and b['slug'] in data['books']]
    out.append('PART 1: BOOKS ON THE SITE WAITING FOR A COVER (' + str(len(need)) + ')')
    if not need:
        out.append('None right now.')
    for i, b in enumerate(need, 1):
        out += ['', '--- Cover ' + str(i) + ' of ' + str(len(need)) + ' ---', save_as(b['slug']), prompt(data, b['slug'])]
    pend = pending(B, today)
    out += ['', '', 'PART 2: SUGGESTED BOOKS NOT ON THE SITE YET (' + str(len(pend)) + ')']
    if not pend:
        out.append('None right now.')
    for i, x in enumerate(pend, 1):
        out += ['', '--- Suggested cover ' + str(i) + ' of ' + str(len(pend)) + ' (' + x['date'] + ') ---',
                save_as(slugify(x['t'])),
                data['header'] + '\n\nBook: ' + x['t'] + (' by ' + x['a'] if x['a'] else '') + '.\nScene: ' + x['scene']]
    if not need and not pend:
        out += ['', 'No new covers needed today.']
    (COV / 'new.txt').write_text('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
