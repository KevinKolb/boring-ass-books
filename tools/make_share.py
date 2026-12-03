#!/usr/bin/env python3
"""Share previews for every book:  python3 tools/make_share.py   (run from the repo root)

For each book in BOOKS (index.html) this writes two files into books/<slug>/:
  share.jpg    1200 x 630 social card: the cover on its own art, title, author, year,
               the one-line description, and the site's name, tagline and address.
  index.html   a tiny share page at https://boringassbooks.com/books/<slug>/ that carries
               the Open Graph / X card tags for that book, then sends people on to the
               book popup (/#book/<slug>). Link previews can't read tags from a #hash URL,
               so this page is the link the Share button hands out.

Safe to run any time: files are only rewritten when they change. A GitHub Action
(.github/workflows/share-previews.yml) runs it on every push that adds or edits a book,
so a new book gets its share card without anyone remembering to run this.
  --check   exit 1 if any book's share files are missing or out of date (writes nothing)
  --only <slug> [<slug> ...]   just these books
"""
import glob, hashlib, html, io, json, os, random, re, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://boringassbooks.com'
FONTS = os.path.join(ROOT, 'tools', 'fonts')
W, H = 1200, 630
NAVY = (7, 11, 29)
INK = (240, 238, 250)
MUTE = (196, 199, 226)
GOLD = (242, 208, 140)
TAGLINE = 'Now you can fall asleep to them all over again.'


def slug(t):
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', t.lower()))


def year(y):
    return f'{-y} BC' if y < 0 else str(y)


def books():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))


def fraunces(size, wght=700, opsz=None):
    f = ImageFont.truetype(os.path.join(FONTS, 'Fraunces.ttf'), size)
    f.set_variation_by_axes([min(144, opsz or size), wght, 0, 0])
    return f


def inter(size, wght=400):
    f = ImageFont.truetype(os.path.join(FONTS, 'Inter.ttf'), size)
    f.set_variation_by_axes([max(14, min(32, size)), wght])
    return f


def wrap(d, text, font, width):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if cur and d.textlength(t, font=font) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def fit(d, text, make, sizes, width, max_lines):
    """Biggest size whose wrapped text fits in max_lines (and no single word overflows)."""
    for s in sizes:
        f = make(s)
        lines = wrap(d, text, f, width)
        if len(lines) <= max_lines and all(d.textlength(l, font=f) <= width for l in lines):
            return f, lines, s
    return f, lines, s


def cover_fill(im, w, h, focus_y=0.35):
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x = (im.width - w) // 2
    y = max(0, min(im.height - h, round((im.height - h) * focus_y)))
    return im.crop((x, y, x + w, y + h))


def card(b, sl):
    folder = os.path.join(ROOT, 'books', sl)
    cover = Image.open(os.path.join(ROOT, b['cover'])).convert('RGB')
    art = glob.glob(os.path.join(folder, '*-original-art.png'))
    art = Image.open(art[0]).convert('RGB') if art else cover

    # Background: the book's own art, softened and pushed into the night-sky navy.
    bg = cover_fill(art, W, H, 0.3).filter(ImageFilter.GaussianBlur(14))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(0.85)).enhance(0.6)
    shade = Image.new('L', (W, H))
    sd = ImageDraw.Draw(shade)
    for x in range(W):  # light on the cover side, deep navy under the text
        t = max(0.0, min(1.0, (x - 300) / 380))
        sd.line([(x, 0), (x, H)], fill=round(70 + 170 * t))
    bg = Image.composite(Image.new('RGB', (W, H), NAVY), bg, shade)

    # A few quiet stars over the text side (same stars every run for a given book).
    rnd = random.Random(sl)
    stars = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    st = ImageDraw.Draw(stars)
    for _ in range(34):
        x, y = rnd.randint(470, W - 10), rnd.randint(8, H - 8)
        r = rnd.choice([0.8, 1, 1, 1.3, 1.8])
        st.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, rnd.randint(35, 120)))
    bg = Image.alpha_composite(bg.convert('RGBA'), stars)

    # Warm glow behind the book, then its shadow.
    ch = 536
    cw = round(cover.width * ch / cover.height)
    cx, cy = 66, (H - ch) // 2
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - 70, cy + 40, cx + cw + 70, cy + ch - 40], fill=(242, 208, 140, 70))
    bg = Image.alpha_composite(bg, glow.filter(ImageFilter.GaussianBlur(60)))
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([cx + 10, cy + 18, cx + cw + 14, cy + ch + 14], 10, fill=(0, 0, 0, 200))
    bg = Image.alpha_composite(bg, shadow.filter(ImageFilter.GaussianBlur(18)))

    # The cover itself, with rounded corners and a hint of a spine.
    c = cover.resize((cw, ch), Image.LANCZOS).convert('RGBA')
    spine = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    sp = ImageDraw.Draw(spine)
    for x in range(16):
        a = round(110 * (1 - x / 16) ** 1.6)
        sp.line([(x, 0), (x, ch)], fill=(0, 0, 0, a))
    sp.line([(17, 0), (17, ch)], fill=(255, 255, 255, 38))
    c = Image.alpha_composite(c, spine)
    mask = Image.new('L', (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], 7, fill=255)
    bg.paste(c, (cx, cy), mask)
    ImageDraw.Draw(bg).rounded_rectangle([cx, cy, cx + cw - 1, cy + ch - 1], 7, outline=(255, 255, 255, 40), width=1)

    im = bg.convert('RGB')
    d = ImageDraw.Draw(im)
    X = cx + cw + 64
    TW = W - X - 60

    # Brand row: the moon-book logo and the name.
    logo = Image.open(os.path.join(ROOT, 'assets', 'logo.png')).convert('RGBA')
    lh = 46
    logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
    im.paste(logo, (X, 48), logo)
    d.text((X + logo.width + 14, 48 + lh / 2), 'BORING ASS BOOKS', font=inter(21, 650), fill=GOLD, anchor='lm')

    # Title (as big as it can be in up to 3 lines), then author and year.
    title_f, tl, ts = fit(d, b['t'], lambda s: fraunces(s, 700), range(76, 50, -2), TW, 2)
    if len(tl) > 2:  # long titles: three smaller lines rather than two cramped ones
        title_f, tl, ts = fit(d, b['t'], lambda s: fraunces(s, 700), range(58, 36, -2), TW, 3)
    hook_f, hl, hs = fit(d, b['h'], lambda s: inter(s, 400), range(25, 18, -1), TW, 3)
    by_f = inter(23, 500)
    lead = round(ts * 1.06)
    block = len(tl) * lead + 18 + 30 + 26 + len(hl) * round(hs * 1.42)
    top = 48 + lh + max(34, (H - 48 - lh - 96 - block) // 2)
    y = top
    for l in tl:
        d.text((X - 2, y), l, font=title_f, fill=INK, anchor='la')
        y += lead
    y += 18
    d.text((X, y), f'{b["a"]}  ·  {year(b["y"])}', font=by_f, fill=GOLD, anchor='la')
    y += 30 + 26
    d.line([(X, y - 16), (X + 56, y - 16)], fill=(242, 208, 140), width=2)
    for l in hl:
        d.text((X, y), l, font=hook_f, fill=MUTE, anchor='la')
        y += round(hs * 1.42)

    # Footer: what the site is, and where.
    d.text((X, H - 82), TAGLINE, font=fraunces(23, 500, 24), fill=INK, anchor='la')
    d.text((X, H - 46), 'Read free  ·  Print  ·  Listen  ·  boringassbooks.com', font=inter(19, 500), fill=MUTE, anchor='la')
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=88, optimize=True, progressive=True)
    return out.getvalue()


