#!/usr/bin/env python3
"""Build PDF + EPUB for each public domain title from Project Gutenberg plain text.
Usage: python3 tools/build_books.py SRC_DIR OUT_DIR   (SRC_DIR has pride.txt moby.txt drac.txt jekyll.txt frank.txt)"""
import re, sys, os
from pathlib import Path
from reportlab.lib.pagesizes import A5
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, PageBreak, NextPageTemplate
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from ebooklib import epub

SRC, OUT = sys.argv[1], sys.argv[2]
ASSETS = Path(__file__).resolve().parents[1] / 'assets'
os.makedirs(OUT, exist_ok=True)
HEAD = re.compile(r'^(SECTION|CHAPTER|Chapter|LETTER|Letter|BOOK|Book|PART|Part|VOLUME|Volume|STAVE)\b.{0,60}$')

EXTRA_HEADS = set()

def fix_war(ps):
    out, i = [], 0
    while i < len(ps):
        if re.fullmatch(r'[IVXL]+\.', ps[i]) and i + 1 < len(ps) and ps[i+1].upper() == ps[i+1]:
            out.append('Chapter ' + ps[i][:-1]); out.append('_' + _title_case(ps[i+1].rstrip('.')) + '_'); i += 2
        elif ps[i] in ('BOOK ONE', 'BOOK TWO') and i + 1 < len(ps):
            out.append(ps[i].title()); out.append('_' + _title_case(ps[i+1].rstrip('.')) + '_'); i += 2
        else:
            out.append(ps[i]); i += 1
    return out


def is_head(p):
    if p in EXTRA_HEADS: return True
    if len(p) > 70 or p[0] in '"\u201c\u2018\'[(': return False
    if HEAD.match(p): return True
    letters = [c for c in p if c.isalpha()]
    return len(letters) >= 3 and p.upper() == p and len(p) < 60 and not p.endswith(('.', ',', '"', ';')) or \
        (len(letters) >= 3 and p.upper() == p and p.endswith('.') and len(p) < 40)

def fix_carmilla(ps):
    ps = ps[:[i for i, p in enumerate(ps) if p.startswith('Other books by')][-1] - 1]  # drop the trailing ad list
    ps = [(p.replace('_', '', 1) if p.startswith('_') else p[::-1].replace('_', '', 1)[::-1]) if p.count('_') % 2 else p for p in ps]
    return merge_numerals(ps)

def fix_garden(ps):
    out, i = [], 0
    while i < len(ps):
        if re.fullmatch(r'CHAPTER [IVXL]+', ps[i]) and i + 1 < len(ps):
            h = f"{ps[i].split()[1]}. {ps[i+1]}"; EXTRA_HEADS.add(h); out.append(h); i += 2
        else:
            out.append(ps[i]); i += 1
    return out

def _merge_next(ps, pat, label):
    """Join a bare chapter-number paragraph with the title paragraph after it into one heading."""
    out, i = [], 0
    while i < len(ps):
        m = re.fullmatch(pat, ps[i])
        if m and i + 1 < len(ps):
            h = label(ps[i], ps[i+1]); EXTRA_HEADS.add(h); out.append(h); i += 2
        else:
            out.append(ps[i]); i += 1
    return out

def fix_tarzan(ps):
    cut = [i for i, p in enumerate(ps) if p.startswith('FOR THE FURTHER ADVENTURES')]
    return _merge_next(ps[:cut[0]] if cut else ps, r'Chapter [IVXL]+', lambda a, b: f"{a.split()[1]}. {b}")
def fix_treasure(ps): return _merge_next(ps, r'\d+', lambda a, b: f"{a}. {b}")
def fix_sherlock(ps): return ['* * *' if re.fullmatch(r'[IVX]+\.', p) else p for p in ps]
def fix_gatsby(ps):
    out = []
    for p in ps:
        if re.fullmatch(r'[IVX]+', p): p = f'Chapter {p}'; EXTRA_HEADS.add(p)
        out.append(p)
    return out
def fix_pooh(ps):
    out, i = [], 0
    while i < len(ps):
        out.append(ps[i])
        if re.fullmatch(r'CHAPTER [IVXL]+', ps[i]) and i + 1 < len(ps) and ps[i+1].startswith('IN WHICH'):
            out.append('_In' + ps[i+1][2:] + '_'); i += 1
        i += 1
    return out

