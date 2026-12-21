"""Shared bits for the pages search engines and AI assistants read.

Used by tools/make_share.py (book pages), tools/make_category_share.py (shelf pages)
and tools/make_seo.py (/books/, sitemap.xml, llms.txt). No "free" anywhere (Kevin, 2026-12-07).
"""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://boringassbooks.com'

e = lambda s: html.escape(str(s), quote=True)


def slug(t):
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', t.lower()))


def year(y):
    return f'{-y} BC' if y < 0 else str(y)


def books():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))


def audio():
    """slug -> audio-state entry, for books with at least one recorded section."""
    try:
        d = json.load(open(os.path.join(ROOT, 'audio-state', 'index.json'), encoding='utf-8'))
        return {k: v for k, v in d.items() if isinstance(v, dict) and v.get('parts')}
    except Exception:
        return {}


def published(b, rec=None):
    """Same rule as live() in index.html: Kevin's cover in and fully done (its YouTube video is public, "yt")."""
    rec = audio() if rec is None else rec
    if b.get('needsCover') or b.get('holdForVideo') or not b.get('yt') or not os.path.isfile(os.path.join(ROOT, b['cover'])):
        return False
    return not b.get('needsAudio') or slug(b['t']) in rec


def fkey(f):  # same as fKey() in index.html
    return '' if f == 'all' else re.sub(r'\s+', '-', re.sub(r'^tag:', '', f).lower())


def filters():
    """(filter, key, label) for every filter pill on the home page except All."""
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return [(f, fkey(f), html.unescape(label))
            for f, label in re.findall(r'<button class="chip" data-f="([^"]+)"[^>]*>([^<]+)</button>', s) if f != 'all']


def shelves_for(b):
    """Shelf pages (key, label) this book appears on, from its tags."""
    keys = {f[4:]: (k, label) for f, k, label in filters() if f.startswith('tag:')}
    return [keys[t] for t in b.get('tags', []) if t in keys]


def thumb(b):
    return '/' + b['cover'].replace('-cover-with-words.jpg', '-thumb.jpg')


def hm(sec):
    m = round(sec / 60)
    h, m = divmod(m, 60)
    return (f'{h} hr {m} min' if m else f'{h} hr') if h else f'{max(1, m)} min'


def iso_dur(sec):
    m = round(sec / 60)
    return f'PT{m // 60}H{m % 60}M'


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'


HEAD_COMMON = '''<link rel="icon" href="/favicon.ico?v=4" sizes="any">
<link rel="apple-touch-icon" href="/assets/icon-180.png?v=4">
<meta name="theme-color" content="#070b1d">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'''

