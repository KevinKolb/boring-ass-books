#!/usr/bin/env python3
"""KDP hardcover (case laminate) cover wraps for 6 x 9 in books, cream paper.
Layout (KDP calculator): 0.591 wrap | back board 6.197 | spine (pages*0.0025 + 0.189) | front board 6.197 | 0.591 wrap; height 9.236 + 2*0.591.
Usage: python3 tools/make_hardcover_cover.py [slug ...]  (needs books/<slug>/<Title>-6x9.pdf for page counts) -> books/<slug>/<Title>-6x9-cover.pdf"""
import sys, re, json, subprocess
from pathlib import Path
from PIL import Image, ImageFilter
from reportlab.lib.units import inch
from reportlab.lib.colors import Color
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfgen import canvas as pdfcanvas
sys.path.insert(0, str(Path(__file__).parent))
import make_kdp as K
from blurbs import BLURBS
ROOT = K.ROOT
WRAP, BW, BH, HINGE = 0.591 * inch, 6.197 * inch, 9.236 * inch, 0.189 * inch
DPI = 300

def make(b, slug, pages, out):
    spine = pages * 0.0025 * inch + HINGE
    W = 2 * WRAP + 2 * BW + spine; H = BH + 2 * WRAP
    art0 = Image.open(ROOT / 'books' / slug / (re.sub(r'[^A-Za-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', b['t']).encode('ascii', 'ignore').decode()).strip('-') + '-cover-with-words.jpg')).convert('RGB')
    fw = int(round((BW + WRAP) / inch * DPI)); fh = int(round(H / inch * DPI))
    # Background: colours taken from the art's own left and right edge strips (no ghosted text), blended across the panel.
    import numpy as np
    A = np.asarray(art0, dtype=float); n = max(4, A.shape[1] // 25)
    L = A[:, :n].mean(axis=1); R = A[:, -n:].mean(axis=1)          # per art row
    rows = np.clip(np.linspace(0, A.shape[0] - 1, int(round(art0.height * (0.90 * BW / inch * DPI) / art0.width))), 0, A.shape[0] - 1).astype(int)
    ah0 = len(rows); oy0 = (fh - ah0) // 2
    idx = np.clip(np.arange(fh) - oy0, 0, ah0 - 1)
    Lc = L[rows][idx]; Rc = R[rows][idx]
    t = np.linspace(0, 1, fw)[None, :, None]
    bgarr = Lc[:, None, :] * (1 - t) + Rc[:, None, :] * t
    img = Image.fromarray(bgarr.astype('uint8')).filter(ImageFilter.GaussianBlur(25))
    # Sharp art: 90% of the board width, centred on the board, so the title and author clear KDP's safe zone.
    aw = int(round(0.90 * BW / inch * DPI)); ah = int(round(art0.height * aw / art0.width))
    art = art0.resize((aw, ah), Image.LANCZOS)
    mask = Image.new('L', (aw, ah), 255)
    from PIL import ImageDraw
    f = 36
    for i in range(f):
        v = int(255 * i / f)
        ImageDraw.Draw(mask).rectangle([i, i, aw - 1 - i, ah - 1 - i], outline=v)
    ox = (int(round(BW / inch * DPI)) - aw) // 2; oy = (fh - ah) // 2
    img.paste(art, (ox, oy), mask)
    px = img.crop((0, fh - 40, fw, fh)).resize((1, 1), Image.BOX).getpixel((0, 0))
    bg = Color(px[0] / 255, px[1] / 255, px[2] / 255)
    tmp = ROOT / 'books' / slug / '_front.jpg'; img.save(tmp, quality=95, dpi=(DPI, DPI))
    c = pdfcanvas.Canvas(str(out), pagesize=(W, H)); c.setTitle(b['t'] + ' hardcover cover'); c.setAuthor('boringassbooks.com')
    c.setFillColor(bg); c.rect(0, 0, W, H, stroke=0, fill=1)
    fx = WRAP + BW + spine
    c.drawImage(str(tmp), fx, 0, width=BW + WRAP, height=H)
    cream = Color(0.957, 0.922, 0.839)
    bx0 = WRAP + 0.6 * inch; bw = BW - 1.2 * inch
    y = H - WRAP - 0.95 * inch
    c.setFillColor(cream); c.setFont('Crimson-Semi', 15)
    t = b['t'].upper()
    if c.stringWidth(t, 'Crimson-Semi', 15) > bw: c.setFont('Crimson-Semi', 12)
    c.drawCentredString(WRAP + BW / 2, y, t); y -= 0.35 * inch
    hook = ParagraphStyle('hook', fontName='Crimson-Italic', fontSize=14, leading=18.5, alignment=TA_CENTER, textColor=cream)
    p = Paragraph(K.esc(b['h']), hook); w, h = p.wrap(bw, 2.5 * inch); p.drawOn(c, bx0, y - h); y -= h + 0.3 * inch
    bs = ParagraphStyle('bk', fontName='Crimson', fontSize=11.5, leading=16, alignment=TA_JUSTIFY, textColor=cream)
    paras = list(K.BOOKS['frankenstein']['blurb']) if slug == 'frankenstein' else list(BLURBS[slug]) + ['This edition sets the text for comfortable reading, with notes on the world the book came from.']
    for t in paras:
        p = Paragraph(K.esc(t), bs); w, h = p.wrap(bw, 4 * inch); p.drawOn(c, bx0, y - h); y -= h + 9
    note = K.BOOKS.get(slug, {}).get('back_note')
    if note: K.draw_back_note(c, note, bx0, y, bw, 12, 16.5, cream)
    # No barcode box: KDP prints its own barcode with a white background, so nothing here can misalign. Keep the lower right of the back cover empty.
    c.setFillColor(cream); c.setFont('Crimson-Semi', 8.5); c.drawString(bx0, WRAP + 0.9 * inch, 'BORING ASS BOOKS')
    c.setFont('Crimson', 8.5); c.drawString(bx0, WRAP + 0.75 * inch, 'boringassbooks.com')
    face = pages * 0.0025 * inch
    if pages >= 80:
        cx = WRAP + BW + spine / 2
        c.saveState(); c.translate(cx, H / 2); c.rotate(-90); c.setFillColor(cream)
        fs = min(15, face / inch * 22); tt = b['t'].upper()
        while c.stringWidth(tt, 'Crimson-Semi', fs) > H - 2 * WRAP - 2.6 * inch and fs > 7: fs -= 0.5
        c.setFont('Crimson-Semi', fs); c.drawString(-H / 2 + WRAP + 0.7 * inch, -fs * 0.3, tt)
        c.setFont('Crimson', min(12, face / inch * 17)); c.drawRightString(H / 2 - WRAP - 0.6 * inch, -3.5, b['a'].upper())
        c.restoreState()
    c.showPage(); c.save(); tmp.unlink()
    return W / inch, H / inch, spine / inch

s = open(ROOT / 'index.html', encoding='utf-8').read()
books = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))
for b in books:
    slug = re.sub(r'[^a-z0-9]+', '-', b['t'].lower()).strip('-')
    if len(sys.argv) > 1 and slug not in sys.argv[1:]: continue
    safe = re.sub(r'[^A-Za-z0-9]+', '-', b['t']).strip('-')
    ip = ROOT / 'books' / slug / f'{safe}-6x9-kdp.pdf'
    pages = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', str(ip)], capture_output=True, text=True).stdout).group(1))
    w, h, sp = make(b, slug, pages, ROOT / 'books' / slug / f'{safe}-6x9-cover-kdp.pdf')
    print(f'{b["t"]}: {pages}pp  {w:.3f} x {h:.3f} in  spine {sp:.3f}', flush=True)
