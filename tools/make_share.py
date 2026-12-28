#!/usr/bin/env python3
"""Share previews for every book:  python3 tools/make_share.py   (run from the repo root)

For each book in BOOKS (index.html) this writes two files into books/<slug>/:
  share.jpg    1200 x 630 social card: the cover on its own art, title, author, year,
               the one-line description, and the site's name, tagline and address.
  index.html   the book's page at https://boringassbooks.com/books/<slug>/: Open Graph / X card
               tags for link previews, plus a full page people can use: a copy of the book's popup
               whose buttons open the player and reader on the home page. Link previews and search
               engines can't read a #hash URL, so this page is the link the Share button hands out
               and what Google lists.

Safe to run any time: files are only rewritten when they change. A GitHub Action
(.github/workflows/share-previews.yml) runs it on every push that adds or edits a book,
so a new book gets its share card without anyone remembering to run this.
  --check   exit 1 if any book's share files are missing or out of date (writes nothing)
  --only <slug> [<slug> ...]   just these books
  --pages-only   keep each share.jpg as it is and only rewrite the pages
Published books get a real page (cover, description, chapters, related books, schema.org data)
so search engines and AI assistants can find them; see tools/seo_common.py and tools/make_seo.py.
"""
import glob, hashlib, html, io, json, os, random, re, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seo_common as seo  # noqa: E402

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


_SNAPS = None


def snapshots():
    """Each book's popup as the home page draws it (tools/snap_popups.py saves them)."""
    global _SNAPS
    if _SNAPS is None:
        f = os.path.join(ROOT, 'tools', 'popup-snapshots.json')
        _SNAPS = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    return _SNAPS


def site_css():
    """The home page's own stylesheet, so a book page looks like the popup and follows its changes.
    On a book page the popup is the page itself (<main id="dlg">), not a dialog."""
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return re.search(r'<style>(.*?)</style>', s, re.S).group(1).replace('dialog#dlg', '#dlg')


# Where each popup button goes from a book page. Listen and Read have their own address; any other
# button (say "Other ways to read") opens the home page with ?do=<button>, which presses it there.
ACT_TO = {'listenfull': 'listen', 'listen': 'listen', 'sample': 'listen', 'read': 'read'}


def popup_html(snap, sl):
    """A saved popup made fit for a page at /books/<slug>/: links work without the home page's script."""
    h = re.sub(r'\s+onerror="[^"]*"', '', snap)
    h = re.sub(r'\b(src|href)="(?!https?:|/|#|mailto:|data:)', r'\1="/', h)

    def fix(m):
        tag = m.group(0)
        act = re.search(r'data-act="([^"]*)"', tag)
        if act and 'href="#"' in tag:
            tag = tag.replace('href="#"', f'href="{act_url(act.group(1), sl)}"').replace(' role="button"', '')
        elif act and act.group(1) == 'ytways':  # a plain YouTube link without the script; the same menu as the popup here
            tag = re.sub(r'href="[^"]*"', f'href="{act_url("ytways", sl)}"', tag).replace(' role="button"', '')
        return tag
    h = re.sub(r'(<a class="wk [^>]*>)W</a>', r'\1</a>', h)  # drawn by CSS, so the heading reads "Frankenstein", not "FrankensteinW"
    h = re.sub(r'<h2 id="dtitle">(.*?)</h2>', r'<h1 id="dtitle">\1</h1>', h, count=1, flags=re.S)
    return re.sub(r'<a\b[^>]*>', fix, h)


def analytics():
    """The home page's visitor counter: people stay on book pages, so their visits have to count here."""
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = re.search(r"<script[^>]*static\.cloudflareinsights\.com[^>]*></script>", s)
    return m.group(0) if m else ''


def act_url(act, sl):
    return f'/#{ACT_TO[act]}/{sl}' if act in ACT_TO else f'/?do={act}#book/{sl}'


