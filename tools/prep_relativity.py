#!/usr/bin/env python3
"""Turn PG #36114 LaTeX source (Relativity, Lawson's 1920 translation, 3rd ed.) into plain paragraphs
with a fake '*** START' / '*** END' wrapper, for tools/build_books.py.
Usage: rel_prep.py r.tex(utf-8) out.txt"""
import re, sys

src = open(sys.argv[1], encoding='utf-8').read().split('\n')
def find(pat, start=0):
    for i in range(start, len(src)):
        if src[i].startswith(pat): return i
    raise SystemExit('missing ' + pat)
pre = find('\\Preface'); bio = find('\\Section{Biographical Note}')
part1 = find('\\Part{I}'); bib = find('\\Bibliography{')
lines = src[pre:bio] + src[part1:bib]
t = '\n'.join(lines)
t = t.replace('\r', '')
t = re.sub(r'(?<!\\)%[^\n]*\n?', '', t)  # comments (a TeX comment eats its newline)

def arg(s, i):
    """s[i] must be '{'; return (content, index after closing brace)"""
    assert s[i] == '{', s[i:i+40]
    d = 0
    for j in range(i, len(s)):
        if s[j] == '{': d += 1
        elif s[j] == '}':
            d -= 1
            if d == 0: return s[i+1:j], j + 1
    raise ValueError('unbalanced')

def opt(s, i):
    if i < len(s) and s[i] == '[':
        j = s.index(']', i); return s[i+1:j], j + 1
    return None, i

def sub_cmd(s, name, n, fn, optional=False):
    """replace \\name[opt]{a}{b}... (n args) by fn(*args)"""
    out, i = [], 0
    pat = re.compile(r'\\' + name + r'(?![A-Za-z])')
    while True:
        m = pat.search(s, i)
        if not m: out.append(s[i:]); break
        out.append(s[i:m.start()]); j = m.end()
        o = None
        if optional: o, j = opt(s, j)
        args = []
        for _ in range(n):
            while j < len(s) and s[j] in ' \n': j += 1
            a, j = arg(s, j); args.append(a)
        out.append(fn(*args)); i = j
    return ''.join(out)

t = t.replace('{Back Matter}', '')
t = re.sub(r'\\PageSep\{[^}]*\}\n?', '', t)
t = re.sub(r'\\footnotemark|\\backmatter|\\displaybreak(\[\d\])?', '', t)
for c in ('index', 'PageSep', 'label', 'footnote', 'footnotetext', 'BookMark', 'phantomsection'):
    t = sub_cmd(t, c, 0 if c == 'phantomsection' else 1, lambda *a: '')
t = sub_cmd(t, 'Figure', 1, lambda a: '\n\n', optional=True)
t = sub_cmd(t, 'WFigure', 2, lambda a, b: '\n\n')

SUP = dict(zip('0123456789+-=()nijkx\'', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱʲᵏˣ\''))
SUB = dict(zip('0123456789+-=()', '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎'))
GREEK = {'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'Delta': 'Δ', 'epsilon': 'ε', 'kappa': 'κ', 'lambda': 'λ',
         'mu': 'μ', 'nu': 'ν', 'pi': 'π', 'rho': 'ρ', 'sigma': 'σ', 'phi': 'φ', 'omega': 'ω', 'theta': 'θ', 'tau': 'τ'}

