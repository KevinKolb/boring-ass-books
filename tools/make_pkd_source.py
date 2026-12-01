#!/usr/bin/env python3
"""Combine thirteen Project Gutenberg Philip K. Dick stories into one source file.
Usage: python3 tools/make_pkd_source.py CLONES_DIR OUT_FILE  (CLONES_DIR holds the GITenberg clones)"""
import re, sys, os
D, OUT = sys.argv[1], sys.argv[2]
S = [  # dir, title, magazine line, first paragraph of the story proper
 ('Second-Variety_32032', 'Second Variety', 'Space Science Fiction, May 1953', 'The Russian soldier made his way'),
 ('The-Hanging-Stranger_41562', 'The Hanging Stranger', 'Science Fiction Adventures, December 1953', 'Five o\'clock Ed Loyce'),
 ('Beyond-Lies-the-Wub_28554', 'Beyond Lies the Wub', 'Planet Stories, July 1952', 'They had almost finished'),
 ('The-Variable-Man_32154', 'The Variable Man', 'Space Science Fiction, September 1953', 'Security Commissioner Reinhart'),
 ('The-Defenders_28767', 'The Defenders', 'Galaxy Science Fiction, January 1953', 'Taylor sat back'),
 ('The-Eyes-Have-It_31516', 'The Eyes Have It', 'Science Fiction Stories, 1953', 'It was quite by accident'),
 ('The-Skull_30255', 'The Skull', 'If, September 1952', '"What is this opportunity?"'),
 ('The-Gun_29132', 'The Gun', 'Planet Stories, September 1952', 'The Captain peered'),
 ('Mr.-Spaceship_32522', 'Mr. Spaceship', 'Imagination, January 1953', 'Kramer leaned back'),
 ('Piper-in-the-Woods_32832', 'Piper in the Woods', 'Imagination, February 1953', '"Well, Corporal Westerburg," Doctor Henry Harris said gently'),
 ('The-Crystal-Crypt_28698', 'The Crystal Crypt', 'Planet Stories, January 1954', '"Attention, Inner-Flight ship!'),
 ('Beyond-the-Door_28644', 'Beyond the Door', 'Fantastic Universe, January 1954', 'That night at the dinner table'),
 ('Tony-and-the-Beetles_40964', 'Tony and the Beetles', 'Orbit, 1953', 'Reddish-yellow sunlight'),
]
out = ['*** START OF COMPOSITE']
for d, title, mag, first in S:
    f = d.split('_')[-1] + '.txt'
    t = open(os.path.join(D, d, f), encoding='utf-8-sig', errors='replace').read()
    s = t.find('*** START'); s = t.find('\n', s); e = t.rfind('*** END')
    ps = [re.sub(r'\s+', ' ', p).strip() for p in t[s:e].split('\n\n') if p.strip()]
    i = [k for k, p in enumerate(ps) if first in p][0]
    ps = ps[i:]
    ps[0] = ps[0][ps[0].index(first):]
    for k, p in enumerate(ps):
        if p.startswith(("Transcriber's Note", '[Transcriber', 'THE END', '--PHILIP K. DICK')) or p.startswith('End of '):
            ps = ps[:k]; break
    body = []
    for p in ps:
        if re.fullmatch(r'(\* ?)+|[IVX]+(--[IVX]+\.?)?', p): p = '* * *'
        elif p.upper() == p and sum(c.isalpha() for c in p) >= 3 and len(p) < 70: p = p.capitalize()  # newspaper headlines inside stories
        if p.startswith('[Illustration'): continue
        if p.startswith('_...') and p.endswith('_'): continue  # illustration captions
        body.append(p)
    out += [title, '_' + mag + '_'] + body
open(OUT, 'w').write('\n\n'.join(out) + '\n\n*** END\n')
print(len(out), 'paragraphs')
