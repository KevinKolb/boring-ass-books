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
_BOOKS_DIR = Path(__file__).resolve().parents[1] / 'books'
_COVER_FILE = {"david-copperfield": "David-Copperfield-cover-with-words.jpg", "the-worst-journey-in-the-world": "The-Worst-Journey-in-the-World-cover-with-words.jpg", "the-celtic-twilight": "The-Celtic-Twilight-cover-with-words.jpg", "a-tale-of-two-cities": "A-Tale-of-Two-Cities-cover-with-words.jpg", "my-man-jeeves": "My-Man-Jeeves-cover-with-words.jpg", "the-blue-fairy-book": "The-Blue-Fairy-Book-cover-with-words.jpg", "the-poems-of-emily-dickinson": "The-Poems-of-Emily-Dickinson-cover-with-words.jpg", "the-iliad": "The-Iliad-cover-with-words.jpg", "the-elements-of-style": "The-Elements-of-Style-cover-with-words.jpg", "a-room-with-a-view": "A-Room-with-a-View-cover-with-words.jpg", "the-canterville-ghost": "The-Canterville-Ghost-cover-with-words.jpg", "south": "South-cover-with-words.jpg", "the-diary-of-a-nobody": "The-Diary-of-a-Nobody-cover-with-words.jpg", "the-enchanted-april": "The-Enchanted-April-cover-with-words.jpg", "aesop-s-fables": "Aesop-s-Fables-cover-with-words.jpg", "the-man-who-was-thursday": "The-Man-Who-Was-Thursday-cover-with-words.jpg", "spoon-river-anthology": "Spoon-River-Anthology-cover-with-words.jpg", "life-on-the-mississippi": "Life-on-the-Mississippi-cover-with-words.jpg", "the-lost-world": "The-Lost-World-cover-with-words.jpg", "on-the-origin-of-species": "On-the-Origin-of-Species-cover-with-words.jpg", "soards-guide-book-of-new-orleans": "Soards-Guide-Book-of-New-Orleans-cover-with-words.jpg", "the-times-picayune-guide-to-new-orleans": "The-Times-Picayune-Guide-to-New-Orleans-cover-with-words.jpg", "norman-s-new-orleans-and-environs": "Norman-s-New-Orleans-and-Environs-cover-with-words.jpg", "the-phantom-of-the-opera": "The-Phantom-of-the-Opera-cover-with-words.jpg", "the-federalist-papers": "The-Federalist-Papers-cover-with-words.jpg", "the-red-house-mystery": "The-Red-House-Mystery-cover-with-words.jpg", "a-child-s-garden-of-verses": "A-Child-s-Garden-of-Verses-cover-with-words.jpg", "sense-and-sensibility": "Sense-and-Sensibility-cover-with-words.jpg", "leaves-of-grass": "Leaves-of-Grass-cover-with-words.jpg", "the-story-of-doctor-dolittle": "The-Story-of-Doctor-Dolittle-cover-with-words.jpg", "pride-and-prejudice": "Pride-and-Prejudice-cover-with-words.jpg", "frankenstein": "Frankenstein-cover-with-words.jpg", "dracula": "Dracula-cover-with-words.jpg", "moby-dick": "Moby-Dick-cover-with-words.jpg", "the-strange-case-of-dr-jekyll-and-mr-hyde": "The-Strange-Case-of-Dr-Jekyll-and-Mr-Hyde-cover-with-words.jpg", "walden": "Walden-cover-with-words.jpg", "wuthering-heights": "Wuthering-Heights-cover-with-words.jpg", "peter-pan": "Peter-Pan-cover-with-words.jpg", "great-expectations": "Great-Expectations-cover-with-words.jpg", "the-picture-of-dorian-gray": "The-Picture-of-Dorian-Gray-cover-with-words.jpg", "the-wonderful-wizard-of-oz": "The-Wonderful-Wizard-of-Oz-cover-with-words.jpg", "carmilla": "Carmilla-cover-with-words.jpg", "the-time-machine": "The-Time-Machine-cover-with-words.jpg", "alice-s-adventures-in-wonderland": "Alices-Adventures-in-Wonderland-cover-with-words.jpg", "the-wind-in-the-willows": "The-Wind-in-the-Willows-cover-with-words.jpg", "the-secret-garden": "The-Secret-Garden-cover-with-words.jpg", "grimms-fairy-tales": "Grimms-Fairy-Tales-cover-with-words.jpg", "the-adventures-of-sherlock-holmes": "The-Adventures-of-Sherlock-Holmes-cover-with-words.jpg", "a-christmas-carol": "A-Christmas-Carol-cover-with-words.jpg", "treasure-island": "Treasure-Island-cover-with-words.jpg", "the-great-gatsby": "The-Great-Gatsby-cover-with-words.jpg", "winnie-the-pooh": "Winnie-the-Pooh-cover-with-words.jpg", "tarzan-of-the-apes": "Tarzan-of-the-Apes-cover-with-words.jpg", "the-adventures-of-tom-sawyer": "The-Adventures-of-Tom-Sawyer-cover-with-words.jpg", "adventures-of-huckleberry-finn": "Adventures-of-Huckleberry-Finn-cover-with-words.jpg", "meditations": "Meditations-cover-with-words.jpg", "don-quixote": "Don-Quixote-cover-with-words.jpg", "around-the-world-in-80-days": "Around-the-World-in-80-Days-cover-with-words.jpg", "the-count-of-monte-cristo": "The-Count-of-Monte-Cristo-cover-with-words.jpg", "crime-and-punishment": "Crime-and-Punishment-cover-with-words.jpg", "through-the-looking-glass": "Through-the-Looking-Glass-cover-with-words.jpg", "pinocchio": "Pinocchio-cover-with-words.jpg", "struwwelpeter": "Struwwelpeter-cover-with-words.jpg", "the-war-of-the-worlds": "The-War-of-the-Worlds-cover-with-words.jpg", "the-invisible-man": "The-Invisible-Man-cover-with-words.jpg", "the-island-of-doctor-moreau": "The-Island-of-Doctor-Moreau-cover-with-words.jpg", "twenty-thousand-leagues-under-the-sea": "Twenty-Thousand-Leagues-Under-the-Sea-cover-with-words.jpg", "flatland": "Flatland-cover-with-words.jpg", "second-variety-and-other-stories": "Second-Variety-and-Other-Stories-cover-with-words.jpg", "war-and-peace": "War-and-Peace-cover-with-words.jpg", "gulliver-s-travels": "Gulliver-s-Travels-cover-with-words.jpg", "les-mis-rables": "Les-Miserables-cover-with-words.jpg", "the-scarlet-letter": "The-Scarlet-Letter-cover-with-words.jpg", "heidi": "Heidi-cover-with-words.jpg", "anne-of-green-gables": "Anne-of-Green-Gables-cover-with-words.jpg", "jane-eyre": "Jane-Eyre-cover-with-words.jpg", "robinson-crusoe": "Robinson-Crusoe-cover-with-words.jpg", "the-jungle-book": "The-Jungle-Book-cover-with-words.jpg", "the-autobiography-of-benjamin-franklin": "The-Autobiography-of-Benjamin-Franklin-cover-with-words.jpg", "the-science-of-getting-rich": "The-Science-of-Getting-Rich-cover-with-words.jpg", "the-art-of-war": "The-Art-of-War-cover-with-words.jpg", "the-prince": "The-Prince-cover-with-words.jpg", "the-art-of-public-speaking": "The-Art-of-Public-Speaking-cover-with-words.jpg", "the-interpretation-of-dreams": "The-Interpretation-of-Dreams-cover-with-words.jpg", "the-crowd": "The-Crowd-cover-with-words.jpg", "the-odyssey": "The-Odyssey-cover-with-words.jpg", "the-voyage-of-the-beagle": "The-Voyage-of-the-Beagle-cover-with-words.jpg", "the-arabian-nights": "The-Arabian-Nights-cover-with-words.jpg", "the-hound-of-the-baskervilles": "The-Hound-of-the-Baskervilles-cover-with-words.jpg", "the-velveteen-rabbit": "The-Velveteen-Rabbit-cover-with-words.jpg", "the-diary-of-samuel-pepys": "The-Diary-of-Samuel-Pepys-cover-with-words.jpg", "little-women": "Little-Women-cover-with-words.jpg", "the-call-of-the-wild": "The-Call-of-the-Wild-cover-with-words.jpg", "persuasion": "Persuasion-cover-with-words.jpg", "three-men-in-a-boat": "Three-Men-in-a-Boat-cover-with-words.jpg", "siddhartha": "Siddhartha-cover-with-words.jpg", "the-legend-of-sleepy-hollow": "The-Legend-of-Sleepy-Hollow-cover-with-words.jpg", "gitanjali": "Gitanjali-cover-with-words.jpg", "the-compleat-angler": "The-Compleat-Angler-cover-with-words.jpg", "cranford": "Cranford-cover-with-words.jpg", "the-chemical-history-of-a-candle": "The-Chemical-History-of-a-Candle-cover-with-words.jpg", "the-moonstone": "The-Moonstone-cover-with-words.jpg", "the-histories": "The-Histories-cover-with-words.jpg", "the-book-of-tea": "The-Book-of-Tea-cover-with-words.jpg", "travels-with-a-donkey-in-the-cevennes": "Travels-with-a-Donkey-in-the-Cevennes-cover-with-words.jpg", "black-beauty": "Black-Beauty-cover-with-words.jpg", "kwaidan": "Kwaidan-cover-with-words.jpg", "the-consolation-of-philosophy": "The-Consolation-of-Philosophy-cover-with-words.jpg", "far-from-the-madding-crowd": "Far-from-the-Madding-Crowd-cover-with-words.jpg", "the-natural-history-of-selborne": "The-Natural-History-of-Selborne-cover-with-words.jpg", "just-so-stories": "Just-So-Stories-cover-with-words.jpg", "the-rime-of-the-ancient-mariner": "The-Rime-of-the-Ancient-Mariner-cover-with-words.jpg", "the-mysterious-affair-at-styles": "The-Mysterious-Affair-at-Styles-cover-with-words.jpg", "the-kalevala": "The-Kalevala-cover-with-words.jpg", "a-lady-s-life-in-the-rocky-mountains": "A-Lady-s-Life-in-the-Rocky-Mountains-cover-with-words.jpg", "the-wonderful-adventures-of-nils": "The-Wonderful-Adventures-of-Nils-cover-with-words.jpg", "the-chimes": "The-Chimes-cover-with-words.jpg", "the-cricket-on-the-hearth": "The-Cricket-on-the-Hearth-cover-with-words.jpg", "the-haunted-man-and-the-ghost-s-bargain": "The-Haunted-Man-and-the-Ghost-s-Bargain-cover-with-words.jpg", "the-night-before-christmas-and-other-popular-stories-for-children": "The-Night-Before-Christmas-and-Other-Popular-Stories-for-Children-cover-with-words.jpg", "the-gift-of-the-magi-and-other-stories": "The-Gift-of-the-Magi-and-Other-Stories-cover-with-words.jpg", "the-life-and-adventures-of-santa-claus": "The-Life-and-Adventures-of-Santa-Claus-cover-with-words.jpg", "the-story-of-the-other-wise-man": "The-Story-of-the-Other-Wise-Man-cover-with-words.jpg", "christmas-stories": "Christmas-Stories-cover-with-words.jpg", "ghost-stories-of-an-antiquary": "Ghost-Stories-of-an-Antiquary-cover-with-words.jpg", "the-pilgrim-s-progress": "The-Pilgrim-s-Progress-cover-with-words.jpg", "the-bhagavad-gita": "The-Bhagavad-Gita-cover-with-words.jpg", "the-life-of-the-spider": "The-Life-of-the-Spider-cover-with-words.jpg", "the-railway-children": "The-Railway-Children-cover-with-words.jpg", "a-little-princess": "A-Little-Princess-cover-with-words.jpg", "the-prophet": "The-Prophet-cover-with-words.jpg", "the-innocence-of-father-brown": "The-Innocence-of-Father-Brown-cover-with-words.jpg", "old-christmas": "Old-Christmas-cover-with-words.jpg", "cape-cod": "Cape-Cod-cover-with-words.jpg", "emma": "Emma-cover-with-words.jpg", "the-woman-in-white": "The-Woman-in-White-cover-with-words.jpg", "relativity-the-special-and-general-theory": "Relativity-The-Special-and-General-Theory-cover-with-words.jpg"}
_COVER_SLUG = {"david-copperfield-cover.jpg": "david-copperfield", "worst-journey-cover.jpg": "the-worst-journey-in-the-world", "celtic-twilight-cover.jpg": "the-celtic-twilight", "tale-of-two-cities-cover.jpg": "a-tale-of-two-cities", "my-man-jeeves-cover.jpg": "my-man-jeeves", "blue-fairy-book-cover.jpg": "the-blue-fairy-book", "emily-dickinson-cover.jpg": "the-poems-of-emily-dickinson", "iliad-cover.jpg": "the-iliad", "elements-of-style-cover.jpg": "the-elements-of-style", "room-with-a-view-cover.jpg": "a-room-with-a-view", "canterville-ghost-cover.jpg": "the-canterville-ghost", "south-cover.jpg": "south", "diary-of-a-nobody-cover.jpg": "the-diary-of-a-nobody", "enchanted-april-cover.jpg": "the-enchanted-april", "aesop-cover.jpg": "aesop-s-fables", "thursday-cover.jpg": "the-man-who-was-thursday", "spoon-river-cover.jpg": "spoon-river-anthology", "mississippi-cover.jpg": "life-on-the-mississippi", "lost-world-cover.jpg": "the-lost-world", "origin-of-species-cover.jpg": "on-the-origin-of-species", "soards-guide-cover.jpg": "soards-guide-book-of-new-orleans", "times-picayune-guide-cover.jpg": "the-times-picayune-guide-to-new-orleans", "norman-new-orleans-cover.jpg": "norman-s-new-orleans-and-environs", "phantom-opera-cover.jpg": "the-phantom-of-the-opera", "federalist-papers-cover.jpg": "the-federalist-papers", "red-house-mystery-cover.jpg": "the-red-house-mystery", "child-s-garden-cover.jpg": "a-child-s-garden-of-verses", "sense-and-sensibility-cover.jpg": "sense-and-sensibility", "leaves-of-grass-cover.jpg": "leaves-of-grass", "doctor-dolittle-cover.jpg": "the-story-of-doctor-dolittle", "pride-and-prejudice-cover.jpg": "pride-and-prejudice", "frankenstein-cover.jpg": "frankenstein", "dracula-cover.jpg": "dracula", "moby-dick-cover.jpg": "moby-dick", "jekyll-and-hyde-cover.jpg": "the-strange-case-of-dr-jekyll-and-mr-hyde", "walden-cover.jpg": "walden", "wuthering-heights-cover.jpg": "wuthering-heights", "peter-pan-cover.jpg": "peter-pan", "great-expectations-cover.jpg": "great-expectations", "dorian-gray-cover.jpg": "the-picture-of-dorian-gray", "wizard-of-oz-cover.jpg": "the-wonderful-wizard-of-oz", "carmilla-cover.jpg": "carmilla", "the-time-machine-cover.jpg": "the-time-machine", "alice-in-wonderland-cover.jpg": "alice-s-adventures-in-wonderland", "wind-in-the-willows-cover.jpg": "the-wind-in-the-willows", "secret-garden-cover.jpg": "the-secret-garden", "grimms-fairy-tales-cover.jpg": "grimms-fairy-tales", "sherlock-holmes-cover.jpg": "the-adventures-of-sherlock-holmes", "christmas-carol-cover.jpg": "a-christmas-carol", "treasure-island-cover.jpg": "treasure-island", "great-gatsby-cover.jpg": "the-great-gatsby", "winnie-the-pooh-cover.jpg": "winnie-the-pooh", "tarzan-of-the-apes-cover.jpg": "tarzan-of-the-apes", "tom-sawyer-cover.jpg": "the-adventures-of-tom-sawyer", "huckleberry-finn-cover.jpg": "adventures-of-huckleberry-finn", "meditations-cover.jpg": "meditations", "don-quixote-cover.jpg": "don-quixote", "around-the-world-in-80-days-cover.jpg": "around-the-world-in-80-days", "count-of-monte-cristo-cover.jpg": "the-count-of-monte-cristo", "crime-and-punishment-cover.jpg": "crime-and-punishment", "through-the-looking-glass-cover.jpg": "through-the-looking-glass", "pinocchio-cover.jpg": "pinocchio", "struwwelpeter-cover.jpg": "struwwelpeter", "the-war-of-the-worlds-cover.jpg": "the-war-of-the-worlds", "the-invisible-man-cover.jpg": "the-invisible-man", "the-island-of-doctor-moreau-cover.jpg": "the-island-of-doctor-moreau", "twenty-thousand-leagues-cover.jpg": "twenty-thousand-leagues-under-the-sea", "flatland-cover.jpg": "flatland", "second-variety-cover.jpg": "second-variety-and-other-stories", "war-and-peace-cover.jpg": "war-and-peace", "gullivers-travels-cover.jpg": "gulliver-s-travels", "les-miserables-cover.jpg": "les-mis-rables", "the-scarlet-letter-cover.jpg": "the-scarlet-letter", "heidi-cover.jpg": "heidi", "anne-of-green-gables-cover.jpg": "anne-of-green-gables", "jane-eyre-cover.jpg": "jane-eyre", "robinson-crusoe-cover.jpg": "robinson-crusoe", "the-jungle-book-cover.jpg": "the-jungle-book", "the-autobiography-of-benjamin-franklin-cover.jpg": "the-autobiography-of-benjamin-franklin", "the-science-of-getting-rich-cover.jpg": "the-science-of-getting-rich", "the-art-of-war-cover.jpg": "the-art-of-war", "the-prince-cover.jpg": "the-prince", "the-art-of-public-speaking-cover.jpg": "the-art-of-public-speaking", "the-interpretation-of-dreams-cover.jpg": "the-interpretation-of-dreams", "the-crowd-cover.jpg": "the-crowd", "the-odyssey-cover.jpg": "the-odyssey", "the-voyage-of-the-beagle-cover.jpg": "the-voyage-of-the-beagle", "the-arabian-nights-cover.jpg": "the-arabian-nights", "the-hound-of-the-baskervilles-cover.jpg": "the-hound-of-the-baskervilles", "the-velveteen-rabbit-cover.jpg": "the-velveteen-rabbit", "the-diary-of-samuel-pepys-cover.jpg": "the-diary-of-samuel-pepys", "little-women-cover.jpg": "little-women", "the-call-of-the-wild-cover.jpg": "the-call-of-the-wild", "persuasion-cover.jpg": "persuasion", "three-men-in-a-boat-cover.jpg": "three-men-in-a-boat", "siddhartha-cover.jpg": "siddhartha", "sleepy-hollow-cover.jpg": "the-legend-of-sleepy-hollow", "gitanjali-cover.jpg": "gitanjali", "compleat-angler-cover.jpg": "the-compleat-angler", "cranford-cover.jpg": "cranford", "candle-cover.jpg": "the-chemical-history-of-a-candle", "moonstone-cover.jpg": "the-moonstone", "histories-cover.jpg": "the-histories", "book-of-tea-cover.jpg": "the-book-of-tea", "travels-with-a-donkey-cover.jpg": "travels-with-a-donkey-in-the-cevennes", "black-beauty-cover.jpg": "black-beauty", "kwaidan-cover.jpg": "kwaidan", "consolation-cover.jpg": "the-consolation-of-philosophy", "madding-cover.jpg": "far-from-the-madding-crowd", "selborne-cover.jpg": "the-natural-history-of-selborne", "just-so-cover.jpg": "just-so-stories", "ancient-mariner-cover.jpg": "the-rime-of-the-ancient-mariner", "styles-cover.jpg": "the-mysterious-affair-at-styles", "kalevala-cover.jpg": "the-kalevala", "rocky-mountains-cover.jpg": "a-lady-s-life-in-the-rocky-mountains", "nils-cover.jpg": "the-wonderful-adventures-of-nils", "chimes-cover.jpg": "the-chimes", "cricket-cover.jpg": "the-cricket-on-the-hearth", "haunted-man-cover.jpg": "the-haunted-man-and-the-ghost-s-bargain", "night-before-christmas-cover.jpg": "the-night-before-christmas-and-other-popular-stories-for-children", "gift-of-the-magi-cover.jpg": "the-gift-of-the-magi-and-other-stories", "santa-claus-cover.jpg": "the-life-and-adventures-of-santa-claus", "other-wise-man-cover.jpg": "the-story-of-the-other-wise-man", "christmas-stories-cover.jpg": "christmas-stories", "ghost-stories-antiquary-cover.jpg": "ghost-stories-of-an-antiquary", "pilgrims-progress-cover.jpg": "the-pilgrim-s-progress", "bhagavad-gita-cover.jpg": "the-bhagavad-gita", "life-of-the-spider-cover.jpg": "the-life-of-the-spider", "railway-children-cover.jpg": "the-railway-children", "little-princess-cover.jpg": "a-little-princess", "prophet-cover.jpg": "the-prophet", "father-brown-cover.jpg": "the-innocence-of-father-brown", "old-christmas-cover.jpg": "old-christmas", "cape-cod-cover.jpg": "cape-cod", "emma-cover.jpg": "emma", "woman-in-white-cover.jpg": "the-woman-in-white", "relativity-cover.jpg": "relativity-the-special-and-general-theory"}
class _A:
    def __truediv__(self, name): return _BOOKS_DIR / _COVER_SLUG[name] / _COVER_FILE[_COVER_SLUG[name]]
