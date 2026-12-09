#!/usr/bin/env python3
"""Plain placeholder cover art for a new book that is waiting for Kevin's cover.
Night-sky gradient, stars and a moon, no illustration. The BOOKS entry keeps "needsCover":true
until Kevin's art replaces books/<slug>/<Name>-original-art.png.
Usage: python3 tools/make_placeholder_art.py <slug> <Name>   (e.g. the-kalevala The-Kalevala)"""
import hashlib, math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
W, H = 1024, 1536
slug, name = sys.argv[1], sys.argv[2]
r = random.Random(int(hashlib.md5(slug.encode()).hexdigest()[:8], 16))
hue = [(18, 24, 58), (40, 22, 52), (14, 40, 52), (46, 30, 24), (20, 44, 34)][r.randrange(5)]
top = tuple(max(0, c // 2) for c in hue); low = (6, 6, 12)
im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
for y in range(H):
    t = y / (H - 1); k = 1 - abs(t - .55) * 1.6
    c = tuple(int(a + (b - a) * max(0, k)) for a, b in zip(top if t < .55 else low, hue))
    d.line([(0, y), (W, y)], fill=c)
im = im.convert('RGBA'); lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
mx, my = r.randint(240, 780), r.randint(560, 820)
ld.ellipse([mx - 150, my - 150, mx + 150, my + 150], fill=(255, 230, 180, 70))
im = Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(60)))
d = ImageDraw.Draw(im, 'RGBA')
d.ellipse([mx - 56, my - 56, mx + 56, my + 56], fill=(246, 236, 210, 255))
for _ in range(260):
    x, y, s = r.randint(0, W), r.randint(0, int(H * .8)), r.choice((1, 1, 1, 2, 2, 3))
    d.ellipse([x, y, x + s, y + s], fill=(255, 250, 235, r.randint(90, 230)))
ph = r.random() * 6
hills = [(0, H)] + [(x, int(H * .8 + 40 * math.sin(x / 170 + ph) + 18 * math.sin(x / 61 + 2 * ph))) for x in range(0, W + 1, 16)] + [(W, H)]
d.polygon(hills, fill=(8, 8, 14, 255))
out = Path(__file__).resolve().parents[1] / 'books' / slug; out.mkdir(parents=True, exist_ok=True)
im.convert('RGB').save(out / f'{name}-original-art.png')
print('wrote', out / f'{name}-original-art.png')
