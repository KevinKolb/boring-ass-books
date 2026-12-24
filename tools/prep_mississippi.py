#!/usr/bin/env python3
"""Prepare Life on the Mississippi (PG #245) for build_books.py.
Usage: python3 tools/prep_mississippi.py 245.txt mississippi.txt
- the inline {footnote [...]} notes are dropped; {half} and {three-quarters} become fractions
- chapter 16's steamboat speed tables and the Robert E. Lee's time table are turned into sentences, one paragraph per table,
  so they can be read and narrated
- the ruled pilot's blank in chapter 15 becomes one line of its column names
"""
import re, sys


def dur(vals, units):
    names = {'D': 'day', 'H': 'hour', 'M': 'minute'}
    out = []
    for u, v in zip(units, vals):
        if not v: continue
        one = v in ('1', '01', '\u00bd')
        v = v.lstrip('0') or '0'
        if v == '0': continue
        if v == '\u00bd': v = 'half a'; one = True
        out.append(f"{v} {names[u]}{'' if one else 's'}")
    return ', '.join(out)


def tables(block):
    """Rows under a 'D. H. M.' header line -> one paragraph of sentences; other lines are kept."""
    out, cols, rows = [], None, []
    def flush():
        nonlocal rows, cols
        if rows: out.extend(['', ' '.join(rows), ''])
        rows, cols = [], None
    for l in block.split('\n'):
        if re.fullmatch(r'\s*(D\.\s+H\.(\s+M\.)?|H\.\s+M\.|D\.\s+M\.)\s*', l):
            flush(); cols = [(m.group(0)[0], m.start()) for m in re.finditer(r'[DHM]\.', l)]; continue
        if cols is None: out.append(l); continue
        if not l.strip():
            if rows: flush()
            continue
        w = cols[0][1] - 5      # names end before the first column; times start there
        m = re.match(r'^ (?:(\d{4})\.? )?(.*)$', l[:w])
        assert m, l
        nums = [(x.group(0), w + x.start()) for x in re.finditer(r'\d[\d\u00bd]*', l[w:])]
        vals = [''] * len(cols)
        for v, pos in nums:      # nearest column, by the number's last character
            e = pos + len(v.rstrip('\u00bd')) - 1
            k = min(range(len(cols)), key=lambda c: abs(cols[c][1] - e))
            assert not vals[k], (l, vals)
            vals[k] = v
        name = re.sub(r'\s*(made the run( i?n?)?|"[\s"]*)\s*$', '', m.group(2)).strip()
        time = dur(vals, [c[0] for c in cols])
        rows.append(f'{m.group(1)}, {name}: {time}.' if m.group(1) else f'{name}: {time}.')
    flush()
    return '\n'.join(out)


def main(src, dst):
    t = open(src, encoding='cp1252').read().replace('\r', '')
    t = re.sub(r'\s*\{footnote \[.*?\]\s*\}', '', t, flags=re.S)
    t = t.replace('{half}', '\u00bd').replace('{three-quarters}', '\u00be')
    assert '{' not in t[:t.index('*** END')], re.findall(r'.{40}\{.{40}', t)[:3]
    a = t.index('  + ---- ----'); b = t.index('These blanks were filled up')
    t = t[:a] + 'CROSSINGS. SOUNDINGS. MARKS. REMARKS.\n\n' + t[b:]
    a = t.index('THE RECORD OF SOME FAMOUS'); b = t.index('The Lee landed at St. Louis at 11.25')
    # the St. Louis to Alton column is headed D. in the source; the 30 miles took an hour and a half, not a day
    rec = re.sub(r'D\.(\s+)M\.(?=\n 1853 Altona)', r'H.\1M.', t[a:b])
    t = t[:a] + tables(rec).replace('THE RECORD OF SOME FAMOUS\n\n                                    TRIPS', 'THE RECORD OF SOME FAMOUS TRIPS') + '\n\n' + t[b:]
    t = t.replace("Southemer", "Southerner").replace("A DYING MAN S CONFESSION", "A DYING MAN'S CONFESSION")
    open(dst, 'w', encoding='utf-8').write(t)


if __name__ == '__main__':
    main(*sys.argv[1:3])