def page(b, sl, img_bytes):
    e = lambda s: html.escape(s, quote=True)
    url = f'{SITE}/books/{sl}/'
    img = f'{SITE}/books/{sl}/share.jpg?v={hashlib.sha1(img_bytes).hexdigest()[:8]}'
    title = f'{b["t"]} by {b["a"]} | Boring Ass Books'
    desc = f'{b["h"]} Read it free, print it, or fall asleep to it at Boring Ass Books.'
    alt = f'Cover of {b["t"]} by {b["a"]} ({year(b["y"])}) with the line: {b["h"]} Boring Ass Books: {TAGLINE}'
    cover = '/' + b['cover']
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<!-- Made by tools/make_share.py. Edit that script, not this file. -->
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="noindex">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.ico">
<meta property="og:type" content="book">
<meta property="og:site_name" content="Boring Ass Books">
<meta property="og:title" content="{e(b["t"])} by {e(b["a"])}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(alt)}">
<meta property="book:author" content="{e(b["a"])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@boringassbooks">
<meta name="twitter:title" content="{e(b["t"])} by {e(b["a"])}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{img}">
<meta name="twitter:image:alt" content="{e(alt)}">
<meta name="theme-color" content="#070b1d">
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#070b1d;color:#eceaf7;font:16px/1.5 system-ui,sans-serif;text-align:center}}img{{width:180px;border-radius:6px;box-shadow:0 12px 40px #000}}a{{color:#f2d08c}}</style>
<script>location.replace("/#book/{sl}")</script>
</head>
<body>
<main><img src="{e(cover)}" alt="Cover of {e(b["t"])} by {e(b["a"])}"><p><a href="/#book/{sl}">Open {e(b["t"])} at Boring Ass Books</a></p></main>
</body>
</html>
'''


def main():
    args = sys.argv[1:]
    check = '--check' in args
    only = set(args[args.index('--only') + 1:]) if '--only' in args else None
    stale = []
    for b in books():
        sl = slug(b['t'])
        if only and sl not in only:
            continue
        folder = os.path.join(ROOT, 'books', sl)
        if not os.path.isfile(os.path.join(ROOT, b['cover'])):
            print(f'skip {sl}: no cover yet ({b["cover"]})')
            continue
        img = card(b, sl)
        want = {'share.jpg': img, 'index.html': page(b, sl, img).encode('utf-8')}
        for name, data in want.items():
            p = os.path.join(folder, name)
            have = open(p, 'rb').read() if os.path.exists(p) else None
            if have == data:
                continue
            stale.append(f'books/{sl}/{name}')
            if not check:
                with open(p, 'wb') as f:
                    f.write(data)
    if check and stale:
        print('Share previews missing or out of date (run python3 tools/make_share.py):', *stale, sep='\n  ')
        sys.exit(1)
    print(f'{"would update" if check else "updated"} {len(stale)} file(s)' if stale else 'ok: every book has an up-to-date share preview')


if __name__ == '__main__':
    main()
