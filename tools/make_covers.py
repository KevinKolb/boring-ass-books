#!/usr/bin/env python3
"""Add title and author text to the cover artwork (same look as the Frankenstein cover).
Usage: python3 tools/make_covers.py   (reads art from tools/cover_art/, writes assets/*-cover.jpg)"""
import sys, glob
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'tools' / 'cover_art'
OUT = ROOT / 'assets'
FONT = next(iter(glob.glob('/usr/share/fonts/**/LiberationSerif-Regular.ttf', recursive=True) +
                 glob.glob('/usr/share/fonts/**/FreeSerif.ttf', recursive=True)))
CREAM = (244, 235, 214)
W, H = 1024, 1536

COVERS = [
    dict(art='dracula.png', out='dracula-cover.jpg', top=['DRACULA'], small=None, author='BRAM STOKER'),
    dict(art='pride.png', out='pride-and-prejudice-cover.jpg', top=['PRIDE AND', 'PREJUDICE'], small=None, author='JANE AUSTEN'),
    dict(art='moby.png', out='moby-dick-cover.jpg', top=['MOBY-DICK'], small=None, author='HERMAN MELVILLE'),
    dict(art='hyde.png', out='jekyll-and-hyde-cover.jpg', top=['DR JEKYLL', 'AND MR HYDE'], small='THE STRANGE CASE OF', author='ROBERT LOUIS STEVENSON'),
]

def spaced_width(d, text, font, track):
    return sum(d.textlength(c, font=font) for c in text) + track * (len(text) - 1)

def draw_spaced(d, text, cx, y, size, track_frac, max_w, fill=CREAM):
    track = size * track_frac
    while True:
        font = ImageFont.truetype(FONT, size)
        w = spaced_width(d, text, font, track)
        if w <= max_w or size < 20: break
        size -= 2; track = size * track_frac
    x = cx - w / 2
    for c in text:
        d.text((x, y), c, font=font, fill=fill)
        x += d.textlength(c, font=font) + track
    return size

def scrim(im, top_h, bottom_h):
    over = Image.new('RGBA', im.size, (0, 0, 0, 0))
    px = over.load()
    for y in range(H):
        a = 0
        if y < top_h: a = int(170 * (1 - y / top_h) ** 1.6)
        elif y > H - bottom_h: a = int(170 * ((y - (H - bottom_h)) / bottom_h) ** 1.6)
        if a:
            for x in range(W): px[x, y] = (0, 0, 0, a)
    return Image.alpha_composite(im.convert('RGBA'), over)

for c in COVERS:
    im = Image.open(ART / c['art']).convert('RGB').resize((W, H), Image.LANCZOS)
    two = len(c['top']) == 2
    im = scrim(im, 420 if two else 300, 260)
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0))
    for layer, fill in ((shadow, (0, 0, 0, 200)), (None, CREAM)):
        img = layer if layer is not None else Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        y = 52
        if c['small']:
            s = draw_spaced(d, c['small'], W / 2, y, 36, 0.28, 760, fill); y += 62
        sz = 124 if not two else 112
        for line in c['top']:
            s = draw_spaced(d, line, W / 2, y, sz, 0.1, 900, fill); y += int(s * 1.18)
        draw_spaced(d, c['author'], W / 2, H - 120, 58, 0.22, 900, fill)
        if layer is not None:
            shadow = img.filter(ImageFilter.GaussianBlur(6))
        else:
            text = img
    im = Image.alpha_composite(Image.alpha_composite(im, shadow), text).convert('RGB')
    OUT.mkdir(exist_ok=True)
    im.save(OUT / c['out'], quality=90)
    print('wrote', c['out'])
