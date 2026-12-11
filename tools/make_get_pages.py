#!/usr/bin/env python3
"""Build the post-purchase download pages: get/<token>/index.html (+ PDF/EPUB copies).
Tokens are random and stored in tools/stripe_tokens.json so URLs stay stable across runs.
Usage: python3 tools/make_get_pages.py   (run from repo root)"""
import re, json, os, shutil, secrets, unicodedata, html
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
s=open('index.html').read()
BOOKS=json.loads(re.search(r'const BOOKS=(\[.*?\]);\n',s,re.S).group(1))
def slug(t): return re.sub(r'[^a-z0-9]+','-',t.lower()).strip('-')
def safe(t):
    t=unicodedata.normalize('NFKD',t).encode('ascii','ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+','-',t).strip('-')
TF='tools/stripe_tokens.json'
tok=json.load(open(TF)) if os.path.exists(TF) else {}
PAGE='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Your book: {t}</title>
<style>body{{margin:0;background:#070b1d;color:#f3ead8;font:16px/1.5 Inter,system-ui,sans-serif;display:flex;min-height:100vh;align-items:center;justify-content:center;padding:24px}}main{{max-width:480px;text-align:center}}img{{width:180px;border-radius:8px;box-shadow:0 12px 40px rgba(0,0,0,.5)}}h1{{font:700 2rem Georgia,serif;margin:18px 0 4px}}p{{color:#aab;margin:6px 0 18px}}a.b{{display:block;margin:10px 0;padding:14px 18px;border-radius:12px;background:#e6c98a;color:#0a0f26;font-weight:700;text-decoration:none}}a.h{{color:#e6c98a}}a.b small{{display:block;font-weight:500;font-size:.85rem;opacity:.8}}p.n{{font-size:.92rem;margin-top:20px}}#w[hidden]{{display:none}}</style></head><body><main id="w" hidden>
<img src="/{cover}" alt="Cover of {t}"><h1>{t}</h1><p>{a}. Thank you for your purchase! Here is the whole book, three ways.</p>
<a class="b" href="/#read/{slug}">Read it here<small>Right on this website, on any device</small></a><a class="b" href="{pdf}" download>Print it (PDF, {pdfs})<small>Print at home, or read it on a computer</small></a><a class="b" href="{epub}" download>Phone or Kindle (EPUB, {epubs})<small>For your phone, tablet or Kindle</small></a>
<p class="n">Lost this page later? Go to <a class="h" href="/mybooks/">Find my books</a> and type the email you used to buy. We'll email you a link to all your books.</p>
<p style="margin-top:22px"><a class="h" href="/">Back to Boring Ass Books</a></p></main>
<script>/* The files now live in private storage: once they are gone from here, this page hands over to Find my books. */
fetch("{pdf}",{{method:"HEAD"}}).then(r=>{{if(!r.ok)throw 0;try{{const o=JSON.parse(localStorage.getItem("bab_owned")||"[]");if(!o.includes("{slug}"))o.push("{slug}");localStorage.setItem("bab_owned",JSON.stringify(o))}}catch(e){{}}document.getElementById("w").hidden=false}}).catch(()=>location.replace("/mybooks/"))</script></body></html>'''
out={}
for b in BOOKS:
    sl=slug(b['t']); st=safe(b['t']); d=f'books/{sl}'
    if not os.path.isdir(d): print('MISSING DIR',d); continue
    pdf=f'{d}/{st}.pdf'; epub=f'{d}/{st}.epub'
    t=tok.setdefault(sl,secrets.token_hex(8))
    g=f'get/{t}'; os.makedirs(g,exist_ok=True)
    for f in (pdf,epub):
        # New books only: the sold files of older books live in the private bucket (tools/move_ebooks.py).
        if os.path.exists(f) and not os.path.exists(f'{g}/{os.path.basename(f)}'): shutil.copy2(f,f'{g}/{os.path.basename(f)}')
    open(f'{g}/index.html','w').write(PAGE.format(t=html.escape(b['t']),slug=sl,a=html.escape(b['a']),cover=b['cover'],
        pdf=f'{st}.pdf',epub=f'{st}.epub',pdfs=b['files'].get('pdf',''),epubs=b['files'].get('epub','')))
    out[sl]=t
json.dump(tok,open(TF,'w'),indent=1,sort_keys=True)
print(len(out),'pages')