ASSETS = _A()
os.makedirs(OUT, exist_ok=True)
HEAD = re.compile(r'^(SECTION|CHAPTER|Chapter|LETTER|Letter|BOOK|Book|PART|Part|VOLUME|Volume|STAVE)\b.{0,60}$')

EXTRA_HEADS = set()
NOT_HEADS = set()   # short all-caps lines that are not headings (e.g. a signature)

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
    if p in NOT_HEADS: return False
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

def fix_scarlet(ps):
    """Drop the contents list and the second title; turn 'I. THE PRISON DOOR' into 'Chapter I' + italic title."""
    out = []
    for p in ps:
        if p in ('THE SCARLET LETTER', 'INTRODUCTORY TO "THE SCARLET LETTER"'): continue
        m = re.fullmatch(r'([IVXL]+)\. (.+)', p)
        if m:
            out.append(f'Chapter {m.group(1)}'); out.append('_' + _title_case(m.group(2)) + '_')
        elif p == 'THE CUSTOM-HOUSE':
            out.append('The Custom-House')
        else:
            out.append(p)
    EXTRA_HEADS.add('The Custom-House')
    return out

def _tc2(t):
    """Title case that also handles quotes and hyphenated words ('"GOOD-BYE TILL WE MEET AGAIN"')."""
    small = {'of', 'the', 'and', 'in', 'to', 'a', 'an', 'with', 'by', 'for', 'on', 'at', 'from', 'as', 'or', 'into', 'upon'}
    def cap(w, first):
        m = re.match(r'^([^A-Za-z]*)([A-Za-z].*)$', w)
        if not m: return w
        pre, rest = m.groups()
        if not first and rest.lower() in small: return pre + rest.lower()
        return pre + '-'.join(x[:1].upper() + x[1:] for x in rest.split('-'))
    ws = t.lower().split(' ')
    return ' '.join(cap(w, i == 0) for i, w in enumerate(ws))

def _numbered_chapters(ps, pat, split_title=True):
    """'CHAPTER I. TITLE' (or 'CHAPTER I—TITLE') -> 'Chapter I' + italic title line; a bare 'CHAPTER I' becomes 'Chapter I'."""
    out = []
    for p in ps:
        m = re.fullmatch(pat, p)
        if m:
            out.append('Chapter ' + m.group(1))
            if m.lastindex and m.lastindex > 1 and m.group(2): out.append('_' + _tc2(m.group(2).strip()) + '_')
        else:
            out.append(p)
    return out

def fix_heidi(ps): return _numbered_chapters([p for p in ps if not p.startswith('End of The Project')], r'CHAPTER ([IVXL]+)\. (.+)')
def fix_anne(ps):
    ps = [p[1:] if p.startswith('|') else p for p in ps]
    return _numbered_chapters(ps, r'CHAPTER ([IVXL]+)\. (.+)')
def fix_crusoe(ps): return _numbered_chapters(ps, r'CHAPTER ([IVXL]+)\u2014(.+)')
def fix_janeeyre(ps): return _numbered_chapters(ps, r'CHAPTER ([IVXL]+)(?:--(.+))?')
JUNGLE_HEADS = ['Mowgli\u2019s Brothers', 'Hunting-Song of the Seeonee Pack', 'Kaa\u2019s Hunting', 'Road-Song of the Bandar-Log', '\u201cTiger! Tiger!\u201d', 'Mowgli\u2019s Song',
                'The White Seal', 'Seal Lullaby', 'Lukannon', '\u201cRikki-Tikki-Tavi\u201d', 'Darzee\u2019s Chant', 'Toomai of the Elephants', 'Shiv and the Grasshopper',
                'Her Majesty\u2019s Servants', 'Parade Song of the Camp Animals']
def fix_jungle(ps):
    ps = list(ps)
    i = ps.index('The White Seal')
    if ps[i + 2] == 'Seal Lullaby': ps[i + 1], ps[i + 2] = ps[i + 2], ps[i + 1]  # the lullaby's title comes after its verse in the source
    return ps


def _roman_chapters(ps, pat, stop_after=None):
    out = []
    for p in ps:
        m = re.fullmatch(pat, p)
        if m:
            out.append('Chapter ' + m.group(1)); out.append('_' + _tc2(m.group(2).strip().rstrip('.')) + '_')
        else:
            out.append(p)
    return out

def fix_franklin(ps):
    out = []
    for p in ps:
        if p.startswith(('+', '|')) or p in ('1706-1757', 'Form of the pages.') or re.match(r'\[\d+\] ', p): continue
        out.append(re.sub(r'\[\d+\]', '', p))
    return out

def fix_wattles(ps):
    ps = [{'PREFACE.': 'Preface', 'THE AUTHOR.': '_The Author_'}.get(p, p) for p in ps]
    return _roman_chapters(ps, r'CHAPTER ([IVXL]+)\. (.+)')

def fix_suntzu(ps): return _roman_chapters(ps, r'([IVXL]+)\. ([A-Z ,\'-]+)')

def fix_prince(ps):
    ps = [p for p in ps if p not in ('THE PRINCE',) and not p.startswith('(*)')]
    ps = [re.sub(r'\(\*\)', '', p) for p in ps]
    ps = ['Dedication' if p == 'DEDICATION' else p for p in ps]
    return _roman_chapters(ps, r'CHAPTER ([IVXL]+) -- (.+)')

def fix_carnegie(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]
        if re.fullmatch(r'CHAPTER [IVXL]+', p) and i + 1 < len(ps):
            out.append('Chapter ' + p.split()[1]); out.append('_' + _tc2(ps[i + 1]) + '_'); i += 2; continue
        i += 1
        if p in ('FOOTNOTES:', '* * * * *', 'THE ART OF PUBLIC SPEAKING') or re.match(r'\[\d+\] ', p): continue
        if p == 'A FOREWORD': out.append('Foreword'); continue
        if re.fullmatch(r'--[^a-z]+', p): out.append('\u2014' + _tc2(p[2:])); continue
        if re.fullmatch(r'_?[^a-z_]*[A-Z][^a-z_]*_?', p) and len(p) < 80 and any(c.isalpha() for c in p):
            out.append('_' + _tc2(p.strip('_')) + '_'); continue
        out.append(re.sub(r'\[\d+\]', '', p))
    return out

def _caps_italic(p):
    return '_' + _tc2(p.strip('_')) + '_'

def _is_caps_line(p):
    return len(p) < 90 and any(c.isalpha() for c in p) and not re.search(r'[a-z]', p.replace('_', ''))

def fix_dreams(ps):
    ps = list(ps)
    a = ps.index('CONTENTS'); b = ps.index('THE INTERPRETATION OF DREAMS')
    ps = ps[:a] + ps[b + 1:]
    ps = [p for p in ps if p not in ('DREAMS ***',)]
    out, i = [], 0
    pre = {'INTRODUCTORY REMARKS', 'PREFACE TO THE SECOND EDITION', 'PREFACE TO THE THIRD EDITION', "TRANSLATOR\u2019S PREFACE"}
    while i < len(ps):
        p = ps[i]; i += 1
        p = re.sub(r'\[(?:[A-Z]{1,2}|\d+)\]', '', p)
        m = re.fullmatch(r'(VII|VI|V|IV|III|II|I) ([A-Z][A-Z ,\'\u2019-]+)', p)
        if m and m.group(2) not in ('LITERARY INDEX',):
            out.append('Chapter ' + m.group(1)); out.append('_' + _tc2(m.group(2).strip()) + '_')
            if i < len(ps) and _is_caps_line(ps[i]) and not re.fullmatch(r'(VII|VI|V|IV|III|II|I) .*', ps[i]):
                out.append('_' + _tc2(ps[i]) + '_'); i += 1
            continue
        if p in pre: out.append(_tc2(p).replace('\u2019S', '\u2019s')); continue
        if _is_caps_line(p): out.append(_caps_italic(p)); continue
        out.append(p)
    return out

def fix_odyssey(ps):
    # Butler's prose translation: 'Book I' then an ALL-CAPS argument line -> heading + italic summary
    ps = [re.sub(r'\s*\{\d+\}', '', p) for p in ps]
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if re.fullmatch(r'Book [IVXL]+', p) and i < len(ps) and ps[i].upper() == ps[i]:
            out.append(p); out.append('_' + '--'.join(_title_case(x.strip()) for x in re.split(r'-{2,}', ps[i].rstrip('.'))) + '_'); i += 1
            continue
        out.append(p)
    return out

def _caps_lead(p):
    # 'AFTER having', 'APRIL 4th', 'IN THE end' -> normal case for a paragraph's opening caps run
    m = re.match(r"((?:[A-Z][A-Z']+ )+)(?=[a-z0-9])", p) or re.match(r"([A-Z][A-Z']+)(?=[ ,.])", p)
    if not m or len(m.group(1).strip()) < 2: return p
    words = m.group(1).strip().split(' ')
    small = {'THE', 'OF', 'AND', 'A', 'AN', 'IN', 'TO', 'AT', 'ON'}
    fixed = ' '.join(w.capitalize() if (i == 0 or w not in small) else w.lower() for i, w in enumerate(words))
    return fixed + p[len(m.group(1).rstrip()):]

def fix_beagle(ps):
    ps = [p for p in ps if not re.match(r'\[\d+\]', p) and p != 'THE VOYAGE OF THE BEAGLE']
    ps = [re.sub(r'\s*\[\d+\]', '', p) for p in ps]
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p == 'PREFACE': out.append('Preface'); continue
        if re.fullmatch(r'CHAPTER [IVXL]+', p):
            title = _title_case(re.sub(r'[.:]*-{2,}', ', ', ps[i]).rstrip('.'))
            h = ('Chapter ' + p.split()[1] + ': ' + title).replace(' De ', ' de ')
            EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + ps[i + 1].replace('--', ', ').rstrip('.') + '_'); i += 2
            continue
        out.append(_caps_lead(p))
    return out

ARABIAN_HEADS = set()
def fix_arabian(ps):
    out = []
    for p in ps:
        if len(p) < 90 and not re.search(r'[.?!,;:"\'’”]$', p):
            ARABIAN_HEADS.add(p); EXTRA_HEADS.add(p)
        out.append(p)
    return out

def fix_velveteen(ps):
    caps = {'Christmas Morning', 'The Skin Horse Tells His Story', 'Spring Time', 'Summer Days', 'Anxious Times', 'The Fairy Flower', 'At Last! At Last!'}
    ps = ps[[i for i, p in enumerate(ps) if p.startswith('HERE was once')][0]:]
    ps = [p for p in ps if p not in caps and not p.startswith('___')]
    return [p.replace('HERE was once', 'There was once', 1) if i == 0 else p for i, p in enumerate(ps)]

