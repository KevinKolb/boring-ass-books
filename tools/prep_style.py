#!/usr/bin/env python3
"""Prepare The Elements of Style (PG #37134) for build_books.py.
Usage: python3 tools/prep_style.py 37134.txt style.txt

The source marks its layout with indents: an example has two spaces, and where the original printed
examples in two columns the right one has four. Strunk's own comments speak of "the left-hand
version" and "the right-hand column", so each pair becomes one paragraph, "Left: ... Right: ...",
which also makes sense read aloud. The seven chapters are the only headings; the eighteen rules are
italic lines under them. The contents list and the transcriber's notes are left out."""
import re, sys

t = open(sys.argv[1], encoding='utf-8-sig').read().replace('\r', '')
t = t[t.index('\nI. INTRODUCTORY\n'):t.rindex("  [ Transcriber's Note:")]
raw = [b.strip('\n') for b in re.split(r'\n\s*\n', t) if b.strip()]
blocks = [(min(len(l) - len(l.lstrip()) for l in b.split('\n')), re.sub(r'\s+', ' ', b).strip()) for b in raw]


def stop(s):
    return s if re.search(r'[.!?;:][)"_]*$', s) else s.rstrip(',') + '.'


out, i, exercises = [], 0, False
while i < len(blocks):
    ind, p = blocks[i]; i += 1
    m = re.fullmatch(r'([IVX]+)\. ([A-Z ]+)', p)
    if m and ind == 0:
        out += ['Chapter ' + m.group(1), '_' + m.group(2).capitalize().replace('chapters ii and iii', 'Chapters II and III') + '_']
        exercises = m.group(1) == 'VII'
        continue
    if ind == 0:
        m = re.fullmatch(r'(\d+)\. (.+)', p)
        if m: out.append(f'_Rule {m.group(1)}. {m.group(2)}_'); continue
        if p == 'WORDS OFTEN MISSPELLED':
            out.append('_Words often misspelled_')
            out.append(', '.join(blocks[i][1].split()) + '.'); i += 1; continue
        out.append(re.sub(r'=(.+?)=', r'_\1_', p)); continue
    if exercises: out.append(p); continue
    if p == 'August 9, 1918 (9 August 1918)':
        out.append('; '.join(x[1] for x in blocks[i - 1:i + 3]) + '.'); i += 3; continue
    if re.match(r'1 [A-Z]', p): p = re.sub(r'(?<![\w-])(\d(?:-\d)?) (?=\S)', r'(\1) ', p)
    rights = []
    while i < len(blocks) and blocks[i][0] == 4 and not p.endswith(':'):
        rights.append(blocks[i][1]); i += 1
    if rights: p = 'Left: ' + stop(p) + ''.join(' Right: ' + stop(r) for r in rights)
    out.append(p)
open(sys.argv[2], 'w', encoding='utf-8').write('\n\n'.join(out) + '\n')
