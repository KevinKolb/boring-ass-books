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
    dict(art='walden.png', out='walden-cover.jpg', top=['WALDEN'], small='OR, LIFE IN THE WOODS', author='HENRY DAVID THOREAU'),
    dict(art='dracula.png', out='dracula-cover.jpg', top=['DRACULA'], small=None, author='BRAM STOKER'),
    dict(art='pride.png', out='pride-and-prejudice-cover.jpg', top=['PRIDE AND', 'PREJUDICE'], small=None, author='JANE AUSTEN'),
    dict(art='moby.png', out='moby-dick-cover.jpg', top=['MOBY-DICK'], small=None, author='HERMAN MELVILLE'),
    dict(art='hyde.png', out='jekyll-and-hyde-cover.jpg', top=['DR JEKYLL', 'AND MR HYDE'], small='THE STRANGE CASE OF', author='ROBERT LOUIS STEVENSON'),
    dict(art='wuthering', out='wuthering-heights-cover.jpg', top=['WUTHERING','HEIGHTS'], small=None, author='EMILY BRONTË'),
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


def walden_art():
    """Original night-pond artwork (no source image): deep green-blue sky, moon, pines, still water."""
    import random
    random.seed(7)
    im = Image.new('RGB', (W, H))
    px = im.load()
    horizon = int(H * 0.62)
    for y in range(H):
        if y < horizon:
            t = y / horizon
            c = (int(10 + 26 * t), int(22 + 52 * t), int(40 + 44 * t))
        else:
            t = (y - horizon) / (H - horizon)
            c = (int(22 - 10 * t), int(46 - 20 * t), int(60 - 24 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(140):
        x, y, r = random.randint(0, W), random.randint(0, horizon - 60), random.choice([1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, random.randint(90, 230)))
    mx, my, mr = 700, 470, 78
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([mx - 230, my - 230, mx + 230, my + 230], fill=(255, 235, 180, 70))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(247, 236, 200, 255))
    # far tree line and pines
    pts = [(0, horizon)]
    x = 0
    while x < W:
        h = random.randint(40, 95); pts += [(x + 12, horizon - h), (x + 26, horizon)]; x += 26
    d.polygon(pts + [(W, horizon)], fill=(8, 20, 24, 255))
    for px0, ph in ((90, 330), (210, 250), (860, 360), (960, 270)):
        for k in range(7):
            w = 30 + k * 16; yy = horizon - ph + k * (ph // 7)
            d.polygon([(px0, yy - 38), (px0 - w, yy + ph // 7), (px0 + w, yy + ph // 7)], fill=(5, 14, 17, 255))
        d.rectangle([px0 - 5, horizon - 40, px0 + 5, horizon + 6], fill=(5, 14, 17, 255))
    # water reflection of the moon and ripples
    for i in range(26):
        yy = horizon + 18 + i * 17
        if yy > H - 210: break
        ww = max(10, int(150 * (1 - i / 30)) + random.randint(-14, 14))
        d.rounded_rectangle([mx - ww, yy, mx + ww, yy + 4], 2, fill=(247, 236, 200, max(20, 150 - i * 6)))
    for i in range(16):
        yy = horizon + 30 + i * 50 + random.randint(-8, 8)
        if yy > H - 210: continue
        xx = random.randint(40, W - 240)
        d.rounded_rectangle([xx, yy, xx + random.randint(90, 230), yy + 2], 1, fill=(160, 200, 205, 36))
    return im.convert('RGB')

def wuthering_art():
    """Original moor artwork: stormy dark sky, pale moon behind cloud, heather hills, lone house with one lit window."""
    import random
    random.seed(11)
    im = Image.new('RGB', (W, H))
    px = im.load()
    horizon = int(H * 0.66)
    for y in range(H):
        t = min(1, y / horizon)
        c = (int(18 + 40 * t), int(20 + 38 * t), int(34 + 46 * t)) if y < horizon else (int(18 - 6 * ((y-horizon)/(H-horizon))), int(16 - 4 * ((y-horizon)/(H-horizon))), int(22 - 6 * ((y-horizon)/(H-horizon))))
        for x in range(W): px[x, y] = c
    mx, my = 640, 520
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([mx-260, my-260, mx+260, my+260], fill=(210, 215, 235, 80))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([mx-70, my-70, mx+70, my+70], fill=(236, 236, 242, 255))
    clouds = Image.new('RGBA', im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(clouds)
    for _ in range(46):
        x, y = random.randint(-100, W), random.randint(300, 760)
        w, h = random.randint(260, 560), random.randint(26, 60)
        cd.ellipse([x, y, x+w, y+h], fill=(14, 15, 26, random.randint(120, 200)))
    im = Image.alpha_composite(im, clouds.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(im, 'RGBA')
    # rolling hills (far to near)
    for base, amp, col in ((horizon-40, 50, (24, 22, 36)), (horizon+10, 70, (15, 14, 24)), (horizon+120, 90, (9, 9, 15))):
        pts = [(0, H)]
        ph = random.random() * 6
        import math
        for x in range(0, W + 8, 8):
            pts.append((x, base - amp * (0.5 + 0.5 * math.sin(x / 190 + ph)) - amp * 0.3 * math.sin(x / 61 + ph * 2)))
        pts.append((W, H))
        d.polygon(pts, fill=col + (255,))
    # house on the far ridge
    hx, hy = 300, horizon - 62
    d.polygon([(hx-70, hy+62), (hx-70, hy), (hx, hy-48), (hx+70, hy), (hx+70, hy+62)], fill=(6, 6, 11, 255))
    d.rectangle([hx+36, hy-52, hx+52, hy-8], fill=(6, 6, 11, 255))
    d.rectangle([hx-14, hy+14, hx+6, hy+36], fill=(244, 190, 96, 255))
    wg = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(wg).ellipse([hx-60, hy-20, hx+50, hy+70], fill=(244, 190, 96, 70))
    im = Image.alpha_composite(im, wg.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im, 'RGBA')
    # bent lone tree
    d.line([(840, H-300), (850, H-420), (810, H-520)], fill=(4, 4, 8, 255), width=16)
    for a, b in (((850, H-420), (930, H-480)), ((830, H-480), (760, H-540)), ((820, H-520), (880, H-590))):
        d.line([a, b], fill=(4, 4, 8, 255), width=8)
    # heather specks
    for _ in range(900):
        x, y = random.randint(0, W), random.randint(horizon+40, H-120)
        d.ellipse([x, y, x+3, y+2], fill=(90, 60, 110, random.randint(40, 110)))
    return im.convert('RGB')

for c in COVERS:
    im = (wuthering_art() if c['art']=='wuthering' else walden_art() if c['art'] is None else Image.open(ART / c['art']).convert('RGB').resize((W, H), Image.LANCZOS))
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