def fix_pepys(ps):
    out, skip = [], False
    for p in ps:
        if p.startswith("ETEXT EDITOR"): skip = True; continue
        if skip: skip = False; continue
        out.append(p)
    txt = '\n\n'.join(out)
    res, depth = [], 0
    for c in txt:  # drop the editors' bracketed notes (Braybrooke/Wheatley), some spanning paragraphs
        if c == '[': depth += 1; continue
        if c == ']' and depth: depth -= 1; continue
        if depth == 0: res.append(c)
    ps = [re.sub(r'\s+', ' ', p).strip() for p in ''.join(res).split('\n\n')]
    ps = [p for p in ps if p]
    MON = re.compile(r'[A-Z]+ \d{4}(-\d{2,4})?')
    m = []
    for p in ps:  # rejoin sentences the notes had split
        if m and not MON.fullmatch(p) and not MON.fullmatch(m[-1]) and (p[0].islower() or p[0] in ',;' or not re.search(r'[.?!"\'’”:)]$', m[-1])):
            m[-1] = m[-1] + ' ' + p
        else: m.append(p)
    out = []
    for p in m:
        p = re.sub(r' +([,;.])', r'\1', p)
        if MON.fullmatch(p): p = _title_case(p.split()[0]) + ' ' + p.split()[1]; EXTRA_HEADS.add(p)
        elif p.upper() == p and len(p) < 60: p = _title_case(p)
        out.append(p)
    return out

def fix_crowd(ps):
    ps = [p for p in ps if not p.startswith('End of The Project') and not re.match(r'\[\d+\] ', p)]
    ps = [re.sub(r'\[\d+\]', '', p) for p in ps]
    ps = ps[ps.index('The following work is devoted to an account of the characteristics of crowds.'):]
    a = ps.index('CONTENTS'); b = ps.index('INTRODUCTION. THE ERA OF CROWDS.')
    ps = ['Preface'] + ps[:a] + ps[b:]
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p == 'INTRODUCTION. THE ERA OF CROWDS.':
            out.append('Introduction'); out.append('_The Era of Crowds_'); continue
        m = re.fullmatch(r'(BOOK|CHAPTER) ([IVXL]+)', p)
        if m and i < len(ps):
            out.append(m.group(1).title() + ' ' + m.group(2)); out.append(_caps_italic(ps[i].rstrip('.'))); i += 1; continue
        if _is_caps_line(p) and p != 'Preface': out.append(_caps_italic(p)); continue
        out.append(p)
    return out

_LW_NUM = 'ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN TWENTY THIRTY FORTY'.split()
def fix_littlewomen(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        m = re.fullmatch(r'CHAPTER ([A-Z-]+)', p)
        if m and i < len(ps):
            n = m.group(1).title()
            if n == 'One': out.append('Part One'); EXTRA_HEADS.add('Part One')
            if n == 'Twenty-Four': out.append('Part Two'); EXTRA_HEADS.add('Part Two')
            h = 'Chapter ' + n; EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _title_case(ps[i]).replace("'S ", "'s ").replace('P.c.', 'P.C.').replace('P.o.', 'P.O.') + '_'); i += 1
            continue
        if p == 'LITTLE WOMEN PART 2': continue
        out.append(_caps_italic_line(p))
    return out

def _caps_italic_line(p):
    # short ALL-CAPS lines inside the text (newspaper headings, poem titles) -> italic, not chapter headings
    if p.upper() == p and len(p) < 60 and re.search('[A-Z]{2}', p) and not p.startswith(('"', "'")):
        return '_' + _title_case(p).replace("'S", "'s") + '_'
    return p

def fix_siddhartha(ps):
    out = []
    for p in ps:
        if p.startswith(('To Romain Rolland', 'Dedicated to Wilhelm')):
            out.append('_' + p + '_'); continue
        if p.upper() == p and len(p) < 40 and re.search('[A-Z]{2}', p):
            h = _title_case(p); EXTRA_HEADS.add(h); out.append(h); continue
        out.append(p)
    return out

def fix_threemen(ps):
    cut = [i for i, p in enumerate(ps) if p == 'Footnotes.']
    if cut: ps = ps[:cut[0]]
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        p = re.sub(r'\[Picture:[^\]]*\]\s*', '', p).strip()
        p = re.sub(r'\s*\{\d+\}', '', p)
        if not p: continue
        if p == 'PREFACE.':
            out.append('Preface'); EXTRA_HEADS.add('Preface'); continue
        if p.startswith('_The chief beauty'):
            out.append('_' + p.replace('_', '') + '_'); continue
        if p.startswith('LONDON, _August_'):
            out.append('London, August, 1889.'); continue
        m = re.fullmatch(r'CHAPTER ([IVXL]+)\.', p)
        if m and i < len(ps):
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + ps[i].replace('_', '') + '_'); i += 1
            continue
        out.append(_caps_italic_line(p))
    return out

def fix_sleepy(ps):
    out = []
    for p in ps:
        if p.startswith('FOUND AMONG THE PAPERS'): out.append('_Found among the papers of the late Diedrich Knickerbocker._'); continue
        if p.startswith('A pleasing land of drowsy head'): out.append('_' + p.replace(' CASTLE OF INDOLENCE.', '') + '_ (Castle of Indolence)'); continue
        if p == 'POSTSCRIPT.': out.append('Postscript'); EXTRA_HEADS.add('Postscript'); continue
        if p.startswith('FOUND IN THE HANDWRITING'): out.append('_Found in the handwriting of Mr. Knickerbocker._'); continue
        if p == 'THE END.': continue
        out.append(p)
    return out

def fix_gitanjali(ps):
    # gitanjali.txt is prepared from PG #7164 with 'SONG n' lines added (the PG text leaves the 103 songs unnumbered)
    out = []
    for p in ps:
        if p == 'INTRODUCTION':
            out += ['Introduction', '_by W. B. Yeats_']; EXTRA_HEADS.add('Introduction'); continue
        m = re.fullmatch(r'SONG (\d+)', p)
        if m:
            h = m.group(1); EXTRA_HEADS.add(h); out.append(h); continue
        out.append(p)
    return out

