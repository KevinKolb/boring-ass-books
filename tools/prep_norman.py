#!/usr/bin/env python3
"""Prepare Norman's New Orleans and Environs (PG #38837, 1845) for build_books.py.
Usage: python3 tools/prep_norman.py 38837-8.txt norman.txt
- keeps the Preface through Travelling Routes; the index, the publisher's advertisements and the transcriber's notes are dropped
- big sections -> chapter headings, the small ones ('THE CATHEDRAL') -> italic title lines
- the tables (population, weather, yellow fever, travelling routes) are written out as sentences so they can be read aloud
- footnotes follow the paragraph they belong to; a short note about the book's age and attitudes goes first
"""
import re, sys

NOTE = ["A Note Before You Start",
 "This is a real guide book, printed in New Orleans in 1845 for visitors arriving by steamboat. The prices, distances, hotels and railroads are the ones a traveller would have found that year.",
 "It is also a book of its time. Louisiana was a slave state, and the author writes about slavery as an ordinary part of the city, and about Black and Native American people in ways that were wrong then and are wrong now. His words are left as he printed them, so the record stays honest."]
# (heading as printed, chapter heading here); 'Public Buildings' is used twice in the original
CHAPTERS = [('PREFACE', 'Preface'),
 ('A BRIEF SKETCH OF THE DISCOVERY AND TERRITORIAL HISTORY OF LOUISIANA', 'The Discovery and Territorial History of Louisiana'),
 ('THE STATE OF LOUISIANA', 'The State of Louisiana'), ('NEW ORLEANS', 'New Orleans'), ('PUBLIC BUILDINGS', 'Public Buildings'),
 ('CHARITABLE INSTITUTIONS', 'Charitable Institutions'), ('HOSPITALS', 'Hospitals'), ('PUBLIC BUILDINGS', 'Public Buildings, Continued'),
 ('MANUFACTURES', 'Manufactures'), ('AMUSEMENTS', 'Amusements'), ('THE PUBLIC SQUARES', 'The Public Squares'),
 ('THE OLDEN TIME', 'The Olden Time'), ('EXCURSIONS', 'Excursions'), ('TRAVELLING ROUTES', 'Travelling Routes')]
SMALL = {'of', 'the', 'and', 'in', 'to', 'a', 'or', 'for', 'de', 'la'}
WIND = {'N.': 'north', 'S.': 'south', 'E.': 'east', 'W.': 'west', 'S. E.': 'southeast', 'S. W.': 'southwest', 'N. E.': 'northeast', 'N. W.': 'northwest'}
MON = {'Jan': 'January', 'Feb': 'February', 'Mar': 'March', 'Aug': 'August', 'Sept': 'September', 'Oct': 'October', 'Nov': 'November', 'Dec': 'December'}

def title(t):
    ws = t.lower().split(' ')
    return ' '.join(w if i and w in SMALL else re.sub(r'(^|[-(])([a-zé])', lambda m: m.group(1) + m.group(2).upper(), w) for i, w in enumerate(ws))

def month(d):
    return re.sub(r'^(\w+)\.', lambda m: MON.get(m.group(1), m.group(1)), d)

def population(rows):
    out = []
    for r in rows:
        m = re.match(r'\s*(?:In )?(\d{4})\s+(\S+)\s+(\S+)\s+(\S+)$', r)
        if not m: continue
        y, b, w, t = m.groups()
        out.append(f'In {y}, {t} in all' + (f', of whom {w} were white and {b} were Black' if '-' not in b else '') + '.')
    return [' '.join(out)]

def weather(rows):
    temp, rain = {}, {}
    for r in rows:
        m = re.match(r"\s+([A-Z][a-z]+|Ann'l Mean),\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", r)
        if m: temp[m.group(1)] = m.groups()[1:]; continue
        m = re.match(r"\s+([A-Z][a-z]+|Ann'l Mean),\s+(\d+)\s+((?:[NSEW]\. ?)+)?\s*([\d.]+)\s+(\d+)\s+(\d+)$", r)
        if m: rain[m.group(1)] = m.groups()[1:]
    assert len(temp) == len(rain) == 13, (len(temp), len(rain))
    out = []
    for k, (hi, lo, rg, bh, bl, br) in temp.items():
        days, wind, force, inch, th = rain[k]
        if k.startswith('Ann'):
            out.append(f'For the whole year, the mean of the highest readings was {hi} degrees and of the lowest {lo}, with a mean range of {rg}. The barometer averaged {bh} inches at its highest and {bl} at its lowest, a range of {br}. There were {days} rainy days, the winds had a mean force of {force}, and {inch}.{th} inches of rain fell.')
        else:
            out.append(f'{k}, 1844. Highest temperature, {hi} degrees; lowest, {lo}; range, {rg}. Barometer, highest {bh} inches; lowest, {bl}; range, {br}. Rainy days, {days}. Prevailing wind, {WIND[wind.strip()]}, with a force of {force} on a scale of ten. Rain, {inch}.{th} inches.')
    return out