def merge_numerals(ps):
    """Join a lone roman-numeral paragraph with the chapter title that follows it ('I', 'Introduction' -> 'I. Introduction')."""
    out, i = [], 0
    while i < len(ps):
        if re.fullmatch(r'[IVX]+', ps[i]) and i + 1 < len(ps):
            h = f"{ps[i]}. {ps[i+1].strip('_')}"; EXTRA_HEADS.add(h); out.append(h); i += 2
        else:
            out.append(ps[i]); i += 1
    return out

def _title_case(t):
    small = {'of', 'the', 'and', 'in', 'to', 'a', 'an', 'with', 'by', 'for', 'on', 'at', 'from', 'his', 'her', 'is', 'as', 'or', 'which', 'that', 'into'}
    words = t.lower().split(' ')
    out = [w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words)]
    r = ' '.join(out)
    r = re.sub(r"(\w)'S\b", lambda m: m.group(1) + "'s", r)
    r = re.sub(r"'(\w)", lambda m: "'" + m.group(1).upper(), r) if False else r
    return r

def _chapter_then_title(ps, pat):
    """A bare 'CHAPTER N' paragraph followed by an ALL-CAPS title paragraph -> heading + italic title line."""
    out, i = [], 0
    while i < len(ps):
        m = re.fullmatch(pat, ps[i])
        if m and i + 1 < len(ps) and ps[i+1].upper() == ps[i+1] and len(ps[i+1]) > 8:
            out.append(re.sub(r'\.$', '', ps[i])); out.append('_' + _title_case(ps[i+1]) + '_'); i += 2
        else:
            out.append(ps[i]); i += 1
    return out

def fix_quixote(ps):
    ps = [p for p in ps if p != '===']
    try:
        a = [i for i, p in enumerate(ps) if p == 'END OF PART I.'][0]
        b = [i for i, p in enumerate(ps) if p == 'PART II.'][0]
        ps = ps[:a + 1] + ps[b:]
    except IndexError:
        pass
    return _chapter_then_title(ps, r'CHAPTER [IVXLC]+\.')

def fix_eighty(ps): return _chapter_then_title(ps, r'Chapter [IVXL]+')

def fix_monte(ps):
    cut = [i for i, p in enumerate(ps) if p == 'FOOTNOTES:' or re.match(r'\d+ \(return\) \[', p)]
    if cut: ps = ps[:cut[0]]
    return [p for p in ps if not re.fullmatch(r'\d{4}m', p)]

def fix_gulliver(ps):
    out = []
    for i, p in enumerate(ps):
        if p == 'FOOTNOTES:': break
        p = re.sub(r' ?\{\d+[a-z]?\}', '', p)
        out.append(p)
    # chapter argument paragraph (right after "CHAPTER X.") in italics
    res, k = [], 0
    for j, p in enumerate(out):
        if j and re.fullmatch(r'CHAPTER [IVXL]+\.', out[j-1]) and '_' not in p: p = '_' + p + '_'
        res.append(p)
    EXTRA_HEADS.update(p for p in res if p.startswith('PART '))
    return res

def fix_lesmis(ps):
    for i, p in enumerate(ps):
        if p.startswith('FOOTNOTES:'): ps = ps[:i]; break
    out = []
    for p in ps:
        if p == 'Enlarge': continue
        if re.match(r'(VOLUME|BOOK)\b', p) and 'CHAPTER I--' in p: continue   # per-volume contents lists
        out.append(p)
    EXTRA_HEADS.update(p for p in out if re.match(r'(VOLUME|BOOK|CHAPTER) [^a-z]*$', p))
    return out

