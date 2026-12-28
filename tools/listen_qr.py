"""The "hear this book read aloud" QR code that goes in every version of every book.

The code opens the book's home page, https://boringassbooks.com/books/<slug>/, which has the audio version.
The address is printed under the code. It is on paper for good, so never move or rename books/<slug>/.

    draw(...)        draws the code, address and explanation on a reportlab canvas (print files and the PDF)
    epub_html(...)   the same for the EPUB's Bedtime Edition page, with png(...) as its picture

make_kdp.py, build_books.py and epub_lib.py use these for new files; add_listen_qr.py adds it to files already made.
"""
import io
from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
from reportlab.lib.colors import Color
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Flowable, Paragraph

SITE = 'boringassbooks.com'
HEAD = 'Hear this book read aloud'
PRINT = ('Point your phone’s camera at the code and tap the link that pops up. It opens the home page of <i>{t}</i>, '
         'where you can play the audio version: the whole book, read slowly in a calm voice, with soft background '
         'sounds and a sleep timer. You can also type the address above into any web browser.')
SCREEN = ('Tap the code or the address, or point another phone’s camera at it. It opens the home page of <i>{t}</i>, '
          'where you can play the audio version: the whole book, read slowly in a calm voice, with soft background '
          'sounds and a sleep timer.')
esc = lambda x: x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
address = lambda slug: f'{SITE}/books/{slug}'            # what people read and type
url = lambda slug: f'https://{SITE}/books/{slug}/'       # what the code holds


def matrix(slug):
    q = QRCode(None, QRErrorCorrectLevel.M)
    q.addData(url(slug)); q.make()
    return q.modules


def draw(c, cx, top, width, title, slug, fonts, text=PRINT, size=108):
    """Draw the block centred on cx, starting at y=top. fonts = (regular, bold). Returns (bottom, link box)."""
    ink = Color(0.07, 0.07, 0.07)
    reg, bold = fonts
    c.saveState(); c.setFillColor(ink)
    y = top - 16
    c.setFont(bold, 16); c.drawCentredString(cx, y, HEAD)
    y -= 18 + size
    m = matrix(slug); n = len(m); u = size / n; x0 = cx - size / 2
    p = c.beginPath()
    for r, row in enumerate(m):
        k = 0
        while k < n:                                     # one rectangle per run of dark squares: no hairline gaps
            if not row[k]: k += 1; continue
            e = k
            while e < n and row[e]: e += 1
            p.rect(x0 + k * u, y + size - (r + 1) * u, (e - k) * u, u); k = e
    c.drawPath(p, stroke=0, fill=1)
    lines, fs = [address(slug)], 11.5
    if c.stringWidth(lines[0], bold, 8.5) > width: lines = [f'{SITE}/books/', slug]   # a very long title takes two lines
    while max(c.stringWidth(t, bold, fs) for t in lines) > width: fs -= 0.25
    y -= 12
    for t in lines: y -= 12; c.setFont(bold, fs); c.drawCentredString(cx, y, t)
    box = (cx - width / 2, y - 6, cx + width / 2, y + 12 + 12 * len(lines) + size)
    st = ParagraphStyle('listen', fontName=reg, fontSize=10.5, leading=14.5, alignment=TA_CENTER, textColor=ink)
    w = min(width, 325)
    para = Paragraph(text.format(t=esc(title)), st); _, h = para.wrap(w, 400)
    y -= 12; para.drawOn(c, cx - w / 2, y - h)
    c.restoreState()
    return y - h, box


class ListenBlock(Flowable):
    """draw() at the current spot in a reportlab story, for the PDF."""
    def __init__(self, title, slug, fonts): super().__init__(); self.a = (title, slug, fonts)
    def wrap(self, aw, ah): self.width = aw; return aw, 260
    def draw(self):
        _, box = draw(self.canv, self.width / 2, 260, self.width, *self.a, text=SCREEN)
        self.canv.linkURL(url(self.a[1]), box, relative=1)


def png(slug, scale=12, quiet=4):
    from PIL import Image
    m = matrix(slug); n = len(m)
    im = Image.new('1', (n + 2 * quiet,) * 2, 1)
    for r in range(n):
        for k in range(n):
            if m[r][k]: im.putpixel((k + quiet, r + quiet), 0)
    b = io.BytesIO(); im.resize((im.width * scale,) * 2, Image.NEAREST).save(b, 'PNG')
    return b.getvalue()


PNG_NAME = 'listen-qr.png'


def epub_html(title, slug):
    return (f'<div style="margin-top:2.5em;text-align:center"><p class="c"><b>{HEAD}</b></p>'
            f'<p class="c"><a href="{url(slug)}"><img src="{PNG_NAME}" alt="QR code that opens {url(slug)}" style="width:10em;height:auto"/></a></p>'
            f'<p class="c"><a href="{url(slug)}"><b>{address(slug)}</b></a></p>'
            f'<p class="c">{SCREEN.format(t=esc(title))}</p></div>')