def fever(rows):
    out = []
    for r in rows:
        m = re.match(r'\s+(18\d\d)\s+(\w+\.? \d+)\.\s+(?:(\w+\. \d+)\.)?\s+(\d+)(?:\s+(\d+))?\s+(\d+)$', r)
        if not m:
            assert not re.match(r'\s+18\d\d', r), r
            continue
        y, a, z, adm, dis, died = m.groups()
        out.append(f'{y}. First case, {month(a)}' + (f'; last case, {month(z)}' if z else '') + f'. Admitted, {adm}' + (f'; discharged, {dis}' if dis else '') + f'; died, {died}.')
    assert len(out) == 22, len(out)
    return out + ['Total number admitted, 7787; discharged, 4034; died, 3803. The discharged and the dead come to 7837, a discrepancy of 50.']

def route(rows):
    """'Red Church,   20 |   26' rows -> one paragraph per dozen stops: 'Red Church, 20 miles; ... 26 miles from New Orleans.'"""
    stops = []
    for r in rows:
        m = re.match(r'\s+(.+?),?\s+(?:do\s+)?(\d+)?\s*\|\s*(\d+)?$', r)
        if not m: continue
        name = re.sub(r',?\s+do$', '', m.group(1)).strip().rstrip(',')
        name = name.replace(', K.', ', Ky.').replace(' K.', ' Ky.').replace(', Ia.', ', Ind.').replace(', Il.', ', Ill.').replace(', M.', ', Mich.').replace('U. C.', 'Upper Canada')
        stops.append((name, m.group(2), m.group(3) or m.group(2)))
    out = []
    for i in range(0, len(stops), 12):
        g = stops[i:i + 12]
        out.append('; '.join(f'{n}, {d} mile' + ('' if d == '1' else 's') if d else n for n, d, _ in g) + f'. In all, {g[-1][2]} miles.')
    return out, len(stops)

def main(src, dst):
    t = open(src, encoding='latin-1').read().replace('\r', '')
    t = t[t.index('\nPREFACE\n'):t.index('\nGENERAL INDEX\n')]
    notes = dict(re.findall(r'\n\[(\d)\] (.+?)(?=\n\n)', t, re.S))
    t = re.sub(r'\n\[\d\] .+?(?=\n\n)', '\n', t, flags=re.S)
    t = re.sub(r'\nFOOTNOTES?:', '\n', t)
    t = re.sub(r'\[Illustration[^\]]*\]', '\n', t)
    t = re.sub(r"\n\nNORMAN'S\nNEW ORLEANS AND ENVIRONS\.\n", '\n', t)
    # table blocks -> sentences, before the text is cut into paragraphs
    def block(a, b, fn):
        nonlocal t
        i = t.index(a); j = t.index(b, i)
        t = t[:i] + '\n\n'.join(fn(t[i:j].split('\n'))) + '\n\n' + t[j:]
    i = t.index('_Blacks._'); i = t.rindex('\n', 0, i) + 1
    block(t[i:i + 60], 'The first ordinance for the establishment', population)
    block('    METEOROLOGICAL TABLE.', '    Annual range of the', weather)
    block('    TABLE.\n', t[t.index('\n\n', t.index('7837             7837')):][:80], fever)
    parts = re.split(r'\n(?=ROUTE \d+\.--)', t)
    total = 0
    for k in range(1, len(parts)):
        h, body = parts[k].split('\n\n', 1)
        m = re.match(r'ROUTE (\d+)\.--_(.+?)\.?_$', re.sub(r'\s+', ' ', h))
        paras, n = route(body.split('\n')); total += n
        parts[k] = f'_Route {m.group(1)}. {m.group(2)}_\n\n' + '\n\n'.join(paras) + '\n'
    assert total == sum(1 for l in t.split('\n') if re.search(r'\|\s*\d*$', l) and re.search(r'\d', l)), total
    t = '\n\n'.join(parts)
    ps = [re.sub(r'\s+', ' ', p).strip() for p in t.split('\n\n')]
    ps = [p for p in ps if p and not re.fullmatch(r'[* ]+', p)]
    out, c = [], 0
    for p in ps:
        if c < len(CHAPTERS) and p == CHAPTERS[c][0]:
            out.append(CHAPTERS[c][1]); c += 1; continue
        if p.upper() == p and len(p) < 70 and re.search('[A-Z]{3}', p):
            out.append('_' + title(p.rstrip('.')) + '_'); continue
        marks = re.findall(r'\[(\d)\]', p)
        out.append(re.sub(r'\[\d\]', '', p))
        out += ['(Note: ' + re.sub(r'\s+', ' ', notes[n]).strip() + ')' for n in marks]
    assert c == len(CHAPTERS), (c, CHAPTERS[c])
    out = [re.sub(r'\s*--\s*', '\u2014', p) for p in NOTE + out]
    open(dst, 'w', encoding='utf-8').write('*** START\n\n' + '\n\n'.join(out) + '\n\n*** END\n')

if __name__ == '__main__':
    main(*sys.argv[1:3])
