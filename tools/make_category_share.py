#!/usr/bin/env python3
"""Share previews for every home page filter:  python3 tools/make_category_share.py   (run from the repo root)

Each filter pill on the home page (Christmas, Adventure, Full audio, ...) gets its own page
at https://boringassbooks.com/<name>/ (e.g. /christmas/, /science-fiction/, /full/):
  <name>/share.jpg    1200 x 630 social card: a fan of covers from that category, its name,
                      a line about it, and the site's name, tagline and address.
  <name>/index.html   the shelf's page: Open Graph / X card tags, a readable list of its books
                      (for search engines too) and a button to the home page with the filter on (/?f=<name>).
Link previews can't see ?f= (they all show the home page card), so the Share button hands out
these pages instead. Same look as the book cards (tools/make_share.py).

Safe to run any time: files are only rewritten when they change. The "Book share previews"
GitHub Action runs this too, so a new filter pill or new books in a category update by themselves.
  --check   exit 1 if any category's share files are missing or out of date (writes nothing)
  --dirs    print the folders this script owns (used by the Action's git add)
"""
import hashlib, html, io, json, os, random, re, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seo_common as seo  # noqa: E402
from make_share import ROOT, SITE, W, H, NAVY, INK, MUTE, GOLD, TAGLINE, slug, books, fraunces, inter, fit, cover_fill  # noqa: E402

MARK = 'Made by tools/make_category_share.py'

# Words for each filter: (heading on the card, title for link previews, description).
# A filter missing here still gets a page, with plain wording. No "free" anywhere (Kevin, 2026-12-07).
WORDS = {
    'full': ('Full audiobooks', 'Full audiobooks to fall asleep to',
             'Whole books, read start to finish in a slow, quiet voice. Press play and go to sleep.'),
    'christmas': ('Christmas', 'Christmas books to fall asleep to',
                  'Maybe you\u2019ll get visions of sugar-plums dancing in your head.'),
    'adventure': ('Adventure', 'Adventure books to fall asleep to',
                  'Shipwrecks, jungles and treasure maps, read so slowly you’ll be asleep before anyone gets anywhere.'),
    'children': ('Children’s books', 'Children’s books to fall asleep to',
                 'The bedtime stories you grew up with, read aloud slowly for grown-ups who still need one.'),
    'science-fiction': ('Science fiction', 'Science fiction to fall asleep to',
                        'Time machines, Martians and invisible men, read in a voice calm enough to sleep through the invasion.'),
    'classic': ('Classics', 'Classics to fall asleep to',
                'The classics you pretended to read, read aloud slowly so you can fall asleep to them all over again.'),
    'gothic': ('Gothic', 'Gothic novels to fall asleep to',
               'Crumbling castles and stormy moors, read so gently the vampires barely register.'),
    'horror': ('Horror', 'Horror to fall asleep to',
               'Monsters and ghosts, read in a voice far too sleepy to scare anyone.'),
    'fantasy': ('Fantasy', 'Fantasy books to fall asleep to',
                'Wizards, rabbit holes and talking animals, read aloud slowly to carry you off to sleep.'),
    'short': ('Short books', 'Short books to fall asleep to',
              'Books you can finish in a night. Or not, if you fall asleep first.'),
    'satire': ('Satire', 'Satire to fall asleep to',
               'Centuries-old jokes at someone’s expense, read slowly enough to put you right out.'),
    'romance': ('Romance', 'Romance novels to fall asleep to',
                'Courtships, letters and long walks, read aloud slowly in a quiet voice.'),
    'mystery': ('Mystery', 'Mysteries to fall asleep to',
                'Detectives, clues and locked rooms, read slowly. You’ll be asleep before the big reveal.'),
    'historical': ('Historical', 'Historical books to fall asleep to',
                   'History and historical novels, read aloud slowly, one dusty century at a time.'),
    'russian': ('Russian novels', 'Russian novels to fall asleep to',
                'Long Russian novels, read slowly. The patronymics alone will put you under.'),
    'philosophy': ('Philosophy', 'Philosophy to fall asleep to',
                   'Ancient wisdom and big questions, read aloud slowly so you can stop thinking about them.'),
    'psychology': ('Psychology', 'Psychology books to fall asleep to',
                   'Old books about the mind, read aloud slowly to quiet yours.'),
    'business': ('Business', 'Business books to fall asleep to',
                 'Old books about money and work, read aloud slowly. The most boring shelf in the library.'),
}


def fkey(f):  # same as fKey() in index.html
    return '' if f == 'all' else re.sub(r'\s+', '-', re.sub(r'^tag:', '', f).lower())


def filters():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    out = []
    for f, label in re.findall(r'<button class="chip" data-f="([^"]+)"[^>]*>([^<]+)</button>', s):
        if f != 'all':
            out.append((f, fkey(f), html.unescape(label)))
    return out


