#!/usr/bin/env python3
"""Put the "hear this book read aloud" QR code (listen_qr.py) into book files that are already made.

    python3 tools/add_listen_qr.py                       every book: print insides, PDF and EPUB
    python3 tools/add_listen_qr.py frankenstein ...      only these
    python3 tools/add_listen_qr.py --print SLUG TITLE FILE.pdf ...   print insides kept somewhere else

Print insides get it on page 2, which was blank, so page numbers, page count and the cover's spine don't change.
The PDF and EPUB get it on the Bedtime Edition page. Files that already have it are skipped. PDFs are changed by
adding to the end of the file, so git stores only the few new KB. Needs reportlab, pypdf, Pillow and the Crimson
Text fonts (see make_kdp.py). Also updates the file sizes in index.html.
"""
import io, json, re, sys, unicodedata, zipfile
from pathlib import Path
import pypdf
from pypdf.annotations import Link
from reportlab.pdfgen import canvas
sys.path.insert(0, str(Path(__file__).resolve().parent))
import listen_qr as Q
from bedtime_codes import slug as slugify
ROOT = Path(__file__).resolve().parents[1]
safe = lambda t: re.sub(r'[^A-Za-z0-9]+', '-', unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()).strip('-')
size = lambda n: f'{n/1048576:.1f} MB' if n >= 1048576 else f'{round(n/1024)} KB'


def stamp(path, index, paint):
    """Draw on one page of a PDF. paint(canvas, W, H, page) -> link box or None."""
    w = pypdf.PdfWriter(str(path), incremental=True)
    page = w.pages[index]; W, H = float(page.mediabox.width), float(page.mediabox.height)
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(W, H), initialFontName=paint.font)
    box = paint(c, W, H, page); c.showPage(); c.save()
    page.merge_page(pypdf.PdfReader(io.BytesIO(buf.getvalue())).pages[0])
    if box: w.add_annotation(index, Link(rect=box[0], url=box[1]))
    out = io.BytesIO(); w.write(out)
    path.write_bytes(out.getvalue())


def has_it(page): return Q.SITE + '/books/' in page.extract_text().replace('\n', '')


def print_inside(path, title, slug):
    import make_kdp as K
    r = pypdf.PdfReader(path)
    if has_it(r.pages[1]): return False
    assert not r.pages[1].extract_text().strip() and 'brought to you by' in r.pages[0].extract_text(), f'{path}: page 2 is not the blank one'
    six = float(r.pages[0].mediabox.width) > 5.75 * K.inch
    def paint(c, W, H, page): K.draw_listen(c, W, H, title, slug, *((.85 * K.inch, .65 * K.inch) if six else (.75 * K.inch, .6 * K.inch)))
    paint.font = 'Crimson'
    stamp(path, 1, paint); return True


def screen_pdf(path, title, slug):
    r = pypdf.PdfReader(path)
    if has_it(r.pages[2]): return False
    assert 'Bedtime Edition' in r.pages[2].extract_text(), f'{path}: page 3 is not the Bedtime Edition page'
    ys = []; r.pages[2].extract_text(visitor_text=lambda t, cm, tm, f, s: t.strip() and ys.append(tm[5] * cm[3] + cm[5]))
    def paint(c, W, H, page):
        bottom, box = Q.draw(c, W / 2, min(ys) - 26, W - 80, title, slug, ('Times-Roman', 'Times-Bold'), text=Q.SCREEN, size=96)
        assert bottom > 40, f'{path}: does not fit'
        return box, Q.url(slug)
    paint.font = 'Times-Roman'
    stamp(path, 2, paint); return True


def epub(path, title, slug):
    with zipfile.ZipFile(path) as z:
        files = [(i, z.read(i)) for i in z.infolist()]
    if any(i.filename.endswith(Q.PNG_NAME) for i, _ in files): return False
    out = io.BytesIO(); hit = 0
    with zipfile.ZipFile(out, 'w') as z:
        for i, d in files:
            if i.filename == 'EPUB/bedtime.xhtml':
                a = b'</div>\n  </body>'; assert d.count(a) == 1, path
                d = d.replace(a, b'</div>\n    ' + Q.epub_html(title, slug).encode() + b'\n  </body>'); hit += 1
            elif i.filename == 'EPUB/content.opf':
                a = b'<manifest>'; assert d.count(a) == 1, path
                d = d.replace(a, a + f'\n    <item href="{Q.PNG_NAME}" id="listen-qr" media-type="image/png"/>'.encode()); hit += 1
            z.writestr(i, d, compress_type=i.compress_type)
        z.writestr(zipfile.ZipInfo('EPUB/' + Q.PNG_NAME, (2026, 12, 28, 0, 0, 0)), Q.png(slug))
    assert hit == 2, path
    path.write_bytes(out.getvalue()); return True


def main():
    if '--print' in sys.argv:
        slug, title, *files = sys.argv[2:]
        for f in files: print(f, 'added' if print_inside(Path(f), title, slug) else 'already there')
        return
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    books = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', html, re.S).group(1))
    tok = json.load(open(ROOT / 'tools/stripe_tokens.json')); only = set(sys.argv[1:]); n = 0
    for b in books:
        t = b['t']; sl = slugify(t)
        if only and sl not in only: continue
        d, g, s = ROOT / 'books' / sl, ROOT / 'get' / tok[sl], safe(t); did = []
        for f, fn in ((d / f'{s}-interior-kdp.pdf', print_inside), (d / f'{s}-6x9-kdp.pdf', print_inside), (g / f'{s}.pdf', screen_pdf), (g / f'{s}.epub', epub)):
            if not f.exists(): print('  missing', f.relative_to(ROOT))
            elif fn(f, t, sl): did.append(f.name); n += 1
        k = html.find('{"t":' + json.dumps(t, ensure_ascii=False) + ','); assert k >= 0, t
        for key in ('pdf', 'epub'):
            f = g / f'{s}.{key}'
            if f.exists():
                m = re.compile(r'"' + key + r'":"[^"]*"').search(html, k)
                html = html[:m.start()] + f'"{key}":"{size(f.stat().st_size)}"' + html[m.end():]
        print(t, len(did), 'files', flush=True)
    (ROOT / 'index.html').write_text(html, encoding='utf-8')
    print(n, 'files changed')


if __name__ == '__main__':
    main()
