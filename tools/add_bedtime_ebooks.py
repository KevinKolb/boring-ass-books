#!/usr/bin/env python3
"""Rebuild every sold EPUB (get/<token>/) from books/<slug>/read.json and add the Bedtime Edition page to every sold PDF
(inserted after the Boring Ass Books page; skipped if already there). Updates the file sizes in index.html.
Usage: python3 tools/add_bedtime_ebooks.py [slug ...]   (no args = all books)"""
import sys, re, json, io, unicodedata, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'tools'))
from epub_lib import write_epub
import bedtime_codes as BC
import add_listen_qr
import pypdf
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Frame
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
html = (ROOT / 'index.html').read_text(encoding='utf-8')
BOOKS = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', html, re.S).group(1))
src = (ROOT / 'tools' / 'build_books.py').read_text(encoding='utf-8')
SUB = {t: s for t, s in re.findall(r"title=['\"](.+?)['\"], subtitle='(.+?)'", src)}
SUB.setdefault('Frankenstein', 'or, The Modern Prometheus')
tok = json.load(open(ROOT / 'tools/stripe_tokens.json'))
safe = lambda t: re.sub(r'[^A-Za-z0-9]+', '-', unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()).strip('-')
size = lambda n: f'{n/1048576:.1f} MB' if n >= 1048576 else f'{round(n/1024)} KB'
only = set(sys.argv[1:])
for b in BOOKS:
    sl = BC.slug(b['t'])
    if only and sl not in only: continue
    g = ROOT / 'get' / tok[sl]; st = safe(b['t'])
    d = json.load(open(ROOT / 'books' / sl / 'read.json', encoding='utf-8'))
    ep = g / f'{st}.epub'
    write_epub(ep, b['t'], b['a'], d['items'], d.get('ctx', []), ROOT / 'books' / sl / f'{st}-cover-with-words.jpg', SUB.get(b['t']), b['h'])
    pp = g / f'{st}.pdf'
    r = pypdf.PdfReader(pp)
    assert 'brought to you by' in r.pages[1].extract_text(), sl
    if 'Bedtime Edition' not in r.pages[2].extract_text():
        W, H = float(r.pages[1].mediabox.width), float(r.pages[1].mediabox.height)
        buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(W, H))
        para = Paragraph(BC.note_html(b['t'], BC.ensure(sl)), ParagraphStyle('bed', fontName='Times-Roman', fontSize=12, leading=18, alignment=TA_CENTER))
        Frame(40, 48, W - 80, H - 93 - 150).addFromList([para], c); c.showPage(); c.save()
        w = pypdf.PdfWriter(clone_from=r)
        w.insert_page(pypdf.PdfReader(io.BytesIO(buf.getvalue())).pages[0], 2)
        w.write(pp)
    add_listen_qr.screen_pdf(pp, b['t'], sl)   # QR code for the audio version, on the same page (the EPUB gets its own in epub_lib)
    # update sizes shown on the site
    k = html.find('{"t":' + json.dumps(b['t'], ensure_ascii=False) + ',')
    assert k >= 0, b['t']
    for key, f in (('pdf', pp), ('epub', ep)):
        m = re.compile(r'"' + key + r'":"[^"]*"').search(html, k)
        html = html[:m.start()] + f'"{key}":"{size(f.stat().st_size)}"' + html[m.end():]
    print(b['t'], size(pp.stat().st_size), size(ep.stat().st_size), flush=True)
(ROOT / 'index.html').write_text(html, encoding='utf-8')