def recorded():
    try:
        d = json.load(open(os.path.join(ROOT, 'audio-state', 'index.json'), encoding='utf-8'))
        return {k for k, v in d.items() if isinstance(v, dict) and v.get('parts')}
    except Exception:
        return set()


def members(f):
    rec = recorded()
    out = []
    for b in books():
        sl = slug(b['t'])
        if b.get('needsCover') or not os.path.isfile(os.path.join(ROOT, b['cover'])):
            continue
        if b.get('needsAudio') and sl not in rec:  # not on the site yet
            continue
        if f == 'full':
            ok = sl in rec and not b.get('needsAudio')
        elif f.startswith('tag:'):
            ok = f[4:] in b.get('tags', [])
        else:
            ok = bool(b.get('files', {}).get(f))
        if ok:
            out.append(b)
    return out


def card(key, heading, desc, bs):
    covers = [Image.open(os.path.join(ROOT, b['cover'])).convert('RGB') for b in bs[:4]]
    if not covers:
        covers = [Image.open(os.path.join(ROOT, 'assets', 'og-image.jpg')).convert('RGB')]

    bg = cover_fill(covers[0], W, H, 0.3).filter(ImageFilter.GaussianBlur(16))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(0.85)).enhance(0.55)
    shade = Image.new('L', (W, H))
    sd = ImageDraw.Draw(shade)
    for x in range(W):
        t = max(0.0, min(1.0, (x - 380) / 360))
        sd.line([(x, 0), (x, H)], fill=round(70 + 170 * t))
    bg = Image.composite(Image.new('RGB', (W, H), NAVY), bg, shade).convert('RGBA')

    rnd = random.Random(key)
    stars = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    st = ImageDraw.Draw(stars)
    for _ in range(34):
        x, y = rnd.randint(560, W - 10), rnd.randint(8, H - 8)
        r = rnd.choice([0.8, 1, 1, 1.3, 1.8])
        st.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, rnd.randint(35, 120)))
    bg = Image.alpha_composite(bg, stars)

    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([20, 90, 520, H - 70], fill=(242, 208, 140, 70))
    bg = Image.alpha_composite(bg, glow.filter(ImageFilter.GaussianBlur(70)))

    # A fan of covers: the first book in front, the rest tilted behind it.
    n = len(covers)
    ch = 440 if n > 1 else 520
    spots = {1: [(0, 0)], 2: [(-3, 40), (9, -60)], 3: [(0, 0), (11, -100), (-11, 100)],
             4: [(0, 10), (12, -110), (-12, 120), (5, -55)]}[n]  # (tilt, sideways shift); [0] is the front book
    centre = (300, H // 2 + 6)
    for i in reversed(range(n)):  # back to front
        c = covers[i]
        cw = round(c.width * ch / c.height)
        ang, dx = spots[i]
        face = c.resize((cw, ch), Image.LANCZOS).convert('RGBA')
        mask = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], 7, fill=255)
        face.putalpha(mask)
        pad = 40
        tile = Image.new('RGBA', (cw + pad * 2, ch + pad * 2), (0, 0, 0, 0))
        sh = Image.new('RGBA', tile.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad + 8, pad + 14, pad + cw + 10, pad + ch + 12], 10, fill=(0, 0, 0, 190))
        tile = Image.alpha_composite(tile, sh.filter(ImageFilter.GaussianBlur(14)))
        tile.alpha_composite(face, (pad, pad))
        ImageDraw.Draw(tile).rounded_rectangle([pad, pad, pad + cw - 1, pad + ch - 1], 7, outline=(255, 255, 255, 40), width=1)
        tile = tile.rotate(ang, resample=Image.BICUBIC, expand=True)
        x = centre[0] + dx - tile.width // 2
        y = centre[1] - tile.height // 2
        bg.alpha_composite(tile, (x, y))

    im = bg.convert('RGB')
    d = ImageDraw.Draw(im)
    X = 590
    TW = W - X - 56

    logo = Image.open(os.path.join(ROOT, 'assets', 'logo.png')).convert('RGBA')
    lh = 46
    logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
    im.paste(logo, (X, 48), logo)
    d.text((X + logo.width + 14, 48 + lh / 2), 'BORING ASS BOOKS', font=inter(21, 650), fill=GOLD, anchor='lm')

    title_f, tl, ts = fit(d, heading, lambda s: fraunces(s, 700), range(84, 46, -2), TW, 2)
    hook_f, hl, hs = fit(d, desc, lambda s: inter(s, 400), range(26, 18, -1), TW, 4)
    sub = "Audiobooks to fall asleep to"
    sub_f = inter(22, 500)
    lead = round(ts * 1.06)
    block = len(tl) * lead + 18 + 30 + 26 + len(hl) * round(hs * 1.42)
    y = 48 + lh + max(30, (H - 48 - lh - 96 - block) // 2)
    for l in tl:
        d.text((X - 2, y), l, font=title_f, fill=INK, anchor='la')
        y += lead
    y += 18
    d.text((X, y), sub, font=sub_f, fill=GOLD, anchor='la')
    y += 30 + 26
    d.line([(X, y - 16), (X + 56, y - 16)], fill=GOLD, width=2)
    for l in hl:
        d.text((X, y), l, font=hook_f, fill=MUTE, anchor='la')
        y += round(hs * 1.42)

    d.text((X, H - 82), TAGLINE, font=fraunces(23, 500, 24), fill=INK, anchor='la')
    d.text((X, H - 46), f'boringassbooks.com/{key}', font=inter(19, 500), fill=MUTE, anchor='la')
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=88, optimize=True, progressive=True)
    return out.getvalue()


