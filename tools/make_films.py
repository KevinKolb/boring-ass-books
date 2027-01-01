"""Writes films/index.html: every book of ours with a film in the US public domain (released by 1931, as of 2027).

Run it by hand after changing FILMS: python3 tools/make_films.py
The films were checked against copies on archive.org (2027-01-01). The home page row has its own short list (FILMS in index.html).
"""
import os
import seo_common as seo

# (book slug, film title, year)
FILMS = [
    ('frankenstein', 'Frankenstein', 1931),
    ('dracula', 'Dracula', 1931),
    ('the-strange-case-of-dr-jekyll-and-mr-hyde', 'Dr. Jekyll and Mr. Hyde', 1931),
    ('the-phantom-of-the-opera', 'The Phantom of the Opera', 1925),
    ('the-hound-of-the-baskervilles', 'Der Hund von Baskerville', 1929),
    ('the-legend-of-sleepy-hollow', 'The Headless Horseman', 1922),
    ('the-great-gatsby', 'The Great Gatsby', 1926),
    ('the-adventures-of-sherlock-holmes', 'Sherlock Holmes', 1922),
    ('moby-dick', 'Moby Dick', 1930),
    ('twenty-thousand-leagues-under-the-sea', '20,000 Leagues Under the Sea', 1916),
    ('robinson-crusoe', 'Robinson Crusoe', 1927),
    ('gulliver-s-travels', "Gulliver's Travels", 1902),
    ('the-odyssey', "Homer's Odyssey", 1911),
    ('the-arabian-nights', 'The Adventures of Prince Achmed', 1926),
    ('don-quixote', 'Don Quixote', 1903),
    ('tarzan-of-the-apes', 'Tarzan of the Apes', 1918),
    ('les-mis-rables', 'Les Misérables', 1925),
    ('the-count-of-monte-cristo', 'Monte Cristo', 1922),
    ('crime-and-punishment', 'Raskolnikow', 1923),
    ('the-scarlet-letter', 'The Scarlet Letter', 1926),
    ('the-picture-of-dorian-gray', 'The Picture of Dorian Gray', 1915),
    ('the-woman-in-white', 'The Woman in White', 1917),
    ('adventures-of-huckleberry-finn', 'Huckleberry Finn', 1931),
    ('the-adventures-of-tom-sawyer', 'Tom Sawyer', 1930),
    ('black-beauty', 'Black Beauty', 1921),
    ('alice-s-adventures-in-wonderland', 'Alice in Wonderland', 1915),
    ('the-wonderful-wizard-of-oz', 'The Wonderful Wizard of Oz', 1910),
    ('peter-pan', 'Peter Pan', 1924),
    ('pinocchio', 'Pinocchio', 1911),
    ('grimms-fairy-tales', 'Snow White', 1916),
    ('a-little-princess', 'The Little Princess', 1917),
    ('a-christmas-carol', 'A Christmas Carol', 1910),
    ('the-cricket-on-the-hearth', 'The Cricket on the Hearth', 1909),
    ('the-night-before-christmas-and-other-popular-stories-for-children', 'The Night Before Christmas', 1905),
    ('relativity-the-special-and-general-theory', 'The Einstein Theory of Relativity', 1923),
]
T = 'Read the books behind the films'
IMG = seo.SITE + '/films/share.jpg?v=1'


def page():
    by = {seo.slug(b['t']): b for b in seo.books()}
    bs = [(by[s], f, y) for s, f, y in FILMS]
    d = f'{len(bs)} classic books whose films are in the US public domain, from Frankenstein and Dracula to The Wizard of Oz. Read them, or have them read to you until you fall asleep.'
    e = seo.e
    li = ''.join(f'<li><a href="/books/{seo.slug(b["t"])}/"><img src="{e(seo.thumb(b))}" alt="" width="64" height="96" loading="lazy" decoding="async">'
                 f'<span><b>{e(b["t"])}</b><small>{e(b["a"])}</small><p>{"Film trailer" if b["t"] == "The Great Gatsby" else "Film"}: {e(f)}, {y}</p></span></a></li>' for b, f, y in bs)
    url = seo.SITE + '/films/'
    ld = seo.ld({'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': T, 'url': url, 'description': d, 'mainEntity': seo.item_list([b for b, _, _ in bs])})
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<!-- Made by tools/make_films.py. Edit that script, not this file. -->
<title>{T} | Boring Ass Books</title>
<meta name="description" content="{e(d)}">
<link rel="canonical" href="{url}">
{seo.HEAD_COMMON}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Boring Ass Books">
<meta property="og:title" content="{T}">
<meta property="og:description" content="{e(d)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{IMG}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{T}: covers of Frankenstein, Dracula, and The Strange Case of Dr Jekyll and Mr Hyde.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@boringassbooks">
{ld}
{seo.CSS}
</head>
<body>
{seo.top()}
<main class="wrap">
<div class="intro"><h1>{T}</h1><p>These {len(bs)} books all have a film in the US public domain. The newest arrivals, from 1931, joined on January 1, 2027. Pick a book to read it, or have it read to you until you fall asleep.</p></div>
<ul class="grid">{li}</ul>
</main>
{seo.foot()}
</body>
</html>
'''


if __name__ == '__main__':
    open(os.path.join(seo.ROOT, 'films', 'index.html'), 'w', encoding='utf-8').write(page())
    print('wrote films/index.html,', len(FILMS), 'books')