def math(m):
    m = m.replace('\\left', '').replace('\\right', '')
    m = re.sub(r'\\([A-Za-z]+)(?![A-Za-z])', lambda g: GREEK.get(g.group(1), g.group(0)), m)
    m = re.sub(r'\\Tag\{([^}]*)\}', r'   \1', m)
    m = re.sub(r'\\Eqref\{([^}]*)\}', r'\1', m)
    m = sub_cmd(m, 'Add', 1, lambda a: a)
    m = sub_cmd(m, 'Change', 2, lambda a, b: b)
    m = sub_cmd(m, 'text', 1, lambda a: a)
    m = sub_cmd(m, 'intertext', 1, lambda a: '\n\n' + a + '\n\n')
    m = sub_cmd(m, 'overline', 1, lambda a: a + '\u0305')
    m = sub_cmd(m, 'mathfrak', 1, lambda a: a)
    def sup(x):
        x = x.strip()
        return ''.join(SUP[c] for c in x) if all(c in SUP for c in x) else '^(' + x + ')'
    def sb(x):
        x = x.strip()
        return ''.join(SUB[c] for c in x) if all(c in SUB for c in x) else ' (' + x + ')'
    m = re.sub(r'\^\{([^{}]*)\}', lambda g: sup(g.group(1)), m)
    m = re.sub(r'\^(\w)', lambda g: sup(g.group(1)), m)
    m = re.sub(r'_\{([^{}]*)\}', lambda g: sb(g.group(1)), m)
    m = re.sub(r'_(\w)', lambda g: sb(g.group(1)), m)
    for _ in range(4):
        m = sub_cmd(m, 'sqrt', 1, lambda a: '√' + (a if re.fullmatch(r'\w', a) else '(' + a + ')'))
        for f in ('frac', 'dfrac', 'tfrac'):
            m = sub_cmd(m, f, 2, lambda a, b: (a if re.fullmatch(r'[\w.′\'⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉]+', a) else '(' + a + ')') + '/' + (b if re.fullmatch(r'[\w.′\'√⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉]+', b) else '(' + b + ')'))
    m = re.sub(r'\\([A-Za-z]+)', lambda g: GREEK.get(g.group(1), {'cdot': '·', 'times': '×', 'dots': '…', 'ldots': '…', 'cdots': '…',
               'longrightarrow': '⟶', 'partial': '∂', 'sin': 'sin ', 'inf': 'inf', 'quad': ' ', 'qquad': ' ', 'big': ''}.get(g.group(1), '\\' + g.group(1))), m)
    m = m.replace('\\,', ' ').replace('\\;', ' ').replace('\\!', '').replace('\\ ', ' ').replace('~', ' ')
    m = m.replace('&', '').replace('\\\\', '\n').replace('{', '').replace('}', '')
    m = m.replace('-', '−').replace('′', "'")
    m = re.sub(r'/\((√\([^()]*\))\)', r'/\1', m)
    return re.sub(r'[ \t]+', ' ', m).strip()

# the star table in Appendix III
tab = re.search(r'\\\[\s*\\begin\{array\}.*?\\end\{array\}\s*\\\]', t, re.S)
rows = re.findall(r'^\s*(?:\\Z)?(\d+) & (\S+) & (\S+) & (\S+) & (\S+) \\\\', tab.group(0), re.M)
tabtxt = '\n\n'.join(f'Star {n}: first co-ordinate, observed {a.replace("-", "−")}, calculated {b.replace("-", "−")}; second co-ordinate, observed {c.replace("-", "−")}, calculated {d.replace("-", "−")}.' for n, a, b, c, d in rows)
t = t[:tab.start()] + '\n\n' + tabtxt + '\n\n' + t[tab.end():]

# display math -> own paragraphs; inline math
def disp(g):
    body = g.group(1)
    body = re.sub(r'\\(begin|end)\{(aligned|align\*|multline\*|gathered)\}', '', body)
    lines = [math(x) for x in re.split(r'\\\\(?:\[[^\]]*\])?', body)]
    return '\n\n' + '\n\n'.join(x for x in lines if x.strip()) + '\n\n'
t = re.sub(r'\\\[(.*?)\\\]', disp, t, flags=re.S)
t = re.sub(r'\\begin\{(?:align\*|multline\*)\}(.*?)\\end\{(?:align\*|multline\*)\}', disp, t, flags=re.S)
t = re.sub(r'\$([^$]+)\$', lambda g: math(g.group(1)), t)

