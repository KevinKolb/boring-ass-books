#!/usr/bin/env python3
"""Write covers/dates.json: {slug: time the book's cover art last changed}, newest first.

Taken from git history (last commit touching books/<slug>/*-original-art.png, or the
cover-with-words.jpg if there is no original art). admin/covers.html sorts by it.
Needs full history: in Actions, checkout with fetch-depth 0 (filter blob:none is enough).
  --now SLUG ...   mark these books' covers as changed right now (covers being committed).
"""
import json, subprocess, pathlib, re, sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    out = subprocess.run(
        ['git', 'log', '--format=@%cI', '--name-only', '--',
         'books/*/*-original-art.png', 'books/*/*-cover-with-words.jpg'],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    art, words, when = {}, {}, None
    for line in out.splitlines():
        if line.startswith('@'):
            when = line[1:]
            continue
        m = re.match(r'books/([^/]+)/.*-(original-art\.png|cover-with-words\.jpg)$', line)
        if not m:
            continue
        d = art if m.group(2).startswith('original') else words
        d.setdefault(m.group(1), when)  # git log is newest first
    dates = {s: art.get(s) or words[s] for s in set(art) | set(words)
             if (ROOT / 'books' / s).is_dir()}
    if '--now' in sys.argv:
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        for slug in sys.argv[sys.argv.index('--now') + 1:]:
            dates[slug] = now
    dates = dict(sorted(dates.items(), key=lambda kv: kv[1], reverse=True))
    (ROOT / 'covers' / 'dates.json').write_text(json.dumps(dates, indent=1) + '\n')
    print(f'{len(dates)} cover dates')


if __name__ == '__main__':
    main()
