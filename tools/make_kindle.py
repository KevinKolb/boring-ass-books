#!/usr/bin/env python3
"""Kindle (KDP eBook) files for a book on the site: a clean EPUB manuscript and a JPG cover.

Usage: python3 tools/make_kindle.py frankenstein   (writes kdp/<Title>-kindle.epub and kdp/<Title>-kindle-cover.jpg)

KDP accepts EPUB directly for Kindle eBooks (KPF is only the output format of Amazon's Kindle Create app).
Cover: 1600 x 2560 px JPG (the 1:1.6 ratio KDP recommends), RGB, under 50 MB.
"""
import sys, json, re
from pathlib import Path
from PIL import Image, ImageFilter
from ebooklib import epub

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]

BOOKS = {
    'frankenstein': dict(
        title='Frankenstein', subtitle='or, The Modern Prometheus', author='Mary Shelley', json='frankenstein.json',
        cover='frankenstein-cover.jpg', year=1818,
        desc='Victor Frankenstein, a young scientist obsessed with the secret of life, brings a creature to life, then recoils in horror and runs from what he has made. '
             'Mary Shelley\'s 1818 novel, set for comfortable reading on any device.'),
}

CSS = '''
body{margin:0;padding:0;line-height:1.45}
h1,h2{text-align:center;font-weight:bold}
h2{margin:3em 0 1.6em;page-break-before:always;font-size:1.4em}
p{margin:0;text-indent:1.3em;text-align:justify;widows:2;orphans:2}
p.first,p.plain{text-indent:0}
p.c{text-align:center;text-indent:0;margin:0.4em 0}
div.title{text-align:center;margin-top:25%}
div.title h1{font-size:2em;letter-spacing:0.08em;margin:0 0 0.4em}
p.sub{font-style:italic;text-align:center;text-indent:0;margin-bottom:2.5em}
p.note{font-size:0.85em;text-align:left;text-indent:0;margin:0.6em 0}
'''


def esc(x):
    x = x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return re.sub(r'_(.+?)_', r'<i>\1</i>', x)


def cover_jpg(m, out):
    W, H = 1600, 2560
    art = Image.open(ROOT / 'assets' / m['cover']).convert('RGB')
    ah = round(art.height * W / art.width)
    art = art.resize((W, ah), Image.LANCZOS)
    img = Image.new('RGB', (W, H))
    y0 = (H - ah) // 2
    img.paste(art, (0, y0))
    if y0 > 0:  # extend top and bottom with a soft mirrored edge (the art is 2:3, Kindle prefers 1:1.6)
        top = art.crop((0, 0, W, y0)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(16))
        bot = art.crop((0, ah - (H - y0 - ah), W, ah)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(16))
        img.paste(top, (0, 0)); img.paste(bot, (0, y0 + ah))
    img.save(out, 'JPEG', quality=92, dpi=(300, 300), optimize=True)


def build(key):
    m = BOOKS[key]
    out = ROOT / 'kdp'; out.mkdir(exist_ok=True)
    cov = out / f'{m["title"]}-kindle-cover.jpg'
    cover_jpg(m, cov)
    data = json.load(open(ROOT / 'read' / m['json'], encoding='utf-8'))

    bk = epub.EpubBook()
    bk.set_identifier(f'bab-kindle-{key}')
    bk.set_title(f'{m["title"]}; {m["subtitle"]}'.replace('; or,', '; or,'))
    bk.set_language('en'); bk.add_author(m['author'])
    bk.add_metadata('DC', 'publisher', 'Boring Ass Books')
    bk.add_metadata('DC', 'description', m['desc'])
    bk.add_metadata('DC', 'rights', 'Public domain in the United States')
    css = epub.EpubItem(uid='css', file_name='style.css', media_type='text/css', content=CSS)
    bk.add_item(css)

    bk.set_cover('cover.jpg', cov.read_bytes(), create_page=False)
    cp = epub.EpubHtml(title='Cover', file_name='cover.xhtml', lang='en')
    cp.content = '<div style="text-align:center"><img src="cover.jpg" alt="Cover" style="max-width:100%;height:auto"/></div>'
    cp.add_item(css); bk.add_item(cp)

    tp = epub.EpubHtml(title='Title page', file_name='title.xhtml', lang='en')
    tp.content = (f'<div class="title"><h1>{esc(m["title"]).upper()}</h1><p class="sub">{esc(m["subtitle"])}</p>'
                  f'<p class="c">{esc(m["author"])}</p><p class="c" style="margin-top:4em"><i>Boring Ass Books</i><br/>boringassbooks.com</p></div>')
    tp.add_item(css); bk.add_item(tp)

    cr = epub.EpubHtml(title='About this edition', file_name='about.xhtml', lang='en')
    notes = ''.join(f'<p class="note"><b>{l}.</b> {t}</p>' for l, t in data.get('ctx', []))
    cr.content = (f'<div style="margin-top:20%"><p class="note"><i>{esc(m["title"])}</i> is in the public domain. This edition was set by Boring Ass Books. '
                  f'You can read it, download it and print it for free at boringassbooks.com.</p>{notes}</div>')
    cr.add_item(css); bk.add_item(cr)

    chapters, cur, name, firsts = [], [], m['title'], True
    def flush():
        if cur:
            c = epub.EpubHtml(title=name, file_name=f'c{len(chapters):03d}.xhtml', lang='en')
            c.content = f'<h2>{esc(name)}</h2>' + ''.join(cur)
            c.add_item(css); chapters.append(c)
    first = True
    for kind, t in data['items']:
        if kind == 'h':
            flush(); cur = []; name = t; first = True
        else:
            cur.append(f'<p class="{"first" if first else ""}">{esc(t)}</p>'.replace(' class=""', '')); first = False
    flush()
    for c in chapters: bk.add_item(c)
    bk.toc = [epub.Link('title.xhtml', 'Title page', 'title')] + [epub.Link(c.file_name, c.title, f'ch{i}') for i, c in enumerate(chapters)]
    bk.add_item(epub.EpubNcx()); bk.add_item(epub.EpubNav())
    bk.spine = [cp, tp, cr, 'nav'] + chapters
    path = out / f'{m["title"]}-kindle.epub'
    epub.write_epub(str(path), bk)
    return path, cov


if __name__ == '__main__':
    p, c = build(sys.argv[1])
    print(p, p.stat().st_size, c, c.stat().st_size)