BOOKS = [
 dict(src='pride.txt', cover=ASSETS / 'pride-and-prejudice-cover.jpg', title='Pride and Prejudice', author='Jane Austen', start=lambda ps: ps.index('Chapter 1')),
 dict(src='frank.txt', title='Frankenstein', author='Mary Wollstonecraft Shelley', cover=ASSETS / 'frankenstein-cover.jpg',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'Letter 1'][-1]),
 dict(src='drac.txt', cover=ASSETS / 'dracula-cover.jpg', title='Dracula', author='Bram Stoker',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'CHAPTER I'][-1]),
 dict(src='moby.txt', cover=ASSETS / 'moby-dick-cover.jpg', title='Moby-Dick', author='Herman Melville', start=lambda ps: ps.index('ETYMOLOGY.')),
 dict(src='jekyll.txt', cover=ASSETS / 'jekyll-and-hyde-cover.jpg', title='The Strange Case of Dr Jekyll and Mr Hyde', author='Robert Louis Stevenson',
      start=lambda ps: ps.index('STORY OF THE DOOR')),
 dict(src='walden.txt', cover=ASSETS / 'walden-cover.jpg', title='Walden', subtitle='or, Life in the Woods', author='Henry David Thoreau',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'Economy'][-1],
      end=lambda ps: [i for i, p in enumerate(ps) if p == 'ON THE DUTY OF CIVIL DISOBEDIENCE'][-1],
      heads={'Economy', 'Where I Lived, and What I Lived For', 'Reading', 'Sounds', 'Solitude', 'Visitors',
             'The Bean-Field', 'The Village', 'The Ponds', 'Baker Farm', 'Higher Laws', 'Brute Neighbors',
             'House-Warming', 'Former Inhabitants and Winter Visitors', 'Winter Animals', 'The Pond in Winter',
             'Spring', 'Conclusion'}),
 dict(src='wuth.txt', cover=ASSETS / 'wuthering-heights-cover.jpg', title='Wuthering Heights', author='Emily Brontë',
      start=lambda ps: ps.index('CHAPTER I')),
 dict(src='peter.txt', cover=ASSETS / 'peter-pan-cover.jpg', title='Peter Pan', author='J. M. Barrie',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('Chapter 1 PETER')][-1]),
 dict(src='great.txt', cover=ASSETS / 'great-expectations-cover.jpg', title='Great Expectations', author='Charles Dickens',
      start=lambda ps: ps.index('Chapter I')),
 dict(src='dorian.txt', cover=ASSETS / 'dorian-gray-cover.jpg', title='The Picture of Dorian Gray', author='Oscar Wilde',
      start=lambda ps: ps.index('THE PREFACE')),
 dict(src='oz.txt', cover=ASSETS / 'wizard-of-oz-cover.jpg', title='The Wonderful Wizard of Oz', author='L. Frank Baum',
      start=lambda ps: ps.index('Introduction'),
      heads={'Introduction', 'THE WONDERFUL WIZARD OF OZ', '1. The Cyclone', '2. The Council with the Munchkins', '3. How Dorothy Saved the Scarecrow', '4. The Road Through the Forest', '5. The Rescue of the Tin Woodman', '6. The Cowardly Lion', '7. The Journey to the Great Oz', '8. The Deadly Poppy Field', '9. The Queen of the Field Mice', '10. The Guardian of the Gates', '11. The Emerald City of Oz', '12. The Search for the Wicked Witch', '13. The Rescue', '14. The Winged Monkeys', '15. The Discovery of Oz the Terrible', '16. The Magic Art of the Great Humbug', '17. How the Balloon Was Launched', '18. Away to the South', '19. Attacked by the Fighting Trees', '20. The Dainty China Country', '21. The Lion Becomes the King of Beasts', '22. The Country of the Quadlings', "23. Glinda The Good Witch Grants Dorothy's Wish", '24. Home Again'}),
 dict(src='carm.txt', cover=ASSETS / 'carmilla-cover.jpg', title='Carmilla', author='J. Sheridan Le Fanu',
      start=lambda ps: ps.index('PROLOGUE'), fix=fix_carmilla, heads={'PROLOGUE'}),
 dict(src='time.txt', cover=ASSETS / 'the-time-machine-cover.jpg', title='The Time Machine', subtitle='An Invention', author='H. G. Wells',
      start=lambda ps: ps.index('I'), fix=merge_numerals, heads={'Epilogue', 'EPILOGUE'}),
 dict(src='alice.txt', cover=ASSETS / 'alice-in-wonderland-cover.jpg', title='Alice’s Adventures in Wonderland', author='Lewis Carroll',
      start=lambda ps: ps.index('CHAPTER I. Down the Rabbit-Hole')),
 dict(src='wind.txt', cover=ASSETS / 'wind-in-the-willows-cover.jpg', title='The Wind in the Willows', author='Kenneth Grahame',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'I. THE RIVER BANK'][-1]),
 dict(src='garden.txt', cover=ASSETS / 'secret-garden-cover.jpg', title='The Secret Garden', author='Frances Hodgson Burnett',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'CHAPTER I'][-1], fix=fix_garden),
 dict(src='grimm.txt', cover=ASSETS / 'grimms-fairy-tales-cover.jpg', title='Grimms’ Fairy Tales', author='The Brothers Grimm',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'THE GOLDEN BIRD'][-1]),
 dict(src='sherlock.txt', cover=ASSETS / 'sherlock-holmes-cover.jpg', title='The Adventures of Sherlock Holmes', author='Sir Arthur Conan Doyle',
      start=lambda ps: ps.index('ADVENTURE I. A SCANDAL IN BOHEMIA'), fix=fix_sherlock),
 dict(src='carol.txt', cover=ASSETS / 'christmas-carol-cover.jpg', title='A Christmas Carol', subtitle='In Prose, Being a Ghost Story of Christmas', author='Charles Dickens',
      start=lambda ps: [i for i, p in enumerate(ps) if p.upper().startswith('STAVE I:')][-1]),
 dict(src='treasure.txt', cover=ASSETS / 'treasure-island-cover.jpg', title='Treasure Island', author='Robert Louis Stevenson',
      start=lambda ps: ps.index('PART ONE--The Old Buccaneer'), fix=fix_treasure),
 dict(src='gatsby.txt', cover=ASSETS / 'great-gatsby-cover.jpg', title='The Great Gatsby', author='F. Scott Fitzgerald',
      start=lambda ps: ps.index('I'), fix=fix_gatsby),
 dict(src='pooh.txt', cover=ASSETS / 'winnie-the-pooh-cover.jpg', title='Winnie-the-Pooh', author='A. A. Milne',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'INTRODUCTION'][-1], fix=fix_pooh),
 dict(src='tarzan.txt', cover=ASSETS / 'tarzan-of-the-apes-cover.jpg', title='Tarzan of the Apes', author='Edgar Rice Burroughs',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'Chapter I'][-1], fix=fix_tarzan),
 dict(src='tom.txt', cover=ASSETS / 'tom-sawyer-cover.jpg', title='The Adventures of Tom Sawyer', author='Mark Twain',
      start=lambda ps: ps.index('PREFACE'), fix=lambda ps: [{'THE AUTHOR.': 'The Author.', 'HARTFORD, 1876.': 'Hartford, 1876.'}.get(p, p) for p in ps]),
 dict(src='huck.txt', cover=ASSETS / 'huckleberry-finn-cover.jpg', title='Adventures of Huckleberry Finn', author='Mark Twain',
      start=lambda ps: ps.index('EXPLANATORY'), fix=lambda ps: [{'THE AUTHOR.': 'The Author.', 'THE END. YOURS TRULY, _HUCK FINN_.': 'The end. Yours truly, _Huck Finn_.'}.get(p, p) for p in ps if p != 'HUCKLEBERRY FINN']),

 dict(src='med.txt', cover=ASSETS / 'meditations-cover.jpg', title='Meditations', subtitle='The Thoughts of the Emperor Marcus Aurelius Antoninus', author='Marcus Aurelius',
      start=lambda ps: ps.index('THE FIRST BOOK'), end=lambda ps: [i for i, p in enumerate(ps) if p == 'APPENDIX'][-1]),
 dict(src='quixote.txt', cover=ASSETS / 'don-quixote-cover.jpg', title='Don Quixote', author='Miguel de Cervantes',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'VOLUME I.'][0], fix=fix_quixote),
 dict(src='eighty.txt', cover=ASSETS / 'around-the-world-in-80-days-cover.jpg', title='Around the World in 80 Days', author='Jules Verne',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'Chapter I'][0], fix=fix_eighty),
 dict(src='monte.txt', cover=ASSETS / 'count-of-monte-cristo-cover.jpg', title='The Count of Monte Cristo', author='Alexandre Dumas',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('Chapter 1. Marseilles')][-1] - 1, fix=fix_monte),
 dict(src='crime.txt', cover=ASSETS / 'crime-and-punishment-cover.jpg', title='Crime and Punishment', author='Fyodor Dostoevsky',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'PART I'][0]),
 dict(src='looking.txt', cover=ASSETS / 'through-the-looking-glass-cover.jpg', title='Through the Looking-Glass', subtitle='and What Alice Found There', author='Lewis Carroll',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'CHAPTER I. Looking-Glass house'][-1]),
 dict(src='pinocchio.txt', cover=ASSETS / 'pinocchio-cover.jpg', title='Pinocchio', subtitle='The Tale of a Puppet', author='Carlo Collodi',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'CHAPTER I'][-1], fix=lambda ps: _chapter_then_title(ps, r'CHAPTER [IVXLC]+')),
 dict(src='struw.txt', cover=ASSETS / 'struwwelpeter-cover.jpg', title='Struwwelpeter', subtitle='Merry Stories and Funny Pictures', author='Heinrich Hoffmann',
      start=lambda ps: 0, heads=['Cruel Frederick', 'Shock-headed Peter', 'The Dreadful Story of Harriet and the Matches', 'The Story of Augustus', 'The Story of Fidgety Philip', 'The Story of Flying Robert', 'The Story of Johnny Head-in-Air', 'The Story of Little Suck-a-Thumb', 'The Story of the Inky Boys', 'The Story of the Man that went out Shooting']),
 dict(src='warworlds.txt', cover=ASSETS / 'the-war-of-the-worlds-cover.jpg', title='The War of the Worlds', author='H. G. Wells',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'BOOK ONE'][-1], fix=fix_war),
 dict(src='invisible.txt', cover=ASSETS / 'the-invisible-man-cover.jpg', title='The Invisible Man', subtitle='A Grotesque Romance', author='H. G. Wells',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'CHAPTER I'][-1], fix=lambda ps: _chapter_then_title(ps, r'CHAPTER [IVXLC]+')),
 dict(src='moreau.txt', cover=ASSETS / 'the-island-of-doctor-moreau-cover.jpg', title='The Island of Doctor Moreau', author='H. G. Wells',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('I. IN THE DINGEY')][-1], heads={'I. IN THE DINGEY OF THE "LADY VAIN."'}),
 dict(src='leagues.txt', cover=ASSETS / 'twenty-thousand-leagues-cover.jpg', title='Twenty Thousand Leagues Under the Sea', author='Jules Verne',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'PART ONE'][-1],
      fix=lambda ps: [p for p in _chapter_then_title(ps, r'CHAPTER [IVXLC]+') if not (p.upper() == p and len(p) < 40 and not p.startswith(('PART', 'CHAPTER')))]),
 dict(src='flatland.txt', cover=ASSETS / 'flatland-cover.jpg', title='Flatland', subtitle='A Romance of Many Dimensions', author='Edwin A. Abbott',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'PART 1'][-1]),
 dict(src='pkd.txt', cover=ASSETS / 'second-variety-cover.jpg', title='Second Variety and Other Stories', subtitle='Thirteen Early Stories', author='Philip K. Dick',
      start=lambda ps: 0,
      heads=['Second Variety', 'The Hanging Stranger', 'Beyond Lies the Wub', 'The Variable Man', 'The Defenders', 'The Eyes Have It', 'The Skull', 'The Gun', 'Mr. Spaceship', 'Piper in the Woods', 'The Crystal Crypt', 'Beyond the Door', 'Tony and the Beetles']),
 dict(src='new_2600.txt', cover=ASSETS / 'war-and-peace-cover.jpg', title='War and Peace', author='Leo Tolstoy',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'BOOK ONE: 1805'][-1]),
 dict(src='new_829.txt', cover=ASSETS / 'gullivers-travels-cover.jpg', title="Gulliver's Travels", subtitle='Into Several Remote Nations of the World', author='Jonathan Swift',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'THE PUBLISHER TO THE READER.'][-1], fix=fix_gulliver),
 dict(src='new_135.txt', cover=ASSETS / 'les-miserables-cover.jpg', title='Les Misérables', author='Victor Hugo',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'VOLUME I.--FANTINE.'][-1], fix=fix_lesmis),
]