POPUP_CSS = """#dlg{position:relative;inset:auto;display:block;margin:8px auto 40px;max-height:none;overflow:visible;z-index:1}
@media(max-width:700px){#dlg{margin:0;height:auto;max-height:none}}
.bnav{display:flex;align-items:center;justify-content:space-between;width:min(900px,calc(100vw - 48px));height:64px;margin:0 auto}
.bnav a{color:var(--mute);text-decoration:none;font-size:.92rem;padding:10px 0}.bnav a:hover{color:var(--ink)}
.bnav .bhome{display:flex;align-items:center;gap:10px;color:var(--ink);font-weight:600;font-size:1rem}.bnav b{color:var(--gold);font-weight:600}.bnav img{height:30px;width:auto}
@media(max-width:700px){.bnav{width:auto;padding:0 18px}}
a.wk:empty::before{content:"W"}
.dhead h1{font:700 2.3rem/1.1 Fraunces,Georgia,serif;letter-spacing:normal;margin:0 0 8px;color:#fff6e0}
@media(max-width:700px){.dhead{padding-right:18px}.dhead h1{font-size:1.5rem}}
.bx{padding:8px 36px 30px;color:#cfd3dc}
.bx section{padding:22px 0 6px;border-top:1px solid var(--line);margin-top:16px}
.bx h2{font:700 1.35rem/1.2 Fraunces,Georgia,serif;margin:0 0 12px;color:#fff6e0}
.bx .ch{columns:2 240px;column-gap:32px;padding-left:22px;margin:0}.bx .ch li{break-inside:avoid;margin:3px 0}.bx .ch span{color:var(--mute);font-size:.85rem;margin-left:6px}
.bx .shelf{color:var(--mute);font-size:.92rem;margin:16px 0 0}.bx .shelf a{color:var(--gold);margin-right:10px}
.bx .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px;list-style:none;padding:0;margin:0}
.bx .grid a{display:flex;gap:14px;padding:12px;border:1px solid var(--line);border-radius:14px;background:rgba(255,255,255,.04);text-decoration:none;color:var(--ink);height:100%}
.bx .grid img{width:60px;height:90px;object-fit:cover;border-radius:4px;flex:none}
.bx .grid b{display:block;font-family:Fraunces,Georgia,serif;font-size:1.02rem;line-height:1.2}
.bx .grid small{display:block;color:var(--gold);margin:3px 0}.bx .grid p{margin:0;color:var(--mute);font-size:.84rem;line-height:1.4}
.bx .about{color:var(--mute);font-size:.85rem}
@media(max-width:700px){.bx{padding:6px 18px 28px}}"""

# The little that a book page does itself: Share, taps anywhere on a Listen/Read card, and any popup
# button that isn't a link (pressed on the home page through ?do=, like the links above).
PAGE_JS = """<script>
(function(){
const box=document.getElementById("dbody"),sl="%s",share=box.querySelector(".bshare");
if(share)share.addEventListener("click",async()=>{
  const url=document.querySelector("link[rel=canonical]").href,label=share.querySelector("span");
  if(navigator.share&&matchMedia("(pointer:coarse)").matches){navigator.share({title:document.querySelector('meta[property="og:title"]').content,url}).catch(()=>{});return}
  try{await navigator.clipboard.writeText(url);label.textContent="Link copied"}catch(e){prompt("Copy this link:",url)}
  setTimeout(()=>{label.textContent="Share"},2500);
});
box.addEventListener("click",e=>{
  const act=e.target.closest("button[data-act]");
  if(act){location.href="/?do="+encodeURIComponent(act.dataset.act)+"#book/"+sl;return}
  if(e.target.closest("a,button"))return;
  const card=e.target.closest(".dlcard"),big=card&&card.querySelector("a.dlbig");
  if(big)big.click();
});
})();
</script>"""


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
    d.text((X, H - 46), 'boringassbooks.com', font=inter(19, 500), fill=MUTE, anchor='la')
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=88, optimize=True, progressive=True)
    return out.getvalue()


