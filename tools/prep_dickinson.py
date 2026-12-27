#!/usr/bin/env python3
"""Prepare The Poems of Emily Dickinson (PG #12242, three series complete) for build_books.py.
Usage: python3 tools/prep_dickinson.py 12242.txt dickinson.txt
- '## ' headings: the three prefaces, the poem before the first series, and the four parts of each series ('First Series: Life'),
  so the audio and the print book don't start a new section for every short poem
- a poem's number and title become an italic line ('_1. Success_', '_2_'); editors' notes in brackets become italic lines too
- the transcriber's note and the title pages are left out
- the old spaced contractions ("'T is", "I 'm", "did n't") are closed up so they read aloud properly; stanzas stay paragraphs
"""
import re, sys

SERIES = ['First Series', 'Second Series', 'Third Series']
PARTS = {'I. LIFE.': 'Life', 'II. LOVE.': 'Love', 'III. NATURE.': 'Nature', 'IV. TIME AND ETERNITY.': 'Time and Eternity'}
SMALL = {'of', 'the', 'and', 'in', 'to', 'a', 'an', 'with', 'by', 'for', 'on', 'at', 'from', 'et'}


def value(r):
    v = [dict(I=1, V=5, X=10, L=50, C=100)[c] for c in r]
    return sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))


def title(t):
    t = re.sub(r'\."?$', lambda m: m.group(0)[1:], t).replace('BRONTE', 'BRONT\u00cb')
    w = t.lower().split(' ')
    w = [x if i and x in SMALL else re.sub(r'^(\W*)(\w)', lambda m: m.group(1) + m.group(2).upper(), x) for i, x in enumerate(w)]
    return re.sub(r'-(\w)', lambda m: '-' + m.group(1).upper(), ' '.join(w))


def close(p):
    p = p.replace("'T WAS", "'T was").replace('"GOING to him', '"Going to him').replace("'Bronte'", "'Bront\u00eb'")
    p = re.sub(r"'([Tt]) (is|was|were|will|would)\b", r"'\1\2", p)
    p = re.sub(r"(\w) n't\b", r"\1n't", p)
    p = re.sub(r"(\w) ('(?:s|m|ll|ve|d|re|t)\b)", r"\1\2", p)
    return re.sub(r'\s*--+\s*', '\u2014', p)


def main(src, dst):
    t = open(src, encoding='utf-8').read().replace('\r', '')
    t = t[t.index('\n', t.index('*** START')):t.index('*** END')]
    t = t.replace('MY DEAR FRIEND,', 'My dear Friend,').replace("THE WlND'S VISIT", "THE WIND'S VISIT")
    t = re.sub(r"TRANSCRIBER'S NOTE.*?---JT", '', t, flags=re.S)
    t = re.sub(r'(?m)^([IVXLC]+\.)[ ]*$', r'\n\1\n', t)
    ps = [' '.join(p.split()) for p in re.split(r'\n\s*\n', t) if p.strip()]
    ps = ps[ps.index('POEMS'):]
    out, series, part, num, count = [], -1, None, None, 0
    for p in ps:
        if re.fullmatch(r'PREFACE\.?', p): continue
        if p == 'POEMS':
            series += 1; part = None; out.append(f'## Preface to the {SERIES[series]}'); continue
        if p in PARTS:
            part = PARTS[p]; num = None; last = 0; out.append(f'## {SERIES[series]}: {part}'); continue
        if p.startswith('This is my letter to the world'):
            out.append('## This Is My Letter to the World')
        if part is None:
            if p in ('Second Series', 'Third Series') or p.startswith(('by EMILY', 'Edited by', 'MABEL LOOMIS TODD and')) or p == 'MABEL LOOMIS TODD': continue
            m = re.fullmatch(r'-+\s*(.+)', p)
            if m or p in ('MABEL LOOMIS TODD.', 'HELEN JACKSON.'): p = '_' + (m.group(1) if m else p).title().rstrip('.') + '_'
            elif p == 'M. L. T.': p = '_M. L. T._'
            elif p.startswith('AMHERST'): p = '_' + p.replace('_', '').replace('I891', '1891').title() + '_'
            out.append(close(p)); continue
        m = re.fullmatch(r'([IVXLC]+)\.', p)
        if m and out[-1].endswith('. Forbidden Fruit_'):   # the two poems of this name are marked I. and II. under the title
            out[-1] = out[-1][:-1] + ', ' + m.group(1) + '_'; continue
        if m:
            if value(m.group(1)) != last + 1: print('misnumbered in the source:', series + 1, part, p, 'is number', last + 1)
            last += 1; count += 1; num = last; out.append(f'_{num}_'); continue
        if num and p.upper() == p and re.search('[A-Z]{2}', p):
            assert out[-1] == f'_{num}_', p
            out[-1] = f'_{num}. {title(p)}_'; continue
        if p.startswith(('[', 'NOTE.')): out.append('_' + close(p).replace('_', '') + '_'); continue
        out.append(close(p))
    open(dst, 'w', encoding='utf-8').write('\n\n'.join(out) + '\n')
    print(count, 'poems,', sum(o.startswith('## ') for o in out), 'headings')


if __name__ == '__main__':
    main(*sys.argv[1:3])
