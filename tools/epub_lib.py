"""The one EPUB every book gets: used for the website's eBook download and for Amazon KDP (Kindle eBook).

write_epub() takes the book's items ([["h"|"p", text], ...], the same data the on-site reader uses), the
"what was going on in the world" notes, and the cover image, and writes a clean EPUB 3 with a 1600 x 2560 cover
(the 1:1.6 shape KDP recommends), a linked table of contents and publisher metadata.
"""
import re, io
from pathlib import Path
from PIL import Image, ImageFilter
from ebooklib import epub

CSS = '''
body{margin:0;padding:0;line-height:1.45}
h1,h2{text-align:center;font-weight:bold}
h2{margin:3em 0 1.6em;page-break-before:always;font-size:1.4em}
p{margin:0;text-indent:1.3em;text-align:justify;widows:2;orphans:2}
p.first{text-indent:0}
p.c{text-align:center;text-indent:0;margin:0.4em 0}
div.title{text-align:center;margin-top:25%}
div.title h1{font-size:2em;letter-spacing:0.08em;margin:0 0 0.4em}
p.sub{font-style:italic;text-align:center;text-indent:0;margin-bottom:2.5em}
p.note{font-size:0.85em;text-align:left;text-indent:0;margin:0.6em 0}
'''


def esc(x):
    x = x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return re.sub(r'_(.+?)_', r'<i>\1</i>', x)


def cover_bytes(cover_path, W=1600, H=2560):
    """Resize the cover to 1600 px wide and extend top and bottom with a soft mirrored edge to reach 1:1.6."""
    art = Image.open(cover_path).convert('RGB')
    ah = round(art.height * W / art.width)
    art = art.resize((W, ah), Image.LANCZOS)
    img = Image.new('RGB', (W, H))
    y0 = max(0, (H - ah) // 2)
    img.paste(art, (0, y0))
    if y0 > 0:
        top = art.crop((0, 0, W, y0)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(16))
        bot = art.crop((0, ah - (H - y0 - ah), W, ah)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(16))
        img.paste(top, (0, 0)); img.paste(bot, (0, y0 + ah))
    buf = io.BytesIO(); img.save(buf, 'JPEG', quality=88, dpi=(300, 300), optimize=True)
    return buf.getvalue()


def write_epub(path, title, author, items, ctx=(), cover=None, subtitle=None, desc=''):
    bk = epub.EpubBook()
    bk.set_identifier('bab-' + re.sub(r'\W+', '-', title.lower()))
    bk.set_title(title); bk.set_language('en'); bk.add_author(author)
    bk.add_metadata('DC', 'publisher', 'Boring Ass Books')
    if desc: bk.add_metadata('DC', 'description', desc)
    bk.add_metadata('DC', 'rights', 'Public domain in the United States')
    css = epub.EpubItem(uid='css', file_name='style.css', media_type='text/css', content=CSS)
    bk.add_item(css)
    front = []
    if cover:
        # create_page=False plus our own cover page: ebooklib's built-in cover page has empty content and
        # makes write_epub silently drop the nav and cover files.
        bk.set_cover('cover.jpg', cover_bytes(cover), create_page=False)
        cp = epub.EpubHtml(title='Cover', file_name='cover.xhtml', lang='en')
        cp.content = '<div style="text-align:center"><img src="cover.jpg" alt="Cover" style="max-width:100%;height:auto"/></div>'
        cp.add_item(css); bk.add_item(cp); front.append(cp)
    tp = epub.EpubHtml(title='Title page', file_name='title.xhtml', lang='en')
    tp.content = (f'<div class="title"><h1>{esc(title).upper()}</h1>' + (f'<p class="sub">{esc(subtitle)}</p>' if subtitle else '')
                  + f'<p class="c">{esc(author)}</p><p class="c" style="margin-top:4em"><i>Boring Ass Books</i><br/>boringassbooks.com</p></div>')
    tp.add_item(css); bk.add_item(tp); front.append(tp)
    import listen_qr  # QR code and address of the book's home page, for the audio version
    import bedtime_codes  # every ebook carries the Bedtime Edition note and its code (new books get one automatically)
    bd = epub.EpubHtml(title='Bedtime Edition', file_name='bedtime.xhtml', lang='en')
    sl = bedtime_codes.slug(title)
    bd.content = f'<div style="margin-top:30%;text-align:center"><p class="c">{bedtime_codes.note_html(title, bedtime_codes.ensure(sl))}</p></div>' + listen_qr.epub_html(title, sl)
    bk.add_item(epub.EpubItem(uid='listen-qr', file_name=listen_qr.PNG_NAME, media_type='image/png', content=listen_qr.png(sl)))
    bd.add_item(css); bk.add_item(bd); front.append(bd)
    ab = epub.EpubHtml(title='About this edition', file_name='about.xhtml', lang='en')
    notes = ''.join(f'<p class="note"><b>{l}.</b> {t}</p>' for l, t in ctx)
    ab.content = (f'<div style="margin-top:20%"><p class="note"><i>{esc(title)}</i> is in the public domain. This edition was set by Boring Ass Books, boringassbooks.com.</p>{notes}</div>')
    ab.add_item(css); bk.add_item(ab); front.append(ab)

    chapters, cur, name, first = [], [], title, True
    def flush():
        if cur:
            c = epub.EpubHtml(title=name, file_name=f'c{len(chapters):04d}.xhtml', lang='en')
            c.content = f'<h2>{esc(name)}</h2>' + ''.join(cur)
            c.add_item(css); chapters.append(c)
    for kind, t in items:
        if kind == 'h':
            flush(); cur = []; name = t; first = True
        else:
            cur.append(f'<p class="first">{esc(t)}</p>' if first else f'<p>{esc(t)}</p>'); first = False
    flush()
    for c in chapters: bk.add_item(c)
    bk.toc = [epub.Link('title.xhtml', 'Title page', 'title')] + [epub.Link(c.file_name, c.title, f'ch{i}') for i, c in enumerate(chapters)]
    bk.add_item(epub.EpubNcx()); bk.add_item(epub.EpubNav())
    bk.spine = front + ['nav'] + chapters
    epub.write_epub(str(path), bk)
