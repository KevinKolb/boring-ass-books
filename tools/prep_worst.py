#!/usr/bin/env python3
"""Prepare The Worst Journey in the World (PG #14363, both volumes) for build_books.py.
Usage: python3 tools/prep_worst.py pg14363.txt worst.txt
- '## ' headings: Preface, Introduction, Chapter I to XIX and the appendix to volume one; chapter titles and part titles are italic lines
- the footnotes (nearly all page references) and their numbers, picture captions, glossary, index and both title pages are left out
- the mottoes that open the chapters become one italic paragraph with the author's name in normal case
- the lists laid out in columns (who was on which sledge, the Winter Journey weights, the depots) become sentences, so they can be read aloud
- 'depôt' is written 'depot', which the narrating voice can say
"""
import re, sys

KEEP = {'I. THE BARRIER STAGE': 'I. The Barrier Stage', 'II. THE BEARDMORE GLACIER': 'II. The Beardmore Glacier',
        'III. THE PLATEAU FROM MOUNT DARWIN TO LAT. 87° 32´ S.': 'III. The Plateau from Mount Darwin to Lat. 87° 32´ S.',
        'IV. RETURNING PARTIES': 'IV. Returning Parties', 'V. THE POLE AND AFTER': 'V. The Pole and After', 'VI. FARTHEST SOUTH': 'VI. Farthest South'}
ITALIC = {'THE RETURN OF THE PONY PARTY FROM ONE TON DEPOT': 'The Return of the Pony Party from One Ton Depot', 'THE RETURN OF THE DOG PARTY': 'The Return of the Dog Party',
          'THE PROTOPLASMIC CYCLE': 'The Protoplasmic Cycle', 'NOTE': 'Note', 'MESSAGE TO THE PUBLIC': 'Message to the Public',
          "PROFESSOR COSSAR EWART'S REPORT": "Professor Cossar Ewart's Report", 'From my own diary': 'From my own diary', 'January to March 1911': 'January to March 1911'}
TITLES = {'THE DEPOT JOURNEY': 'The Depot Journey'}
BY = {'_Dido and Aeneas._': 'Dido and Aeneas', 'GEORGE HERBERT.': 'George Herbert', 'MILTON, _Paradise Lost_, II.': 'Milton, Paradise Lost, II', 'ROBERT BROWNING.': 'Robert Browning',
      '--HUXLEY.': 'Huxley', 'R. BROWNING, _Andrea del Sarto._': 'R. Browning, Andrea del Sarto', 'TENNYSON, _Ulysses._': 'Tennyson, Ulysses', '--SCOTT.': 'Scott', '--NANSEN.': 'Nansen',
      '--H. G. WELLS.': 'H. G. Wells', 'SPENSER, _The Faerie Queen._': 'Spenser, The Faerie Queen', 'SHAKESPEARE.': 'Shakespeare', 'HERBERT.': 'Herbert'}
WHOLE = {   # whole paragraphs, by how they start
 'SCOTT MEARES CREAN': 'Scott, Wilson, Lieutenant Evans, Bowers, Oates, Meares, Atkinson, Cherry-Garrard, Gran, Keohane, Crean, Forde and Dimitri.',
 'Sleeping-boots. Sleeping-socks.': 'Sleeping-boots, sleeping-socks, an extra pair of day socks, a shirt, tobacco and pipe, a notebook for diary and pencil, an extra balaclava helmet, extra woollen mitts, '
   'a housewife containing buttons, needles, darning needles, thread and wool, an extra pair of finnesko, big safety-pins with which to hang up our socks, and perhaps one small book.',
 "Scott with 'Nobby.'": "Scott with 'Nobby,' Oates with 'Punch,' Bowers with 'Uncle Bill,' Gran with 'Weary Willie,' and Cherry-Garrard with 'Guts.'",
 '_Expendible Stores_': "_Expendible Stores._ 'Antarctic' biscuit, 135 lbs.; three cases for same, 12 lbs.; pemmican, 110 lbs.; butter, 21 lbs.; salt, 3 lbs.; tea, 4 lbs.; oil, 60 lbs.; "
   'spare parts for primus, and matches, 2 lbs.; toilet paper, 2 lbs.; candles, 8 lbs.; packing, 5 lbs.; spirit, 8 lbs. In all, 370 lbs.',
 '_Permanent Weights': '_Permanent Weights, etc._ Two 9-ft. sledges, 41 lbs. each, 82 lbs.; one cooker complete, 13 lbs.; two primus filled with oil, 8 lbs.; one double tent complete, 35 lbs.; '
   'one sledging shovel, 3.5 lbs.; three reindeer sleeping-bags, 12 lbs. each, 36 lbs.; three eider-down sleeping-bag linings, 4 lbs. each, 12 lbs.; one Alpine rope, 5 lbs.; '
   "one bosun's bag, containing repairing materials, and one Bonsa outfit, containing repairing tools, 5 lbs.; three personal bags, each containing 15 lbs. spare clothing, etc., 45 lbs.; "
   'lamp box with knives, steel, etc., for seal and penguin, 21 lbs.; medical and scientific box, 40 lbs.; two ice axes, 3 lbs. each, 6 lbs.; three man-harnesses, 3 lbs.; '
   'three portaging harnesses, 3 lbs.; cloth for making roof and door for stone igloo, 24 lbs.; instrument box, 7 lbs.; three pairs ski and sticks (discarded afterwards), 33 lbs.; '
   'one pickaxe, 11 lbs.; three crampons, 2 lbs. 3 oz. each, 6.5 lbs.; two bamboos for measuring tide if possible, 14 feet each, 4 lbs.; two male bamboos, 4 lbs.; '
   'one plank to form top of door of igloo, 2 lbs.; one bag sennegrass, 1 lb.; six small female bamboo ends and one knife for cutting snow block to make igloo, 4 lbs.; packing, 8 lbs. '
   'In all, 420 lbs. The whole came to 790 lbs.',
 '1 Lamp for burning blubber.': 'One lamp for burning blubber, one lamp for burning spirit, one tent candle lamp, one blubber cooker and one blowpipe.',
 '_First Sledge_': '_First Sledge:_ Scott, Wilson, Oates and Seaman Evans. _Second Sledge:_ Lieutenant Evans, Bowers, Lashly and Crean.',
 '(I) _5 men dead._': '_Five men dead:_ Scott, Wilson, Bowers, Oates and Seaman Evans.',
 'SCOTT OATES ARCHER': '_Nine men gone home:_ Lieutenant Evans, Simpson, Meares, Taylor, Ponting, Day, Forde, Clissold and Anton. _Two men landed:_ Archer and Williamson.',
 '(II) _9 men gone home._': '_Thirteen men at Cape Evans for third year:_ Atkinson, Cherry-Garrard, Wright, Debenham, Gran, Nelson, Lashly, Crean, Keohane, Dimitri, Hooper, Williamson and Archer.',
 '_The Polar Party._': '_The Polar Party:_ Scott, Wilson, Bowers, Oates and Seaman Evans.',
 'SCOTT One Ton': '_Depots:_ One Ton, 79° 29´; Upper Barrier or Mount Hooper, 80° 32´; Middle Barrier, 81° 35´; Lower Barrier, 82° 47´; Shambles Camp, north of Gateway; Lower Glacier, south of Gateway; '
   'Middle Glacier, or Cloudmaker; Upper Glacier, or Mount Darwin; Three Degree, 86° 56´; One and a Half Degree, 88° 29´; Last Depot, 89° 32´.',
}
SPEAKERS = r'(THE DEVIL|DON JUAN|THE STATUE|(?:FIRST|SECOND|CHIEF|MINOR|JUNIOR) CUSTODIAN|(?:HEROIC )?EXPLORER)\. '