# headings
t = sub_cmd(t, 'Preface', 0, lambda: '\n\nPreface\n\n')
t = sub_cmd(t, 'SectTitle', 1, lambda a: '\n\n' + a + '\n\n')
t = sub_cmd(t, 'Part', 3, lambda a, b, c: f'\n\nPart {a}\n\n_{b}_\n\n')
t = sub_cmd(t, 'Chapter', 2, lambda a, b: f'\n\nSection {a}\n\n_{b}_\n\n', optional=True)
t = sub_cmd(t, 'Appendix', 3, lambda a, b, c: f'\n\nAppendix {a}\n\n_{b}_\n\n' + (f'_{c}_\n\n' if c.strip() else ''))
t = sub_cmd(t, 'Subsection', 2, lambda a, b: f'\n\n_({a}) {b}_\n\n')
t = sub_cmd(t, 'Signature', 1, lambda a: f'\n\n{a}\n\n', optional=True)

# text macros
t = sub_cmd(t, 'Change', 2, lambda a, b: b)
t = sub_cmd(t, 'Add', 1, lambda a: a)
t = sub_cmd(t, 'First', 1, lambda a: a)
for c in ('emph', 'textit'):
    t = sub_cmd(t, c, 1, lambda a: '_' + a.strip() + '_')
for c in ('textsc', 'textbf', 'mbox', 'hbox'):
    t = sub_cmd(t, c, 1, lambda a: a)
t = sub_cmd(t, 'Figref', 1, lambda a: 'Fig. ' + a)
t = sub_cmd(t, 'Sectionref', 1, lambda a: 'Section ' + a)
t = sub_cmd(t, 'Srefno', 1, lambda a: a)
t = sub_cmd(t, 'Partref', 1, lambda a: 'Part ' + a)
t = sub_cmd(t, 'Appendixref', 1, lambda a: 'Appendix ' + a)
t = sub_cmd(t, 'Eqref', 1, lambda a: a)
t = sub_cmd(t, 'c', 1, lambda a: a + '\u0327')
t = re.sub(r'\\ie\b\\? ?', '_i.e._ ', t); t = re.sub(r'\\eg\b\\? ?', '_e.g._ ', t); t = re.sub(r'\\NB\b\\? ?', '_N.B._ ', t)
t = re.sub(r'\\item([abc])\b ?', lambda g: f'({g.group(1)}) ', t)
t = re.sub(r'\\begin\{itemize\}|\\end\{itemize\}|\\begin\{center\}|\\end\{center\}|\\begin\{minipage\}\{[^}]*\}|\\end\{minipage\}', '\n\n', t)
t = re.sub(r'\\item\b ?', '\n\n', t)
t = t.replace('\\ldots', '…').replace('\\dots', '…')
t = t.replace('``', '“').replace("''", '”').replace('`', '‘')
t = t.replace('---', '—').replace('--', '–').replace('~', ' ').replace('\\&', '&').replace('\\%', '%').replace('\\ ', ' ')
t = re.sub(r'\\(?:smallskip|medskip|bigskip|noindent|vfill|newpage|small|normalsize|footnotesize|scriptsize|centering|raggedright)\b', '', t)
t = re.sub(r'\\\\(\[[^\]]*\])?', ' ', t)
t = t.replace('\\,', ' ').replace('\\-', '').replace('\\/', '')
t = re.sub(r'\.\\ ', '. ', t)
ps = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n', t)]
ps = [p for p in ps if p]
left = sorted(set(re.findall(r'\\[A-Za-z]+|[{}$]', '\n'.join(ps))))
if left: print('LEFTOVER:', left, file=sys.stderr)
open(sys.argv[2], 'w', encoding='utf-8').write('*** START OF RELATIVITY ***\n\n' + '\n\n'.join(ps) + '\n\n*** END\n')
print(len(ps), 'paragraphs')
