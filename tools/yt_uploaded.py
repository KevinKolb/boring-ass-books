#!/usr/bin/env python3
"""Mark a YouTube video as uploaded, and delete the temporary download copies of every uploaded video.

  python3 tools/yt_uploaded.py [BOOK]     BOOK = slug, title or part of the title (optional)
  PART=2 python3 tools/yt_uploaded.py BOOK  just that part of a multi-part video (all parts up = uploaded)
  PART=playlist python3 tools/yt_uploaded.py BOOK   all its parts are in the book's playlist

With BOOK, sets "uploaded": true for it in youtube/videos.json and drops its download links.
Always: deletes the GitHub release yt-<slug> (and its tag) for every video marked uploaded.
Needs GITHUB_TOKEN with contents: write. Run by the "YouTube video uploaded" workflow.
"""
import json, os, re, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://api.github.com/repos/' + os.environ.get('GITHUB_REPOSITORY', 'KevinKolb/boring-ass-books')
F = os.path.join(ROOT, 'youtube', 'videos.json')


def gh(method, url):
    req = urllib.request.Request(url, method=method, headers={
        'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json',
        'User-Agent': 'bab-yt-cleanup'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def main():
    d = json.load(open(F, encoding='utf-8')) if os.path.exists(F) else {}
    want = ' '.join(sys.argv[1:]).strip()
    if want:
        norm = lambda x: re.sub(r'[^a-z0-9]', '', x.lower())
        titles = {}
        try:
            h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
            for b in json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', h, re.S).group(1)):
                titles[re.sub(r'[^a-z0-9]+', '-', b['t'].lower()).strip('-')] = b['t']
        except Exception:
            pass
        w = norm(want)
        hits = [s for s in d if w in (norm(s), norm(titles.get(s, '')))]
        if not hits:
            hits = [s for s in d if w in norm(s) or w in norm(titles.get(s, ''))]
        if not hits:   # typos ("Arounf the World in 80 Days"): take the closest name if it is clearly the one
            import difflib
            names = {norm(titles.get(s2, '')) or norm(s2): s2 for s2 in d}
            names.update({norm(s2): s2 for s2 in d})
            best = difflib.get_close_matches(w, list(names), n=2, cutoff=0.75)
            if best and (len(best) == 1 or names[best[0]] == names[best[1]] or
                         difflib.SequenceMatcher(None, w, best[0]).ratio() - difflib.SequenceMatcher(None, w, best[1]).ratio() > 0.1):
                hits = [names[best[0]]]
                print(f'"{want}" taken as {hits[0]}')
        if len(hits) != 1:
            sys.exit(f'"{want}" matches {len(hits)} videos' + (': ' + ', '.join(hits) if hits else '') +
                     '. Use the book name as in youtube/videos.json, e.g. peter-pan.')
        s = hits[0]
        part = os.environ.get('PART', '').strip()
        if part == 'playlist':                  # every part is in the book's playlist on YouTube
            d[s]['playlist'] = True
            with open(F, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(dict(sorted(d.items())), f, indent=1)
            print('playlist done:', s)
            return
        n = len(d[s].get('files', []))
        if part and n > 1:                      # one part of a multi-part video: remember it, finish when all are up
            got = sorted(set(d[s].get('uploaded_parts', [])) | {int(part)})
            d[s]['uploaded_parts'] = got
            if len(got) < n:
                with open(F, 'w', encoding='utf-8', newline='\n') as f:
                    json.dump(dict(sorted(d.items())), f, indent=1)
                print(f'marked part {part} of {n} uploaded:', s)
                return
        d[s].pop('uploaded_parts', None)
        d[s]['uploaded'] = True
        d[s]['uploaded_on'] = time.strftime('%Y-%m-%d')
        for k in ('download', 'old_on_youtube'):
            d[s].pop(k, None)
        with open(F, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(dict(sorted(d.items())), f, indent=1)
        print('marked uploaded:', s)
    for s, v in d.items():
        if not v.get('uploaded'):
            continue
        rel = gh('GET', f'{API}/releases/tags/yt-{s}')
        if rel:
            gh('DELETE', f'{API}/releases/{rel["id"]}')
            print('deleted the temporary download for', s)
        if gh('GET', f'{API}/git/ref/tags/yt-{s}'):
            gh('DELETE', f'{API}/git/refs/tags/yt-{s}')


if __name__ == '__main__':
    main()