def load(b):
    t = open(os.path.join(SRC, b['src']), encoding='utf-8-sig', errors='replace').read()
    s = t.find('*** START'); s = t.find('\n', s) if s != -1 else 0
    e = t.find('*** END'); body = t[s:e if e != -1 else None]
    ps = [re.sub(r'\s+', ' ', p).strip() for p in body.split('\n\n') if p.strip()]
    stop = b['end'](ps) if 'end' in b else len(ps)
    ps = ps[b['start'](ps):stop]
    if 'fix' in b: ps = b['fix'](ps)
    out = []
    for p in ps:
        if p.startswith(('End of the Project', 'End of Project')): break
        p = re.sub(r'\{pg \d+\}', '', p)
        p = re.sub(r'\[Illustration[^\]]*\]', '', p).strip()
        p = p.replace('—', ', ') if False else p
        if p: out.append(p)
    return out

def esc(x):
    x = x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return re.sub(r'_(.+?)_', r'<i>\1</i>', x)

base = ParagraphStyle('b', fontName='Times-Roman', fontSize=10.5, leading=15, alignment=TA_JUSTIFY, spaceAfter=7, firstLineIndent=14)
head = ParagraphStyle('h', fontName='Times-Bold', fontSize=15, leading=19, alignment=TA_CENTER, spaceBefore=26, spaceAfter=14)
tit = ParagraphStyle('t', fontName='Times-Bold', fontSize=26, leading=30, alignment=TA_CENTER, spaceAfter=10)
sub = ParagraphStyle('s', fontName='Times-Italic', fontSize=14, leading=18, alignment=TA_CENTER, spaceAfter=6)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from book_context import CONTEXT

