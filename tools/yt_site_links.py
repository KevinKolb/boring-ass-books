#!/usr/bin/env python3
"""Turn on the "Other ways to listen" (YouTube) button on a book's page as soon as its video is public.

  python3 tools/yt_site_links.py [--dry-run]

Uploads go up private (tools/yt_api_upload.py) and Kevin makes them public in YouTube Studio.
This checks every uploaded video whose YouTube id is not the "yt" link in its BOOKS entry yet:
when YouTube's public oEmbed page answers for it (public or unlisted; private ones answer 401),
it adds "yt":"https://youtu.be/<id>" (part 1 for books in parts) to the entry in index.html and
pushes. A book whose video was made again keeps its old link until the new video is public; then the link
is switched, so the old video can be deleted without the site ever pointing at nothing. No API key needed. Run nightly by the "YouTube upload (private)" workflow.
"""
import json, os, re, subprocess, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def books():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))


def first_id(v):
    ids = v.get('youtube_ids') or {}
    if not ids:
        return None
    files = v.get('files') or sorted(ids)
    for f in files:
        if ids.get(f):
            return ids[f]
    return next(iter(ids.values()))


def is_public(vid):
    url = 'https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=' + vid
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'bab-yt-links'}), timeout=30) as r:
            return r.status == 200
    except urllib.error.HTTPError:
        return False
    except Exception as e:
        print('could not check', vid, e)
        return False


def todo():
    have = {b['cover'].split('/')[1]: b for b in books() if b.get('cover', '').startswith('books/')}
    vids = json.load(open(os.path.join(ROOT, 'youtube', 'videos.json'), encoding='utf-8'))
    out = []
    for slug, v in vids.items():
        b = have.get(slug)
        vid = first_id(v)
        if b and vid and vid not in (b.get('yt') or '') and v.get('uploaded') and not v.get('remake'):
            out.append((slug, vid))
    return out


def edit_entry(slug, fn):
    """Apply fn(entry_text) -> entry_text to one book's entry in the BOOKS line of index.html."""
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    i = s.index('const BOOKS='); j = s.index('\n', i)
    line = s[i:j]
    k = line.index('"cover":"books/' + slug + '/')
    a = line.rindex('{"t"', 0, k)
    depth, e = 0, a
    for e in range(a, len(line)):
        depth += line[e] == '{'; depth -= line[e] == '}'
        if depth == 0:
            break
    open(p, 'w', encoding='utf-8').write(s[:i] + line[:a] + fn(line[a:e + 1]) + line[e + 1:] + s[j:])


def set_link(entry, vid):
    """The entry with its "yt" link pointing at vid, and no longer held back for a video."""
    entry = re.sub(r',\s*"holdForVideo":\s*true|"holdForVideo":\s*true,\s*', '', entry)   # a relaunched book comes back now
    link = '"yt":"https://youtu.be/%s"' % vid
    new, n = re.subn(r'"yt":\s*"[^"]*"', link, entry, count=1)      # made again: replace the old video's link
    return new if n else entry[:-1] + ',' + link + '}'


def apply(found):
    for slug, vid in found:
        edit_entry(slug, lambda e, vid=vid: set_link(e, vid))


def main():
    dry = '--dry-run' in sys.argv
    found = [(s, v) for s, v in todo() if is_public(v)]
    for s, v in found:
        print('public now:', s, v)
    if not found:
        print('No newly public videos.')
        return
    if dry:
        return
    git = lambda *a: subprocess.run(['git'] + list(a), cwd=ROOT, check=False, capture_output=True, text=True)
    apply(found)
    msg = 'YouTube link on the site: ' + ', '.join(s for s, _ in found)
    for _ in range(8):
        git('add', 'index.html')
        if git('diff', '--cached', '--quiet').returncode == 0:
            return
        git('commit', '-qm', msg)
        if git('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            return
        time.sleep(3 + int.from_bytes(os.urandom(1), 'big') % 8)
        git('fetch', '-q', 'origin', 'main')
        git('reset', '-q', '--hard', 'origin/main')
        apply(found)
    print('::warning::could not push the YouTube links')


if __name__ == '__main__':
    main()
