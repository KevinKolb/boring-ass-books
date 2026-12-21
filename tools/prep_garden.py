#!/usr/bin/env python3
"""Prepare A Child's Garden of Verses (PG #136) for build_books.py.
Usage: python3 tools/prep_garden.py 136.txt versegarden.txt
- the dedication 'To Alison Cunningham' and every poem become '## Title' headings (fix_garden adds them to EXTRA_HEADS);
  the section titles 'The Child Alone', 'Garden Days' and 'Envoys' become headings too
- the table of contents is left out; the Roman numerals before poem titles are dropped (they restart in each section)
- the parts of 'North-West Passage' and 'To My Name-Child' become italic lines ('_1. Good-Night_', '_1_')
- stanzas stay paragraphs
"""
import re, sys

SECTIONS = {'THE CHILD ALONE': 'The Child Alone', 'Garden Days': 'Garden Days', 'ENVOYS': 'Envoys'}

def main(src, dst):
    t = open(src, encoding='utf-8-sig', errors='replace').read().replace('\r', '')
    s = t.index('\n', t.index('*** START')); e = t.index('End of the Project Gutenberg EBook')
    lines = t[s:e].split('\n')
    start = [i for i, l in enumerate(lines) if l.strip() == 'To Alison Cunningham'][0]
    contents = [i for i, l in enumerate(lines) if l.strip() == 'Contents'][0]
    body = [i for i, l in enumerate(lines) if l.strip() == "A Child's Garden of Verses"][-1]
    lines = lines[start:contents] + lines[body + 1:]
    paras, cur, num = [], [], None
    def flush():
        if cur: paras.append(' '.join(cur)); cur.clear()
    for l in lines:
        x = l.strip()
        if not x:
            flush(); continue
        indent = len(l) - len(l.lstrip(' '))
        if indent < 20:                       # a verse line
            cur.append(x); continue
        flush()
        if x in SECTIONS: paras.append('## ' + SECTIONS[x]); continue
        if re.fullmatch(r'[IVXL]+', x): num = x; continue
        if x == 'R. L. S.': paras.append('_' + x + '_'); continue
        if re.fullmatch(r'\d\.?( +.+)?', x):
            paras.append('_' + re.sub(r'\s+', ' ', x) + '_'); continue
        if num:                               # the title line under a numeral
            paras.append('## ' + x); num = None; continue
        raise SystemExit('unexpected indented line: ' + x)
    flush()
    assert paras[:2] == ['To Alison Cunningham', 'From Her Boy'], paras[:2]
    paras[:2] = ['## To Alison Cunningham', '_From Her Boy_']
    open(dst, 'w', encoding='utf-8').write('\n\n'.join(paras) + '\n')

if __name__ == '__main__':
    main(*sys.argv[1:3])