def ctx_html(title):
    out = []
    for label, items in CONTEXT.get(title, []):
        body = ' '.join((f'<i>{esc(pl)}:</i> ' if pl else '') + esc(tx) for pl, tx in items)
        out.append((esc(label), body))
    return out

def make_pdf(b, ps, path):
    cover = b.get('cover')
    def draw_cover(c, d):
        c.setFillColorRGB(0.04, 0.04, 0.04)
        c.rect(0, 0, *A5, stroke=0, fill=1)
        c.drawImage(str(cover), 0, 0, *A5, preserveAspectRatio=True)
    use_caps = not any(HEAD.match(p) for p in ps if is_head(p))  # books with no 'Chapter N' headings (Jekyll) use caps titles
    class Doc(BaseDocTemplate):
        # Track chapter headings so the running footer shows the chapter (or the book title) on each page.
        first_on_page = None
        last_head = None
        def afterFlowable(self, fl):
            if isinstance(fl, Paragraph) and fl.style.name == 'h':
                txt = fl.getPlainText().strip()
                if not (HEAD.match(txt) or use_caps):
                    return
                if self.first_on_page is None:
                    self.first_on_page = txt
                self.last_head = txt
    def foot(c, d):
        label = d.first_on_page or d.last_head or b['title']
        d.first_on_page = None
        front = 2 + int(bool(cover))
        if d.page <= front:
            return  # Boring Ass Books page and title page: no running footer
        label = label if len(label) <= 48 else label[:47] + '\u2026'
        c.setFont('Times-Roman', 8)
        c.drawCentredString(A5[0] / 2, 22, f'{label}  \u00b7  {d.page - front}')
    doc = Doc(path, pagesize=A5, leftMargin=40, rightMargin=40, topMargin=45, bottomMargin=48,
              title=b['title'], author=b['author'])
    if cover:
        doc.addPageTemplates([PageTemplate(id='cover', frames=[Frame(0, 0, *A5)], onPage=draw_cover)])
    doc.addPageTemplates([PageTemplate(id='p', frames=[Frame(40, 48, A5[0] - 80, A5[1] - 93)], onPageEnd=foot)])
    cl = ParagraphStyle('cl', parent=sub, fontSize=7.5, leading=9, spaceBefore=7, textColor=colors.HexColor('#444444'))
    cb = ParagraphStyle('cb', parent=sub, fontSize=8.5, leading=11.5, textColor=colors.HexColor('#222222'))
    ctx = []
    for label, body in ctx_html(b['title']):
        ctx += [Paragraph('<b>' + label.upper() + '</b>', cl), Paragraph(body, cb)]
    nm = ParagraphStyle('n', parent=sub, fontSize=13, leading=16)
    st = [Spacer(1, 70), Paragraph('This public domain work is brought to you by', ParagraphStyle('n2', parent=sub, fontSize=9, spaceAfter=5)), Paragraph('BoringAssBooks.com', nm),
          Spacer(1, 30)] + ctx + [PageBreak(),
          Spacer(1, 170), Paragraph(esc(b['title']).upper(), tit)] + ([Spacer(1, 8), Paragraph(esc(b['subtitle']), sub)] if b.get('subtitle') else []) + [Spacer(1, 16), Paragraph(esc(b['author']), sub), PageBreak()]
    for p in ps:
        st.append(Paragraph(esc(p), head if is_head(p) else base))
    if cover:
        st[:0] = [NextPageTemplate('p'), Spacer(1, 1), PageBreak()]
    doc.build(st)

