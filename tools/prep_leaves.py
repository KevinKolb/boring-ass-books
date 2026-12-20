#!/usr/bin/env python3
"""Prepare Leaves of Grass (PG #1322, 1891-92 'deathbed' edition) for build_books.py.
Usage: python3 tools/prep_leaves.py 1322.txt leaves.txt
- 'BOOK I.  INSCRIPTIONS' -> 'Book I: Inscriptions' (a chapter heading); poem titles -> '_Title_'
- wrapped continuation lines (6-space indent) join the line above; stanzas stay paragraphs
- section numbers inside long poems -> '_1_'; stanzas over ~1,500 characters split at line ends
"""
import re, sys

NAMES = {'INSCRIPTIONS': 'Inscriptions', 'CHILDREN OF ADAM': 'Children of Adam', 'CALAMUS': 'Calamus', 'BIRDS OF PASSAGE': 'Birds of Passage',
         'SEA-DRIFT': 'Sea-Drift', 'BY THE ROADSIDE': 'By the Roadside', 'DRUM-TAPS': 'Drum-Taps', 'MEMORIES OF PRESIDENT LINCOLN': 'Memories of President Lincoln',
         'AUTUMN RIVULETS': 'Autumn Rivulets', 'WHISPERS OF HEAVENLY DEATH': 'Whispers of Heavenly Death', 'FROM NOON TO STARRY NIGHT': 'From Noon to Starry Night',
         'SONGS OF PARTING': 'Songs of Parting', 'SANDS AT SEVENTY': 'Sands at Seventy', 'GOOD-BYE MY FANCY': 'Good-Bye My Fancy'}
def main(src, dst):
    t = open(src, encoding='utf-8-sig', errors='replace').read().replace('\r', '')
    s = t.index('\n', t.index('*** START')); e = t.index('End of the Project Gutenberg EBook')
    lines = t[s:e].split('\n')
    lines = lines[[i for i, l in enumerate(lines) if l.strip() == 'Come, said my soul,'][0]:]
    paras, cur = [], []          # cur = list of verse lines of the current stanza
    def flush():
        if not cur: return
        st, chunk = [], []
        for ln in cur:
            if chunk and sum(len(x) + 1 for x in chunk) + len(ln) > 1500 and re.search(r'[,;:.!?)]$', chunk[-1]):
                st.append(chunk); chunk = []
            chunk.append(ln)
        st.append(chunk)
        paras.extend(' '.join(c) for c in st); cur.clear()
    for l in lines:
        if not l.strip():
            flush(); continue
        if l.startswith('      ') and not re.fullmatch(r'\s+\d+', l) and cur:
            cur[-1] += ' ' + l.strip(); continue
        m = re.fullmatch(r'\s+\[([IVX]+)\]\s+(.+)', l)
        if m:  # numbered sub-poems of 'Fancies at Navesink'
            flush(); paras.append('_' + m.group(1) + '. ' + m.group(2).strip() + '_'); continue
        if re.fullmatch(r'\s+\d+', l):
            ttl = l.strip()
            if ttl.upper() == ttl: ttl = ' '.join(w.capitalize() if i == 0 or w.lower() not in ('at', 'of', 'the', 'and') else w.lower() for i, w in enumerate(ttl.split()))
            flush(); paras.append('_' + ttl + '_'); continue
        m = re.fullmatch(r'BOOK ?([IVXL]+)\.?(?:\s+(.+))?', l.strip()) if not l.startswith(' ') else None
        if m:
            flush(); name = m.group(2)
            paras.append('Book ' + m.group(1) + (': ' + NAMES.get(name, name.title()) if name else ''))
            continue
        if not l.startswith(' '):
            ttl = l.strip()
            if ttl.upper() == ttl: ttl = ' '.join(w.capitalize() if i == 0 or w.lower() not in ('at', 'of', 'the', 'and') else w.lower() for i, w in enumerate(ttl.split()))
            flush(); paras.append('_' + ttl + '_'); continue
        cur.append(l.strip())
    flush()
    out = []
    for p in paras:
        p = re.sub(r'\s*--\s*', '\u2014', p)
        out.append(p)
    # the epigraph's signature
    out = ['_Walt Whitman_' if p == 'Walt Whitman' else p for p in out]
    open(dst, 'w', encoding='utf-8').write('*** START\n\n' + '\n\n'.join(out) + '\n\n*** END\n')

if __name__ == '__main__':
    main(*sys.argv[1:3])
