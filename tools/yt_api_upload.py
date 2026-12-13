#!/usr/bin/env python3
"""Upload finished videos and Shorts to YouTube through the YouTube Data API, as PRIVATE.

  python3 tools/yt_api_upload.py [--kind videos|shorts|both] [--book SLUG] [--max N]

Takes the videos in youtube/videos.json (and Shorts in youtube/shorts.json) that are not uploaded yet
and have a temporary download on a GitHub release, Shorts first, then oldest first. Without --book, a Short
only goes up once its book's full video is up. For each one it downloads the .mp4,
uploads it with the title, description and tags from its "paste" text, sets the thumbnail, then marks it
uploaded (with "private": true and the YouTube id) and commits that to main, one book at a time.
Kevin makes them public in YouTube Studio when he is ready.

Videos being remade ("remake" or "old_on_youtube") are skipped. Stops quietly when the day's
API quota runs out; the next run carries on.

Needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (Google OAuth, scope youtube.upload; the playlist step
after it, tools/yt_playlists.py, also needs scope youtube)
and GH_TOKEN (contents: write). Run by the "YouTube upload (private)" workflow.
"""
import argparse, http.client, json, os, subprocess, sys, tempfile, time, urllib.parse, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEOS = os.path.join(ROOT, 'youtube', 'videos.json')
SHORTS = os.path.join(ROOT, 'youtube', 'shorts.json')
REPO = os.environ.get('GITHUB_REPOSITORY', 'KevinKolb/boring-ass-books')
CHUNK = 64 * 1024 * 1024
CATEGORY = '24'   # Entertainment
LANG = 'en-US'    # title/description and audio language: English (United States) (Kevin, 2026-12-10)


class QuotaOut(Exception):
    pass


# ---------- bookkeeping ----------

def load(f):
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}


def save_videos(d):        # same style as tools/yt_uploaded.py and farm.py
    with open(VIDEOS, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(sorted(d.items())), f, indent=1)


def save_shorts(d):        # same style as tools/shorts.py
    with open(SHORTS, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(sorted(d.items())), f, indent=1, ensure_ascii=False)
        f.write('\n')


def record(kind, slug, file, vid, done):
    """Write one upload into videos.json / shorts.json. done = every file of this book is up."""
    today = time.strftime('%Y-%m-%d')
    if kind == 'video':
        d = load(VIDEOS)
        if slug not in d:
            return
        e = d[slug]
        e.setdefault('youtube_ids', {})[file] = vid
        if done:
            e['uploaded'] = True
            e['uploaded_on'] = today
            e['private'] = True
            e.pop('uploaded_parts', None)
            e.pop('download', None)
        save_videos(d)
    else:
        d = load(SHORTS)
        if slug not in d:
            return
        e = d[slug]
        e['youtube_id'] = vid
        e['uploaded'] = True
        e['uploaded_on'] = today
        e['private'] = True
        for k in ('download', 'old_on_youtube', 'remake'):
            e.pop(k, None)
        save_shorts(d)


