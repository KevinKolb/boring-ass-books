#!/usr/bin/env python3
"""Rename every video's temporary-download thumbnail from thumbnail.jpg to <Book-Title>.jpg, right away
(the farms also rename their local copies). Updates youtube/videos.json. Needs GITHUB_TOKEN (contents: write).
Run by the "YouTube thumbnails" workflow."""
import json, os, re, sys, unicodedata, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://api.github.com/repos/' + os.environ.get('GITHUB_REPOSITORY', 'KevinKolb/boring-ass-books')
F = os.path.join(ROOT, 'youtube', 'videos.json')


def gh(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json',
        'User-Agent': 'bab-yt-thumbs', **({'Content-Type': 'application/json'} if data else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def thumb_name(title):
    t = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '-', t).strip('-') + '.jpg'


def main():
    h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    titles = {}
    for b in json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', h, re.S).group(1)):
        m = re.match(r'books/([^/]+)/', b.get('cover', ''))
        titles[m.group(1) if m else re.sub(r'[^a-z0-9]+', '-', b['t'].lower()).strip('-')] = b['t']
    d = json.load(open(F, encoding='utf-8'))
    changed = 0
    for slug, v in d.items():
        new = thumb_name(titles.get(slug, slug))
        dl = dict(v.get('download') or {})
        rel = gh('GET', f'{API}/releases/tags/yt-{slug}')
        if rel:
            for a in rel.get('assets', []):
                if a['name'] == 'thumbnail.jpg':
                    a = gh('PATCH', f'{API}/releases/assets/{a["id"]}', {'name': new})
                    print(f'{slug}: thumbnail.jpg -> {new}')
                if a['name'] == new:
                    dl[new] = a['browser_download_url']
        dl.pop('thumbnail.jpg', None)
        nv = dict(v, thumbnail=new)
        if v.get('download') is not None or dl:
            nv['download'] = dl
        if nv != v:
            d[slug] = nv; changed += 1
    with open(F, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(sorted(d.items())), f, indent=1)
    print(changed, 'entries updated')


if __name__ == '__main__':
    main()