def make_epub(b, ps, path):
    bk = epub.EpubBook(); bk.set_identifier('bab-' + re.sub(r'\W+', '-', b['title'].lower()))
    bk.set_title(b['title']); bk.set_language('en'); bk.add_author(b['author'])
    chapters, cur, name = [], [], b['title']
    def flush():
        if cur:
            c = epub.EpubHtml(title=name, file_name=f'c{len(chapters):04d}.xhtml', lang='en')
            c.content = f'<h2>{esc(name)}</h2>' + ''.join(f'<p>{esc(x)}</p>' for x in cur)
            chapters.append(c)
    for p in ps:
        if is_head(p) and (len(p) < 60 or p in EXTRA_HEADS):
            flush(); cur, name = [], p
        else:
            cur.append(p)
    flush()
    bp = epub.EpubHtml(title='BoringAssBooks.com', file_name='bab.xhtml', lang='en')
    bp.content = ('<div style="text-align:center"><p>This public domain work is brought to you by</p><h1>BoringAssBooks.com</h1>'
                  + ''.join(f'<p style="font-size:0.9em"><b>{l}</b><br/>{t}</p>' for l, t in ctx_html(b['title'])) + '</div>')
    bk.add_item(bp)
    tp = epub.EpubHtml(title='Title page', file_name='title.xhtml', lang='en')
    tp.content = f'<div style="text-align:center;margin-top:30%"><h1>{esc(b["title"])}</h1>' + (f'<p><i>{esc(b["subtitle"])}</i></p>' if b.get('subtitle') else '') + f'<p>{esc(b["author"])}</p></div>'
    bk.add_item(tp)
    for c in chapters: bk.add_item(c)
    bk.toc = chapters; bk.add_item(epub.EpubNcx()); bk.add_item(epub.EpubNav()); bk.spine = [bp, tp, 'nav'] + chapters
    if cover := b.get('cover'):
        # create_page=False plus our own cover page: ebooklib's built-in cover page has empty content and
        # makes write_epub silently drop the nav and cover files.
        bk.set_cover('cover.jpg', cover.read_bytes(), create_page=False)
        cp = epub.EpubHtml(title='Cover', file_name='cover.xhtml', lang='en')
        cp.content = '<div style="text-align:center"><img src="cover.jpg" alt="Cover" style="max-width:100%;height:auto"/></div>'
        bk.add_item(cp)
        bk.spine.insert(0, cp)
    epub.write_epub(path, bk)

ONLY = os.environ.get('ONLY')
for b in BOOKS:
    if ONLY and b['src'] not in ONLY.split(','): continue
    EXTRA_HEADS.clear(); EXTRA_HEADS.update(b.get('heads', ()))
    ps = load(b)
    # text for the on-site reader: [["h"|"p", text], ...]
    import json
    slug = re.sub(r'[^a-z0-9]+', '-', b['title'].lower()).strip('-')
    os.makedirs(os.path.join(OUT, 'read'), exist_ok=True)
    json.dump({'t': b['title'], 'a': b['author'], 'ctx': ctx_html(b['title']), 'items': [['h' if is_head(p) else 'p', p] for p in ps]},
              open(os.path.join(OUT, 'read', slug + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    if os.environ.get('TEXT_ONLY'):
        print(b['title'], len(ps), 'paragraphs (text only)'); continue
    make_pdf(b, ps, os.path.join(OUT, b['title'] + '.pdf'))
    make_epub(b, ps, os.path.join(OUT, b['title'] + '.epub'))
    print(b['title'], len(ps), 'paragraphs')
