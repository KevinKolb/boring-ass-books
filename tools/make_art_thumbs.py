#!/usr/bin/env python3
"""Small JPG thumbnails of each book's original cover art (no words), for admin/covers.html.
books/<slug>/<Name>-original-art.png -> books/<slug>/<Name>-art-thumb.jpg (300 px wide).
Only makes missing thumbs (--all remakes every one, e.g. after new art replaces old). The full-size PNGs aren't on the Pages site,
so the page links them on raw.githubusercontent.com."""
import sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
made = 0
for src in sorted(ROOT.glob('books/*/*-original-art.png')):
    dst = src.with_name(src.name.replace('-original-art.png', '-art-thumb.jpg'))
    if dst.exists() and '--all' not in sys.argv:
        continue
    im = Image.open(src).convert('RGB')
    im.thumbnail((300, 450), Image.LANCZOS)
    im.save(dst, 'JPEG', quality=82, optimize=True, progressive=True)
    made += 1
# Art in covers/inbox/ for suggested books not on the site yet -> covers/waiting/<slug>.jpg,
# so the Images page can show it before the book comes in. Thumbs whose art has gone are removed.
WAIT = ROOT / 'covers' / 'waiting'
srcs = {f.stem: f for f in sorted((ROOT / 'covers' / 'inbox').glob('*')) if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp')}
for old in WAIT.glob('*.jpg'):
    if old.stem not in srcs:
        old.unlink()
for slug, src in srcs.items():
    dst = WAIT / (slug + '.jpg')
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime and '--all' not in sys.argv:
        continue
    WAIT.mkdir(exist_ok=True)
    im = Image.open(src).convert('RGB')
    im.thumbnail((300, 450), Image.LANCZOS)
    im.save(dst, 'JPEG', quality=82, optimize=True, progressive=True)
    made += 1
print('art thumbs made:', made)
