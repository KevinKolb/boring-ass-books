#!/usr/bin/env python3
"""Pages and files for search engines and AI assistants:  python3 tools/make_seo.py   (run from the repo root)

Writes:
  books/index.html   "All books": every published book, linking to its book page
  sitemap.xml        home, /books/, every shelf page and every published book page
  llms.txt           a plain-text guide to the site for AI assistants (llmstxt.org)

Only published books are listed (Kevin's cover in, and audio once needsAudio is set; same rule
as the site). The "Book share previews" GitHub Action runs this after the share pages, and once a
day, so a book shows up here on its own once its first audio lands.
  --check   exit 1 if any of these files is missing or out of date (writes nothing)
"""
import html, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seo_common as seo  # noqa: E402
from seo_common import ROOT, SITE, e  # noqa: E402


def tkey(t):  # same as tkey() in index.html
    return re.sub(r'^Adventures of ', '', re.sub(r'^Strange Case of Dr ', '', re.sub(r'^(The|A|An) ', '', t))).lower()


def shelf_dirs():
    """Shelf pages that make_category_share.py owns (a folder used by something else is skipped there too)."""
    out = []
    for f, k, label in seo.filters():
        p = os.path.join(ROOT, k, 'index.html')
        if os.path.exists(p) and 'Made by tools/make_category_share.py' in open(p, encoding='utf-8').read():
            out.append((f, k, label))
    return out


def all_books_page(bs):
    title = 'Every book in the library'
    desc = (f'All {len(bs)} classic books at Boring Ass Books, read aloud slowly in a calm, quiet voice '
            'so you can fall asleep to them. Listen, or read them in your browser.')
    url = f'{SITE}/books/'
    data = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': title, 'url': url, 'description': desc,
            'isPartOf': {'@type': 'WebSite', 'name': 'Boring Ass Books', 'url': SITE + '/'}, 'mainEntity': seo.item_list(bs)}
    shelves = ''.join(f'<li><a href="/{k}/">{e(label)}</a></li>' for _, k, label in shelf_dirs())
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<!-- Made by tools/make_seo.py. Edit that script, not this file. -->
<title>Every book: classic audiobooks to fall asleep to | Boring Ass Books</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
{seo.HEAD_COMMON}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Boring Ass Books">
<meta property="og:title" content="Every book at Boring Ass Books">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og-image.jpg?v=2">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@boringassbooks">
{seo.ld(data)}
{seo.CSS}
</head>
<body>
{seo.top()}
<main class="wrap">
<div class="intro">
<p class="eyebrow">Boring Ass Books</p>
<h1>{title}</h1>
<p>{e(desc)}</p>
<p class="cta"><a class="btn" href="/">Open the library</a></p>
</div>
<section><h2>Shelves</h2><ul class="shelves">{shelves}</ul></section>
<section><h2>A to Z</h2>{seo.grid(bs)}</section>
</main>
{seo.foot()}
</body>
</html>
'''


def sitemap(bs):
    urls = [SITE + '/', SITE + '/books/', SITE + '/films/'] + [f'{SITE}/{k}/' for _, k, _ in shelf_dirs()] + [f'{SITE}/books/{seo.slug(b["t"])}/' for b in bs]
    body = ''.join(f'<url><loc>{u}</loc></url>\n' for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n'


def llms(bs, rec):
    L = ['# Boring Ass Books', '',
         '> Classic, public-domain books read aloud slowly in a calm, quiet voice so you can fall asleep to them. '
         'Listen in the browser with optional background sounds (rain, ocean, fire and more) and a sleep timer, '
         'or read any book in a phone-friendly reader. Every book also comes as an eReader file (EPUB) and a printable PDF, '
         'and some as paperback and hardcover editions.', '',
         'Website: https://boringassbooks.com/ . Each book has its own page at https://boringassbooks.com/books/<slug>/ '
         'with a description, the recorded chapters, and a Listen button into the player. The audio is AI-generated narration.', '',
         '## Main pages', '',
         f'- [Home and player]({SITE}/): search, filter and play every book',
         f'- [All books]({SITE}/books/): every title, A to Z',
         '- [YouTube channel](https://www.youtube.com/@boringbooks): long sleep videos of the same recordings', '',
         '## Shelves', '']
    for _, k, label in shelf_dirs():
        L.append(f'- [{label}]({SITE}/{k}/)')
    L += ['', '## Books', '']
    for b in bs:
        sl = seo.slug(b['t'])
        au = rec.get(sl)
        tag = ''
        if au:
            tot = sum(p.get('d') or 0 for p in au['parts'])
            tag = f' Audio: {"full book" if (au.get("note") or "").startswith("Complete") else "partly recorded"}, {seo.hm(tot)}.'
        L.append(f'- [{b["t"]}]({SITE}/books/{sl}/): {b["a"]}, {seo.year(b["y"])}. {b["h"]}{tag}')
    return '\n'.join(L) + '\n'


def home_footer():
    """index.html with its footer "Browse" links set to every home page filter, so a new category shows up there too."""
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    links = ' · '.join(['<a href="/books/">All books</a>', '<a href="/members/">Become a member</a>'] +
                       [f'<a href="/{k}/">{html.escape(label)}</a>' for _, k, label in seo.filters()])
    return re.sub(r'(<nav class="footlinks" aria-label="Browse">).*?(</nav>)', lambda m: m.group(1) + links + m.group(2), s, count=1, flags=re.S)


def main():
    check = '--check' in sys.argv[1:]
    rec = seo.audio()
    bs = sorted((b for b in seo.books() if seo.published(b, rec)), key=lambda b: tkey(b['t']))
    want = {'books/index.html': all_books_page(bs), 'sitemap.xml': sitemap(bs), 'llms.txt': llms(bs, rec),
            'index.html': home_footer()}
    stale = []
    for name, text in want.items():
        p = os.path.join(ROOT, name)
        have = open(p, encoding='utf-8').read() if os.path.exists(p) else None
        if have == text:
            continue
        stale.append(name)
        if not check:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
    if check and stale:
        print('Out of date (run python3 tools/make_seo.py):', *stale, sep='\n  ')
        sys.exit(1)
    print(f'{"would update" if check else "updated"}: {", ".join(stale)}' if stale else 'ok: sitemap, llms.txt, /books/ and the home footer are up to date')


if __name__ == '__main__':
    main()
