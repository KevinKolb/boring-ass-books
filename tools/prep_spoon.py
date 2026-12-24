#!/usr/bin/env python3
"""Prepare Spoon River Anthology (PG #1280) for build_books.py.
Usage: python3 tools/prep_spoon.py 1280.txt spoon.txt
- the contents list is left out; a poem title is a lone line after three or more blank lines
- '## ' headings: 'The Hill', the epitaphs in groups of twenty ('Epitaphs 1 to 20', so the audio and the print book don't start
  a new section for every short poem) and 'The Spooniad'; each epitaph's name is an italic line
- the note on The Spooniad, printed after THE END in the source, goes before that poem
- opening words in capitals ('HERE I lie') to normal case; scanning slips fixed; poems over 1,500 characters split at sentence ends
"""
import re, sys

GROUP = 20
# compounds the scan broke with a double hyphen; every other '--' in the poems is a dash
HYPHEN = '''bay windows|card board|cliff swallow|corner stone|court house|cross currents|deep set|disk flowers|earth layers|earth sphere|far off
grand children|grist mill|gun smith|hall way|hot houses|house top|lock jaw|mansion house|never ending|new fallen|ninety six|pop eyed|sixty five
soft toned|soft winged|star light|thirty five|to morrow|twenty one|under tenant|ounty board'''.replace('\n', '|').split('|')
FIX = [('hog--eyed', 'hog-eyed'), ('the hog--one', 'the hog-eyed one'), ('non--resistant', 'non-resistant'),
       ('PASSER-BY', 'Passer-by'), ('THE: Prohib', 'The Prohib'), ('MR. KESSLER', 'Mr. Kessler')]
NAMES = ['Knowlt Hoheimer', 'Reverend Wiley', 'Jonas Keene', 'Harry Wilmans']


def lead(p):
    """'HERE I lie' -> 'Here I lie', 'THEY told' -> 'They told'."""
    m = re.match(r"(?:[A-Z][A-Z']*[ ,]+)*[A-Z][A-Z']+(?=[\s,.!?;:-])", p)
    if not m: return p
    r = m.group(0).lower()
    r = re.sub(r"\bi\b", 'I', r[0].upper() + r[1:])
    r += p[m.end():]
    for a in NAMES:
        if r.lower().startswith(a.lower()): r = a + r[len(a):]
    return r


def split(p, limit=1500):
    if len(p) <= limit: return [p]
    out, cur = [], ''
    for s in re.split(r'(?<=[.!?;])\s+(?=[A-Z"\'])', p):
        if cur and len(cur) + len(s) > limit: out.append(cur); cur = s
        else: cur = (cur + ' ' + s).strip()
    return out + [cur]


def main(src, dst):
    t = open(src, encoding='cp1252').read().replace('\r', '').replace('\u2019', "'").replace('\u2018', "'")
    for a, b in FIX: t = t.replace(a, b)
    for h in HYPHEN: t = t.replace(h.replace(' ', '--'), h.replace(' ', '-'))
    t = t.replace('shades--l ', 'shades--I ')
    lines = t.split('\n')
    first = max(i for i, l in enumerate(lines) if l.strip() == 'The Hill')
    end = next(i for i, l in enumerate(lines) if l.strip() == 'THE END')
    note = t[t.index('The late Mr. Jonathan Swift Somers, laureate'):t.index('End of Project Gutenberg')]
    note = '_' + ' '.join(note.split()) + '_'
    poems, blanks, cur = [], 9, []
    for i in range(first, end):
        x = lines[i].strip()
        if not x:
            blanks += 1
            if cur: poems[-1][1].append(' '.join(cur)); cur = []
            continue
        if blanks >= 3 and not lines[i + 1].strip():
            poems.append((x, []))
        else:
            cur.append(x)
        blanks = 0
    if cur: poems[-1][1].append(' '.join(cur))
    assert poems[0][0] == 'The Hill' and poems[-1][0] == 'The Spooniad', (poems[0][0], poems[-1][0])
    n = len(poems) - 2
    out = []
    for k, (title, stanzas) in enumerate(poems):
        assert stanzas, title
        if k == 0 or k == len(poems) - 1:
            out.append('## ' + title)
            if k: out.append(note)
        else:
            if (k - 1) % GROUP == 0:
                last = k - 1 + GROUP
                if n - last < GROUP // 2 or last > n: last = n
                if k == 1 or not done: out.append(f'## Epitaphs {k} to {last}')
                done = last == n
            out.append('_' + title + '_')
        done = locals().get('done', False)
        body = [lead(stanzas[0])] + stanzas[1:]
        for s in body: out += split(re.sub(r'\s*--\s*', '\u2014', s))
    open(dst, 'w', encoding='utf-8').write('\n\n'.join(out) + '\n')
    print(n, 'epitaphs,', sum(o.startswith('## ') for o in out), 'headings')


if __name__ == '__main__':
    main(*sys.argv[1:3])
