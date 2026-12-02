#!/usr/bin/env python3
"""600 x 600 Gumroad product thumbnails: python3 tools/make_gumroad_thumbs.py
For each book, the full cover (so the title and author stay visible) on a blurred, darkened copy of itself.
-> books/<slug>/<Title>-gumroad-thumb.jpg"""
import glob, os
from PIL import Image, ImageFilter, ImageEnhance
S = 600
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'books', '*', '*-cover-with-words.jpg'))):
    im = Image.open(f).convert('RGB')
    bg = im.resize((S, int(S * im.height / im.width)), Image.LANCZOS)
    top = (bg.height - S) // 2
    bg = bg.crop((0, top, S, top + S)).filter(ImageFilter.GaussianBlur(28))
    bg = ImageEnhance.Brightness(bg).enhance(0.45)
    h = 540; w = round(im.width * h / im.height)
    fg = im.resize((w, h), Image.LANCZOS)
    bg.paste(fg, ((S - w) // 2, (S - h) // 2))
    out = f.replace('-cover-with-words.jpg', '-gumroad-thumb.jpg')
    bg.save(out, quality=90, optimize=True)
    print(os.path.basename(out))