def page(key, heading, title, desc, bs, img_bytes):
    """The shelf's page: link-preview tags plus a readable list of its books (each linking to its
    book page). People who open it go straight to the home page with the filter on (/?f=<key>,
    Kevin 2026-12-13); link previews and anything without JavaScript read the page itself."""
    e = lambda s: html.escape(s, quote=True)
    url = f'{SITE}/{key}/'
    img = f'{SITE}/{key}/share.jpg?v={hashlib.sha1(img_bytes).hexdigest()[:8]}'
    go = f'/?f={key}'
    names = ', '.join(b['t'] for b in bs[:4])
    alt = f'{heading} at Boring Ass Books' + (f': covers of {names}' if names else '') + f'. {TAGLINE}'
    full = f'{title} | Boring Ass Books'
    others = ''.join(f'<li><a href="/{k}/">{e(lb)}</a></li>' for _, k, lb in seo.filters() if k != key)
    data = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': title, 'url': url, 'description': desc,
            'isPartOf': {'@type': 'WebSite', 'name': 'Boring Ass Books', 'url': SITE + '/'}, 'mainEntity': seo.item_list(bs)}
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script>location.replace("{go}"+location.hash)</script>
<meta name="viewport" content="width=device-width,initial-scale=1">
<!-- {MARK}. Edit that script, not this file. -->
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
{seo.HEAD_COMMON}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Boring Ass Books">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@boringassbooks">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{img}">
<meta name="twitter:image:alt" content="{e(alt)}">
{seo.ld(data)}
{seo.CSS}
</head>
<body>
{seo.top()}
<main class="wrap">
<div class="intro">
<p class="eyebrow">Boring Ass Books</p>
<h1>{e(title)}</h1>
<p>{e(desc)}</p>
<p class="cta"><a class="btn" href="{go}">Open the shelf in the player</a></p>
</div>
<section><h2>{len(bs)} book{"" if len(bs) == 1 else "s"}</h2>{seo.grid(bs)}</section>
<section><h2>Other shelves</h2><ul class="shelves"><li><a href="/books/">All books</a></li>{others}</ul></section>
</main>
{seo.foot()}
</body>
</html>
'''


def main():
    args = sys.argv[1:]
    fs = filters()
    if '--dirs' in args:
        print(' '.join(k for _, k, _ in fs))
        return
    check = '--check' in args
    stale = []
    for f, key, label in fs:
        folder = os.path.join(ROOT, key)
        own = os.path.join(folder, 'index.html')
        if os.path.exists(folder) and not (os.path.exists(own) and MARK in open(own, encoding='utf-8').read()):
            print(f'skip {key}: /{key}/ is already used by something else')
            continue
        heading, title, desc = WORDS.get(key, (label, f'{label} books to fall asleep to',
                                               f'{label} books read aloud slowly, in a quiet voice, so you can fall asleep.'))
        bs = members(f)
        jp = os.path.join(folder, 'share.jpg')
        img = open(jp, 'rb').read() if '--pages-only' in args and os.path.exists(jp) else card(key, heading, desc, bs)
        want = {'share.jpg': img, 'index.html': page(key, heading, title, desc, bs, img).encode('utf-8')}
        for name, data in want.items():
            p = os.path.join(folder, name)
            have = open(p, 'rb').read() if os.path.exists(p) else None
            if have == data:
                continue
            stale.append(f'{key}/{name}')
            if not check:
                os.makedirs(folder, exist_ok=True)
                with open(p, 'wb') as fh:
                    fh.write(data)
    if check and stale:
        print('Category share previews missing or out of date (run python3 tools/make_category_share.py):', *stale, sep='\n  ')
        sys.exit(1)
    print(f'{"would update" if check else "updated"} {len(stale)} file(s)' if stale else 'ok: every category has an up-to-date share preview')


if __name__ == '__main__':
    main()
