#!/usr/bin/env python3
"""Put new cover art in place automatically.

Drop the plain art (no words) in covers/inbox/<slug>.png (or .jpg/.webp), where <slug> is the
book's folder name under books/ (covers/new.txt gives it for every cover). For each file whose
slug is a book in BOOKS, this:
  - saves it as books/<slug>/<Name>-original-art.png (cropped to 2:3, 1024x1536)
  - adds the title and author (tools/make_covers.py, ONLY=<art key>) -> <Name>-cover-with-words.jpg
    and <Name>-thumb.jpg
  - makes <Name>-ebook-cover-kdp.jpg, <Name>-gumroad-thumb.jpg and <Name>-art-thumb.jpg
  - rebuilds the book's EPUB download (get/<token>/<Name>.epub, it carries the cover)
  - removes "needsCover" from the book's BOOKS entry, so it publishes once it also has audio
  - deletes the inbox file
Files for books not on the site yet stay in the inbox until the book is added.
Prints the changed slugs on the last line as "APPLIED: slug slug ..." (used by the workflow).
Usage: python3 tools/apply_cover.py"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from epub_lib import write_epub

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / 'covers' / 'inbox'
W, H = 1024, 1536
SUB = dict(re.findall(r"title=['\"](.+?)['\"], subtitle='(.+?)'", (ROOT / 'tools' / 'build_books.py').read_text(encoding='utf-8')))
SUB.setdefault('Frankenstein', 'or, The Modern Prometheus')


def books():
    s = (ROOT / 'index.html').read_text(encoding='utf-8')
    return json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))


def art_key(slug):
    s = (ROOT / 'tools' / 'make_covers.py').read_text(encoding='utf-8')
    m = json.loads(re.search(r'^ART_SLUG = (\{.*\})$', s, re.M).group(1))
    return next((k for k, v in m.items() if v == slug), None)


def fit(im):
    """Centre-crop to 2:3 and resize to 1024x1536."""
    im = im.convert('RGB')
    w, h = im.size
    if w / h > W / H:
        nw = round(h * W / H); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w * H / W); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return im.resize((W, H), Image.LANCZOS)


def edit_entry(slug, fn):
    """Apply fn(entry_text) -> entry_text to one book's entry in the BOOKS line of index.html."""
    p = ROOT / 'index.html'
    s = p.read_text(encoding='utf-8')
    i = s.index('const BOOKS='); j = s.index('\n', i)
    line = s[i:j]
    k = line.index('"cover":"books/' + slug + '/') if '"cover":"books/' + slug + '/' in line else line.index('"cover": "books/' + slug + '/')
    a = line.rindex('{"t"', 0, k)
    depth, e = 0, a
    for e in range(a, len(line)):
        depth += line[e] == '{'; depth -= line[e] == '}'
        if depth == 0: break
    entry = line[a:e + 1]
    new = fn(entry)
    p.write_text(s[:i] + line[:a] + new + line[e + 1:] + s[j:], encoding='utf-8')


def drop_needs_cover(slug):
    edit_entry(slug, lambda e: re.sub(r'"needsCover":\s*true,\s*', '', re.sub(r',\s*"needsCover":\s*true', '', e)))


def set_epub_size(slug, n):
    size = f'{n/1048576:.1f} MB' if n >= 1048576 else f'{round(n/1024)} KB'
    edit_entry(slug, lambda e: re.sub(r'"epub":\s*"[^"]*"', '"epub":"' + size + '"', e, count=1))


def main():
    B = {b['cover'].split('/')[1]: b for b in books()}
    done = []
    for f in sorted(INBOX.glob('*')):
        if f.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp'):
            continue
        slug = f.stem.lower().strip()
        b = B.get(slug)
        if not b:
            print('waiting (book not on the site yet):', f.name)
            continue
        key = art_key(slug)
        if not key:
            print('no make_covers.py entry for', slug, '- left in inbox'); continue
        d = ROOT / 'books' / slug
        name = Path(b['cover']).name.replace('-cover-with-words.jpg', '')
        fit(Image.open(f)).save(d / f'{name}-original-art.png', optimize=True)
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'make_covers.py')], check=True, env={**os.environ, 'ONLY': key})
        cov = Image.open(d / f'{name}-cover-with-words.jpg').convert('RGB')
        # ebook cover: scaled to 2560 high, centre-cropped to 1600 wide
        e = cov.resize((round(cov.width * 2560 / cov.height), 2560), Image.LANCZOS)
        x = (e.width - 1600) // 2
        e.crop((x, 0, x + 1600, 2560)).save(d / f'{name}-ebook-cover-kdp.jpg', quality=92)
        # Gumroad thumb (same recipe as make_gumroad_thumbs.py)
        S = 600
        bg = cov.resize((S, int(S * cov.height / cov.width)), Image.LANCZOS)
        t = (bg.height - S) // 2
        bg = ImageEnhance.Brightness(bg.crop((0, t, S, t + S)).filter(ImageFilter.GaussianBlur(28))).enhance(0.45)
        fg = cov.resize((round(cov.width * 540 / cov.height), 540), Image.LANCZOS)
        bg.paste(fg, ((S - fg.width) // 2, (S - 540) // 2))
        bg.save(d / f'{name}-gumroad-thumb.jpg', quality=90, optimize=True)
        a = Image.open(d / f'{name}-original-art.png').convert('RGB'); a.thumbnail((300, 450), Image.LANCZOS)
        a.save(d / f'{name}-art-thumb.jpg', 'JPEG', quality=82, optimize=True, progressive=True)
        # The EPUB carries the cover: rebuild the sold copy in get/<token>/. The sold files live in the
        # private bucket, so the copy is written even when none is in the repo; the "Move eBooks to
        # private storage" workflow then copies it into the bucket and removes it from the repo.
        tok = json.load(open(ROOT / 'tools' / 'stripe_tokens.json')).get(slug)
        targets = {*(ROOT / 'get').glob(f'*/{name}.epub')} | ({ROOT / 'get' / tok / f'{name}.epub'} if tok else set())
        for g in targets:
            g.parent.mkdir(parents=True, exist_ok=True)
            rd = json.load(open(d / 'read.json', encoding='utf-8'))
            write_epub(g, b['t'], b['a'], rd['items'], rd.get('ctx', []), d / f'{name}-cover-with-words.jpg', SUB.get(b['t']), b['h'])
            set_epub_size(slug, g.stat().st_size)
        drop_needs_cover(slug)
        f.unlink()
        done.append(slug)
        print('cover applied:', slug)
    print('APPLIED:', ' '.join(done))


if __name__ == '__main__':
    main()
