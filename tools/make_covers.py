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
    dict(art='walden.png', out='walden-cover.jpg', top=['WALDEN'], small=None, below='OR, LIFE IN THE WOODS', author='HENRY DAVID THOREAU'),
    dict(art='dracula.png', out='dracula-cover.jpg', top=['DRACULA'], small=None, author='BRAM STOKER'),
    dict(art='pride.png', out='pride-and-prejudice-cover.jpg', top=['PRIDE AND', 'PREJUDICE'], small=None, author='JANE AUSTEN'),
    dict(art='moby.png', out='moby-dick-cover.jpg', top=['MOBY-DICK'], small=None, author='HERMAN MELVILLE'),
    dict(art='hyde.png', out='jekyll-and-hyde-cover.jpg', top=['DR JEKYLL', 'AND MR HYDE'], small='THE STRANGE CASE OF', author='ROBERT LOUIS STEVENSON'),
    dict(art='wuthering.png', out='wuthering-heights-cover.jpg', top=['WUTHERING','HEIGHTS'], small=None, author='EMILY BRONTË'),
    dict(art='peter.png', out='peter-pan-cover.jpg', top=['PETER PAN'], small=None, author='J. M. BARRIE'),
    dict(art='great.png', out='great-expectations-cover.jpg', top=['GREAT','EXPECTATIONS'], small=None, author='CHARLES DICKENS'),
    dict(art='dorian.png', out='dorian-gray-cover.jpg', top=['THE PICTURE OF','DORIAN GRAY'], small=None, author='OSCAR WILDE'),
    dict(art='oz.png', out='wizard-of-oz-cover.jpg', top=['THE WONDERFUL','WIZARD OF OZ'], small=None, bottom=True, author='L. FRANK BAUM'),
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