def page(b, sl, img_bytes, rec=None):
    """The book's page. Published books get a real page that search engines and AI assistants can read
    (Kevin, 2026-12-11: help people find the site on Google), with a big Listen button into the player.
    Books not on the site yet keep the old tiny page: noindex, and straight on to /#book/<slug>.
    Kevin (2026-12-28): the page of a published book stays put, for people and Google alike. It used to jump
    to the home page popup (2026-12-17), which can keep a page out of search results. It is still a copy of
    that popup (tools/snap_popups.py), with the chapter list and related books under it."""
    rec = seo.audio() if rec is None else rec
    e = lambda s: html.escape(s, quote=True)
    url = f'{SITE}/books/{sl}/'
    img = f'{SITE}/books/{sl}/share.jpg?v={hashlib.sha1(img_bytes).hexdigest()[:8]}'
    live = seo.published(b, rec)
    au = rec.get(sl)
    title = f'{b["t"]} by {b["a"]}' + (', audiobook to fall asleep to' if live and au else '') + ' | Boring Ass Books'
    desc = b['h']
    if live:
        desc = (f'{b["t"]} by {b["a"]}, read aloud slowly in a calm voice so you can fall asleep. ' if au
                else f'{b["t"]} by {b["a"]}, to read slowly before sleep. ') + b['h']
    alt = f'Cover of {b["t"]} by {b["a"]} ({year(b["y"])}) with the line: {b["h"]} Boring Ass Books: {TAGLINE}'
    cover = '/' + b['cover']
    og = f'''<meta property="og:type" content="book">
<meta property="og:site_name" content="Boring Ass Books">
<meta property="og:title" content="{e(b["t"])} by {e(b["a"])}">
<meta property="og:description" content="{e(b['h'])}">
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
<meta name="twitter:description" content="{e(b['h'])}">
<meta name="twitter:image" content="{img}">
<meta name="twitter:image:alt" content="{e(alt)}">'''
    if not live:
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
{og}
<meta name="theme-color" content="#070b1d">
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#070b1d;color:#eceaf7;font:16px/1.5 system-ui,sans-serif;text-align:center}}img{{width:180px;border-radius:6px;box-shadow:0 12px 40px #000}}a{{color:#f2d08c}}</style>
<script>location.replace("/#book/{sl}")</script>
</head>
<body>
<main><img src="{e(cover)}" alt="Cover of {e(b["t"])} by {e(b["a"])}"><p><a href="/#book/{sl}">Open {e(b["t"])} at Boring Ass Books</a></p></main>
</body>
</html>
'''

    # What's recorded, and the chapter list.
    facts, chapters, total = [], '', 0
    if au:
        parts = au['parts']
        total = sum(p.get('d') or 0 for p in parts)
        done = (au.get('note') or '').startswith('Complete')
        facts.append(f'Full audiobook, {seo.hm(total)}' if done else f'{seo.hm(total)} recorded so far, more added over time')
        facts.append('Read slowly in a calm, quiet voice, with rain, ocean or a crackling fire in the background if you like')
        lis = ''.join(f'<li>{e(p.get("t") or f"Part {i + 1}")}<span>{seo.hm(p.get("d") or 0)}</span></li>' for i, p in enumerate(parts))
        chapters = f'<section><h2>{"Chapters" if done else "Recorded so far"}</h2><ol class="ch">{lis}</ol></section>'
    facts.append('Read it in your browser, comfortably on your phone')
    facts.append('Also as an eReader file (EPUB) and a printable PDF')
    buy = b.get('buy') or {}
    for k, label in (('paperback', 'Paperback'), ('hardcover', 'Hardcover')):
        if buy.get(k):
            facts.append(f'<a href="{e(buy[k])}" rel="sponsored nofollow noopener" target="_blank">{label} on Amazon</a>')
    fl = ''.join(f'<li>{f if f.startswith("<a ") else e(f)}</li>' for f in facts)
    shelves = seo.shelves_for(b)
    shelf = ('<p class="shelf">Shelves: ' + ''.join(f'<a href="/{k}/">{e(lb)}</a>' for k, lb in shelves) + '</p>') if shelves else ''

    # More books from this book's shelves.
    allb = [x for x in books() if seo.published(x, rec) and x['t'] != b['t']]
    tags = b.get('tags', [])
    more = sorted(allb, key=lambda x: (-len(set(tags) & set(x.get('tags', []))), x['t']))[:6]
    more_html = f'<section><h2>More books to fall asleep to</h2>{seo.grid(more)}</section>' if more else ''

    author = {'@type': 'Person', 'name': b['a']}
    data = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Book', '@id': url + '#book', 'name': b['t'], 'author': author, 'url': url, 'image': SITE + cover,
         'description': b['h'], 'inLanguage': 'en', 'genre': tags,
         'publisher': {'@type': 'Organization', 'name': 'Boring Ass Books', 'url': SITE + '/'},
         'workExample': ([{'@type': 'Audiobook', 'name': b['t'], 'author': author, 'url': url, 'inLanguage': 'en',
                           'duration': seo.iso_dur(total), 'bookFormat': 'https://schema.org/AudiobookFormat'}] if au else [])
         + [{'@type': 'Book', 'name': b['t'], 'author': author, 'bookFormat': 'https://schema.org/EBook', 'inLanguage': 'en'}]},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Boring Ass Books', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'All books', 'item': SITE + '/books/'},
            {'@type': 'ListItem', 'position': 3, 'name': b['t'], 'item': url}]}]}

    snap = snapshots().get(sl)
    if snap:
        about = f'<p class="about">{e(seo.ABOUT)}</p>'
        return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<!-- Made by tools/make_share.py from the home page's popup (tools/snap_popups.py). Edit those, not this file. -->
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
{seo.HEAD_COMMON}
{og}
{seo.ld(data)}
<style>{site_css()}
{POPUP_CSS}</style>
</head>
<body>
<nav class="bnav" aria-label="Site"><a class="bhome" href="/"><img src="/assets/logo.png" alt="" width="30" height="30"><span>Boring Ass <b>Books</b></span></a><a href="/books/">All books</a></nav>
<main id="dlg" aria-labelledby="dtitle"><div id="dbody">{popup_html(snap, sl)}
<div class="bx">{chapters}{shelf}{more_html}{about}</div></div></main>
{PAGE_JS % sl}
{analytics()}
</body>
</html>
'''

    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<!-- Made by tools/make_share.py. Edit that script, not this file. -->
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
{seo.HEAD_COMMON}
{og}
{seo.ld(data)}
{seo.CSS}
</head>
<body>
{seo.top()}
<main class="wrap">
<article class="book">
<img class="cov" src="{e(cover)}" alt="Cover of {e(b["t"])} by {e(b["a"])}" width="400" height="600">
<div>
<p class="eyebrow">{"Audiobook to fall asleep to" if au else "A book to fall asleep to"}</p>
<h1>{e(b["t"])}</h1>
<p class="by">{e(b["a"])} · {year(b["y"])}</p>
<p class="hook">{e(b["h"])}</p>
<p class="cta">{f'<a class="btn" href="/#listen/{sl}">Listen now</a><a class="btn2" href="/#read/{sl}">Read it</a>' if au else f'<a class="btn" href="/#read/{sl}">Read it</a>'}<a class="btn2" href="/#book/{sl}">All options</a></p>
<ul class="facts">{fl}</ul>
{shelf}
</div>
</article>
{chapters}
{more_html}
</main>
{seo.foot()}
</body>
</html>
'''


def main():
    args = sys.argv[1:]
    check = '--check' in args
    only = set(args[args.index('--only') + 1:]) if '--only' in args else None
    pages_only = '--pages-only' in args  # reuse each share.jpg as it is (quick, and no Pillow work)
    rec = seo.audio()
    stale = []
    for b in books():
        sl = slug(b['t'])
        if only and sl not in only:
            continue
        folder = os.path.join(ROOT, 'books', sl)
        if not os.path.isfile(os.path.join(ROOT, b['cover'])):
            print(f'skip {sl}: no cover yet ({b["cover"]})')
            continue
        jp = os.path.join(folder, 'share.jpg')
        img = open(jp, 'rb').read() if pages_only and os.path.exists(jp) else card(b, sl)
        want = {'share.jpg': img, 'index.html': page(b, sl, img, rec).encode('utf-8')}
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
