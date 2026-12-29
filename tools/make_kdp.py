#!/usr/bin/env python3
"""Amazon KDP print files (paperback, 5.5 x 8.5 in, cream paper) for a book on the site.

Usage: python3 tools/make_kdp.py frankenstein     (writes books/<slug>/<Title>-interior-kdp.pdf and -cover-kdp.pdf)

Interior: no bleed, embedded fonts, mirrored margins with a wider inside (gutter) margin, running heads,
page numbers, contents page. Cover: one flat PDF (back + spine + front) with 0.125 in bleed. The spine width is
computed from the interior page count (cream paper: 0.0025 in per page). Leave the barcode box blank: KDP puts the
barcode there (add your own ISBN, or take KDP's free one).
"""
import sys, json, re
from pathlib import Path
from PIL import Image, ImageFilter
from reportlab.lib.units import inch
from reportlab.lib.colors import Color
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (TableStyle, BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, PageBreak, Flowable, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfgen import canvas as pdfcanvas

ROOT = Path(__file__).resolve().parents[1]
FONTS = Path('/usr/share/fonts/truetype/google-fonts/ofl/crimsontext')
for n, f in [('Crimson', 'Regular'), ('Crimson-Italic', 'Italic'), ('Crimson-Bold', 'Bold'), ('Crimson-BoldItalic', 'BoldItalic'), ('Crimson-Semi', 'SemiBold')]:
    pdfmetrics.registerFont(TTFont(n, str(FONTS / f'CrimsonText-{f}.ttf')))
pdfmetrics.registerFontFamily('Crimson', normal='Crimson', italic='Crimson-Italic', bold='Crimson-Bold', boldItalic='Crimson-BoldItalic')

from reportlab import rl_config
rl_config.canvas_basefontname = 'Crimson'
ParagraphStyle.defaults['fontName'] = 'Crimson'   # otherwise the unused default Helvetica is listed as a non-embedded font

BOOKS = {
    'frankenstein': dict(
        title='Frankenstein', subtitle='or, The Modern Prometheus', author='Mary Shelley', json='frankenstein.json',
        cover='frankenstein-cover.jpg',
        hook='A scientist builds a man, then refuses to deal with it. Far more lakes than lightning.',
        blurb=['Victor Frankenstein, a young scientist obsessed with the secret of life, assembles a creature and brings it to life, '
               'then recoils in horror and runs from what he has made. Abandoned and alone, the creature learns to speak, to read, and to hate.',
               'Mary Shelley began the story at eighteen, during a rainy summer by Lake Geneva. It has been retold ever since, '
               'but the original is stranger, sadder, and far more interesting than the movies.',
               'First published in 1818. This edition sets the text Mary Shelley revised in 1831, for comfortable reading.'],
        # printed on the back cover under the blurb; the code itself is only inside the book
        back_note='<b>Listen to it, too.</b> There’s a code inside this book for the whole story read aloud, '
                  'with soft background sounds and a sleep timer. Enter it at <b>boringassbooks.com/bedtime</b>.',
    ),
}

# Printed on the page facing the start of the book (otherwise blank, so page count and spine don't change).
LANGUAGE_NOTES = {
    'the-worst-journey-in-the-world':
        'This book was first published in 1922, and its language is of its time. Some words in it, including the name of '
        'the ship’s cat, are offensive today. They are printed here as the author wrote them.',
}

sys.path.insert(0, str(ROOT / 'tools'))
import listen_qr
import bedtime_codes  # every printed book gets a code; new books get one automatically
BEDTIME_CODES = bedtime_codes.load()

TRIM_W, TRIM_H = 5.5 * inch, 8.5 * inch
INSIDE, OUTSIDE, TOP, BOTTOM = 0.75 * inch, 0.6 * inch, 0.75 * inch, 0.8 * inch
INK = Color(0.07, 0.07, 0.07)

body = ParagraphStyle('body', fontName='Crimson', fontSize=11.2, leading=14.6, alignment=TA_JUSTIFY, firstLineIndent=16, textColor=INK, allowWidows=0, allowOrphans=0)
first = ParagraphStyle('first', parent=body, firstLineIndent=0)
head = ParagraphStyle('head', fontName='Crimson-Semi', fontSize=17, leading=22, alignment=TA_CENTER, spaceBefore=0, spaceAfter=26, textColor=INK)
center = ParagraphStyle('center', fontName='Crimson', fontSize=10.5, leading=14, alignment=TA_CENTER, textColor=INK, spaceAfter=6)
small = ParagraphStyle('small', parent=center, fontSize=9.2, leading=12.4, alignment=TA_JUSTIFY, firstLineIndent=0)


def esc(x):
    x = x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return re.sub(r'_(.+?)_', r'<i>\1</i>', x)


class Blank(Flowable):
    """A page with nothing on it (no running head or number)."""
    def wrap(self, aw, ah): return (0, 0)
    def draw(self): self.canv._blank = True


def draw_listen(c, W, H, title, slug, inside, outside):
    """Page 2 of the book: the QR code and address of the book's home page, for the audio version (listen_qr.py)."""
    w = W - inside - outside
    listen_qr.draw(c, outside + w / 2, H - 1.9 * inch, w, title, slug, ('Crimson', 'Crimson-Semi'), size=1.6 * inch)


class ListenPage(Blank):
    """The left-hand page after the Boring Ass Books page. No running head or number."""
    def __init__(self, title, slug): super().__init__(); self.a = (title, slug)
    def draw(self):
        super().draw(); c = self.canv; c.saveState()
        x, y = c.absolutePosition(0, 0); c.translate(-x, -y)
        draw_listen(c, TRIM_W, TRIM_H, *self.a, INSIDE, OUTSIDE); c.restoreState()


class Doc(BaseDocTemplate):
    def __init__(self, path, meta, front_pages, **kw):
        super().__init__(path, pagesize=(TRIM_W, TRIM_H), title=meta['title'], author=meta['author'], creator='boringassbooks.com', **kw)
        self.meta, self.front, self.chap_pages, self.blank_pages = meta, front_pages, set(), set()
        # Mirrored margins: odd pages are rectos (inside margin on the left), even pages are versos.
        w_text = TRIM_W - INSIDE - OUTSIDE
        fr_r = Frame(INSIDE, BOTTOM, w_text, TRIM_H - TOP - BOTTOM, 0, 0, 0, 0, id='r')
        fr_l = Frame(OUTSIDE, BOTTOM, w_text, TRIM_H - TOP - BOTTOM, 0, 0, 0, 0, id='l')
        self.addPageTemplates([PageTemplate(id='R', frames=[fr_r], onPageEnd=self.decorate), PageTemplate(id='L', frames=[fr_l], onPageEnd=self.decorate)])

    def handle_pageBegin(self):
        self.pageTemplate = self.pageTemplates[0 if (self.page + 1) % 2 else 1]
        self._cur_chap = False
        super().handle_pageBegin()

    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == 'head':
            txt = fl.getPlainText()
            if not self._cur_chap or True:
                self.chap_pages.add(self.page)
            self.notify('TOCEntry', (0, txt, self.page - self.front))
        if isinstance(fl, Blank): self.blank_pages.add(self.page)

    def decorate(self, canv, doc):
        pn = doc.page
        if pn <= self.front or pn in self.blank_pages: return
        canv.saveState()
        canv.setFillColor(INK)
        shown = pn - self.front
        canv.setFont('Crimson', 10)
        canv.drawCentredString(TRIM_W / 2 + (INSIDE - OUTSIDE) / 2 * (1 if pn % 2 else -1), BOTTOM - 0.38 * inch, str(shown))
        if pn not in self.chap_pages:
            canv.setFont('Crimson-Italic', 9.5)
            txt = self.meta['author'] if pn % 2 == 0 else self.meta['title']
            canv.drawCentredString(TRIM_W / 2 + (INSIDE - OUTSIDE) / 2 * (1 if pn % 2 else -1), TRIM_H - TOP + 0.3 * inch, txt)
        canv.restoreState()


def interior(key, out_path, pad_to_even=False):
    m = BOOKS[key]
    data = json.load(open(ROOT / 'books' / key / 'read.json', encoding='utf-8'))
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle('toc', fontName='Crimson', fontSize=11, leading=15.5, textColor=INK, leftIndent=18, rightIndent=18)]
    toc.dotsMinLevel = 0
    toc.tableStyle = TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('FONTNAME', (0, 0), (-1, -1), 'Crimson'), ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)])  # default table font is Helvetica (not embedded)
    s = []
    # front matter (owner's order): Boring Ass Books page, QR code for the audio version, title page, copyright page, contents, blank
    nm = ParagraphStyle('nm', parent=center, fontName='Crimson-Semi', fontSize=22, leading=26, spaceAfter=26)
    s += [Spacer(1, 1.6 * inch), Paragraph('This public domain work is brought to you by', ParagraphStyle('n2', parent=center, fontSize=11, spaceAfter=6)), Paragraph('BoringAssBooks.com', nm)]
    code = bedtime_codes.ensure(key, BEDTIME_CODES)
    if code:  # bedtime edition note (owner's wording); codes in tools/bedtime_codes.json, redeemed at boringassbooks.com/bedtime
        s.append(Paragraph(f'This is the Bedtime Edition of <i>{esc(m["title"])}</i>. Your copy also comes with the whole book read aloud, '
                           f'with soft background sounds and a sleep timer. To listen, go to <b>boringassbooks.com/bedtime</b> and enter the code <b>{code}</b>.',
                           ParagraphStyle('bed', parent=center, fontSize=10.5, leading=14.5, spaceAfter=22)))
    for label, txt in data.get('ctx', []):
        s.append(Paragraph(f'<b>{label.upper()}.</b> {txt}', small))
    s.append(PageBreak())
    s += [ListenPage(m['title'], key), Spacer(1, 1), PageBreak()]
    tp = ParagraphStyle('tp', parent=center, fontName='Crimson-Semi', fontSize=34, leading=38, spaceAfter=10)
    s += [Spacer(1, 1.9 * inch), Paragraph(esc(m['title']).upper(), tp)]
    if m.get('subtitle'): s.append(Paragraph(f'<i>{esc(m["subtitle"])}</i>', ParagraphStyle('st', parent=center, fontSize=14, leading=18, spaceAfter=40)))
    s += [Spacer(1, 30), Paragraph(esc(m['author']), ParagraphStyle('au', parent=center, fontSize=15, leading=19)), PageBreak()]
    s += [Spacer(1, 3.4 * inch), Paragraph(f'<i>{esc(m["title"])}</i> is in the public domain. This edition is brought to you by BoringAssBooks.com.', small),
          Spacer(1, 8), Paragraph('Printed in the United States by Amazon KDP', small), PageBreak()]
    s += [Paragraph('Contents', ParagraphStyle('contents', parent=head, spaceBefore=30, spaceAfter=18)), toc, PageBreak()]
    s += [Blank(), Spacer(1, 1)]
    if key in LANGUAGE_NOTES:
        s += [Spacer(1, 2.6 * inch), Paragraph('A note on the language', ParagraphStyle('ln', parent=center, fontName='Crimson-Semi', fontSize=14, leading=18, spaceAfter=10)),
              Paragraph(LANGUAGE_NOTES[key], ParagraphStyle('lt', parent=center, fontSize=11, leading=15.5))]
    s.append(PageBreak())
    first_head = True
    nxt_first = False
    for kind, t in data['items']:
        if kind == 'h':
            if not first_head: s.append(PageBreak())
            first_head = False
            s += [Spacer(1, 0.9 * inch), Paragraph(esc(t), head)]
            nxt_first = True
        else:
            s.append(Paragraph(esc(t), first if nxt_first else body)); nxt_first = False
    if pad_to_even:
        s += [PageBreak(), Blank(), Spacer(1, 1)]
    doc = Doc(str(out_path), m, front_pages=6)
    doc.multiBuild(s)
    return doc.page