def commit(msg, redo):
    """Commit youtube/*.json and push; if a farm pushed first, redo the change on the newest main."""
    git = lambda *a: subprocess.run(['git'] + list(a), cwd=ROOT, check=False, capture_output=True, text=True)
    for _ in range(8):
        git('add', 'youtube')
        if git('diff', '--cached', '--quiet').returncode == 0:
            return
        git('commit', '-qm', msg)
        if git('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            return
        time.sleep(3 + int.from_bytes(os.urandom(1), 'big') % 8)
        git('fetch', '-q', 'origin', 'main')
        git('reset', '-q', '--hard', 'origin/main')
        redo()
    print('::warning::could not push the record for', msg)


def gh(*a):
    return subprocess.run(['gh'] + list(a), check=False, capture_output=True, text=True)


# ---------- Google ----------

_token = {}


def token():
    if _token.get('exp', 0) > time.time() + 120:
        return _token['t']
    cid, csec, rt = (os.environ[k].strip().strip('"\'') for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'))
    body = urllib.parse.urlencode({
        'client_id': cid, 'client_secret': csec, 'refresh_token': rt, 'grant_type': 'refresh_token'}).encode()
    try:
        with urllib.request.urlopen('https://oauth2.googleapis.com/token', body, timeout=60) as r:
            j = json.load(r)
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:300]
        if 'invalid_client' in t:
            hint = ('Google does not recognise YT_CLIENT_ID / YT_CLIENT_SECRET. YT_CLIENT_ID should be the Client ID '
                    '(ends in .apps.googleusercontent.com, here it %s) and YT_CLIENT_SECRET the Client secret '
                    '(usually starts GOCSPX-, here it %s), both from the same Web client.'
                    % ('does' if cid.endswith('.apps.googleusercontent.com') else 'does NOT',
                       'does' if csec.startswith('GOCSPX-') else 'does NOT'))
        elif 'unauthorized_client' in t:
            hint = ('The refresh token was made with a different OAuth client than YT_CLIENT_ID / YT_CLIENT_SECRET. '
                    'In the OAuth Playground, open the gear icon, tick "Use your own OAuth credentials" and paste '
                    'that same Client ID and secret BEFORE clicking Authorize APIs, then put the new refresh token '
                    'in YT_REFRESH_TOKEN.')
        else:
            hint = 'The refresh token may have expired: make a new one and update the YT_REFRESH_TOKEN secret.'
        sys.exit('Google sign-in failed (%s): %s\n%s' % (e.code, t, hint))
    _token.update(t=j['access_token'], exp=time.time() + j.get('expires_in', 3600))
    return _token['t']


def is_quota(text):
    # 'Video Uploads per day' comes back as rateLimitExceeded (seen 2026-12-11 after ~90 uploads in a day).
    return ('quotaExceeded' in text or 'uploadLimitExceeded' in text or 'dailyLimitExceeded' in text
            or 'Video Uploads per day' in text)


def upload(path, title, description, tags):
    """Resumable upload; returns the new video id."""
    size = os.path.getsize(path)
    meta = {
        'snippet': {'title': title[:100], 'description': description[:5000], 'tags': tags, 'categoryId': CATEGORY,
                    'defaultLanguage': LANG, 'defaultAudioLanguage': LANG},
        # AI-use label No (Kevin, 2026-12-10): YouTube's criteria are real people, real events/places,
        # realistic scenes or AI music; the descriptions still say the narration is AI-generated.
        'status': {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': False},
    }
    req = urllib.request.Request(
        'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false',
        data=json.dumps(meta).encode(), method='POST', headers={
            'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json; charset=UTF-8',
            'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            loc = r.headers['Location']
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        if is_quota(t):
            raise QuotaOut(t[:300])
        raise RuntimeError('upload start failed %s: %s' % (e.code, t[:500]))
    u = urllib.parse.urlparse(loc)
    sent, tries = 0, 0
    with open(path, 'rb') as f:
        while True:
            f.seek(sent)
            chunk = f.read(CHUNK)
            end = sent + len(chunk) - 1
            c = http.client.HTTPSConnection(u.netloc, timeout=600)
            try:
                c.request('PUT', u.path + '?' + u.query, body=chunk, headers={
                    'Authorization': 'Bearer ' + token(), 'Content-Length': str(len(chunk)),
                    'Content-Range': 'bytes %d-%d/%d' % (sent, end, size)})
                r = c.getresponse()
                body = r.read().decode(errors='replace')
            except (OSError, http.client.HTTPException) as e:
                tries += 1
                if tries > 6:
                    raise
                print('  connection dropped (%s), resuming' % e)
                time.sleep(5 * tries)
                sent = resume_point(u, size)
                continue
            finally:
                c.close()
            if r.status in (200, 201):
                return json.loads(body)['id']
            if r.status == 308:
                rng = r.getheader('Range')
                sent = int(rng.split('-')[1]) + 1 if rng else 0
                print('  %d%%' % (100 * sent // size), flush=True)
                tries = 0
                continue
            if r.status >= 500 and tries < 6:
                tries += 1
                time.sleep(5 * tries)
                sent = resume_point(u, size)
                continue
            if is_quota(body):
                raise QuotaOut(body[:300])
            raise RuntimeError('upload failed %s: %s' % (r.status, body[:500]))


def resume_point(u, size):
    c = http.client.HTTPSConnection(u.netloc, timeout=120)
    try:
        c.request('PUT', u.path + '?' + u.query, body=b'', headers={
            'Authorization': 'Bearer ' + token(), 'Content-Length': '0', 'Content-Range': 'bytes */%d' % size})
        r = c.getresponse()
        r.read()
        rng = r.getheader('Range')
        return int(rng.split('-')[1]) + 1 if rng else 0
    finally:
        c.close()


def set_thumbnail(vid, jpg):
    data = open(jpg, 'rb').read()
    req = urllib.request.Request(
        'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=' + vid, data=data, method='POST',
        headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'image/jpeg'})
    try:
        urllib.request.urlopen(req, timeout=120).read()
        print('  thumbnail set')
        return True
    except urllib.error.HTTPError as e:   # e.g. the channel can't use custom thumbnails yet: not worth stopping for
        print('::warning::thumbnail not set for %s (%s): %s' % (vid, e.code, e.read().decode()[:300]))
        return False


def mark_thumb(slug, vid, pending):
    """Remember (or forget) a video whose custom thumbnail still has to be set, in videos.json "thumb_pending"."""
    d = load(VIDEOS)
    if slug not in d:
        return
    lst = [x for x in d[slug].get('thumb_pending', []) if x != vid] + ([vid] if pending else [])
    if lst:
        d[slug]['thumb_pending'] = lst
    else:
        d[slug].pop('thumb_pending', None)
    save_videos(d)


def retry_thumbnails(tmp):
    """Set thumbnails that failed before (usually because the day's API limit ran out right after the upload).
    The release with the original .jpg is gone by then, so it is made again from the book's cover,
    exactly as tools/make_youtube.py makes it."""
    pending = [(slug, vid) for slug, e in load(VIDEOS).items() for vid in e.get('thumb_pending', [])]
    if not pending:
        return
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import make_youtube as my
    print('%d thumbnail(s) left over from earlier runs' % len(pending))
    for slug, vid in pending:
        try:
            b = my.book_info(slug)
            jpg = os.path.join(tmp, my.thumb_name(b['t']))
            my.frame(my.repo_file(b['cover'], tmp), (1280, 720)).save(jpg, quality=92)
        except BaseException as e:   # book_info exits when the book is gone
            print('::warning::could not make the thumbnail for %s: %s' % (slug, e))
            continue
        print('%s: thumbnail for https://youtu.be/%s' % (slug, vid))
        if set_thumbnail(vid, jpg):
            args = (slug, vid, False)
            mark_thumb(*args)
            commit('YouTube thumbnail: %s' % slug, lambda a=args: mark_thumb(*a))


# ---------- the work ----------

def tags_of(p):
    t = p.get('tags') or []
    if isinstance(t, str):
        t = [x.strip() for x in t.split(',') if x.strip()]
    out, n = [], 0
    for x in t:                     # YouTube caps tags at 500 characters in all
        if n + len(x) + 1 > 480:
            break
        out.append(x)
        n += len(x) + 1
    return out


def fetch(tag, name, folder):
    r = gh('release', 'download', tag, '-p', name, '-D', folder, '-R', REPO, '--clobber')
    p = os.path.join(folder, name)
    if r.returncode or not os.path.exists(p):
        raise RuntimeError('could not download %s from release %s: %s' % (name, tag, r.stderr.strip()[:300]))
    return p


def todo(kind, book):
    jobs = []
    if kind in ('videos', 'both'):
        for s, v in load(VIDEOS).items():
            if v.get('uploaded') or not v.get('download') or v.get('remake') or v.get('old_on_youtube'):
                continue
            if book and s != book:
                continue
            jobs.append((v.get('made', ''), 'video', s))
    if kind in ('shorts', 'both'):
        vids = load(VIDEOS)
        for s, v in load(SHORTS).items():
            if v.get('uploaded') or not v.get('download') or v.get('remake'):
                continue
            if book and s != book:
                continue
            # A Short points people to the book's full video on the channel, so without a book picked
            # only Shorts whose full video is already up go (Kevin, 2026-12-10).
            if not book and not (vids.get(s) or {}).get('uploaded'):
                continue
            jobs.append((v.get('made', ''), 'short', s))
    # Christmas books first while it's the season (Nov 15 to Dec 25), so they're up before Christmas.
    # Then Shorts: they're few, and each one sends people to a video that is already up. Then oldest first.
    season = seasonal()
    return [j[1:] for j in sorted(jobs, key=lambda j: (j[2] not in season, j[1] != 'short', j[0]))]


def seasonal():
    """Slugs of Christmas-tagged books, from Nov 15 to Dec 25 (empty the rest of the year)."""
    import datetime, re
    d = datetime.date.today()
    if not ((d.month == 11 and d.day >= 15) or (d.month == 12 and d.day <= 25)):
        return set()
    try:
        s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        books = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', s, re.S).group(1))
    except Exception:
        return set()
    slug = lambda t: re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')
    return {slug(b['t']) for b in books if 'Christmas' in (b.get('tags') or [])}


def do_video(slug, tmp):
    v = load(VIDEOS)[slug]
    files, paste, ids = v['files'], v.get('paste') or {}, v.get('youtube_ids') or {}
    thumb = None
    if v.get('thumbnail') and v['thumbnail'] in (v.get('download') or {}):
        try:
            thumb = fetch('yt-' + slug, v['thumbnail'], tmp)
        except RuntimeError as e:
            print('::warning::', e)
    for i, name in enumerate(files):
        if name in ids:
            continue
        p = paste.get(name)
        if not p:
            raise RuntimeError('no title/description for %s in videos.json' % name)
        print('%s: downloading %s' % (slug, name), flush=True)
        path = fetch('yt-' + slug, name, tmp)
        print('%s: uploading %s (%.1f GB)' % (slug, name, os.path.getsize(path) / 1e9), flush=True)
        vid = upload(path, p['title'], p.get('description', ''), tags_of(p))
        os.remove(path)
        print('%s: on YouTube (private) https://youtu.be/%s' % (slug, vid), flush=True)
        thumb_ok = set_thumbnail(vid, thumb) if thumb else True
        ids[name] = vid
        done = all(f in ids for f in files)
        args = ('video', slug, name, vid, done)

        def redo(a=args, ok=thumb_ok):
            record(*a)
            if not ok:
                mark_thumb(a[1], a[3], True)
        redo()
        commit('YouTube upload (private): %s%s' % (slug, '' if len(files) == 1 else ' part %d' % (i + 1)), redo)
    if thumb and os.path.exists(thumb):
        os.remove(thumb)


def do_short(slug, tmp):
    v = load(SHORTS)[slug]
    p = v.get('paste') or {}
    if not p.get('title'):
        raise RuntimeError('no title for the %s Short in shorts.json' % slug)
    name = v['download'].rsplit('/', 1)[-1]
    print('%s Short: downloading' % slug, flush=True)
    path = fetch('shorts', name, tmp)
    vid = upload(path, p['title'], p.get('description', ''), tags_of(p))
    os.remove(path)
    print('%s Short: on YouTube (private) https://youtube.com/shorts/%s' % (slug, vid), flush=True)
    args = ('short', slug, name, vid, True)
    record(*args)
    commit('YouTube Short upload (private): ' + slug, lambda a=args: record(*a))
    gh('release', 'delete-asset', 'shorts', name, '-y', '-R', REPO)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kind', default='videos', choices=['videos', 'shorts', 'both'])
    ap.add_argument('--book', default='')
    ap.add_argument('--max', type=int, default=6, help='most books (or Shorts) this run')
    a = ap.parse_args()
    for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'):
        if not os.environ.get(k):
            print('::warning::%s secret is not set yet, so nothing was uploaded.' % k)
            return
    with tempfile.TemporaryDirectory() as tmp:
        try:
            retry_thumbnails(tmp)
        except Exception as e:
            print('::warning::thumbnail retry: %s' % e)
    jobs = todo(a.kind, a.book.strip())
    if not jobs:
        print('Nothing waiting to upload.')
        return
    print('%d waiting; doing up to %d this run' % (len(jobs), a.max))
    token()
    done, failed = 0, 0
    with tempfile.TemporaryDirectory() as tmp:
        for kind, slug in jobs[:a.max]:
            try:
                (do_video if kind == 'video' else do_short)(slug, tmp)
                done += 1
            except QuotaOut as e:
                print("Today's YouTube upload limit is used up; the rest go up on the next run. (%s)" % e)
                break
            except Exception as e:
                failed += 1
                print('::error::%s %s: %s' % (kind, slug, e))
    print('Uploaded %d, failed %d, still waiting %d' % (done, failed, len(todo(a.kind, a.book.strip()))))
    if failed and not done:
        sys.exit(1)


if __name__ == '__main__':
    main()
