#!/usr/bin/env python3
"""Original procedural cover art for War and Peace, Gulliver's Travels and Les Misérables.
Writes tools/cover_art/{warpeace,gulliver,lesmis}.png; make_covers.py then adds the title text."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
W, H = 1024, 1536
OUT = Path(__file__).resolve().parent / 'cover_art'

def grad(stops):
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0); d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(c0, c1))); break
    return im

def blur(im, fn, r):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); fn(ImageDraw.Draw(lay))
    return Image.alpha_composite(im.convert('RGBA'), lay.filter(ImageFilter.GaussianBlur(r)))

def smoke(im, seed, y0, y1, col, n=26, a=(30, 70)):
    r = random.Random(seed)
    def f(d):
        for _ in range(n):
            x, y = r.randint(-200, W), r.randint(y0, y1); w = r.randint(260, 620)
            d.ellipse([x, y, x + w, y + r.randint(70, 170)], fill=col + (r.randint(*a),))
    return blur(im, f, 34)

def war_and_peace():
    r = random.Random(2600)
    im = grad([(0, (10, 12, 30)), (.45, (60, 34, 52)), (.66, (196, 92, 46)), (.7, (30, 20, 24)), (1, (10, 8, 14))])
    im = blur(im, lambda d: d.ellipse([560, 780, 980, 1120], fill=(255, 168, 70, 150)), 70)
    im = smoke(im, 1, 380, 900, (28, 24, 40)); im = smoke(im, 2, 700, 1020, (90, 50, 40), 14, (30, 60))
    d = ImageDraw.Draw(im, 'RGBA'); ink = (8, 6, 12, 255)
    # Moscow skyline on fire glow, left: onion domes and spires
    d.rectangle([0, 1010, W, H], fill=(70, 46, 54, 255))
    for yy in range(1010, H, 4): d.line([(0, yy), (W, yy)], fill=(14, 10, 18, int(255 * (yy - 1010) / (H - 1010) ** 1.0)))
    for x, h, rad in ((40, 250, 46), (190, 170, 36), (300, 330, 54), (440, 200, 40)):
        top = 1010 - h
        d.rectangle([x - rad * .55, top + rad, x + rad * .55, 1012], fill=ink)
        d.ellipse([x - rad, top - rad * .6, x + rad, top + rad * 1.35], fill=ink)
        d.polygon([(x - rad * .4, top + rad * .15), (x, top - rad * 1.9), (x + rad * .4, top + rad * .15)], fill=ink)
        d.line([(x, top - rad * 1.9), (x, top - rad * 2.5)], fill=ink, width=5); d.line([(x - 13, top - rad * 2.25), (x + 13, top - rad * 2.25)], fill=ink, width=5)
    # ranks of soldiers with bayonets, marching right across the field
    for row, (y, s, n, al) in enumerate(((1090, .55, 30, 255), (1180, .8, 20, 255), (1300, 1.15, 12, 255))):
        for i in range(n):
            x = 30 + i * (W / n) + r.randint(-14, 14); h = 150 * s
            d.rectangle([x - 12 * s, y - h * .62, x + 12 * s, y], fill=ink)                       # coat
            d.ellipse([x - 11 * s, y - h * .86, x + 11 * s, y - h * .62], fill=ink)               # head
            d.rectangle([x - 12 * s, y - h * 1.0, x + 12 * s, y - h * .84], fill=ink)             # shako
            d.line([(x + 14 * s, y - h * .5), (x + 26 * s, y - h * 1.55)], fill=ink, width=max(3, int(5 * s)))  # musket
            d.polygon([(x + 25 * s, y - h * 1.55), (x + 27 * s, y - h * 1.55), (x + 26 * s, y - h * 1.78)], fill=(190, 190, 205, 255))
    # tattered flag
    px = 770; d.line([(px, 1010), (px, 540)], fill=ink, width=8)
    d.polygon([(px, 556), (px + 150, 590), (px + 112, 640), (px + 160, 690), (px, 660)], fill=(150, 30, 34, 255))
    im = smoke(im, 3, 1000, 1200, (120, 70, 50), 10, (20, 40))
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(90):
        x, y = r.randint(0, W), r.randint(300, 1100); d.ellipse([x, y, x + 3, y + 3], fill=(255, 190, 110, r.randint(60, 200)))
    return im.convert('RGB')

def gulliver():
    r = random.Random(829)
    im = grad([(0, (8, 14, 38)), (.5, (40, 66, 104)), (.66, (150, 150, 150)), (.67, (24, 40, 36)), (1, (8, 16, 14))])
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(120):
        x, y = r.randint(0, W), r.randint(0, 780); d.ellipse([x, y, x + 3, y + 3], fill=(255, 250, 230, r.randint(80, 230)))
    im = blur(im, lambda g: g.ellipse([700, 400, 900, 600], fill=(255, 244, 210, 200)), 50)
    d = ImageDraw.Draw(im, 'RGBA'); d.ellipse([740, 440, 860, 560], fill=(255, 248, 224, 255))
    # distant sea and little ship
    d.rectangle([0, 1010, W, 1030], fill=(70, 100, 132, 255))
    sx = 150; d.polygon([(sx, 1000), (sx + 80, 1000), (sx + 66, 1016), (sx + 12, 1016)], fill=(10, 12, 20, 255))
    for mx, mh in ((sx + 22, 56), (sx + 48, 70)):
        d.line([(mx, 1000), (mx, 1000 - mh)], fill=(10, 12, 20, 255), width=3); d.polygon([(mx, 1000 - mh), (mx + 20, 996 - mh // 2), (mx, 1000 - 6)], fill=(10, 12, 20, 255))
    ink = (6, 10, 10, 255); skin = (58, 74, 78, 255)
    # rolling hill ground
    d.polygon([(0, 1030), (300, 1000), (700, 1040), (1024, 1010), (1024, H), (0, H)], fill=(30, 50, 42, 255))
    # Gulliver: a vast sleeping figure on his back, seen in profile across the lower field
    d.ellipse([60, 1090, 260, 1250], fill=skin)                                    # head
    d.ellipse([80, 1160, 130, 1190], fill=(40, 46, 44, 255))
    d.polygon([(220, 1130), (700, 1100), (860, 1150), (1000, 1180), (1000, 1290), (860, 1280), (700, 1300), (220, 1290)], fill=skin)   # body
    d.polygon([(700, 1110), (1000, 1160), (1040, 1220), (1040, 1300), (700, 1300)], fill=skin)
    d.ellipse([230, 1180, 320, 1270], fill=skin)
    d.rectangle([0, 1290, W, H], fill=(20, 34, 30, 255))
    # ropes pegged to the ground
    rope = (196, 164, 110, 210)
    for i in range(15):
        bx = 120 + i * 58 + r.randint(-10, 10); by = 1120 + abs(math.sin(i * .4)) * 80
        px = bx + r.randint(-190, 190); py = r.randint(1330, 1500)
        d.line([(bx, by), (px, py)], fill=rope, width=2); d.ellipse([px - 4, py - 3, px + 4, py + 3], fill=(120, 90, 50, 255))
    # tiny Lilliputians with ladders, a cannon and a lantern
    for _ in range(26):
        x, y = r.randint(120, 940), r.randint(1100, 1190); d.rectangle([x, y - 12, x + 4, y], fill=(235, 200, 120, 255)); d.ellipse([x - 1, y - 18, x + 5, y - 12], fill=(235, 200, 120, 255))
    for lx in (420, 640, 820):
        d.line([(lx, 1250), (lx + 40, 1130)], fill=(150, 112, 70, 255), width=4); d.line([(lx + 18, 1250), (lx + 58, 1130)], fill=(150, 112, 70, 255), width=4)
        for k in range(5): yy = 1240 - k * 22; d.line([(lx + 4 + k * 8, yy), (lx + 22 + k * 8, yy)], fill=(150, 112, 70, 255), width=3)
    im = blur(im, lambda g: [g.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(255, 200, 100, 180)) for x, y in ((380, 1100), (760, 1330), (200, 1400))], 14)
    # little town on the far right hill
    d = ImageDraw.Draw(im, 'RGBA')
    for tx in range(700, 1000, 38):
        h = r.randint(26, 70); d.rectangle([tx, 1020 - h, tx + 28, 1030], fill=(14, 14, 20, 255)); d.polygon([(tx - 3, 1020 - h), (tx + 14, 1004 - h), (tx + 31, 1020 - h)], fill=(14, 14, 20, 255))
        d.rectangle([tx + 10, 1032 - h // 2, tx + 16, 1042 - h // 2], fill=(255, 212, 120, 255))
    return smoke(im, 5, 880, 1060, (110, 120, 140), 8, (18, 36)).convert('RGB')

def les_mis():
    r = random.Random(135)
    im = grad([(0, (8, 10, 26)), (.5, (28, 36, 62)), (.72, (70, 54, 70)), (1, (10, 8, 14))])
    im = blur(im, lambda d: d.ellipse([140, 160, 380, 400], fill=(220, 230, 255, 120)), 46)
    d = ImageDraw.Draw(im, 'RGBA'); d.ellipse([200, 220, 320, 340], fill=(236, 240, 255, 255))
    im = smoke(im, 7, 380, 900, (50, 50, 72), 24, (30, 60))
    d = ImageDraw.Draw(im, 'RGBA'); ink = (6, 6, 12, 255)
    # Paris rooftops with chimneys and lit windows
    x = -20
    while x < W:
        w, h = r.randint(90, 170), r.randint(300, 520); top = 1000 - h
        d.rectangle([x, top, x + w, 1100], fill=(12, 12, 22, 255))
        d.polygon([(x - 8, top), (x + w // 2, top - r.randint(40, 90)), (x + w + 8, top)], fill=(8, 8, 16, 255))
        d.rectangle([x + w * .7, top - 70, x + w * .7 + 16, top - 20], fill=(8, 8, 16, 255))
        for wy in range(top + 34, 1060, 54):
            for wx in range(x + 16, x + w - 20, 36):
                if r.random() < .3: d.rectangle([wx, wy, wx + 12, wy + 22], fill=(246, 200, 120, 230))
        x += w + r.randint(-6, 8)
    im = blur(im, lambda g: g.rectangle([0, 960, W, 1110], fill=(255, 140, 70, 60)), 40)
    d = ImageDraw.Draw(im, 'RGBA')
    # barricade: heap of carts, chairs, paving stones and barrels
    d.polygon([(0, 1300), (0, 1150), (260, 1100), (520, 1130), (780, 1090), (1024, 1140), (1024, 1300)], fill=ink)
    d.rectangle([0, 1250, W, H], fill=ink)
    for _ in range(46):
        x, y = r.randint(-20, 980), r.randint(1090, 1280); ln = r.randint(70, 240); a = r.uniform(-.9, .9)
        d.line([(x, y), (x + ln * math.cos(a), y - ln * math.sin(a))], fill=(18, 14, 18, 255), width=r.randint(8, 20))
    for cx_ in (130, 420, 700, 910):
        d.ellipse([cx_ - 62, 1130, cx_ + 62, 1260], fill=(16, 12, 16, 255)); d.arc([cx_ - 62, 1130, cx_ + 62, 1200], 200, 340, fill=(60, 48, 40, 255), width=4)
    d.line([(560, 1110), (600, 1230)], fill=(40, 30, 26, 255), width=10); d.ellipse([480, 1190, 640, 1300], outline=(40, 30, 26, 255), width=12)  # cart wheel
    # tricolour flag, waving, on a pole atop the barricade
    px, py = 640, 1100; d.line([(px, py), (px, 480)], fill=ink, width=10); d.ellipse([px - 10, 462, px + 10, 482], fill=(210, 170, 80, 255))
    for i, col in enumerate(((22, 54, 150, 255), (240, 240, 236, 255), (206, 32, 44, 255))):
        pts_t = [(px + 8 + k * 14, 520 + i * 50 + math.sin(k / 2.3) * 26 - k * 1.2) for k in range(0, 21)]
        pts_b = [(x, y + 50) for x, y in reversed(pts_t)]
        d.polygon(pts_t + pts_b, fill=col)
    # fighters with raised arms on the heap
    for fx in (190, 360, 860):
        d.rectangle([fx - 16, 1020, fx + 16, 1110], fill=ink); d.ellipse([fx - 15, 984, fx + 15, 1018], fill=ink); d.line([(fx + 10, 1030), (fx + 46, 960)], fill=ink, width=12)
    im = smoke(im, 9, 1020, 1250, (150, 100, 80), 10, (20, 40))
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(110):
        x, y = r.randint(0, W), r.randint(300, 1200); d.ellipse([x, y, x + 3, y + 3], fill=(255, 190, 110, r.randint(50, 180)))
    return im.convert('RGB')

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for name, fn in (('warpeace', war_and_peace), ('gulliver', gulliver), ('lesmis', les_mis)):
        fn().save(OUT / f'{name}.png'); print('wrote', name)
