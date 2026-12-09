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
print('art thumbs made:', made)
