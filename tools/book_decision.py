#!/usr/bin/env python3
"""Kevin's Approve / Reject on a suggested book (the Approve and Reject buttons on /admin/).

python3 tools/book_decision.py approve <slug>    the nightly run brings the book in (unpublished)
python3 tools/book_decision.py reject  <slug>    never brought in, drops off /admin/
python3 tools/book_decision.py undo    <slug>    back to waiting for a decision

Writes covers/decisions.json ({slug: {t, a, d, on}}) and rebuilds covers/pending.json.
No suggested book is ever added to the site without "approved" here.
"""
import datetime, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
F = ROOT / 'covers' / 'decisions.json'


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('approve', 'reject', 'undo'):
        sys.exit(__doc__)
    act, slug = sys.argv[1], sys.argv[2].strip().lower()
    if not re.fullmatch(r'[a-z0-9-]{1,120}', slug):
        sys.exit('bad slug: ' + slug)
    pend = {x['slug']: x for x in json.loads((ROOT / 'covers' / 'pending.json').read_text())}
    dec = json.loads(F.read_text()) if F.exists() else {}
    if act == 'undo':
        dec.pop(slug, None)
    else:
        if slug not in pend and slug not in dec:
            sys.exit('not a suggested book: ' + slug)
        x = pend.get(slug) or dec[slug]
        dec[slug] = {'t': x['t'], 'a': x.get('a', ''), 'd': 'approved' if act == 'approve' else 'rejected',
                     'on': datetime.date.today().isoformat()}
    F.write_text(json.dumps(dec, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'cover_prompts.py')], check=True)
    print(act, slug)


if __name__ == '__main__':
    main()