CSS = '''<style>
:root{--bg:#070b1d;--line:rgba(255,255,255,.1);--ink:#eceaf7;--mute:#9a9cc0;--gold:#f2d08c;--peri:#8f9bff}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1100px 560px at 75% -10%,#1b2160 0%,rgba(27,33,96,0) 60%),var(--bg);color:var(--ink);font:16px/1.6 Inter,system-ui,-apple-system,Segoe UI,sans-serif;-webkit-font-smoothing:antialiased;min-height:100vh}
a{color:var(--gold)}
.wrap{max-width:1040px;margin:0 auto;padding:0 22px}
.top{border-bottom:1px solid var(--line)}.top .wrap{display:flex;align-items:center;justify-content:space-between;height:60px}
.brand{display:flex;align-items:center;gap:10px;color:var(--ink);text-decoration:none;font-weight:600}.brand b{color:var(--gold);font-weight:600}.brand img{height:30px;width:auto}
.toplink{color:var(--mute);text-decoration:none;font-size:.9rem}.toplink:hover{color:var(--ink)}
h1,h2{font-family:Fraunces,Georgia,serif;letter-spacing:-.02em;line-height:1.1}
h1{font-size:clamp(2.1rem,6vw,3.4rem);margin:4px 0 10px}
h2{font-size:1.5rem;margin:0 0 14px}
.eyebrow{color:var(--gold);font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;font-weight:600;margin:0}
.book{display:grid;grid-template-columns:260px 1fr;gap:40px;align-items:start;padding:44px 0 26px}
.cov{width:100%;height:auto;border-radius:8px;box-shadow:0 18px 50px rgba(0,0,0,.6)}
.by{color:var(--gold);font-weight:500;margin:0 0 14px}
.hook{font-size:1.15rem;color:#d6d5ea;margin:0 0 22px;max-width:620px}
.cta{display:flex;gap:12px;flex-wrap:wrap;margin:0 0 22px}
.btn{display:inline-block;background:var(--gold);color:#0a0f26;font-weight:600;text-decoration:none;padding:13px 24px;border-radius:99px}
.btn2{display:inline-block;color:var(--ink);text-decoration:none;padding:12px 22px;border-radius:99px;border:1px solid rgba(255,255,255,.25)}
.btn:hover{filter:brightness(1.07)}.btn2:hover{border-color:var(--gold)}
.facts{margin:0 0 18px;padding-left:20px;color:#c9c9e0}.facts li{margin:4px 0}
.shelf{color:var(--mute);font-size:.92rem}.shelf a{margin-right:10px}
section{padding:26px 0;border-top:1px solid var(--line)}
.ch{columns:2 260px;column-gap:36px;padding-left:22px;margin:0;color:#c9c9e0}.ch li{break-inside:avoid;margin:3px 0}.ch span{color:var(--mute);font-size:.85rem;margin-left:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px;list-style:none;padding:0;margin:0}
.grid a{display:flex;gap:14px;padding:14px;border:1px solid var(--line);border-radius:14px;background:rgba(255,255,255,.04);text-decoration:none;color:var(--ink);height:100%}
.grid a:hover{border-color:rgba(143,155,255,.45)}
.grid img{width:64px;height:96px;object-fit:cover;border-radius:4px;flex:none}
.grid b{display:block;font-family:Fraunces,Georgia,serif;font-size:1.05rem;line-height:1.2}
.grid small{display:block;color:var(--gold);margin:3px 0}.grid p{margin:0;color:var(--mute);font-size:.85rem;line-height:1.4}
.intro{padding:44px 0 22px}.intro p{color:#d6d5ea;font-size:1.12rem;max-width:640px;margin:0 0 20px}
.shelves{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:0}
.shelves a{display:inline-block;font-size:.88rem;color:var(--mute);border:1px solid var(--line);border-radius:99px;padding:6px 13px;text-decoration:none}.shelves a:hover{color:var(--ink)}
footer{border-top:1px solid var(--line);color:var(--mute);font-size:.85rem;padding:26px 0 40px;margin-top:20px}footer p{margin:0 0 8px;max-width:720px}
@media (max-width:700px){.book{grid-template-columns:1fr;gap:24px;padding-top:28px}.cov{max-width:220px}}
</style>'''


def top():
    return ('<header class="top"><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.png" alt="" width="30" height="30">'
            'Boring Ass <b>Books</b></a><a class="toplink" href="/books/">All books</a></div></header>')


ABOUT = ('Boring Ass Books is a small library of classic, public-domain books recorded slowly in a calm, quiet voice '
         'so you can fall asleep to them. Press play, put the phone down, and drift off. Rather read? Every book reads '
         'comfortably on your phone. The audio is AI-generated.')


def foot():
    links = ''.join(f'<li><a href="/{k}/">{e(label)}</a></li>' for _, k, label in filters())
    return (f'<footer><div class="wrap"><p>{e(ABOUT)}</p>'
            f'<ul class="shelves" aria-label="Shelves"><li><a href="/books/">All books</a></li>{links}</ul></div></footer>')


def grid(bs):
    items = []
    for b in bs:
        sl = slug(b['t'])
        items.append(f'<li><a href="/books/{sl}/"><img src="{e(thumb(b))}" alt="" width="64" height="96" loading="lazy" decoding="async">'
                     f'<span><b>{e(b["t"])}</b><small>{e(b["a"])} · {year(b["y"])}</small><p>{e(b["h"])}</p></span></a></li>')
    return '<ul class="grid">' + ''.join(items) + '</ul>'


def item_list(bs):
    return {'@type': 'ItemList', 'numberOfItems': len(bs), 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'url': f'{SITE}/books/{slug(b["t"])}/', 'name': b['t']} for i, b in enumerate(bs)]}