def fix_angler(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if re.fullmatch(r'The \w+ day', p):
            h = p.title(); EXTRA_HEADS.add(h); out.append(h)
            if i < len(ps) and not re.match(r'(Chapter |Piscator\.|Venator\.)', ps[i]):
                out.append('_' + ps[i] + '_'); i += 1
            continue
        if re.fullmatch(r'Chapter [IVXL]+', p):
            out.append(p)
            if i < len(ps) and len(ps[i]) < 60 and not ps[i].endswith('.'):
                out.append('_' + ps[i] + '_'); i += 1
            continue
        out.append(_caps_italic_line(p))
    return out

def fix_cranford(ps):
    out = []
    for p in ps:
        p = re.sub(r'\[Picture:[^\]]*\]\s*', '', p).strip()
        if not p: continue
        if p.startswith('* * * * *'): break
        m = re.fullmatch(r'CHAPTER ([IVXL]+)—(.+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _title_case(m.group(2)).replace('“your', '“Your') + '_'); continue
        if len(out) > 1 and out[-2].startswith('Chapter ') and out[-1].startswith('_'):
            p = re.sub(r'^((?:I |A )?)([A-Z])([A-Z]+)\b', lambda m: m.group(1) + ((m.group(2) + m.group(3)).lower() if m.group(1) else m.group(2) + m.group(3).lower()), p)  # drop-cap opening word
        out.append(_caps_italic_line(p))
    return out

def fix_candle(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        p = re.sub(r'\[(\d+)\]', '', p)
        if p == 'PREFACE': out.append('Preface'); EXTRA_HEADS.add('Preface'); continue
        if p == 'W. CROOKES.': out.append('_W. Crookes._'); continue
        if p == 'CONTENTS.':
            i = ps.index('THE CHEMICAL HISTORY OF A CANDLE', i) + 1; continue
        if p == 'LECTURE ON PLATINUM.':
            out.append('Lecture on Platinum'); EXTRA_HEADS.add('Lecture on Platinum'); continue
        m = re.fullmatch(r'LECTURE ([IVX]+)\.', p)
        if m:
            h = 'Lecture ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            if i < len(ps) and ps[i].upper() == ps[i]:
                out.append('_' + ps[i].rstrip('.').capitalize().replace('--', ', ') + '_'); i += 1
            continue
        if p == 'SUGAR.': out.append('_Sugar_'); continue
        out.append(p)
    return out

def fix_moonstone(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p == 'PROLOGUE':
            out.append('Prologue'); EXTRA_HEADS.add('Prologue')
            out.append('_' + _title_case(ps[i]) + '_'); i += 1
            out.append('_' + ps[i] + '_'); i += 1
            out.append('I'); EXTRA_HEADS.add('I'); continue
        if p == 'THE STORY': continue
        if p in ('FIRST PERIOD', 'SECOND PERIOD', 'EPILOGUE'):
            h = p.title(); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _title_case(ps[i]) + '_'); i += 1; continue
        if re.fullmatch(r'[A-Z]+ NARRATIVE', p):
            h = p.title(); EXTRA_HEADS.add(h); out.append(h); continue
        if re.fullmatch(r'[IV]+', p):
            EXTRA_HEADS.add(p); out.append(p); continue
        if re.fullmatch(r'CHAPTER [IVXL]+', p):
            out.append('Chapter ' + p[8:]); continue
        if p.startswith(('Extracted from', 'Contributed by', 'The Story Resumed', 'In a Letter from', 'The events related', 'The Statement of', '(In a letter')) and len(p) < 100:
            out.append('_' + p + '_'); continue
        if p == 'THE END OF THE FIRST PERIOD.': out.append('_The End of the First Period._'); continue
        if p == 'GODFREY ABLEWHITE!': out.append('_Godfrey Ablewhite!_'); continue
        if p == 'THOMAS CANDY.': out.append('_Thomas Candy._'); continue
        out.append(p)
    return out

def fix_herodotus(ps):
    # herodotus.txt is prepared from PG #2707 + #2456 (Macaulay): Books I-IX only, end notes and note numbers removed
    out = []
    for p in ps:
        m = re.fullmatch(r'BOOK ([IVX]+)\. (.+)', p)
        if m:
            h = 'Book ' + m.group(1); out.append(h)
            out.append('_' + _title_case(m.group(2)) + '_'); continue
        out.append(re.sub(r'\{([^}]*)\}', r'_\1_', p))
    return out

def fix_tea(ps):
    out = []
    for p in ps:
        m = re.fullmatch(r'([IV]+)\. (.+?)\.?', p)
        if m:
            h = 'Chapter ' + m.group(1); out.append(h); out.append('_' + m.group(2) + '_'); continue
        out.append(p.replace('--', '—'))
    return out

def fix_donkey(ps):
    parts = {'VELAY', 'UPPER GEVAUDAN', 'OUR LADY OF THE SNOWS', 'UPPER GEVAUDAN (continued)', 'THE COUNTRY OF THE CAMISARDS'}
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p == 'R. L. S.': out[-1] += ' R. L. S.'; continue
        if p in parts:
            h = _title_case(p).replace('Gevaudan', 'Gévaudan').replace('(Continued)', '(continued)'); EXTRA_HEADS.add(h); out.append(h)
            # epigraphs and their sources
            while i + 1 < len(ps) and ps[i + 1].upper() == ps[i + 1] and ps[i + 1].endswith('.') and len(ps[i + 1]) < 40:
                out.append('_' + ps[i] + '_'); out.append('_' + _title_case(ps[i + 1].rstrip('.')) + '_'); i += 2
            continue
        if p.upper() == p and len(p) < 60 and re.search('[A-Z]{3}', p) and not p.startswith(("'", '"')):
            h = _title_case(p).replace('Pack-saddle', 'Pack-Saddle').replace('De Montvert', 'de Montvert').replace('Lozere', 'Lozère').replace('Donkey-driver', 'Donkey-Driver'); EXTRA_HEADS.add(h); out.append(h); continue
        out.append(p)
    return out

def fix_beauty(ps):
    out = []
    for p in ps:
        m = re.fullmatch(r'(\d\d) (.+)', p)
        if m:
            h = 'Chapter ' + str(int(m.group(1))); out.append(h); out.append('_' + m.group(2) + '_'); continue
        out.append(p)
    return out

def _dash(p):
    return re.sub(r'\s*--\s*', '—', p)

def fix_kwaidan(ps):
    out, notes = [], False
    for p in ps:
        if p.startswith('= = ='): continue
        if p.startswith('-+-+-'): break
        p = re.sub(r'\s*\[\d+\]', '', p)
        if p == 'KWAIDAN': continue
        if p == 'INSECT STUDIES':
            h = 'Insect Studies'; EXTRA_HEADS.add(h); out.append(h); continue
        if re.fullmatch(r'[IVX]+', p):
            EXTRA_HEADS.add(p); out.append(p); continue
        if p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 50:
            h = _title_case(p).replace('Mimi-nashi-hoichi', 'Mimi-Nashi-Hoichi').replace('O-tei', 'O-Tei').replace('Ubazakura', 'Ubazakura').replace('Rokuro-kubi', 'Rokuro-Kubi').replace('Yuki-onna', 'Yuki-Onna').replace('Jiu-roku-zakura', 'Jiu-Roku-Zakura').replace('Riki-baka', 'Riki-Baka').replace('Hi-mawari', 'Hi-Mawari')
            EXTRA_HEADS.add(h); out.append(h); continue
        if re.fullmatch(r'[IVX]+', p):
            EXTRA_HEADS.add(p); out.append(p); continue
        out.append(_dash(p))
    return ['Author’s Note'] + out

def fix_consolation(ps):
    ps = [p if re.match(r'\[[A-Z]\]', p) else re.sub(r'\s*\[[A-Z]\]', '', p) for p in ps]
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p in ('SUMMARY.', 'SUMMARY', 'Summary'): i += 1; continue
        if p == 'FOOTNOTES:':
            while i < len(ps) and re.match(r'\[[A-Z]\]', ps[i]): i += 1
            continue
        p = re.sub(r'\s*\[[A-Z]\]', '', p)
        m = re.fullmatch(r'BOOK ([IVX]+)\.', p)
        if m:
            h = 'Book ' + m.group(1)
            if out and h in out[-3:]: continue
            out.append(h)
            out.append('_' + _title_case(ps[i].rstrip('.')) + '_'); i += 1; continue
        m = re.fullmatch(r'SONG ([IVX]+)\.', p)
        if m:
            h = 'Song ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _title_case(ps[i].rstrip('.')).replace("Boethius' ", 'Boethius’ ').replace("Fortune's", 'Fortune’s').replace("Man's", 'Man’s').replace("Nero's", 'Nero’s') + '_'); i += 1; continue
        m = re.fullmatch(r'([IVXL]+)\.', p)
        if m:
            h = 'Prose ' + m.group(1); EXTRA_HEADS.add(h); out.append(h); continue
        out.append(_dash(p))
    return out

def fix_madding(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        m = re.fullmatch(r'CHAPTER ([IVXL]+)', p)
        if m:
            out.append('Chapter ' + m.group(1))
            out.append('_' + _dash(_title_case(ps[i])).replace('—', ' — ') + '_'); i += 1; continue
        if re.fullmatch(r'[IVX]+', p): EXTRA_HEADS.add(p); out.append(p); continue
        if p in ('MARRIAGES.', 'ERECTED BY FRANCIS TROY IN BELOVED MEMORY OF FANNY ROBIN'): out.append('_' + p + '_'); continue
        out.append(_dash(p))
    return out

def fix_selborne(ps):
    out = []
    for p in ps:
        if p == 'THE NATURAL HISTORY OF SELBORNE': continue
        if p.startswith('LETTERS to '):
            h = 'Letters to ' + ('Thomas Pennant' if 'PENNANT' in p else 'Daines Barrington'); EXTRA_HEADS.add(h); out.append(h); continue
        if p == 'Advertisement': EXTRA_HEADS.add(p); out.append(p); continue
        if p == 'GIL. WHITE.': out.append('_Gil. White._'); continue
        m = re.fullmatch(r'(Letter [IVXL]+) (To .+)', p)
        if m:
            out.append(m.group(1)); out.append('_' + m.group(2) + '_'); continue
        out.append(_dash(p.replace('- ', '-') if re.search(r'\w- \w', p) else p))
    return out

def fix_justso(ps):
    out, new = [], False
    for p in ps:
        if p.upper() == p and re.search('[A-Z]{4}', p) and len(p) < 50 and not p.startswith(('"', "'")):
            h = _title_case(p).replace("Elephant'S", 'Elephant’s').replace("Elephant's", 'Elephant’s'); EXTRA_HEADS.add(h); out.append(h); new = True; continue
        if new:
            p = re.sub(r"^([A-Z]{2,})\b", lambda m: m.group(1)[0] + m.group(1)[1:].lower(), p); new = False
        out.append(_dash(p))
    return out

def fix_mariner(ps):
    out = []
    for p in ps:
        m = re.fullmatch(r'PART THE ([A-Z]+)\.', p)
        if m:
            h = 'Part the ' + m.group(1).title(); EXTRA_HEADS.add(h); out.append(h); continue
        if p in ('FIRST VOICE.', 'SECOND VOICE.'):
            out.append('_' + p.title() + '_'); continue
        out.append(_dash(p))
    return out

def fix_styles(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        m = re.fullmatch(r'CHAPTER ([IVXL]+)\. (.+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            t = _title_case(m.group(2))
            out.append('_' + t.replace('"it Isn\'t Strychnine, is It?"', '"It Isn\'t Strychnine, Is It?"') + '_'); continue
        if p.startswith('STYLES COURT ESSEX hand written note'):
            out += ['_Styles Court, Essex. July 17th._', 'My dear Evelyn,']; continue
        if p.startswith('Can we not bury the hachet') and i < len(ps) and ps[i].startswith('against my dear husband'):
            p = p + ' ' + ps[i]; i += 1
        if p == 'THE END': break
        out.append(_dash(p.replace('----', '--')))
    return out

def fix_kalevala(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p == 'PROEM.':
            out.append('Proem'); EXTRA_HEADS.add('Proem'); continue
        m = re.fullmatch(r'RUNE ([IVXL]+)\.', p)
        if m:
            h = 'Rune ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            if i < len(ps) and ps[i].upper() == ps[i]:
                out.append('_' + _title_case(ps[i].rstrip('.')) + '_'); i += 1
            continue
        out.append(_dash(p))
    return out

def fix_rockies(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if re.match(r'\[\d+\]', p): continue  # footnotes
        p = re.sub(r'\[\d+\]', '', p)
        m = re.fullmatch(r'(?:Letter|LETTER) ([IVXL]+)', p)
        if m:
            h = 'Letter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            if i < len(ps): out.append('_' + _dash(ps[i]) + '_'); i += 1
            continue
        if p == 'I. L. B.': continue  # her sign-off after each letter
        if p.upper() == p and len(p) < 40:
            p = _title_case(p)  # place lines like 'ESTES PARK.'
        out.append(_dash(p))
    return out

def fix_nils(ps):
    out = []
    for p in ps:
        if p.startswith('[Footnote'): continue
        p = re.sub(r'\[\d+\]', '', p)
        if p.upper() == p and len(p) < 60 and re.search('[A-Z]{2}', p):
            h = _title_case(p).replace("'S ", "'s "); EXTRA_HEADS.add(h); out.append(h); continue
        out.append(_dash(p))
    return out

def _dickens_quarters(ps):
    # 'CHAPTER I—First Quarter.' -> 'Chapter I' + italic subtitle (Chimes, Cricket, Haunted Man)
    out = []
    for p in ps:
        m = re.fullmatch(r'CHAPTER ([IVX]+)\s*[—-]+\s*(.+?)\.?', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h); out.append('_' + m.group(2) + '_'); continue
        if p.startswith('[Picture'): continue
        out.append(_dash(p))
    return out

def fix_nightbefore(ps):
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 50:
            if p.rstrip('.').replace('.', '').replace(' ', '').isalpha() and i < len(ps) and (ps[i].upper() != ps[i] or ps[i].startswith('"')):
                pass
            # story titles end with '.', author signatures are names after a story
            if p.endswith('.') and any(w in p for w in ('CHRISTMAS', 'SANTA', 'GAME', 'FEAST', 'TURKEY', 'CAROLLERS', 'EVE', 'GIFTS', 'PRESENT', 'LETTER', 'PARTY')):
                h = _title_case(p.rstrip('.')).replace("Santa Claus's", "Santa Claus's"); EXTRA_HEADS.add(h); out.append(h); continue
            out.append('_' + p.title().rstrip('.') + '_'); continue  # author's name under a story
        out.append(_dash(p))
    return out

def fix_magi(ps):
    # Stories of The Four Million, with The Gift of the Magi moved to the front
    stories, cur = [], None
    for p in ps:
        if p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 45 and not p.startswith(('ROBERT', '"')) and not p.endswith(('!', '?')):
            t = _title_case(p)
            for a, b in (('Coming-out', 'Coming-Out'), ('Love-philtre', 'Love-Philtre'), ('a La Carte', 'à la Carte')): t = t.replace(a, b)
            cur = [t]; stories.append(cur); continue
        if cur is not None: cur.append(_dash(p))
    stories.sort(key=lambda s: s[0] != 'The Gift of the Magi')
    out = []
    for s in stories:
        EXTRA_HEADS.add(s[0]); out += s
    return out

def fix_santa(ps):
    out, part = [], ''
    for p in ps:
        if p in ('YOUTH', 'MANHOOD', 'OLD AGE'):
            part = p.title(); h = part; EXTRA_HEADS.add(h); out.append(h); continue
        m = re.fullmatch(r'(\d+)\.\s+(.+)', p)
        if m and len(p) < 60:
            h = m.group(1) + '. ' + m.group(2); EXTRA_HEADS.add(h); out.append(h); continue
        out.append(_dash(p))
    return out

def fix_wiseman(ps):
    out = []
    for p in ps:
        if p.startswith('[Illustration'): continue
        if p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 45:
            h = _title_case(p); EXTRA_HEADS.add(h); out.append(h); continue
        out.append(_dash(p))
    return out

def _split_long(p, limit=2200):
    # break a very long prose paragraph at sentence ends into pieces under ~limit characters
    if len(p) <= limit: return [p]
    parts, cur = [], ''
    for sent in re.split(r'(?<=[.!?;])\s+(?=[A-Z‘“"])', p):
        if cur and len(cur) + len(sent) > limit:
            parts.append(cur); cur = sent
        else:
            cur = (cur + ' ' + sent).strip()
    if cur: parts.append(cur)
    return parts

def fix_xmasstories(ps):
    out = []
    for p in ps:
        p = re.sub(r'\s*\[\d{4}\]$', '', p)
        if not p: continue
        m = re.fullmatch(r'CHAPTER ([IVX]+)\s*(?:--|—)\s*(.+)', p) or re.fullmatch(r'((?:FIRST|SECOND|THIRD) BRANCH)\s*(?:--|—)\s*(.+)', p)
        if m:
            h = ('Chapter ' + m.group(1)) if p.startswith('CHAPTER') else m.group(1).title()
            EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _title_case(m.group(2)) + '_'); continue
        if p.upper() == p and re.search('[A-Z]{4}', p) and len(p) < 45 and p.endswith(('.', 'STORY')) and not p.startswith(('THE TURKEY', 'THE BEEF')):
            h = _title_case(p.rstrip('.')).replace('’S ', '’s ').replace('Holly-tree', 'Holly-Tree').replace(' is as ', ' Is as '); EXTRA_HEADS.add(h); out.append(h); continue
        out += _split_long(_dash(p))
    return out

def fix_ghost(ps):
    # Ghost Stories of an Antiquary (PG #8486, Part 1 only): story titles, footnotes dropped, inscriptions in italics
    out = []
    for p in ps:
        if re.fullmatch(r'[*\s]+', p): continue
        if re.match(r'\[\d+\]', p): continue  # footnotes
        p = re.sub(r'\[\d+\]', '', p)
        if p in ('FLA FUR BIS FLE', 'QUIS EST ISTE QUI VENIT'):
            out.append('"_' + p + '_"'); continue  # the whistle's inscriptions (quoted so they don't read as headings)
        if p == 'I': continue  # first section number of The Treasure of Abbot Thomas
        if p in ('II', 'III'):
            out.append('* * *'); continue
        if p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 60:
            h = _tc2(p).replace("Alberic'S", "Alberic's").replace("i'Ll", "I'll").replace("I'Ll", "I'll")
            EXTRA_HEADS.add(h); out.append(h); continue
        out += _split_long(_dash(p))
    return out

def fix_pilgrim(ps):
    # pilgrim.txt is prepared from PG #131 (Part One): paragraph numbers, sidenotes and Bible references removed
    out = []
    for p in ps:
        if p == "The Author's Apology for his Book":
            EXTRA_HEADS.add(p); out.append(p); continue
        if p == 'JOHN BUNYAN.': continue
        if p == "THE PILGRIM'S PROGRESS":
            h = "The Pilgrim's Progress"; EXTRA_HEADS.add(h); out.append(h); continue
        if p == 'In the Similitude of a Dream':
            out.append('_' + p + '_'); continue
        if p == 'The Conclusion.':
            EXTRA_HEADS.add('The Conclusion'); out.append('The Conclusion'); continue
        out.append(_dash(p))
    return out

_GITA_TITLES = ['The Distress of Arjuna', 'The Book of Doctrines', 'Virtue in Work', 'The Religion of Knowledge', 'Religion of Renouncing Works',
    'Religion by Self-Restraint', 'Religion by Discernment', 'Religion by Service of the Supreme', 'Religion by the Kingly Knowledge and the Kingly Mystery',
    'Religion by the Heavenly Perfections', 'The Manifesting of the One and Manifold', 'Religion of Faith', 'Religion by Separation of Matter and Spirit',
    'Religion by Separation from the Qualities', 'Religion by Attaining the Supreme', 'The Separateness of the Divine and Undivine',
    'Religion by the Threefold Faith', 'Religion by Deliverance and Renunciation']

def fix_gita(ps):
    out, n = [], 0
    for p in ps:
        if re.fullmatch(r'[.\s]*(\[FN#\d+\])?', p): continue  # rows of dots marking omitted lines
        p = re.sub(r'\s*\[FN#\d+\]', '', p)
        m = re.fullmatch(r'CHAPTER ([IVXL]+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _GITA_TITLES[n] + '_'); n += 1; continue
        if p.startswith('HERE END'):
            parts = re.split(r'("[^"]*")', p)
            for k in range(0, len(parts), 2):
                t = parts[k].lower().replace('bhagavad-gita', 'Bhagavad-Gita')
                parts[k] = re.sub(r'chapter ([ivxl]+)', lambda m: 'Chapter ' + m.group(1).upper(), t)
            t = ''.join(parts); out.append('_' + t[0].upper() + t[1:] + '_'); continue
        m = re.match(r'(Arjuna|Krishna|Sanjaya|Dhritirashtra)[.:]\s+(?=\S)', p)
        if m:
            out.append('_' + m.group(1) + '_'); p = p[m.end():]
        elif p in ('Arjuna.', 'Krishna.', 'Sanjaya.', 'Sanjaya:', 'Dhritirashtra:'):
            out.append('_' + p[:-1] + '_'); continue
        out += _split_long(_dash(p), 1500)
    return out

def fix_spider(ps):
    out = []
    for p in ps:
        p = re.sub(r'\s*\{\d+\}', '', p)
        m = re.fullmatch(r'CHAPTER ([IVXL]+): (.+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _tc2(m.group(2)) + '_'); continue
        out.append(_dash(p))
    return out

def fix_railway(ps):
    out, glue = [], False
    for p in ps:
        m = re.fullmatch(r'Chapter ([IVXL]+)\. (.+?)\.?', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _tc2(m.group(2)) + '_'); continue
        p = _dash(p)
        if p in ('PETER', 'BOBBIE', 'PHYLLIS', 'THE NEW BOY'):  # titles of the verses in the last chapter
            out.append('_' + _tc2(p) + '_'); continue
        if p in ('LOOK OUT AT THE STATION.', 'SHE IS NEARLY WELL THANK YOU', 'THEIR OWN OLD GENTLEMAN!'):
            out[-1] = out[-1] + ('' if out[-1].endswith('—') else ' ') + p; glue = True; continue  # signs and a shout, run into their sentence
        if glue and p[:1].islower():
            out[-1] += ' ' + p; glue = False; continue
        glue = False
        out.append(p)
    return out

def fix_princess(ps):
    # A Little Princess (PG #146): chapter number paragraph, then its title
    out, i = [], 0
    while i < len(ps):
        p = ps[i]
        if re.fullmatch(r'\d+', p) and i + 1 < len(ps):
            h = 'Chapter ' + p; EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + ps[i + 1].replace('"', '') + '_'); i += 2; continue
        if p == 'MISS MINCHIN,' and ps[i + 1] == 'Select Seminary for Young Ladies.':
            out.append('_Miss Minchin, Select Seminary for Young Ladies._'); i += 2; continue  # the brass plate on the school door
        if p == 'THE LITTLE GIRL IN THE ATTIC.':
            out.append('_The Little Girl in the Attic._'); i += 1; continue  # how Sara signs her note
        p = p.replace(' {another ed. has "No-no,"}', '')
        out.append(_dash(p)); i += 1
    return out

_PROPHET = ['On Love', 'On Marriage', 'On Children', 'On Giving', 'On Eating and Drinking', 'On Work', 'On Joy and Sorrow', 'On Houses',
    'On Clothes', 'On Buying and Selling', 'On Crime and Punishment', 'On Laws', 'On Freedom', 'On Reason and Passion', 'On Pain',
    'On Self-Knowledge', 'On Teaching', 'On Friendship', 'On Talking', 'On Time', 'On Good and Evil', 'On Prayer', 'On Pleasure',
    'On Beauty', 'On Religion', 'On Death']

def fix_prophet(ps):
    # The Prophet (PG #58585): page numbers {n} and drop-cap bars removed; '*****' spacers dropped;
    # each '***** *****' starts the next sermon, titled from the book's contents
    out, n = ['The Coming of the Ship'], 0
    EXTRA_HEADS.add('The Coming of the Ship')
    for p in ps:
        if p == '*****': continue
        if p == '***** *****':
            h = _PROPHET[n]; n += 1; EXTRA_HEADS.add(h); out.append(h); continue
        p = re.sub(r'\s*\{\d+\}\s*', ' ', p).replace('|', '').strip()
        if p.endswith('And now it was evening.'):  # The Farewell begins mid-paragraph in this edition
            out.append(p[:-len('And now it was evening.')].strip())
            EXTRA_HEADS.add('The Farewell'); out += ['The Farewell', 'And now it was evening.']; continue
        if p: out.append(_dash(p))
    return out

_FB_TITLES = ['The Blue Cross', 'The Secret Garden', 'The Queer Feet', 'The Flying Stars', 'The Invisible Man', 'The Honour of Israel Gow',
    'The Wrong Shape', 'The Sins of Prince Saradine', 'The Hammer of God', 'The Eye of Apollo', 'The Sign of the Broken Sword', 'The Three Tools of Death']

def fix_fatherbrown(ps):
    # The Innocence of Father Brown (PG #204): the twelve story titles become headings
    out = []
    for p in ps:
        if p in _FB_TITLES:
            EXTRA_HEADS.add(p); out.append(p); continue
        if re.fullmatch(r'[*\s]+', p):
            out.append('* * *'); continue
        out.append(_dash(p))
    return out

def fix_oldxmas(ps):
    # Old Christmas (PG #1850, the five Christmas papers from The Sketch Book): epigraphs in italics,
    # footnote marks, footnotes and the end notes dropped
    out = []
    heads = {'Christmas', 'The Stage-coach', 'Christmas Eve', 'Christmas Day', 'The Christmas Dinner'}
    for i, p in enumerate(ps):
        if p.startswith('*'): continue  # footnote lines
        p = re.sub(r'\*(\[\d+\])?', '', p).strip()
        if p in heads:
            if p == 'Christmas' and out: continue  # the opening epigraph came first; heading already added
            EXTRA_HEADS.add(p); out.append(p); continue
        if i + 1 < len(ps) and (ps[i + 1] == 'Old Song' or ps[i + 1].startswith('--')) and i < len(ps):
            if not out:  # the first paper's epigraph stands before its title in this edition
                EXTRA_HEADS.add('Christmas'); out.append('Christmas')
            out.append('_' + _dash(p) + '_'); continue
        if p == 'Old Song' or p.startswith('--'):
            a = p.lstrip('-').rstrip('.')
            a = a if a != a.upper() else a.title()
            a = a.replace("Withers'S", "Wither's")
            out.append('_— ' + a + '_'); continue
        out += _split_long(_dash(p))
    return out

def fix_capecod(ps):
    # Cape Cod (PG #34392, 1908 Crowell edition): roman numeral then the chapter title; Greek quotations
    # (Thoreau gives the English after them), footnotes and footnote marks dropped
    out, i, skip = [], 0, False
    while i < len(ps):
        p = ps[i]
        if re.fullmatch(r'[IVX]+', p) and i + 1 < len(ps):
            h = 'Chapter ' + p; EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _tc2(ps[i + 1]) + '_'); i += 2; continue
        i += 1
        if re.match(r'\[\d+\]', p): continue  # footnotes
        p = p.replace('[Greek: atrnletos,]', '_atrugetos_,').replace('has Hitler proved', 'has hitherto proved')  # transcription slips
        g = '[Greek:' in p
        if skip:  # rest of a Greek quotation that runs over two paragraphs
            skip = ']' not in p; p = p.split(']', 1)[1] if ']' in p else ''
        if '[Greek:' in p and ']' not in p.split('[Greek:')[1]:
            p += ']'; skip = True
        p = re.sub(r'\[Greek:[^\]]*\]', '', p)
        if g: p = re.sub(r'[,\s\-]+$', ':', p.strip()) if p.strip() and not p.strip().endswith(('.', ':')) else p
        p = re.sub(r'\s*\[\d+\]', '', p).strip()
        if not p or p in ('The End', 'The University Press, Cambridge, U. S. A.'): continue
        if re.fullmatch(r'[*\s]+', p):
            out.append('* * *'); continue
        out += _split_long(_dash(p))
    return out

def fix_emma(ps):
    # Emma (PG #158): 'VOLUME I' / 'CHAPTER I' headings, '--' to em dash
    out = []
    for p in ps:
        if re.fullmatch(r'(VOLUME|CHAPTER) [IVXL]+', p):
            out.append(p.split()[0].title() + ' ' + p.split()[1]); continue
        if p in ('CHARADE.', 'F. C. WESTON CHURCHILL.'): out.append('_' + p.title().replace('C. Weston', 'C. Weston') + '_'); continue
        out += _split_long(_dash(p))
    return out

def fix_whitewoman(ps):
    # The Woman in White (PG #583): three Epochs, each narrator's part a heading, numbered chapters;
    # Collins's three footnotes and their marks left out; place headings and signatures in italics
    out, i = ['The First Epoch'], 0
    EXTRA_HEADS.add('The First Epoch')
    while i < len(ps):
        p = ps[i]; i += 1
        p = re.sub(r'\[\d\]$', '', p)
        if re.match(r'\[\d\] ', p): continue
        m = re.fullmatch(r'THE STORY (?:BEGUN|CONTINUED|CONCLUDED) (?:BY|IN) .+', p)
        if m or p == 'POSTSCRIPT BY A SINCERE FRIEND' or re.fullmatch(r'\d\. +THE NARRATIVE OF .+', p):
            h = re.sub(r'^(\d\.) the ', r'\1 The ', _tc2(re.sub(r'\.$', '', re.sub(r'^(\d\.) +', r'\1 ', p))))
            EXTRA_HEADS.add(h); out.append(h)
            if i < len(ps) and ps[i].startswith('(') and ps[i].endswith(')'):
                out.append('_' + ps[i] + '_'); i += 1
            continue
        if p in ('THE SECOND EPOCH', 'THE THIRD EPOCH'):
            h = _tc2(p).replace('. the', '. The').replace('; Or', '; or'); lead = True; EXTRA_HEADS.add(h); out.append(h); continue
        if re.fullmatch(r'[IVX]+', p):
            out.append('Chapter ' + p); continue
        if p.startswith('[') and p.endswith(']'):
            out.append('_' + p[1:-1] + '_'); continue
        if re.fullmatch(r"[A-Z][A-Z ,']+\.?", p) or p.startswith('LIMMERIDGE HOUSE, Nov'):
            out.append('_' + _tc2(p).replace("Count'S", "Count's") + '_'); continue
        if re.fullmatch(r"The End of .+'s Narrative\.", p):
            out.append('_' + p + '_'); continue
        out += _split_long(_dash(p))
    return out

def fix_relativity(ps):
    # relativity.txt is prepared from PG #36114 (Lawson's 1920 translation, 3rd edition, LaTeX source) by
    # tools/prep_relativity.py: equations written out in plain text, footnotes, figures, index and bibliography left out
    out = []
    for p in ps:
        if p in ('Preface', 'Note to the Third Edition') or re.fullmatch(r'(Appendix|Section) [IVXL]+', p):
            EXTRA_HEADS.add(p); out.append(p); continue
        if p == 'A. EINSTEIN': out.append('_A. Einstein_'); continue
        out += _split_long(p)
    return out

def fix_leaves(ps):
    # leaves.txt is prepared from PG #1322 by tools/prep_leaves.py: 'Book I: Inscriptions' headings, '_Title_' poem titles
    for p in ps:
        if re.fullmatch(r'Book [IVXL]+(: .+)?', p): EXTRA_HEADS.add(p)
    return ps

_ORD = ['FIRST', 'SECOND', 'THIRD', 'FOURTH', 'FIFTH', 'SIXTH', 'SEVENTH', 'EIGHTH', 'NINTH', 'TENTH', 'ELEVENTH', 'TWELFTH', 'THIRTEENTH',
        'FOURTEENTH', 'FIFTEENTH', 'SIXTEENTH', 'SEVENTEENTH', 'EIGHTEENTH', 'NINETEENTH', 'TWENTIETH', 'LAST']
_ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI']
def fix_dolittle(ps):
    # Doctor Dolittle (PG #501): 'THE FIRST CHAPTER' + 'PUDDLEBY' -> 'Chapter I' + '_Puddleby_'; small-caps first word 'ONCE upon' -> 'Once upon'
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        m = re.fullmatch(r'THE ([A-Z]+) CHAPTER', p)
        if m and m.group(1) in _ORD:
            h = 'Chapter ' + _ROM[_ORD.index(m.group(1))]; EXTRA_HEADS.add(h); out.append(h)
            if i < len(ps) and ps[i].upper() == ps[i]:
                out.append('_' + _tc2(ps[i]) + '_'); i += 1
            continue
        p = re.sub(r'^([A-Z]{2,})(?=[ ,])', lambda m: m.group(1).capitalize() if m.group(1) not in ('I', 'M') else m.group(1), p)
        out.append(_dash(p))
    return out

def fix_versegarden(ps):
    # versegarden.txt is prepared from PG #136 by tools/prep_garden.py: '## Title' = a heading (dedication, poems, the three later sections)
    out = []
    for p in ps:
        if p.startswith('## '):
            h = p[3:]; EXTRA_HEADS.add(h); out.append(h); continue
        if p == '_R. L. S._': NOT_HEADS.add(p)
        out.append(_dash(p))
    return out

def _roman(n):
    r = ''
    for v, c in ((50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while n >= v: r += c; n -= v
    return r

def fix_sense(ps):
    # Sense and Sensibility (PG #161): 'CHAPTER 1' -> 'Chapter I', '***' scene break -> '* * *', '--' to em dash
    out = []
    for p in ps:
        m = re.fullmatch(r'CHAPTER (\d+)', p)
        if m:
            h = 'Chapter ' + _roman(int(m.group(1))); EXTRA_HEADS.add(h); out.append(h); continue
        if p == '***': out.append('* * *'); continue
        if p == 'THE END': break
        out += _split_long(_dash(p))
    return out

def fix_phantom(ps):
    # The Phantom of the Opera (PG #175): 'Chapter I  Is it the Ghost?' -> 'Chapter I' + italic title; footnotes and their [n] marks,
    # picture notes and the magazine article after THE END dropped; ALL-CAPS salutations and subtitles to normal case
    out = []
    for p in ps:
        if p == 'THE END': break
        if re.match(r'\[\d+\] ', p): continue
        p = re.sub(r'\s*\[Illustration[^\]]*\]', '', re.sub(r'\s*\[\d+\]', '', p)).strip()
        if not p: continue
        p = p.replace('life{sic}', 'lift').replace('prespiration{sic}', 'perspiration')
        if p == 'Prologue' or p == 'Epilogue.':
            h = p.rstrip('.'); EXTRA_HEADS.add(h); out.append(h); continue
        m = re.fullmatch(r'Chapter ([IVXL]+) (.+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h); out.append('_' + m.group(2) + '_'); continue
        if p.startswith('IN WHICH THE AUTHOR'):
            out.append('_In which the author of this singular work informs the reader how he acquired the certainty that the Opera ghost really existed_'); continue
        if p.startswith("THE PERSIAN'S NARRATIVE"): out.append('_' + _title_case(p.rstrip('.')) + '_'); continue
        if p == 'GASTON LEROUX.': out.append('_Gaston Leroux._'); continue
        if p == 'TWO HUNDRED KILOS ON THE HEAD OF A CONCIERGE': out.append('_Two hundred kilos on the head of a concierge_'); continue
        if p.upper() == p and p.endswith(':'): out.append(_title_case(p)); continue
        out += _split_long(_dash(p))
    return out

def fix_federalist(ps):
    # The Federalist Papers (PG #1404): 'FEDERALIST No. 1' -> 'Federalist No. 1' + italic title, newspaper and author lines;
    # the notes after each PUBLIUS and their (1) marks dropped; where the source prints two versions of a passage, marked (E1), the first is kept
    out, i, notes = [], 0, False
    ps = [p for p in ps if not p.startswith(('End of the Project', 'End of Project'))]
    second = ('(I have now gone through the examination of those powers', '(With regard to the regulation of the militia', )
    skip = False
    while i < len(ps):
        p = ps[i]; i += 1
        m = re.fullmatch(r'FEDERALIST No\. (\d+)', p)
        if m:
            notes = False
            h = 'Federalist No. ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            title = ps[i]; i += 1
            while not ps[i].startswith('To the People'):
                q = ps[i]; i += 1
                if q.startswith('Considered For'): title += ' Considered'; q = q[len('Considered '):]
                if title: out.append('_' + title.rstrip('.') + '_'); title = ''
                if re.fullmatch(r'[A-Z]+(, with [A-Z]+)?', q): q = 'By ' + re.sub(r'[A-Z]{3,}', lambda k: k.group(0).capitalize(), q)
                out.append('_' + re.sub(r"M[Cc]LE(AN|an)'S|M[Cc]LEAN's", "McLean's", q).rstrip('.') + '_')
            out.append(ps[i].rstrip('.:') + ':'); i += 1
            p = ps[i]; i += 1
            run = re.match(r"(?:[A-Z']+[ ,]+)*[A-Z']{2,}(?=[ ,])", p)   # the paper's opening words are printed in capitals
            if run:
                r = run.group(0).lower()
                r = re.sub(r'\bi\b', 'I', r[0].upper() + r[1:]).replace('Queen anne', 'Queen Anne')
                p = r + p[run.end():]
            p = p.replace('As CONNECTED with', 'As connected with')
        elif notes: continue
        if p.startswith('PUBLIUS'):
            out.append('_Publius_'); notes = True; continue
        if p.startswith(second): continue
        if p.startswith('(But one of the weightiest') and p.endswith('responsibility.'): skip = True; continue   # second version, two paragraphs
        if skip: skip = False; continue
        p = re.sub(r'\(good, without the ill\.\)\(E1\) \(good of that.*?\(E1\)', 'good, without the ill.', p)
        if p.startswith('(') and p.endswith(')(E1)'): p = p[1:-5]
        p = re.sub(r'\((?:E?\d{1,2})\)', '', p)
        out += _split_long(_dash(p))
    return out

def fix_redhouse(ps):
    # The Red House Mystery (PG #1872): contents list dropped, 'CHAPTER I. Title' -> 'Chapter I' + italic title
    a = ps.index('TABLE OF CONTENTS'); b = [i for i, p in enumerate(ps) if p.startswith('CHAPTER I. ')][0]
    EXTRA_HEADS.add('Dedication')
    out = ['Dedication', '_To John Vine Milne_', 'My dear father,'] + ['_A. A. M._' if p == 'A.A.M.' else _dash(p) for p in ps[1:a]]
    for p in ps[b:]:
        m = re.fullmatch(r'CHAPTER ([IVXL]+)\. (.+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + m.group(2).replace('Outside Or', 'Outside or').replace('Guess-work', 'Guess-Work') + '_'); continue
        out += _split_long(_dash(p))
    return out

def _opening_caps(p):
    # a chapter's opening word or words printed in capitals ('THE suburb', '"SIT down') to normal case
    m = re.match(r"""(["']?)([A-Z][A-Z']+(?: [A-Z][A-Z']+)*)(?=[ ,.])""", p)
    if not m: return p
    r = m.group(2).lower()
    r = m.group(1) + r[0].upper() + r[1:] + p[m.end():]
    for a in ('Gabriel Syme', 'La Salle', 'Baton Rouge'):
        if r.lower().startswith(a.lower()): r = a + r[len(a):]
    return r

def fix_april(ps):
    # The Enchanted April (PG #16389): the first chapter has no heading in the source
    out = ['Chapter 1']
    for p in ps:
        if p == '. . .': out.append('* * *'); continue
        out += _split_long(_dash(p.replace('being so--"--she', 'being so"--she').replace('a little--"miserable', 'a little--"miserable')))
    return out

def fix_aesop(ps):
    # Aesop's Fables (PG #11339, V. S. Vernon Jones): each fable's title is an italic line; the fables are headed in groups of twenty
    # so the audio and the print book don't start a new section for every short fable. Chesterton's introduction is left out
    titles = [i for i, p in enumerate(ps) if p.upper() == p and re.search('[A-Z]{3}', p) and not p.startswith(('"', "'"))]
    n, out, k, last = len(titles), [], 0, 0
    for i, p in enumerate(ps):
        if i in titles:
            k += 1
            if k > last:
                last = k + 19 if n - (k + 19) >= 10 else n
                h = f'Fables {k} to {last}'; EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _tc2(p).replace("'S", "'s") + '_'); continue
        out += _split_long(_dash(p.replace('AEsop', 'Aesop')))
    return out

def fix_thursday(ps):
    # The Man Who Was Thursday (PG #1695): the modern note in the source is left out; 'CHAPTER I. TITLE' -> 'Chapter I' + italic title
    EXTRA_HEADS.add('Dedication')
    out, lead = ['Dedication', '_To Edmund Clerihew Bentley_'], False
    for p in ps[1:]:
        if p == 'G. K. C.': NOT_HEADS.add('_G. K. C._'); out.append('_G. K. C._'); continue
        m = re.fullmatch(r'CHAPTER ([IVXL]+)\. (.+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h); out.append('_' + _tc2(m.group(2)).replace('De Worms', 'de Worms') + '_'); lead = True; continue
        if lead: p = _opening_caps(p); lead = False
        out += _split_long(_dash(p))
    return out

def fix_spoon(ps):
    # spoon.txt is prepared from PG #1280 by tools/prep_spoon.py: '## ' headings, '_Name_' above each epitaph
    out = []
    for p in ps:
        if p.startswith('## '): p = p[3:]; EXTRA_HEADS.add(p)
        out.append(p)
    return out

def fix_mississippi(ps):
    # mississippi.txt is prepared from PG #245 by tools/prep_mississippi.py (notes dropped, tables to sentences).
    # 'Chapter 1 The River' -> 'Chapter 1' + italic title; appendices likewise; other ALL-CAPS lines are italic, not headings
    out, lead, appendix = [], False, False
    for p in ps:
        p = p.replace('----', '\u2014\u2014').replace('figure?-A', 'figure?--A')
        if p == '. . . . . . .': out.append('* * *'); continue
        if p == "THE 'BODY OF THE NATION'":
            h = "The 'Body of the Nation'"; EXTRA_HEADS.add(h); out.append(h); lead = True; continue
        m = re.fullmatch(r'Chapter (\d+) (.+)', p)
        if m and len(p) < 90:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h); out.append('_' + m.group(2) + '_'); lead = True; continue
        if re.fullmatch(r'APPENDIX [A-D]', p):
            h = 'Appendix ' + p[-1]; EXTRA_HEADS.add(h); out.append(h); lead = appendix = True; continue
        if p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 110 and not p.startswith(('"', "'")):
            q = '_' + re.sub(r"(?<=[a-z])'S\b", "'s", _tc2(_dash(p).replace('\u2014', ' \u2014 '))).replace(' \u2014 ', '\u2014')
            q = q.replace('Roy De France Et De Navarre, Regne; Le Neuvieme', 'Roy de France et de Navarre, Regne; le Neuvieme') + '_'
            out.append(q); continue
        if lead: p = _opening_caps(p).replace('Mr. JOEL CHANDLER HARRIS', 'Mr. Joel Chandler Harris').replace('Stack ISLAND.', 'Stack Island.'); lead = False
        out += _split_long(_dash(p))
    return out

def fix_lostworld(ps):
    # The Lost World (PG #139): 'CHAPTER I' + '"There Are Heroisms All Round Us"' -> 'Chapter I' + the title in italics; the foreword kept
    a = [i for i, p in enumerate(ps) if p == 'CHAPTER I'][0]
    EXTRA_HEADS.add('Foreword')
    out, title = ['Foreword'] + ps[1:2], False
    for p in ps[a:]:
        m = re.fullmatch(r'CHAPTER ([IVXL]+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h); title = True; continue
        if title:
            t = p.strip('"').split(' '); small = {'the', 'of', 'a', 'in', 'with', 'into'}
            out.append('_"' + ' '.join(w if i and w.lower() in small and w.islower() else w[:1].upper() + w[1:] for i, w in enumerate(t)) + '"_'); title = False; continue
        if p.startswith('THE NEW WORLD GREAT MEETING'):
            out += ['_The New World_', "_Great Meeting at the Queen's Hall_", '_Scenes of Uproar_', '_Extraordinary Incident_', '_What Was It?_',
                    '_Nocturnal Riot in Regent Street_', '_(Special)_']; continue
        p = p.replace('----', '\u2014\u2014').replace('"ENMORE PARK, W.', '"Enmore Park, W.').replace('EDWARD D. MALONE."', 'Edward D. Malone."').replace('"GEORGE EDWARD CHALLENGER."', '"George Edward Challenger."')
        out += _split_long(_dash(p))
    return out

def fix_origin(ps):
    # On the Origin of Species, first edition (PG #1228): '1. VARIATION UNDER DOMESTICATION.' -> 'Chapter 1' + italic title and the chapter's
    # italic summary; ALL-CAPS section titles are italic lines; the table of strata is a sentence; the index is left out
    out, i = [], 0
    while i < len(ps):
        p = ps[i]; i += 1
        if p == 'INTRODUCTION.': EXTRA_HEADS.add('Introduction'); out.append('Introduction'); continue
        if p == '4.': p = '4. ' + ps[i]; i += 1
        m = re.fullmatch(r'(\d+)\. ([A-Z][A-Z ,:-]+)(--continued)?\.', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + _tc2(m.group(2)) + (', Continued' if m.group(3) else '') + '_')
            out.append('_' + _dash(ps[i]).replace('CLASSIFICATION,', 'Classification,') + '_'); i += 1; continue
        if p.upper() == p and re.search('[A-Z]{4}', p) and len(p) < 240:
            t = p.rstrip('.').lower(); out.append('_' + t[0].upper() + t[1:] + '._'); continue
        if p == 'Feet': continue
        if p.startswith('Palaeozoic strata (not including igneous beds).'):
            p = 'Palaeozoic strata (not including igneous beds), 57,154 feet. Secondary strata, 13,190 feet. Tertiary strata, 2,240 feet.'
        out += _split_long(_dash(p))
    return out

def _join_hyphens(p):
    # a word broken after its hyphen at a line end in the source ('breakfast- time') -> 'breakfast-time'
    return re.sub(r'(?<=[a-z])- (?!and |or |to )(?=[A-Za-z])', '-', p)

def fix_roomview(ps):
    # A Room with a View (PG #2641): 'Chapter I: The Bertolini' -> 'Chapter I' + italic title; the two parts kept as headings
    out = []
    for p in ps:
        if p.upper() in ('PART ONE', 'PART TWO'): out.append(p.title()); continue
        if p.startswith('Chapter two was found'): NOT_HEADS.add(p)   # a sentence, not a heading
        m = re.fullmatch(r'Chapter ([IVXL]+): (.+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h)
            out.append('_' + m.group(2).rstrip('.').replace('Freddy, and The', 'Freddy, and the') + '_'); continue
        out += _split_long(_dash(p))
    return out

def fix_canterville(ps):
    # The Canterville Ghost (PG #14522): bare numerals -> 'Chapter I'; captions dropped; the boxed placard is a plain line
    out = []
    for p in ps:
        if p.startswith('[Illustration'): continue
        if re.fullmatch(r'[IVX]+', p):
            h = 'Chapter ' + p; EXTRA_HEADS.add(h); out.append(h); continue
        if p.startswith('+---'):
            p = '_Ye Otis Ghoste. Ye Onlie True and Originale Spook. Beware of Ye Imitationes. All others are counterfeite._'
        out += _split_long(_dash(p))
    return out

def fix_south(ps):
    # South! (PG #5199): 'CHAPTER I' + 'INTO THE WEDDELL SEA' -> 'Chapter I' + italic title; the stores lists are sentences;
    # the appendices (other men's scientific papers, with tables) and the index are left out
    EXTRA_HEADS.add('Preface')
    out, title = [], False
    for p in ps:
        if p == 'PREFACE': out.append('Preface'); continue
        m = re.fullmatch(r'CHAPTER ([IVXL]+)', p)
        if m:
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out.append(h); title = True; continue
        if title:
            t = _tc2(p).replace("'endurance'", "'Endurance'").replace("'aurora's'", "'Aurora's'").replace('Mcmurdo', 'McMurdo')
            out.append('_' + t + '_'); title = False; continue
        if p.startswith('30 boxes of matches.'):
            p = ('Thirty boxes of matches, six and a half gallons of paraffin, one tin of methylated spirit, ten boxes of flamers, one box of blue lights, '
                 'two Primus stoves with spare parts and prickers, one Nansen aluminium cooker, six sleeping-bags, a few spare socks, a few candles and some blubber-oil in an oil-bag.')
        if p.startswith('3 cases sledging rations'):
            p = ('Three cases of sledging rations (300 rations), two cases of nut food (200 rations), two cases of biscuits (600 biscuits), one case of lump sugar, '
                 'thirty packets of Trumilk, one tin of Bovril cubes, one tin of Cerebos salt, thirty-six gallons of water, 250 lbs. of ice.')
        if p.startswith('Sextant. Sea-anchor.'):
            p = 'Sextant, sea-anchor, binoculars, charts, prismatic compass, aneroid.'
        out += _split_long(_dash(_join_hyphens(p)))
    return out

def fix_nobody(ps):
    # The Diary of a Nobody (PG #1026): 'CHAPTER I' -> 'Chapter I', and the summary under it in italics; Mr. Pooter's introduction kept
    EXTRA_HEADS.add('Introduction by Mr. Pooter')
    out, lead = ['Introduction by Mr. Pooter'], False
    for p in ps[1:]:
        if p.startswith('_Why should I not publish'): p = '_' + p.replace('_', '') + '_'
        if p == 'CHARLES POOTER.': p = '_Charles Pooter_'
        if p.startswith('_The Laurels_'): p = '_The Laurels, Brickfield Terrace, Holloway._'
        if p == '* * * * *': out.append('* * *'); continue
        m = re.fullmatch(r'CHAPTER ([IVXL]+|THE LAST)', p)
        if m:
            h = 'Chapter the Last' if m.group(1) == 'THE LAST' else 'Chapter ' + m.group(1)
            EXTRA_HEADS.add(h); out.append(h); lead = True; continue
        if lead: p = '_' + p.replace('_', '') + '_'; lead = False
        out += _split_long(_join_hyphens(p))
    return out

from frankenstein_fixes import fix_frankenstein
def fix_iliad(ps):
    # The Iliad (PG #2199): 'BOOK I' -> 'Book I', and Butler's summary under it in italics
    out, lead = [], False
    for p in ps:
        if re.fullmatch(r'BOOK [IVXL]+', p): out.append('Book ' + p.split()[1]); lead = True; continue
        p = _dash(p)
        if lead: out.append('_' + p + '_'); lead = False; continue
        out += _split_long(p)
    return out

def fix_style(ps):
    # The Elements of Style (PG #37134), already laid out by tools/prep_style.py
    out = []
    for p in ps: out += _split_long(_dash(p))
    return out

def _curl_singles(p):
    # straight single quotes inside curly double quotes: opening at the start of a word, closing or apostrophe everywhere else
    p = re.sub(r"(^|[\s\u201c(\u2014])'(?!(?:em|un|tis|twas|prentice|spectable)\b)(?=\w)", '\\1\u2018', p)
    return p.replace("'", '\u2019')

def fix_twocities(ps):
    # A Tale of Two Cities (PG #98): 'Book the First--Recalled to Life' and 'I. The Period' -> heading + italic title; the breaks in the doctor's letter
    out = []
    for p in ps:
        m = re.fullmatch(r'(Book the \w+)--(.+)', p) or re.fullmatch(r'([IVXL]+)\. (.{3,50})', p)
        if m:
            t = m.group(2)[0].upper() + m.group(2)[1:]
            out += [m.group(1) if m.group(1).startswith('Book') else 'Chapter ' + m.group(1), '_' + _curl_singles(t) + '_']; continue
        if p == '*****': out.append('* * *'); continue
        p = p.replace('fore-most of just', 'foremost of just').replace('MONSIEUR HERETOFORE THE MARQUIS', 'Monsieur heretofore the Marquis').replace('\u201cDEAREST,', '\u201cDearest,')
        out += _split_long(_curl_singles(_dash(p)))
    return out

def fix_jeeves(ps):
    # My Man Jeeves (PG #8164): story titles in capitals -> headings; signatures in capitals to normal case
    out = []
    for p in ps:
        if p == 'THE END': continue
        if re.fullmatch(r'[A-Z][A-Z -]{10,}', p):
            h = _title_case(p).replace('Hard-boiled', 'Hard-Boiled'); EXTRA_HEADS.add(h); out.append(h); continue
        if re.fullmatch(r'(\* ?)+', p): out.append('* * *'); continue
        if re.fullmatch(r'"?[A-Z ]+\."?', p): p = p.title()
        for a, b in (('"DEAR FREDDIE', '"Dear Freddie'), ('"DEAREST AUNT ISABEL', '"Dearest Aunt Isabel'), ('MY DEAR ROCKMETTELLER', 'My dear Rockmetteller')): p = p.replace(a, b)
        p = re.sub(r'^"MY DEAR (OLD )?(\w+),', lambda m: '"My dear ' + (m.group(1) or '').lower() + m.group(2).title() + ',', p)
        out += _split_long(_dash(p))
    return out

_BLUE_SRC = [('Desir et', 'D\u00e9sir et'), ('la Bete', 'la B\u00eate'), ('Fortunee', 'Fortun\u00e9e'), ('des Fees', 'des F\u00e9es'), ('Asbjornsen', 'Asbj\u00f8rnsen')]
def fix_bluefairy(ps):
    # The Blue Fairy Book (PG #503): tale titles in capitals -> headings; Lang's source notes, printed as footnotes, become an italic line
    # after the tale; the three word notes are left out; numbered parts inside a tale stay italic lines, not headings
    out, lead = [], False
    for p in ps:
        if re.fullmatch(r'CHAPTER [IVX]+|II', p): out.append('_' + ('Chapter ' + p[8:] if p.startswith('C') else p) + '_'); continue
        if p.startswith('(1) '):
            if 'Sesame' in p or 'vulgar' in p or 'season' in p: continue
            p = p[4:].rstrip('.')
            for a, b in _BLUE_SRC: p = p.replace(a, b)
            out.append('_' + p + '_'); continue
        p = re.sub(r' ?\(1\)', '', p)
        p = re.sub(r'\u2018(?=(?:tis|Tis|twas|Twas|gainst|twill|em|twere|twould)\b)', '\u2019', p)
        if p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 70 and not p.startswith(('\u201c', '(')):
            if p == 'THE SONG OF THE WESTERN FAIRIES': out.append('_The Song of the Western Fairies_'); continue
            h = _tc2(p).replace('. the', '. The').replace('; Or', '; or'); lead = True; EXTRA_HEADS.add(h); out.append(h); continue
        if lead: p = _opening_caps(p); lead = False
        out += _split_long(_dash(p))
    return out

def fix_dickinson(ps):
    # dick.txt is prepared from PG #12242 by tools/prep_dickinson.py: '## ' headings, '_1. Title_' above each poem
    out = []
    for p in ps:
        if p.startswith('## '): p = p[3:]; EXTRA_HEADS.add(p)
        elif p == '_M. L. T._': NOT_HEADS.add(p)
        out.append(p)
    return out

def _join_signoffs(ps, names):
    # a letter's closing lines, set one under another ('From' 'The' 'Beggared Outcast,' 'WILKINS MICAWBER.'), into one line
    out = []
    for p in ps:
        if re.match('[\u2018\u201c]?(' + names + ')[,.]?( \u2018Magistrate\\.)?[\u2019\u201d]?$', p) or (len(p) < 90 and re.search('( \u2018[A-Z][A-Za-z ]*,?){2,} \u2018(' + names + ')', p)):
            run = [p]
            while out and len(out[-1]) < 34 and re.match('\u2018', out[-1]) and not re.search('[.!?\u2019]$', out[-1]): run.insert(0, out.pop())
            p = '\u2018' + ' '.join(r.lstrip('\u2018') for r in run).replace(' \u2018', ' ')
        out.append(p)
    return out

def fix_copperfield(ps):
    # David Copperfield (PG #766): 'CHAPTER 1. I AM BORN' -> 'Chapter 1' + italic title; both of Dickens's prefaces are kept;
    # Micawber's signatures, printed one word to a line, are joined up; names and salutations in capitals to normal case
    out = []
    for p in _join_signoffs(ps, 'WILKINS MICAWBER|EMMA MICAWBER|W\\. M'):
        if p.startswith('THE PERSONAL HISTORY AND EXPERIENCE'): continue
        if p.startswith('PREFACE TO'):
            h = _tc2(p); EXTRA_HEADS.add(h); out.append(h); continue
        m = re.fullmatch(r'CHAPTER (\d+)\. (.+)', p)
        if m:
            t = _tc2(m.group(2)).rstrip('.').replace('Provided for', 'Provided For')
            h = 'Chapter ' + m.group(1); EXTRA_HEADS.add(h); out += [h, '_' + t + '_']; continue
        for a, b in (('WILKINS MICAWBER', 'Wilkins Micawber'), ('EMMA MICAWBER', 'Emma Micawber'), ('MY DEAR COPPERFIELD', 'My dear Copperfield'), ('MY DEAR SIR', 'My dear Sir'),
                     ('TO DAVID COPPERFIELD, ESQUIRE', 'To David Copperfield, Esquire'), ('THE EMINENT AUTHOR', 'The Eminent Author'), ('DAVID COPPERFIELD.', 'David Copperfield.'),
                     ('CANTERBURY, Monday', 'Canterbury, Monday'), ('I REMARKED in', 'I remarked in'), ('My DEAR YOUNG FRIEND', 'My dear young friend'), ('I PASS over', 'I pass over'), ('friend--\u2018I began', 'friend--\u2019 I began'),
                     ('proud EDWARD', 'proud Edward')): p = p.replace(a, b)
        out += _split_long(_dash(p.replace('---', '--')))
    return out

def fix_worst(ps):
    # worst.txt is prepared from PG #14363 by tools/prep_worst.py: '## ' headings, italic titles, lists as sentences
    out = []
    for p in ps:
        if p.startswith('## '): p = p[3:]; EXTRA_HEADS.add(p); out.append(p); continue
        out += _split_long(_dash(p))
    return out

def fix_celtic(ps):
    # The Celtic Twilight (PG #10459): titles in capitals -> headings; the numbered halves of a piece are parted by '* * *';
    # Yeats's nine footnotes are left out; the verse printed before the first poem is headed by its first line
    out, notes = ['Time Drops in Decay', '_Time drops in decay Like a candle burnt out. And the mountains and woods Have their day, have their day; But, kindly old rout Of the fire-born moods, You pass not away._'], 0
    EXTRA_HEADS.add(out[0])
    for p in ps:
        if p == 'I': continue
        if p == 'II': out.append('* * *'); continue
        if p.startswith('[FN#'): notes += 1; continue
        p = re.sub(r'\[FN#\d\]', '', p).replace('per haps', 'perhaps')
        p = re.sub(r'([a-z])- ([a-z])', r'\1-\2', p)
        if p == 'W. B. YEATS.': p = 'W. B. Yeats.'
        elif p.upper() == p and re.search('[A-Z]{3}', p) and len(p) < 100:
            h = _tc2(p.rstrip('.')).replace('O\u2019byrnes', 'O\u2019Byrnes'); EXTRA_HEADS.add(h); out.append(h); continue
        if p == '1902': p = '1902.'
        out += _split_long(_dash(p.replace('A mayo woman', 'A Mayo woman').replace('land-they stole', 'land--they stole').replace('comer', 'corner').replace('a kines daughter', 'a king\u2019s daughter').replace('up the bum,', 'up the burn,')))
    assert notes == 9
    return out

BOOKS = [
 dict(src='pride.txt', cover=ASSETS / 'pride-and-prejudice-cover.jpg', title='Pride and Prejudice', author='Jane Austen', start=lambda ps: ps.index('Chapter 1')),
 dict(src='frank.txt', title='Frankenstein', author='Mary Wollstonecraft Shelley', cover=ASSETS / 'frankenstein-cover.jpg',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'Letter 1'][-1], fix=fix_frankenstein),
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
 dict(src='new_33.txt', cover=ASSETS / 'the-scarlet-letter-cover.jpg', title='The Scarlet Letter', subtitle='A Romance', author='Nathaniel Hawthorne',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'THE CUSTOM-HOUSE'][-1], fix=fix_scarlet),
 dict(src='heidi.txt', cover=ASSETS / 'heidi-cover.jpg', title='Heidi', author='Johanna Spyri',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('CHAPTER I. ')][0], fix=fix_heidi),
 dict(src='anne.txt', cover=ASSETS / 'anne-of-green-gables-cover.jpg', title='Anne of Green Gables', author='L. M. Montgomery',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('CHAPTER I. ')][0], fix=fix_anne),
 dict(src='janeeyre.txt', cover=ASSETS / 'jane-eyre-cover.jpg', title='Jane Eyre', subtitle='An Autobiography', author='Charlotte Bront\u00eb',
      start=lambda ps: ps.index('CHAPTER I'), fix=fix_janeeyre),
 dict(src='crusoe.txt', cover=ASSETS / 'robinson-crusoe-cover.jpg', title='Robinson Crusoe', subtitle='The Life and Adventures of Robinson Crusoe', author='Daniel Defoe',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('CHAPTER I\u2014')][0], fix=fix_crusoe),
 dict(src='jungle.txt', cover=ASSETS / 'the-jungle-book-cover.jpg', title='The Jungle Book', author='Rudyard Kipling',
      start=lambda ps: ps.index('Mowgli\u2019s Brothers', 5), fix=fix_jungle, heads=JUNGLE_HEADS),
 dict(src='franklin.txt', cover=ASSETS / 'the-autobiography-of-benjamin-franklin-cover.jpg', title='The Autobiography of Benjamin Franklin', author='Benjamin Franklin',
      start=lambda ps: ps.index('HIS AUTOBIOGRAPHY') + 1, end=lambda ps: ps.index("CHIEF EVENTS IN FRANKLIN'S LIFE"), fix=fix_franklin),
 dict(src='wattles.txt', cover=ASSETS / 'the-science-of-getting-rich-cover.jpg', title='The Science of Getting Rich', author='Wallace D. Wattles',
      start=lambda ps: ps.index('PREFACE.'), end=lambda ps: ps.index('FURTHER AIDS TOWARD GETTING RICH RIGHT') - 1, fix=fix_wattles, heads={'Preface'}),
 dict(src='suntzu.txt', cover=ASSETS / 'the-art-of-war-cover.jpg', title='The Art of War', subtitle='Translated by Lionel Giles', author='Sun Tzu',
      start=lambda ps: ps.index('I. LAYING PLANS'), fix=fix_suntzu),
 dict(src='prince.txt', cover=ASSETS / 'the-prince-cover.jpg', title='The Prince', subtitle='Translated by W. K. Marriott', author='Niccol\u00f2 Machiavelli',
      start=lambda ps: ps.index('DEDICATION'), end=lambda ps: [i for i, p in enumerate(ps) if p.startswith('DESCRIPTION OF THE METHODS')][0], fix=fix_prince, heads={'Dedication'}),
 dict(src='carnegie.txt', cover=ASSETS / 'the-art-of-public-speaking-cover.jpg', title='The Art of Public Speaking', author='Dale Carnegie and J. Berg Esenwein',
      start=lambda ps: ps.index('A FOREWORD'), end=lambda ps: ps.index('APPENDICES'), fix=fix_carnegie, heads={'Foreword'}),
 dict(src='dreams.txt', cover=ASSETS / 'the-interpretation-of-dreams-cover.jpg', title='The Interpretation of Dreams', subtitle='Translated by A. A. Brill', author='Sigmund Freud',
      start=lambda ps: ps.index('INTRODUCTORY REMARKS'), end=lambda ps: ps.index('VIII LITERARY INDEX'), fix=fix_dreams, heads={'Introductory Remarks', 'Preface to the Second Edition', 'Preface to the Third Edition', 'Translator\u2019s Preface'}),
 dict(src='crowd.txt', cover=ASSETS / 'the-crowd-cover.jpg', title='The Crowd', subtitle='A Study of the Popular Mind', author='Gustave Le Bon',
      start=lambda ps: 0, fix=fix_crowd, heads={'Preface', 'Introduction'}),
 dict(src='odyssey.txt', cover=ASSETS / 'the-odyssey-cover.jpg', title='The Odyssey', subtitle='Rendered into English prose by Samuel Butler', author='Homer',
      start=lambda ps: ps.index('Book I'), fix=fix_odyssey),
 dict(src='beagle.txt', cover=ASSETS / 'the-voyage-of-the-beagle-cover.jpg', title='The Voyage of the Beagle', subtitle='Journal of Researches into the Natural History and Geology of the Countries Visited', author='Charles Darwin',
      start=lambda ps: ps.index('PREFACE'), fix=fix_beagle, heads={'Preface'}),
 dict(src='arabian.txt', cover=ASSETS / 'the-arabian-nights-cover.jpg', title='The Arabian Nights', subtitle='Selected and edited by Andrew Lang', author='Andrew Lang',
      start=lambda ps: ps.index('Preface'), fix=fix_arabian),
 dict(src='hound.txt', cover=ASSETS / 'the-hound-of-the-baskervilles-cover.jpg', title='The Hound of the Baskervilles', author='Sir Arthur Conan Doyle',
      start=lambda ps: ps.index('Chapter 1. Mr. Sherlock Holmes')),
 dict(src='velveteen.txt', cover=ASSETS / 'the-velveteen-rabbit-cover.jpg', title='The Velveteen Rabbit', subtitle='or, How Toys Become Real', author='Margery Williams',
      start=lambda ps: 0, fix=fix_velveteen),
 dict(src='pepys.txt', cover=ASSETS / 'the-diary-of-samuel-pepys-cover.jpg', title='The Diary of Samuel Pepys', subtitle='Complete, 1660 to 1669, from the edition of Henry B. Wheatley', author='Samuel Pepys',
      start=lambda ps: ps.index('JANUARY 1659-1660'), end=lambda ps: ps.index('END OF THE DIARY.'), fix=fix_pepys),
 dict(src='littlewomen.txt', cover=ASSETS / 'little-women-cover.jpg', title='Little Women', author='Louisa May Alcott',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'CHAPTER ONE'][0], fix=fix_littlewomen),
 dict(src='callwild.txt', cover=ASSETS / 'the-call-of-the-wild-cover.jpg', title='The Call of the Wild', author='Jack London',
      start=lambda ps: ps.index('Chapter I. Into the Primitive')),
 dict(src='persuasion.txt', cover=ASSETS / 'persuasion-cover.jpg', title='Persuasion', author='Jane Austen',
      start=lambda ps: ps.index('Chapter 1'), end=lambda ps: ps.index('Finis')),
 dict(src='threemen.txt', cover=ASSETS / 'three-men-in-a-boat-cover.jpg', title='Three Men in a Boat', subtitle='To Say Nothing of the Dog', author='Jerome K. Jerome',
      start=lambda ps: ps.index('PREFACE.'), fix=fix_threemen),
 dict(src='siddhartha.txt', cover=ASSETS / 'siddhartha-cover.jpg', title='Siddhartha', subtitle='An Indian Tale', author='Hermann Hesse',
      start=lambda ps: ps.index('FIRST PART'), fix=fix_siddhartha),
 dict(src='sleepy.txt', cover=ASSETS / 'sleepy-hollow-cover.jpg', title='The Legend of Sleepy Hollow', author='Washington Irving',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('FOUND AMONG THE PAPERS')][0], fix=fix_sleepy),
 dict(src='gitanjali.txt', cover=ASSETS / 'gitanjali-cover.jpg', title='Gitanjali', subtitle='Song Offerings', author='Rabindranath Tagore',
      start=lambda ps: ps.index('INTRODUCTION'), fix=fix_gitanjali),
 dict(src='angler.txt', cover=ASSETS / 'compleat-angler-cover.jpg', title='The Compleat Angler', subtitle="or, the Contemplative Man's Recreation", author='Izaak Walton',
      start=lambda ps: ps.index('The first day'), fix=fix_angler),
 dict(src='cranford.txt', cover=ASSETS / 'cranford-cover.jpg', title='Cranford', author='Elizabeth Gaskell',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('CHAPTER I—')][0], fix=fix_cranford),
 dict(src='candle.txt', cover=ASSETS / 'candle-cover.jpg', title='The Chemical History of a Candle', subtitle='A Course of Lectures Delivered before a Juvenile Audience at the Royal Institution', author='Michael Faraday',
      start=lambda ps: ps.index('PREFACE'), end=lambda ps: len(ps) - 1 - ps[::-1].index('NOTES.'), fix=fix_candle),
 dict(src='moonstone.txt', cover=ASSETS / 'moonstone-cover.jpg', title='The Moonstone', subtitle='A Romance', author='Wilkie Collins',
      start=lambda ps: ps.index('PROLOGUE'), fix=fix_moonstone),
 dict(src='herodotus.txt', cover=ASSETS / 'histories-cover.jpg', title='The Histories', subtitle='Translated by G. C. Macaulay', author='Herodotus',
      start=lambda ps: 0, fix=fix_herodotus),
 dict(src='tea.txt', cover=ASSETS / 'book-of-tea-cover.jpg', title='The Book of Tea', author='Kakuzo Okakura',
      start=lambda ps: ps.index('I. The Cup of Humanity'), fix=fix_tea),
 dict(src='donkey.txt', cover=ASSETS / 'travels-with-a-donkey-cover.jpg', title='Travels with a Donkey in the Cevennes', author='Robert Louis Stevenson',
      start=lambda ps: ps.index('My Dear Sidney Colvin,'), fix=fix_donkey),
 dict(src='blackbeauty.txt', cover=ASSETS / 'black-beauty-cover.jpg', title='Black Beauty', subtitle='The Autobiography of a Horse', author='Anna Sewell',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'Part I'][1], fix=fix_beauty),
 dict(src='kwaidan.txt', cover=ASSETS / 'kwaidan-cover.jpg', title='Kwaidan', subtitle='Stories and Studies of Strange Things', author='Lafcadio Hearn',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('Most of the following Kwaidan')][0], fix=fix_kwaidan, heads=('Author’s Note',)),
 dict(src='consolation.txt', cover=ASSETS / 'consolation-cover.jpg', title='The Consolation of Philosophy', subtitle='Translated by H. R. James', author='Boethius',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'BOOK I.' and ps[i + 1].startswith('THE SORROWS') and ps[i + 2].startswith('SUMMARY')][0], end=lambda ps: ps.index('EPILOGUE.'), fix=fix_consolation),
 dict(src='madding.txt', cover=ASSETS / 'madding-cover.jpg', title='Far from the Madding Crowd', author='Thomas Hardy',
      start=lambda ps: ps.index('CHAPTER I'), end=lambda ps: [i for i, p in enumerate(ps) if p.startswith('***END OF THE PROJECT')][0], fix=fix_madding),
 dict(src='selborne.txt', cover=ASSETS / 'selborne-cover.jpg', title='The Natural History of Selborne', author='Gilbert White',
      start=lambda ps: ps.index('Advertisement'), end=lambda ps: [i for i, p in enumerate(ps) if p.startswith('End of The Project Gutenberg')][0], fix=fix_selborne),
 dict(src='justso.txt', cover=ASSETS / 'just-so-cover.jpg', title='Just So Stories', author='Rudyard Kipling',
      start=lambda ps: ps.index('HOW THE WHALE GOT HIS THROAT'), fix=fix_justso),
 dict(src='mariner.txt', cover=ASSETS / 'ancient-mariner-cover.jpg', title='The Rime of the Ancient Mariner', subtitle='In Seven Parts', author='Samuel Taylor Coleridge',
      start=lambda ps: ps.index('PART THE FIRST.'), fix=fix_mariner),
 dict(src='styles.txt', cover=ASSETS / 'styles-cover.jpg', title='The Mysterious Affair at Styles', author='Agatha Christie',
      start=lambda ps: ps.index('CHAPTER I. I GO TO STYLES'), fix=fix_styles),
 dict(src='kalevala.txt', cover=ASSETS / 'kalevala-cover.jpg', title='The Kalevala', subtitle='The Epic Poem of Finland, translated by John Martin Crawford', author='Elias Lönnrot',
      start=lambda ps: ps.index('PROEM.'), end=lambda ps: ps.index('GLOSSARY.'), fix=fix_kalevala),
 dict(src='rockies.txt', cover=ASSETS / 'rocky-mountains-cover.jpg', title="A Lady's Life in the Rocky Mountains", author='Isabella L. Bird',
      start=lambda ps: ps.index('Letter I'), fix=fix_rockies),
 dict(src='nils.txt', cover=ASSETS / 'nils-cover.jpg', title='The Wonderful Adventures of Nils', subtitle='Translated by Velma Swanston Howard', author='Selma Lagerlöf',
      start=lambda ps: ps.index('THE BOY'), end=lambda ps: ps.index('TABLE OF PRONUNCIATION'), fix=fix_nils),
 dict(src='chimes.txt', cover=ASSETS / 'chimes-cover.jpg', title='The Chimes', subtitle='A Goblin Story of Some Bells That Rang an Old Year Out and a New Year In', author='Charles Dickens',
      start=lambda ps: ps.index('CHAPTER I—First Quarter.'), fix=_dickens_quarters),
 dict(src='cricket.txt', cover=ASSETS / 'cricket-cover.jpg', title='The Cricket on the Hearth', subtitle='A Fairy Tale of Home', author='Charles Dickens',
      start=lambda ps: ps.index('CHAPTER I—Chirp the First'), fix=_dickens_quarters),
 dict(src='haunted.txt', cover=ASSETS / 'haunted-man-cover.jpg', title="The Haunted Man and the Ghost's Bargain", subtitle='A Fancy for Christmas-Time', author='Charles Dickens',
      start=lambda ps: ps.index('CHAPTER I—The Gift Bestowed'), fix=_dickens_quarters),
 dict(src='nightbefore.txt', cover=ASSETS / 'night-before-christmas-cover.jpg', title='The Night Before Christmas and Other Popular Stories for Children', author='Clement C. Moore and Others',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'THE NIGHT BEFORE CHRISTMAS.'][-1], fix=fix_nightbefore),
 dict(src='magi.txt', cover=ASSETS / 'gift-of-the-magi-cover.jpg', title='The Gift of the Magi and Other Stories', subtitle='The Four Million', author='O. Henry',
      start=lambda ps: [i for i, p in enumerate(ps) if p == "TOBIN'S PALM"][-1], fix=fix_magi),
 dict(src='santa.txt', cover=ASSETS / 'santa-claus-cover.jpg', title='The Life and Adventures of Santa Claus', author='L. Frank Baum',
      start=lambda ps: [i for i, p in enumerate(ps) if p == 'YOUTH'][-1], fix=fix_santa),
 dict(src='wiseman.txt', cover=ASSETS / 'other-wise-man-cover.jpg', title='The Story of the Other Wise Man', author='Henry van Dyke',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('_Who seeks for heaven')][0], fix=fix_wiseman),
 dict(src='xmasstories.txt', cover=ASSETS / 'christmas-stories-cover.jpg', title='Christmas Stories', author='Charles Dickens',
      start=lambda ps: 0, fix=fix_xmasstories),
 dict(src='ghost.txt', cover=ASSETS / 'ghost-stories-antiquary-cover.jpg', title='Ghost Stories of an Antiquary', author='M. R. James',
      start=lambda ps: ps.index("CANON ALBERIC'S SCRAP-BOOK"), fix=fix_ghost),
 dict(src='pilgrim.txt', cover=ASSETS / 'pilgrims-progress-cover.jpg', title="The Pilgrim's Progress", subtitle='From This World to That Which Is to Come, Delivered under the Similitude of a Dream', author='John Bunyan',
      start=lambda ps: ps.index("The Author's Apology for his Book"), fix=fix_pilgrim),
 dict(src='gita.txt', cover=ASSETS / 'bhagavad-gita-cover.jpg', title='The Bhagavad Gita', subtitle='The Song Celestial, translated by Sir Edwin Arnold', author='Vyasa',
      start=lambda ps: ps.index('CHAPTER I'), end=lambda ps: [i for i, p in enumerate(ps) if p.startswith('[FN#1]')][0], fix=fix_gita),
 dict(src='spider.txt', cover=ASSETS / 'life-of-the-spider-cover.jpg', title='The Life of the Spider', subtitle='Translated by Alexander Teixeira de Mattos', author='J. Henri Fabre',
      start=lambda ps: ps.index('CHAPTER I: THE BLACK-BELLIED TARANTULA'), end=lambda ps: ps.index("APPENDIX: THE GEOMETRY OF THE EPEIRA'S WEB"), fix=fix_spider),
 dict(src='railway.txt', cover=ASSETS / 'railway-children-cover.jpg', title='The Railway Children', author='E. Nesbit',
      start=lambda ps: ps.index('Chapter I. The beginning of things.'), fix=fix_railway),
 dict(src='princess.txt', cover=ASSETS / 'little-princess-cover.jpg', title='A Little Princess', subtitle='Being the Whole Story of Sara Crewe Now Told for the First Time', author='Frances Hodgson Burnett',
      start=lambda ps: ps.index('1'), fix=fix_princess),
 dict(src='prophet.txt', cover=ASSETS / 'prophet-cover.jpg', title='The Prophet', author='Kahlil Gibran',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith('|Almustafa')][0], fix=fix_prophet),
 dict(src='fatherbrown.txt', cover=ASSETS / 'father-brown-cover.jpg', title='The Innocence of Father Brown', author='G. K. Chesterton',
      start=lambda ps: ps.index('The Blue Cross'), fix=fix_fatherbrown),
 dict(src='oldxmas.txt', cover=ASSETS / 'old-christmas-cover.jpg', title='Old Christmas', subtitle='From The Sketch Book', author='Washington Irving',
      start=lambda ps: ps.index('THE CHRISTMAS DINNER') + 1, end=lambda ps: ps.index('THE END.'), fix=fix_oldxmas),
 dict(src='capecod.txt', cover=ASSETS / 'cape-cod-cover.jpg', title='Cape Cod', author='Henry David Thoreau',
      start=lambda ps: ps.index('THE SHIPWRECK') - 1, fix=fix_capecod),
 dict(src='emma.txt', cover=ASSETS / 'emma-cover.jpg', title='Emma', author='Jane Austen',
      start=lambda ps: ps.index('VOLUME I'), end=lambda ps: ps.index('FINIS'), fix=fix_emma),
 dict(src='womaninwhite.txt', cover=ASSETS / 'woman-in-white-cover.jpg', title='The Woman in White', author='Wilkie Collins',
      start=lambda ps: len(ps) - 1 - ps[::-1].index('THE STORY BEGUN BY WALTER HARTRIGHT'), fix=fix_whitewoman),
 dict(src='relativity.txt', cover=ASSETS / 'relativity-cover.jpg', title='Relativity: The Special and General Theory', author='Albert Einstein',
      subtitle='Translated by Robert W. Lawson', start=lambda ps: 0, fix=fix_relativity),
 dict(src='leaves.txt', cover=ASSETS / 'leaves-of-grass-cover.jpg', title='Leaves of Grass', author='Walt Whitman',
      start=lambda ps: 0, fix=fix_leaves),
 dict(src='dolittle.txt', cover=ASSETS / 'doctor-dolittle-cover.jpg', title='The Story of Doctor Dolittle', author='Hugh Lofting',
      subtitle='Being the History of His Peculiar Life at Home and Astonishing Adventures in Foreign Parts', start=lambda ps: ps.index('THE FIRST CHAPTER'), fix=fix_dolittle),
 dict(src='versegarden.txt', cover=ASSETS / 'child-s-garden-cover.jpg', title="A Child's Garden of Verses", author='Robert Louis Stevenson',
      start=lambda ps: 0, fix=fix_versegarden),
 dict(src='sense.txt', cover=ASSETS / 'sense-and-sensibility-cover.jpg', title='Sense and Sensibility', author='Jane Austen',
      start=lambda ps: ps.index('CHAPTER 1'), fix=fix_sense),
 dict(src='phantom.txt', cover=ASSETS / 'phantom-opera-cover.jpg', title='The Phantom of the Opera', author='Gaston Leroux',
      start=lambda ps: ps.index('Prologue'), fix=fix_phantom),
 dict(src='fed.txt', cover=ASSETS / 'federalist-papers-cover.jpg', title='The Federalist Papers', author='Alexander Hamilton, James Madison and John Jay',
      start=lambda ps: ps.index('FEDERALIST No. 1'), fix=fix_federalist),
 dict(src='redhouse.txt', cover=ASSETS / 'red-house-mystery-cover.jpg', title='The Red House Mystery', author='A. A. Milne',
      start=lambda ps: ps.index('TO JOHN VINE MILNE MY DEAR FATHER,'), fix=fix_redhouse),
 dict(src='norman.txt', cover=ASSETS / 'norman-new-orleans-cover.jpg', title="Norman's New Orleans and Environs", author='Benjamin Moore Norman',
      start=lambda ps: 0, fix=lambda ps: [q for p in ps for q in _split_long(p)],
      heads=['A Note Before You Start', 'Preface', 'The Discovery and Territorial History of Louisiana', 'The State of Louisiana', 'New Orleans', 'Public Buildings', 'Charitable Institutions', 'Hospitals', 'Public Buildings, Continued', 'Manufactures', 'Amusements', 'The Public Squares', 'The Olden Time', 'Excursions', 'Travelling Routes']),
 dict(src='timespicayune.txt', cover=ASSETS / 'times-picayune-guide-cover.jpg', title='The Times-Picayune Guide to New Orleans', author='The Times-Picayune',
      start=lambda ps: 0, fix=lambda ps: [q for p in ps for q in _split_long(p)],
      heads=['A Note Before You Start', 'In the French Quarter', 'The Hotels', 'The Restaurants', 'Street Car Itineraries', 'In the Beginning', 'New Orleans Today and Tomorrow', 'Mardi Gras', 'Canal Street', 'The Cabildo and the French Quarter', 'Beyond the Vieux Carre', 'The Old Cemeteries', 'The Barracks and the Battlefield', 'Public Buildings and the Port', 'Exchanges and Clubs', 'Schools and Universities', 'Libraries and Museums', 'Churches', 'Hospitals and Homes', 'The Theaters', 'The Monuments', 'Avenues, Parks and Stations', "The City's Vacation Places", 'Old Creole Stories', 'The Street Car Lines']),
 dict(src='soards.txt', cover=ASSETS / 'soards-guide-cover.jpg', title="Soards' Guide Book of New Orleans", author='L. Soards',
      start=lambda ps: 0, fix=lambda ps: [q for p in ps for q in _split_long(p)],
      heads=['A Note Before You Start', 'Places of Interest for Visitors to See', 'Principal Halls and Buildings', 'Public Squares', 'Drives', "The Crescent City's Peculiarities", 'How the People Live', 'The City Street Car System', 'The Fire Alarm Boxes', 'The Street Guide', 'The Streets, A to B', 'The Streets, C', 'The Streets, D to F', 'The Streets, G to J', 'The Streets, K to M', 'The Streets, N to P', 'The Streets, R to S', 'The Streets, T to Z']),
 dict(src='april.txt', cover=ASSETS / 'enchanted-april-cover.jpg', title='The Enchanted April', author='Elizabeth von Arnim',
      start=lambda ps: [i for i, p in enumerate(ps) if p.startswith("It began in a Woman's Club")][0], fix=fix_april),
 dict(src='aesop.txt', cover=ASSETS / 'aesop-cover.jpg', title="Aesop's Fables", subtitle='Translated by V. S. Vernon Jones', author='Aesop',
      start=lambda ps: len(ps) - 1 - ps[::-1].index('THE FOX AND THE GRAPES'), end=lambda ps: ps.index('ILLUSTRATIONS'), fix=fix_aesop),
 dict(src='thursday.txt', cover=ASSETS / 'thursday-cover.jpg', title='The Man Who Was Thursday', subtitle='A Nightmare', author='G. K. Chesterton',
      start=lambda ps: ps.index('To Edmund Clerihew Bentley'), fix=fix_thursday),
 dict(src='spoon.txt', cover=ASSETS / 'spoon-river-cover.jpg', title='Spoon River Anthology', author='Edgar Lee Masters',
      start=lambda ps: 0, fix=fix_spoon),
 dict(src='mississippi.txt', cover=ASSETS / 'mississippi-cover.jpg', title='Life on the Mississippi', author='Mark Twain',
      start=lambda ps: ps.index("THE 'BODY OF THE NATION'"), fix=fix_mississippi),
 dict(src='lostworld.txt', cover=ASSETS / 'lost-world-cover.jpg', title='The Lost World', author='Sir Arthur Conan Doyle',
      start=lambda ps: ps.index('Foreword'), fix=fix_lostworld),
 dict(src='origin.txt', cover=ASSETS / 'origin-of-species-cover.jpg', title='On the Origin of Species', author='Charles Darwin',
      subtitle='By Means of Natural Selection, or the Preservation of Favoured Races in the Struggle for Life',
      start=lambda ps: ps.index('INTRODUCTION.', ps.index('CONTENTS.') + 2), end=lambda ps: ps.index('INDEX.'), fix=fix_origin),
 dict(src='roomview.txt', cover=ASSETS / 'room-with-a-view-cover.jpg', title='A Room with a View', author='E. M. Forster',
      start=lambda ps: len(ps) - 1 - ps[::-1].index('PART ONE'), fix=fix_roomview),
 dict(src='canterville.txt', cover=ASSETS / 'canterville-ghost-cover.jpg', title='The Canterville Ghost', author='Oscar Wilde',
      start=lambda ps: ps.index('I'), fix=fix_canterville),
 dict(src='south.txt', cover=ASSETS / 'south-cover.jpg', title='South!', subtitle='The Story of Shackleton’s Last Expedition, 1914 to 1917', author='Sir Ernest Shackleton',
      start=lambda ps: ps.index('PREFACE'), end=lambda ps: [i for i, p in enumerate(ps) if p.startswith('APPENDIX I') and i > 100][0], fix=fix_south),
 dict(src='nobody.txt', cover=ASSETS / 'diary-of-a-nobody-cover.jpg', title='The Diary of a Nobody', author='George and Weedon Grossmith',
      start=lambda ps: ps.index('INTRODUCTION BY MR. POOTER'), fix=fix_nobody),
 dict(src='iliad.txt', cover=ASSETS / 'iliad-cover.jpg', title='The Iliad', subtitle='Rendered into English prose by Samuel Butler', author='Homer',
      start=lambda ps: ps.index('BOOK I'), fix=fix_iliad),
 dict(src='style.txt', cover=ASSETS / 'elements-of-style-cover.jpg', title='The Elements of Style', author='William Strunk Jr.',
      start=lambda ps: 0, fix=fix_style),
 dict(src='tale.txt', cover=ASSETS / 'tale-of-two-cities-cover.jpg', title='A Tale of Two Cities', subtitle='A Story of the French Revolution', author='Charles Dickens',
      start=lambda ps: ps.index('I. The Period') - 1, fix=fix_twocities),
 dict(src='jeeves.txt', cover=ASSETS / 'my-man-jeeves-cover.jpg', title='My Man Jeeves', author='P. G. Wodehouse',
      start=lambda ps: len(ps) - 1 - ps[::-1].index('LEAVE IT TO JEEVES'), fix=fix_jeeves),
 dict(src='bluefairy.txt', cover=ASSETS / 'blue-fairy-book-cover.jpg', title='The Blue Fairy Book', subtitle='Edited by Andrew Lang', author='Andrew Lang',
      start=lambda ps: ps.index('THE BRONZE RING'), fix=fix_bluefairy),
 dict(src='dick.txt', cover=ASSETS / 'emily-dickinson-cover.jpg', title='The Poems of Emily Dickinson', subtitle='Three Series, Complete', author='Emily Dickinson',
      start=lambda ps: 0, fix=fix_dickinson),
 dict(src='copper.txt', cover=ASSETS / 'david-copperfield-cover.jpg', title='David Copperfield', author='Charles Dickens',
      start=lambda ps: ps.index('PREFACE TO 1850 EDITION'), fix=fix_copperfield),
 dict(src='worst.txt', cover=ASSETS / 'worst-journey-cover.jpg', title='The Worst Journey in the World', subtitle='Antarctic, 1910\u20131913', author='Apsley Cherry-Garrard',
      start=lambda ps: 0, fix=fix_worst),
 dict(src='celtic.txt', cover=ASSETS / 'celtic-twilight-cover.jpg', title='The Celtic Twilight', author='W. B. Yeats',
      start=lambda ps: ps.index('THE HOSTING OF THE SIDHE'), fix=fix_celtic),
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
          Spacer(1, 30)] + ctx + [PageBreak()] + bedtime_page(b['title']) + [
          Spacer(1, 170), Paragraph(esc(b['title']).upper(), tit)] + ([Spacer(1, 8), Paragraph(esc(b['subtitle']), sub)] if b.get('subtitle') else []) + [Spacer(1, 16), Paragraph(esc(b['author']), sub), PageBreak()]
    for p in ps:
        st.append(Paragraph(esc(p), head if is_head(p) else base))
    if cover:
        st[:0] = [NextPageTemplate('p'), Spacer(1, 1), PageBreak()]
    doc.build(st)

def bedtime_page(title):
    # Bedtime Edition note on its own page (owner's wording A); new books get a code automatically
    import bedtime_codes
    import listen_qr  # the QR code and address of the book's home page, for the audio version
    slug = bedtime_codes.slug(title); code = bedtime_codes.ensure(slug)
    return [Spacer(1, 90), Paragraph(bedtime_codes.note_html(title, code), BEDTIME_STYLE), Spacer(1, 30),
            listen_qr.ListenBlock(title, slug, ('Times-Roman', 'Times-Bold')), PageBreak()]

BEDTIME_STYLE = ParagraphStyle('bed', fontName='Times-Roman', fontSize=12, leading=18, alignment=TA_CENTER)

def make_epub(b, ps, path):
    # one EPUB per book, shared by the website download and Amazon KDP (see epub_lib.py)
    from epub_lib import write_epub
    items = [['h' if is_head(p) else 'p', p] for p in ps]
    write_epub(path, b['title'], b['author'], items, ctx_html(b['title']), b.get('cover'), b.get('subtitle'), b.get('desc', ''))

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
