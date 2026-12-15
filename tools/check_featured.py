#!/usr/bin/env python3
"""Fail if a book in BOOKS is missing from the FEAT (best-for-sleep) ranking in index.html.
Run after adding a book:  python3 tools/check_featured.py
New books must be slotted into FEAT at the right spot: best for sleep first, worst last,
and into POP by how popular the book is in the USA: most popular first."""
import re, json, sys
s = open('index.html', encoding='utf-8').read()
books = [b['t'] for b in json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))]
feat = json.loads(re.search(r'const FEAT=(\[.*?\]);\n', s, re.S).group(1))
missing = [t for t in books if t not in feat]
stale = [t for t in feat if t not in books]
if missing: print('NOT RATED (add to FEAT in index.html, best for sleep first):', *missing, sep='\n  ')
if stale: print('In FEAT but not in BOOKS (typo or removed book):', *stale, sep='\n  ')
pop = json.loads(re.search(r'const POP=(\[.*?\]);\n', s, re.S).group(1))
pmissing = [t for t in books if t not in pop]
pstale = [t for t in pop if t not in books]
if pmissing: print('NOT RANKED BY POPULARITY (add to POP in index.html, most popular in the USA first):', *pmissing, sep='\n  ')
if pstale: print('In POP but not in BOOKS (typo or removed book):', *pstale, sep='\n  ')
if missing or stale or pmissing or pstale: sys.exit(1)
print(f'ok: all {len(books)} books are rated and ranked')

# Every book also needs a bedtime code (tools/bedtime_codes.json); give new books one now.
import subprocess
subprocess.run([sys.executable, 'tools/bedtime_codes.py'], check=True)
