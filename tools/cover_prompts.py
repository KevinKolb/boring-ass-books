#!/usr/bin/env python3
"""Cover prompts: builds the files ChatGPT reads and the Book covers admin page uses.

  covers/prompts.json   one scene per book (slug -> t, a, scene, src, date); edit this
  covers/new.txt        what needs making now, each with its SAVE AS path in covers/inbox/:
                        site books with "needsCover", then suggested books not on the site yet
  covers/existing.txt   thumbnail URLs of every finished cover (so new people don't repeat)
  covers/all.txt        every book's single-cover prompt
  covers/pending.json   suggested books (covers/suggestions/, last 30 days, plus every approved one)
                        not on the site yet: [{t, a, slug, info, pitch, scene, date, status}], newest
                        first. "art" = covers/waiting/<slug>.jpg when its cover art is already in
                        covers/inbox/ (those are left out of new.txt). status = "suggested" (waiting for Kevin on /admin/), "approved"
                        (the nightly run brings it in) or "rejected" (kept for the "Said no"
                        list on /admin/, never brought in or suggested again).
  covers/texts/<slug>.txt  opening chapters of each pending book (tools/suggestion_texts.py), linked
                        as "text" in pending.json and from new.txt so covers come from the book itself
  covers/decisions.json Kevin's Approve/Reject taps on /admin/ (tools/book_decision.py)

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


def decisions():
    f = COV / 'decisions.json'
    return json.loads(f.read_text()) if f.exists() else {}


NOSCENE = ("Pick one calm, specific scene from this book's own text, with its people and places "
           "exactly as the author describes them.")
TEXTNOTE = "Book text (read it first and take the scene and people's looks from it): "


def inbox_art(slug):
    """Art ChatGPT (or Kevin) already saved in covers/inbox/ for a book not on the site yet."""
    return next((f for e in ('png', 'jpg', 'jpeg', 'webp') for f in [COV / 'inbox' / (slug + '.' + e)] if f.exists()), None)


def pending(B, today):
    """Suggested books from covers/suggestions/*.md that aren't in BOOKS yet.
    Nothing here is on the site: a book only comes in after Kevin approves it on /admin/."""
    have = {norm(b['t']) for b in B}
    dec = decisions()
    out, seen = [], set()
    for f in sorted((COV / 'suggestions').glob('20??-??-??*.md'), reverse=True):
        date = f.name[:10]
        old = (today - datetime.date.fromisoformat(date)).days > 30
        s = f.read_text()
        scenes = {norm(m.group(1)): ' '.join(m.group(2).split())
                  for m in re.finditer(r'Image \d of \d+ \(([^)]+)\): (.*?)(?=\n\s*\n|\n```)', s, re.S)}
        # Each book: "N. **Title** by Author (year). Genre." then indented lines: the pitch, "Text: <url>".
        for m in re.finditer(r'^\d+\.\s+\*\*(.+?)\*\*(?:,| by)\s+(.+?)\s+\((.*?)\)\.?[ \t]*(.*)\n((?:[ \t]+\S.*\n?)*)', s, re.M):
            t = m.group(1).strip(); k = norm(t); slug = slugify(t)
            if norm(re.split(r'[:;(]', t)[0]) in have:   # "Kwaidan: Stories and..." is "Kwaidan" on the site
                continue
            if k in have or k in seen or any(k.startswith(h) or h.startswith(k) for h in have if len(h) > 8):
                continue
            seen.add(k)
            d = (dec.get(slug) or {}).get('d', '')
            if old and not d:
                continue
            pitch, src = [], ''
            for line in m.group(5).splitlines():
                line = line.strip()
                if re.match(r'(Text|Source):\s*\S', line):
                    src = line.split(':', 1)[1].strip()
                elif line:
                    pitch.append(line)
            g = m.group(4).strip().rstrip('.')
            out.append({'t': t, 'a': m.group(2).strip().rstrip(','), 'slug': slug,
                        'info': (m.group(3) + ('. ' + g if g else '')).strip(), 'pitch': ' '.join(pitch), 'src': src,
                        'scene': scenes.get(k) or next((v for kk, v in scenes.items() if kk.startswith(k) or k.startswith(kk)), ''),
                        'date': date, 'status': d or 'suggested'})
            if (COV / 'texts' / (slug + '.txt')).exists():
                out[-1]['text'] = 'covers/texts/' + slug + '.txt'
            if inbox_art(slug):
                out[-1]['art'] = 'covers/waiting/' + slug + '.jpg'
    # A rejected book whose suggestion file is gone still stays on the "Said no" list.
    for slug, x in dec.items():
        if x.get('d') == 'rejected' and norm(x['t']) not in seen and norm(x['t']) not in have:
            out.append({'t': x['t'], 'a': x.get('a', ''), 'slug': slug, 'info': '', 'pitch': '', 'scene': '',
                        'date': '', 'status': 'rejected'})
            if inbox_art(slug):      # e.g. a book taken down after its cover was made: don't draw it again
                out[-1]['art'] = 'covers/waiting/' + slug + '.jpg'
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
    # Suggested and approved books not on the site yet (Kevin 2026-12-17: the ChatGPT list includes suggestions).
    # Their art waits in covers/inbox/ until the book is brought in. Kevin (2026-12-18): rejected books get covers too.
    # Books whose art is already waiting in covers/inbox/ are left out, so they aren't drawn again every day.
    pend = [x for x in pending(B, today) if not x.get('art')]
    out += ['', '', 'PART 2: SUGGESTED AND REJECTED BOOKS NOT ON THE SITE YET (' + str(len(pend)) + ')']
    if not pend:
        out.append('None right now.')
    for i, x in enumerate(pend, 1):
        out += ['', '--- Suggested cover ' + str(i) + ' of ' + str(len(pend)) + (' (' + x['date'] + ')' if x['date'] else '') + ' ---',
                save_as(slugify(x['t'])),
                data['header'] + '\n\nBook: ' + x['t'] + (' by ' + x['a'] if x['a'] else '') + '.\n'
                + (TEXTNOTE + RAW + x['text'] + '\n' if x.get('text') else '')
                + 'Scene: ' + (x['scene'] or NOSCENE)]
    if not need and not pend:
        out += ['', 'No new covers needed today.']
    (COV / 'new.txt').write_text('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