def cap(t):
    small = {'of', 'the', 'and', 'in', 'to', 'a', 'from'}
    w = t.lower().split(' ')
    return ' '.join(x if i and x in small else x[:1].upper() + x[1:] for i, x in enumerate(w))


def main(src, dst):
    t = open(src, encoding='utf-8-sig').read().replace('\r\n', '\n')
    t = t[t.index('*** START'):t.index('\nGLOSSARY\n\n\nBLIZZARD')]
    t = re.sub(r'\[Illustration[^\]]*\]', '', t)
    t = t.replace('ô', 'o').replace('Ô', 'O')
    ps = [re.sub(r'\s+', ' ', p).strip() for p in t.split('\n\n') if p.strip()]
    a, b = ps.index('END OF VOLUME ONE'), ps.index('CHAPTER VIII')
    ps = ps[ps.index('PREFACE'):ps.index('CONTENTS')] + ps[ps.index('INTRODUCTION'):a] + ps[b:]
    out, notes, state, used = [], False, None, set()
    for p in ps:
        m = re.fullmatch(r'CHAPTER ([IVXL]+)', p)
        if m or p in ('PREFACE', 'INTRODUCTION', 'APPENDIX'):
            while out and out[-1] == '* * *': out.pop()
            out.append('## ' + ('Chapter ' + m.group(1) if m else 'Appendix to Volume One' if p == 'APPENDIX' else p.title()))
            notes = False; state = 'title' if m else None; continue
        if p == 'FOOTNOTES:': notes = True; continue
        if notes:
            assert re.match(r'\[\d+\] ', p), p
            continue
        p = re.sub(r'\[\d+\]', '', p).replace('  ', ' ').replace(' ]', ']').strip()
        if state == 'title':
            out.append('_' + (TITLES.get(p) or cap(p.replace(' (_continued_)', '')) + (', continued' if 'continued' in p else '')) + '_'); state = 'motto'; continue
        if state == 'motto':
            if p in ITALIC: out.append('_' + ITALIC[p] + '_'); continue
            state = None
            for k in sorted(BY, key=len, reverse=True):
                if p.endswith(k):
                    p = '_' + p[:-len(k)].strip().replace('_', '') + '—' + BY[k] + '_'; break
        if re.fullmatch(r'(\* ?)+', p): out.append('* * *'); continue
        if p in KEEP: out.append('_' + KEEP[p] + '_'); continue
        if p in ITALIC: out.append('_' + ITALIC[p] + '_'); continue
        for k in WHOLE:
            if p.startswith(k): p = WHOLE[k]; used.add(k); break
        p = re.sub(r'^' + SPEAKERS, lambda m: '_' + cap(m.group(1)).replace('the ', 'The ') + '._ ', p)
        p = re.sub(r'\bMY DEAR (MRS\. \w+|\w+)\.', lambda m: 'My dear ' + m.group(1).title() + '.', p)
        for x, y in (('R. SCOTT', 'R. Scott'), ('WALT WHITMAN', 'Walt Whitman'), ('BERNARD SHAW', 'Bernard Shaw'), ('APSLEY CHERRY-GARRARD', 'Apsley Cherry-Garrard'), ('AMUNDSEN', 'Amundsen'),
                     ('(NELSON in', '(Nelson in'), ('ZuSO_4', 'ZnSO4'), ("8 A.M. Chaff.", "8 A.M., chaff."), ("12 NOON. Snow. Chaff", "12 noon, snow; chaff"), ("5 P.M. Snow. Hot", "5 P.M., snow; hot")): p = p.replace(x, y)
        out.append(p)
    assert used == set(WHOLE), set(WHOLE) - used
    open(dst, 'w', encoding='utf-8').write('\n\n'.join(out) + '\n')


main(*sys.argv[1:3])