def peter_art():
    """Original Neverland night: deep blue sky, big moon, second star, clouds, pirate ship silhouette, London rooftops."""
    import random, math
    random.seed(5)
    im = Image.new('RGB', (W, H)); px = im.load()
    for y in range(H):
        t = y / H
        c = (int(8 + 30 * t), int(16 + 44 * t), int(48 + 66 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(220):
        x, y, r = random.randint(0, W), random.randint(0, 1000), random.choice([1, 1, 2, 2, 3])
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, random.randint(80, 240)))
    mx, my = 640, 700
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([mx-300, my-300, mx+300, my+300], fill=(255, 236, 180, 90))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([mx-110, my-110, mx+110, my+110], fill=(250, 240, 205, 255))
    # second star to the right
    sx, sy = 880, 420
    for r, a in ((46, 40), (26, 90), (12, 255)):
        d.ellipse([sx-r, sy-r, sx+r, sy+r], fill=(255, 250, 220, a))
    d.polygon([(sx, sy-60), (sx+8, sy-8), (sx+60, sy), (sx+8, sy+8), (sx, sy+60), (sx-8, sy+8), (sx-60, sy), (sx-8, sy-8)], fill=(255, 252, 230, 255))
    # clouds
    cl = Image.new('RGBA', im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
    for _ in range(30):
        x, y = random.randint(-100, W), random.randint(780, 1180)
        cd.ellipse([x, y, x+random.randint(240, 520), y+random.randint(30, 70)], fill=(120, 140, 190, random.randint(40, 90)))
    im = Image.alpha_composite(im, cl.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im, 'RGBA')
    # pirate ship in front of the moon
    ink = (6, 10, 24, 255)
    bx, by = 600, 790
    d.polygon([(bx-190, by), (bx+190, by), (bx+140, by+60), (bx-140, by+60)], fill=ink)
    d.line([(bx+190, by), (bx+250, by-40)], fill=ink, width=10)
    for mxx, mh in ((bx-90, 300), (bx+10, 360), (bx+110, 290)):
        d.line([(mxx, by), (mxx, by-mh)], fill=ink, width=8)
        d.polygon([(mxx-5, by-mh+20), (mxx-70, by-mh+60), (mxx-70, by-60), (mxx-5, by-70)], fill=ink)
        d.polygon([(mxx+5, by-mh+20), (mxx+70, by-mh+60), (mxx+70, by-60), (mxx+5, by-70)], fill=ink)
    d.polygon([(bx+10, by-360), (bx+60, by-345), (bx+10, by-330)], fill=ink)
    # rooftops of London
    pts = [(0, H)]
    x = 0; y = 1250
    while x < W:
        w = random.randint(70, 150); h = random.randint(0, 80)
        pts += [(x, y - h), (x + w//2, y - h - random.randint(30, 60)), (x + w, y - h)]; x += w
    pts += [(W, H)]
    d.polygon(pts, fill=(4, 6, 14, 255))
    for cx in (140, 430, 760, 930):
        d.rectangle([cx, 1150, cx+26, 1260], fill=(4, 6, 14, 255))
    for _ in range(14):
        x, y = random.randint(20, W-40), random.randint(1290, 1380)
        d.rectangle([x, y, x+10, y+14], fill=(244, 196, 110, 220))
    return im.convert('RGB')

def great_art():
    """Original misty marsh at dusk: pale low sun, mist, tombstones, gibbet post, river, lone figure."""
    import random, math
    random.seed(3)
    im = Image.new('RGB', (W, H)); px = im.load()
    horizon = int(H * 0.68)
    for y in range(H):
        if y < horizon:
            t = y / horizon
            c = (int(40 + 150 * t ** 2), int(44 + 100 * t ** 2), int(62 + 50 * t ** 2))
        else:
            t = (y - horizon) / (H - horizon)
            c = (int(40 - 24 * t), int(40 - 22 * t), int(44 - 24 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    sx, sy = 300, horizon - 20
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([sx-260, sy-260, sx+260, sy+260], fill=(255, 210, 150, 120))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([sx-55, sy-55, sx+55, sy+55], fill=(255, 226, 180, 255))
    # river band
    d.rectangle([0, horizon, W, horizon + 40], fill=(120, 120, 130, 255))
    pts = [(0, H)]
    for x in range(0, W + 8, 8):
        pts.append((x, horizon + 40 + 18 * math.sin(x / 130) + 9 * math.sin(x / 41)))
    pts.append((W, H)); d.polygon(pts, fill=(22, 22, 26, 255))
    ink = (10, 10, 14, 255)
    # gibbet on the far shore
    gx, gy = 780, horizon + 6
    d.line([(gx, gy), (gx, gy-190)], fill=ink, width=10)
    d.line([(gx-8, gy-190), (gx-90, gy-190)], fill=ink, width=8)
    d.line([(gx, gy-140), (gx-50, gy-190)], fill=ink, width=5)
    d.line([(gx-86, gy-190), (gx-86, gy-150)], fill=ink, width=3)
    # tombstones
    for x, y, w, h in ((140, 1180, 70, 130), (260, 1230, 60, 100), (860, 1210, 80, 140), (700, 1290, 56, 90), (470, 1330, 90, 150)):
        d.rounded_rectangle([x, y, x+w, y+h], 22, fill=ink)
        d.rectangle([x, y+h//2, x+w, y+h], fill=ink)
    # lone small figure with cap
    fx, fy = 560, 1150
    d.ellipse([fx-14, fy-62, fx+14, fy-34], fill=ink)
    d.polygon([(fx-22, fy-34), (fx+22, fy-34), (fx+30, fy+70), (fx-30, fy+70)], fill=ink)
    # mist
    ml = Image.new('RGBA', im.size, (0, 0, 0, 0)); md = ImageDraw.Draw(ml)
    for _ in range(28):
        x, y = random.randint(-200, W), random.randint(horizon-90, horizon+160)
        md.ellipse([x, y, x+random.randint(300, 640), y+random.randint(30, 70)], fill=(210, 205, 200, random.randint(40, 80)))
    im = Image.alpha_composite(im, ml.filter(ImageFilter.GaussianBlur(26)))
    return im.convert('RGB')


def dorian_art():
    """Original gilded portrait: ornate gold frame holding a dark, shadowed figure, deep green wall, candle glow."""
    import random, math
    random.seed(9)
    im = Image.new('RGB', (W, H)); px = im.load()
    for y in range(H):
        for x in range(W):
            r = math.hypot(x - W/2, y - H*0.52) / 900
            px[x, y] = (int(14 + 20 * max(0, 1 - r)), int(36 + 44 * max(0, 1 - r)), int(30 + 34 * max(0, 1 - r)))
    d = ImageDraw.Draw(im, 'RGBA')
    L, T, R, B = 190, 330, 834, 1210
    for i, col in enumerate(((120, 84, 28), (196, 152, 62), (240, 206, 118), (150, 108, 40), (210, 170, 78))):
        o = i * 14
        d.rounded_rectangle([L+o-40, T+o-40, R-o+40, B-o+40], 18, outline=col + (255,), width=14)
    d.rectangle([L+34, T+34, R-34, B-34], fill=(10, 8, 8, 255))
    # canvas: dark gradient and a shadowed figure, face softly lit
    cv = Image.new('RGBA', im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cv)
    cx, cy = W // 2, 640
    cd.ellipse([cx-210, cy-210, cx+210, cy+210], fill=(150, 90, 40, 70))
    im = Image.alpha_composite(im.convert('RGBA'), cv.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.polygon([(cx-210, B-34), (cx-170, 900), (cx-70, 820), (cx+70, 820), (cx+170, 900), (cx+210, B-34)], fill=(24, 20, 22, 255))
    d.ellipse([cx-76, 560, cx+76, 760], fill=(168, 124, 96, 255))
    d.chord([cx-84, 540, cx+84, 700], 180, 360, fill=(40, 28, 20, 255))
    d.rectangle([cx-26, 740, cx+26, 830], fill=(150, 108, 84, 255))
    shade = Image.new('RGBA', im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(shade)
    sd.ellipse([cx-8, 540, cx+120, 800], fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, shade.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im, 'RGBA')
    # a creeping crack of decay across the lower canvas
    for k in range(5):
        x = cx - 150 + k * 70
        d.line([(x, B-34), (x+random.randint(-30, 30), 1020), (x+random.randint(-40, 40), 940)], fill=(90, 70, 40, 90), width=3)
    # white flower lying at the foot of the frame
    fx, fy = 300, 1275
    for a in range(0, 360, 60):
        px_, py_ = fx + 22 * math.cos(math.radians(a)), fy + 22 * math.sin(math.radians(a))
        d.ellipse([px_-16, py_-16, px_+16, py_+16], fill=(240, 236, 224, 255))
    d.ellipse([fx-9, fy-9, fx+9, fy+9], fill=(214, 170, 70, 255))
    return im.convert('RGB')

def oz_art():
    """Original Emerald City cover: twilight sky, glowing green towers, winding yellow brick road, poppies."""
    import random, math
    random.seed(21)
    im = Image.new('RGB', (W, H)); px = im.load()
    hz = int(H * 0.60)
    for y in range(H):
        if y < hz:
            t = y / hz
            c = (int(10 + 20 * t), int(40 + 90 * t), int(70 + 60 * t))
        else:
            t = (y - hz) / (H - hz)
            c = (int(30 - 14 * t), int(70 - 30 * t), int(34 - 14 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(90):
        x, y, r = random.randint(0, W), random.randint(0, hz - 120), random.choice([1, 1, 2])
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, random.randint(80, 220)))
    cx = W // 2
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([cx-380, hz-420, cx+380, hz+80], fill=(90, 255, 170, 120))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    # emerald city towers
    base = hz + 6
    for x0, w, h, spire in ((cx-250, 70, 190, 70), (cx-170, 60, 270, 90), (cx-100, 80, 340, 120), (cx-10, 20, 480, 0), (cx+20, 80, 330, 110), (cx+110, 60, 260, 90), (cx+180, 70, 190, 70)):
        col = (44, 190, 120, 255)
        d.rectangle([x0, base - h, x0 + w, base], fill=col)
        d.polygon([(x0 - 4, base - h), (x0 + w // 2, base - h - spire), (x0 + w + 4, base - h)], fill=(70, 225, 150, 255))
        for k in range(4):
            wy = base - h + 30 + k * max(30, h // 5)
            if wy < base - 20: d.rectangle([x0 + w // 2 - 5, wy, x0 + w // 2 + 5, wy + 16], fill=(255, 245, 190, 230))
    d.polygon([(cx-5, base-480), (cx+25, base-420), (cx-5, base-380)], fill=(250, 220, 90, 255))
    # fields
    d.rectangle([0, hz, W, H], fill=(26, 62, 34, 255))
    # winding yellow brick road in perspective
    pts_l, pts_r = [], []
    for i in range(0, 101):
        t = i / 100
        y = hz + 6 + (H - hz) * t ** 1.5
        wdt = 14 + 330 * t ** 1.6
        x = cx + math.sin(t * 5.2) * 160 * (1 - t) ** 0.9 + (t * 0) 
        pts_l.append((x - wdt / 2, y)); pts_r.append((x + wdt / 2, y))
    d.polygon(pts_l + pts_r[::-1], fill=(232, 190, 60, 255))
    for i in range(6, 100, 3):
        a, b = pts_l[i], pts_r[i]
        d.line([a, b], fill=(160, 112, 30, 150), width=2)
    # poppies
    for _ in range(420):
        y = random.randint(hz + 30, H - 140)
        x = random.randint(0, W)
        t = (y - hz) / (H - hz)
        i = min(100, max(0, int(100 * (t ** (1 / 1.5)))))
        if pts_l[i][0] - 20 < x < pts_r[i][0] + 20: continue
        r = 2 + int(7 * t)
        d.ellipse([x-r, y-r, x+r, y+r], fill=(220, 40, 50, 230))
    return im.convert('RGB')

for c in COVERS:
    im = (oz_art() if c['art']=='oz' else great_art() if c['art']=='great' else dorian_art() if c['art']=='dorian' else peter_art() if c['art']=='peter' else wuthering_art() if c['art']=='wuthering' else walden_art() if c['art'] is None else Image.open(ART / c['art']).convert('RGB').resize((W, H), Image.LANCZOS))
    two = len(c['top']) == 2
    im = scrim(im, 0, 560) if c.get('bottom') else scrim(im, 440 if (two or c.get('below')) else 300, 260)
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0))
    for layer, fill in ((shadow, (0, 0, 0, 200)), (None, CREAM)):
        img = layer if layer is not None else Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        y = (H - 120 - 20 - 100 * len(c['top']) - 18) if c.get('bottom') else 52
        if c['small']:
            s = draw_spaced(d, c['small'], W / 2, y, 36, 0.28, 760, fill); y += 62
        sz = 124 if not two else (92 if c.get('bottom') else 112)
        for line in c['top']:
            s = draw_spaced(d, line, W / 2, y, sz, 0.1, 900, fill); y += int(s * 1.18)
        if c.get('below'):
            draw_spaced(d, c['below'], W / 2, y + 6, 46, 0.24, 840, fill)
        draw_spaced(d, c['author'], W / 2, H - 120, 58, 0.22, 900, fill)
        if layer is not None:
            shadow = img.filter(ImageFilter.GaussianBlur(6))
        else:
            text = img
    im = Image.alpha_composite(Image.alpha_composite(im, shadow), text).convert('RGB')
    OUT.mkdir(exist_ok=True)
    im.save(OUT / c['out'], quality=90)
    print('wrote', c['out'])