def draw_back_note(c, note, x, y, width, size, leading, color):
    """The bedtime-code note on a back cover, set off by a thin rule. y is the bottom of the blurb."""
    y -= 0.12 * inch
    c.setStrokeColor(color); c.setLineWidth(0.6); c.line(x + width / 2 - 0.5 * inch, y, x + width / 2 + 0.5 * inch, y)
    st = ParagraphStyle('note', fontName='Crimson', fontSize=size, leading=leading, alignment=TA_CENTER, textColor=color)
    p = Paragraph(note, st); w, h = p.wrap(width, 2 * inch); p.drawOn(c, x, y - 0.2 * inch - h)


def cover(key, pages, out_path):
    m = BOOKS[key]
    spine = pages * 0.0025 * inch          # cream paper
    bleed = 0.125 * inch
    W = 2 * TRIM_W + spine + 2 * bleed
    H = TRIM_H + 2 * bleed
    DPI = 300
    # Front artwork: full width of the front panel plus bleed, vertically extended with a soft mirrored edge.
    art = Image.open(ROOT / 'books' / key / (re.sub(r'[^A-Za-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', m['title']).encode('ascii', 'ignore').decode()).strip('-') + '-cover-with-words.jpg')).convert('RGB')
    fw = int(round((TRIM_W + bleed) / inch * DPI)); fh = int(round(H / inch * DPI))
    ah = int(round(art.height * fw / art.width))
    art = art.resize((fw, ah), Image.LANCZOS)
    canvas_img = Image.new('RGB', (fw, fh))
    y0 = (fh - ah) // 2
    canvas_img.paste(art, (0, y0))
    pad = y0
    if pad > 0:
        top = art.crop((0, 0, fw, pad)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(14))
        bot = art.crop((0, ah - (fh - y0 - ah), fw, ah)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(14))
        canvas_img.paste(top, (0, 0)); canvas_img.paste(bot, (0, y0 + ah))
    px = art.crop((0, ah - 40, fw, ah)).resize((1, 1), Image.BOX).getpixel((0, 0))
    bg = Color(px[0] / 255, px[1] / 255, px[2] / 255)
    tmp = ROOT / 'books' / key / '_front.jpg'
    canvas_img.save(tmp, quality=95, dpi=(DPI, DPI))

    c = pdfcanvas.Canvas(str(out_path), pagesize=(W, H))
    c.setTitle(f'{m["title"]} cover'); c.setAuthor('boringassbooks.com')
    c.setFillColor(bg); c.rect(0, 0, W, H, stroke=0, fill=1)
    front_x = bleed + TRIM_W + spine
    c.drawImage(str(tmp), front_x, 0, width=TRIM_W + bleed, height=H)
    cream = Color(0.957, 0.922, 0.839)
    # back cover
    bx0 = bleed + 0.55 * inch; bw = TRIM_W - 1.1 * inch
    y = H - bleed - 0.85 * inch
    c.setFillColor(cream); c.setFont('Crimson-Semi', 15)
    c.drawCentredString(bleed + TRIM_W / 2, y, m['title'].upper())
    y -= 0.33 * inch
    hook = ParagraphStyle('hook', fontName='Crimson-Italic', fontSize=13.5, leading=18, alignment=TA_CENTER, textColor=cream)
    p = Paragraph(esc(m['hook']), hook); w, h = p.wrap(bw, 2 * inch); p.drawOn(c, bx0, y - h); y -= h + 0.3 * inch
    bs = ParagraphStyle('bk', fontName='Crimson', fontSize=11, leading=15.4, alignment=TA_JUSTIFY, textColor=cream, spaceAfter=8)
    for t in m['blurb']:
        p = Paragraph(esc(t), bs); w, h = p.wrap(bw, 4 * inch); p.drawOn(c, bx0, y - h); y -= h + 9
    if m.get('back_note'): draw_back_note(c, m['back_note'], bx0, y, bw, 11.5, 16, cream)
    # barcode box (KDP places the barcode here); keep it blank white
    c.setFillColorRGB(1, 1, 1)
    c.rect(bleed + TRIM_W - 0.25 * inch - 2 * inch, bleed + 0.25 * inch, 2 * inch, 1.2 * inch, stroke=0, fill=1)
    c.setFillColor(cream); c.setFont('Crimson-Semi', 8.5)
    c.drawString(bx0, bleed + 0.45 * inch, 'BORING ASS BOOKS')
    c.setFont('Crimson', 8.5); c.drawString(bx0, bleed + 0.3 * inch, 'boringassbooks.com')
    # spine (title + author read top to bottom), only when thick enough for text
    if pages >= 80:
        cx = bleed + TRIM_W + spine / 2
        c.saveState(); c.translate(cx, H / 2); c.rotate(-90)
        c.setFillColor(cream)
        c.setFont('Crimson-Semi', min(15, spine / inch * 22)); c.drawString(-H / 2 + bleed + 0.7 * inch, -4.5, m['title'].upper())
        c.setFont('Crimson', min(12, spine / inch * 17)); c.drawRightString(H / 2 - bleed - 0.55 * inch, -4, m['author'].upper())
        c.restoreState()
    c.showPage(); c.save()
    tmp.unlink()
    return W / inch, H / inch, spine / inch


if __name__ == '__main__':
    key = sys.argv[1]
    m = BOOKS[key]
    (ROOT / 'books' / key).mkdir(parents=True, exist_ok=True)
    ip = ROOT / 'books' / key / f'{m["title"]}-interior-kdp.pdf'
    n = interior(key, ip)
    if n % 2:
        n = interior(key, ip, pad_to_even=True)
    print('interior pages', n)
    w, h, sp = cover(key, n, ROOT / 'books' / key / f'{m["title"]}-cover-kdp.pdf')
    print(f'cover {w:.3f} x {h:.3f} in, spine {sp:.3f} in')
