#!/usr/bin/env python3
"""The YouTube checkup: looks over every video, Short and playlist on the channel and writes what is
right and wrong to youtube/checkup.json, for the admin page admin/checkup.html.

  python3 tools/yt_checkup.py [--out youtube/checkup.json]

Only looks, never changes anything on YouTube. Kevin runs it by hand from the page (Kevin, 2026-12-22).
Each check in the file has a list of problems; each problem says who takes care of it:
  you    Kevin, at the link given
  auto   the nightly upload and playlist run, or a farm
  claude something to ask Claude to fix
What YouTube's API doesn't report (copyright claims, Related videos, the AI-use label) is read from our own
records where we keep them, or left as a by-hand check on the page.

Costs a few hundred of the 10,000 API units a day. If the day's units are used up, the last results stay and
"error" says why. Needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scope youtube). Run by the
"YouTube checkup" workflow, which needs Pillow for the thumbnail check.
"""
import argparse, datetime, io, json, os, re, sys, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_youtube as my                          # sound names and how the thumbnail is drawn
import yt_api_upload as up                          # the Google sign-in
import yt_playlists as pl                           # the same names and matching the nightly playlist run uses
from yt_insights import seconds
from yt_site_links import books, first_id

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = 'https://studio.youtube.com/video/%s/edit'
THUMB_MAX = 6       # average color difference (0-255) from our cover picture; matching ones measured 1.3 or less (2026-12-22)


def load(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return json.load(f)


def get_url(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'bab-checkup'}), timeout=60) as r:
        return r.read()


def yt_id(url):
    m = re.search(r'(?:youtu\.be/|v=|shorts/)([\w-]{11})', url or '')
    return m.group(1) if m else None


def says_free(title, desc, b):
    """True if our own words say "free". The book's title, its blurb and chapter names are left out."""
    t = title + '\n' + desc
    for x in (b.get('t'), b.get('a'), b.get('h')):
        if x:
            t = t.replace(x, '')
    t = re.sub(r'(?m)^\d+:\d\d(:\d\d)? .*$', '', t)
    return bool(re.search(r'\bfree\b', t, re.I))


def read_channel(known):
    """Every upload (ours by id too, since the uploads list can leave some out) and every playlist with its items."""
    ch = pl.call('GET', 'channels', {'part': 'contentDetails', 'mine': 'true'})['items'][0]
    ids = [it['contentDetails']['videoId'] for it in pl.pages('playlistItems', {
        'part': 'contentDetails', 'playlistId': ch['contentDetails']['relatedPlaylists']['uploads']})]
    ids = list(dict.fromkeys(ids + sorted(known)))
    vids = {}
    for i in range(0, len(ids), 50):
        for v in pl.call('GET', 'videos', {'part': 'snippet,contentDetails,status', 'id': ','.join(ids[i:i + 50])}).get('items', []):
            vids[v['id']] = v
    lists = []
    for p in pl.pages('playlists', {'part': 'snippet,status', 'mine': 'true'}):
        items = [(it['snippet']['resourceId']['videoId'], it['snippet'].get('title', ''))
                 for it in pl.pages('playlistItems', {'part': 'snippet', 'playlistId': p['id']})]
        lists.append({'id': p['id'], 'title': p['snippet']['title'], 'desc': p['snippet'].get('description', ''),
                      'privacy': p.get('status', {}).get('privacyStatus', ''), 'items': items})
    return vids, lists


def thumb_diff(url, cover, tmp):
    """How far YouTube's thumbnail is from the one made from the book's cover (0 = the same picture)."""
    from PIL import Image, ImageChops, ImageStat
    size = (64, 36)
    live = Image.open(io.BytesIO(get_url(url))).convert('RGB').resize(size)
    ours = my.frame(my.repo_file(cover, tmp), (1280, 720)).resize(size)
    return sum(ImageStat.Stat(ImageChops.difference(live, ours)).mean) / 3


def thumbnails(pairs, tmp):
    """{video id: difference, or None when it could not be compared} for [(video id, thumbnail url, cover path)]."""
    covers = {}
    for _, _, c in pairs:             # fetch each cover once, before the threads share them
        if c not in covers:
            try:
                covers[c] = my.repo_file(c, tmp)
            except Exception as e:
                print('no cover', c, e)
                covers[c] = None

    def one(p):
        try:
            return p[0], thumb_diff(p[1], p[2], tmp) if p[1] and covers[p[2]] else None
        except Exception as e:
            print('thumbnail', p[0], e)
            return p[0], None
    with ThreadPoolExecutor(8) as ex:
        return dict(ex.map(one, pairs))


class Check:
    def __init__(self, key, group, title, total, unit):
        self.d = {'key': key, 'group': group, 'title': title, 'total': total, 'unit': unit, 'problems': []}

    def bad(self, text, who, url='', book=None):
        self.d['problems'].append({'text': text, 'who': who, 'url': url, 'book': book})


def run_checks(BOOKS, audio, V, S, ai_no, vids, lists, thumbs):
    """All the checks on plain data, so this can be tried without YouTube."""
    B = {b['cover'].split('/')[1]: b for b in BOOKS if b.get('cover', '').startswith('books/')}
    checks = []

    def check(*a):
        c = Check(*a)
        checks.append(c)
        return c

    def name(slug):
        return B.get(slug, {}).get('t', slug)

    def meta(vid):
        v = vids[vid]
        return v['snippet'], v.get('status', {}), v.get('contentDetails', {})

    def label(slug, part, n):
        return name(slug) + (', part %d' % part if n > 1 else '')

    # Our own list: every video file and Short that should be on the channel.
    full, shorts = [], []            # (slug, part, parts, video id)
    for slug, v in sorted(V.items()):
        files = v.get('files') or []
        full += [(slug, i, len(files), (v.get('youtube_ids') or {}).get(f)) for i, f in enumerate(files, 1)]
    for slug, s in sorted(S.items()):
        if s.get('youtube_id'):
            shorts.append((slug, s['youtube_id']))
    up_full = [x for x in full if x[3] in vids]
    up_short = [x for x in shorts if x[1] in vids]
    ours = {x[3]: x[0] for x in full if x[3]}
    short_of = {vid: slug for slug, vid in shorts}

    # ---- Videos ----
    done = [s for s in B if (audio.get(s) or {}).get('note', '').startswith('Complete') and not B[s].get('needsCover')]
    c = check('v_up', 'Videos', 'Every finished book is on YouTube, with all its parts', len(set(done) | set(V)), 'books')
    for s in done:
        if s not in V:
            c.bad('Fully recorded, but its video is not made yet. A farm makes it.', 'auto', '/admin/farms.html', name(s))
    for slug, part, n, vid in full:
        if not vid:
            c.bad('Not uploaded yet. It goes up in a nightly run.', 'auto', '', label(slug, part, n))
        elif vid not in vids:
            c.bad('We uploaded it, but it is no longer on YouTube.', 'claude', 'https://youtu.be/' + vid, label(slug, part, n))

    c = check('v_public', 'Videos', 'Every video is public', len(up_full), 'videos')
    for slug, part, n, vid in up_full:
        p = meta(vid)[1].get('privacyStatus')
        if p != 'public':
            c.bad('Still %s. Set Visibility to Public.' % p, 'you', STUDIO % vid, label(slug, part, n))

    c = check('v_ok', 'Videos', 'Every video processed properly, is full length and is not blocked or age-restricted', len(up_full), 'videos')
    length = {}
    for slug, part, n, vid in up_full:
        _, st, cd = meta(vid)
        who, url = label(slug, part, n), STUDIO % vid
        length.setdefault(slug, []).append(seconds(cd.get('duration')))
        if st.get('uploadStatus') != 'processed':
            why = st.get('failureReason') or st.get('rejectionReason') or ''
            c.bad('YouTube says "%s"%s.' % (st.get('uploadStatus'), ' (%s)' % why if why else ''),
                  'auto' if st.get('uploadStatus') == 'uploaded' else 'you', url, who)
        rr = cd.get('regionRestriction') or {}
        if rr.get('blocked') or 'allowed' in rr:
            c.bad('Blocked in some countries: %s.' % (', '.join(rr.get('blocked') or []) or 'all but ' + ', '.join(rr['allowed'])), 'you', url, who)
        if (cd.get('contentRating') or {}).get('ytRating'):
            c.bad('Age-restricted, so signed-out people cannot play it.', 'you', url, who)
    for slug, ls in length.items():
        want = sum(p.get('d', 0) for p in (audio.get(slug) or {}).get('parts', []))
        if len(ls) == len(V[slug]['files']) and all(ls) and sum(ls) < want * 0.97:
            c.bad('%.1f hours on YouTube, but %.1f hours are recorded.' % (sum(ls) / 3600, want / 3600), 'claude',
                  'https://youtu.be/' + first_id(V[slug]), name(slug))

    c = check('v_title', 'Videos', 'Titles are right ("Full Audiobook", or "Part 1 of 2")', len(up_full), 'videos')
    for slug, part, n, vid in up_full:
        t = meta(vid)[0]['title']
        # Kevin shortens long titles by hand ("Full Audiobk"), so only the start of the word has to be there.
        if not pl.norm(t).startswith(pl.norm(name(slug))):
            c.bad('Title does not start with the book: "%s"' % t, 'you', STUDIO % vid, label(slug, part, n))
        elif n > 1 and 'part %d of %d' % (part, n) not in t.lower():
            c.bad('Title does not say "Part %d of %d": "%s"' % (part, n, t), 'you', STUDIO % vid, label(slug, part, n))
        elif n == 1 and 'full aud' not in t.lower():
            c.bad('Title does not say "Full Audiobook": "%s"' % t, 'you', STUDIO % vid, name(slug))

    c = check('v_desc', 'Videos', 'Descriptions link to the book\'s page and never say "free"', len(up_full), 'videos')
    for slug, part, n, vid in up_full:
        sn = meta(vid)[0]
        if 'boringassbooks.com/books/%s' % slug not in sn.get('description', ''):
            c.bad('No link to the book\'s page in the description.', 'claude', STUDIO % vid, label(slug, part, n))
        if says_free(sn['title'], sn.get('description', ''), B.get(slug, {})):
            c.bad('Says "free".', 'claude', STUDIO % vid, label(slug, part, n))

    c = check('v_thumb', 'Videos', 'Every video has its cover as the thumbnail', len(up_full), 'videos')
    for slug, part, n, vid in up_full:
        d = thumbs.get(vid)
        if vid in (V[slug].get('thumb_pending') or []):
            c.bad('Thumbnail is waiting. The nightly run sets it.', 'auto', STUDIO % vid, label(slug, part, n))
        elif d is None:
            c.bad('Could not compare the thumbnail with the cover this time.', 'claude', STUDIO % vid, label(slug, part, n))
        elif d > THUMB_MAX:
            c.bad('The thumbnail does not look like the book\'s cover.', 'claude', STUDIO % vid, label(slug, part, n))

    c = check('v_dupes', 'Videos', 'No duplicates or old copies on the channel', len(vids), 'uploads')
    titles = {}
    for vid, v in vids.items():
        titles.setdefault(pl.norm(v['snippet']['title']), []).append(vid)
    for vid, v in vids.items():
        t = v['snippet']['title']
        if vid not in ours and vid not in short_of:
            c.bad('Not the current upload of any book, so probably an old copy. Delete it if you don\'t want it.', 'you', STUDIO % vid, t)
        elif len(titles[pl.norm(t)]) > 1 and all(x in ours or x in short_of for x in titles[pl.norm(t)]):
            c.bad('Another upload has the very same title.', 'claude', STUDIO % vid, t)

    # ---- Shorts ----
    has_video = sorted({x[0] for x in up_full})
    c = check('s_up', 'Shorts', 'Every book with a video has its Short', len(has_video), 'books')
    for slug in has_video:
        s = S.get(slug)
        if not s:
            c.bad('No Short yet. The nightly run makes one.', 'auto', '', name(slug))
        elif not s.get('youtube_id'):
            c.bad('Its Short is made but not on YouTube yet. It goes up in a nightly run.', 'auto', '', name(slug))
        elif s['youtube_id'] not in vids:
            c.bad('We uploaded its Short, but it is no longer on YouTube.', 'claude', 'https://youtu.be/' + s['youtube_id'], name(slug))

    c = check('s_public', 'Shorts', 'Every Short is public', len(up_short), 'Shorts')
    for slug, vid in up_short:
        p = meta(vid)[1].get('privacyStatus')
        if p != 'public':
            c.bad('Still %s. Set its Related video first, then make it Public.' % p, 'you', STUDIO % vid, name(slug))

    c = check('s_related', 'Shorts', 'Every Short has its Related video set (from our records)', len(up_short), 'Shorts')
    for slug, vid in up_short:
        if not S[slug].get('related'):
            c.bad('Set Related video to the full book%s, then tap Done on BAB Admin.'
                  % (' (Part 1)' if len(V.get(slug, {}).get('files') or []) > 1 else ''), 'you', STUDIO % vid, name(slug))

    c = check('s_sound', 'Shorts', 'Every Short uses the same background sound as its video', len(up_short), 'Shorts')
    for slug, vid in up_short:
        a, b = S[slug].get('ambience'), V.get(slug, {}).get('ambience')
        if b and a != b:
            c.bad('The Short has %s, the video has %s. Redo the Short.' % (my.AMBIENCE.get(a, a), my.AMBIENCE.get(b, b)),
                  'you', '/admin/book.html?b=' + slug, name(slug))

    c = check('s_text', 'Shorts', 'Every Short links to the website and never says "free"', len(up_short), 'Shorts')
    for slug, vid in up_short:
        sn = meta(vid)[0]
        if 'boringassbooks.com' not in sn.get('description', ''):
            c.bad('No website link in the description.', 'claude', STUDIO % vid, name(slug))
        if says_free(sn['title'], sn.get('description', ''), B.get(slug, {})):
            c.bad('Says "free".', 'claude', STUDIO % vid, name(slug))

    # ---- Playlists ----
    by_title = {pl.norm(p['title']): p for p in lists}
    sounds = {pl.norm(pl.title_case(x) + ' Ambience'): k for k, x in my.AMBIENCE.items()}

    def url(p):
        return 'https://www.youtube.com/playlist?list=' + p['id']

    def inside(p):
        return [vid for vid, _ in p['items']]

    c = check('p_sound', 'Playlists', 'Every video is in its background sound\'s playlist', len(up_full), 'videos')
    for slug, part, n, vid in up_full:
        t = pl.title_case(my.AMBIENCE.get(V[slug].get('ambience'), '?')) + ' Ambience'
        p = by_title.get(pl.norm(t))
        if not p or vid not in inside(p):
            c.bad('Missing from "%s". The nightly run adds it.' % t, 'auto', url(p) if p else '', label(slug, part, n))

    c = check('p_book', 'Playlists', 'Every book has its own playlist, with its parts in order', len(has_video), 'books')
    book_lists = {}
    for slug in has_video:
        paste = (V[slug].get('paste') or {}).get(V[slug]['files'][0]) or {}
        t = pl.book_title(paste.get('title') or name(slug))
        p = by_title.get(pl.norm(t))
        want = [x[3] for x in up_full if x[0] == slug]
        if not p:
            c.bad('No playlist yet. The nightly run makes it (YouTube allows about 12 new ones a day).', 'auto', '', name(slug))
            continue
        book_lists[p['id']] = slug
        have = [vid for vid in dict.fromkeys(inside(p)) if vid in want]
        if len(have) < len(want):
            c.bad('%d of %d parts are in the playlist. The nightly run adds the rest.' % (len(have), len(want)), 'auto', url(p), name(slug))
        elif have != want:
            c.bad('The parts are out of order.', 'claude', url(p), name(slug))

    c = check('p_shorts', 'Playlists', 'Every Short is in "%s"' % pl.SHORTS_PLAYLIST, len(up_short), 'Shorts')
    sp = by_title.get(pl.norm(pl.SHORTS_PLAYLIST))
    for slug, vid in up_short:
        if not sp or vid not in inside(sp):
            c.bad('Missing. The nightly run adds it.', 'auto', url(sp) if sp else '', name(slug))

    c = check('p_clean', 'Playlists', 'Nothing is listed twice, deleted or in the wrong playlist', sum(len(p['items']) for p in lists), 'playlist entries')
    for p in lists:
        ids, gone = inside(p), 0
        for vid in sorted({x for x in ids if ids.count(x) > 1}):
            c.bad('"%s" is listed twice. The nightly run takes one out.' % dict(p['items'])[vid], 'auto', url(p), p['title'])
        key = pl.norm(p['title'])
        for vid, t in dict(p['items']).items():
            if vid not in vids:
                gone += 1
            elif key in sounds and V.get(ours.get(vid), {}).get('ambience', sounds[key]) != sounds[key]:
                c.bad('"%s" has a different background sound.' % t, 'claude', url(p), p['title'])
            elif p['id'] in book_lists and ours.get(vid) != book_lists[p['id']]:
                c.bad('"%s" is not a part of this book.' % t, 'claude', url(p), p['title'])
            elif p is sp and vid in ours:
                c.bad('"%s" is a full video, not a Short.' % t, 'claude', url(p), p['title'])
        if gone:
            c.bad('%d entr%s for videos that were deleted. Viewers don\'t see them.' % (gone, 'y' if gone == 1 else 'ies'), 'claude', url(p), p['title'])

    c = check('p_public', 'Playlists', 'Every playlist is public, has videos and never says "free"', len(lists), 'playlists')
    for p in lists:
        if p['privacy'] != 'public':
            c.bad('It is %s.' % p['privacy'], 'you', url(p), p['title'])
        if not p['items']:
            c.bad('It is empty.', 'you', url(p), p['title'])
        if re.search(r'\bfree\b', p['title'] + ' ' + p['desc'], re.I):
            c.bad('Says "free".', 'claude', url(p), p['title'])

    # ---- Settings and website ----
    both = [(label(s, p, n), v) for s, p, n, v in up_full] + [(name(s) + ' (Short)', v) for s, v in up_short]
    c = check('x_lang', 'Settings and website', 'Language is English (US), not "made for kids", AI-use label answered', len(both), 'videos and Shorts')
    for who, vid in both:
        sn, st, _ = meta(vid)
        if sn.get('defaultLanguage') != up.LANG or sn.get('defaultAudioLanguage') != up.LANG:
            c.bad('Language is not English (United States). The nightly run sets it.', 'auto', STUDIO % vid, who)
        if st.get('madeForKids') or st.get('selfDeclaredMadeForKids'):
            c.bad('Marked "made for kids". The nightly run changes it.', 'auto', STUDIO % vid, who)
        if vid not in ai_no:
            c.bad('AI-use label not recorded as answered. The nightly run sets it.', 'auto', STUDIO % vid, who)

    linked = [s for s in B if B[s].get('yt') or (s in V and first_id(V[s]) in vids)]
    c = check('x_site', 'Settings and website', 'Every public video is linked from its book page, and the link goes to the right video', len(linked), 'books')
    for s in linked:
        page, cur = 'https://boringassbooks.com/books/%s/' % s, first_id(V[s]) if s in V else None
        public = cur in vids and meta(cur)[1].get('privacyStatus') == 'public'
        link = yt_id(B[s].get('yt'))
        if not B[s].get('yt'):
            if public:
                c.bad('Public, but not on the book page yet. The nightly run adds the link.', 'auto', page, name(s))
        elif link not in vids:
            c.bad('The book page links to a video that is not on the channel.', 'claude', page, name(s))
        elif cur and link != cur:
            c.bad('The book page links to a different video than the current one.', 'claude', page, name(s))
        elif meta(link)[1].get('privacyStatus') != 'public':
            c.bad('The book page links to a video that is not public.', 'you', STUDIO % link, name(s))

    # The newest public video and Short, for the by-hand checks on the page.
    def newest(ids):
        ids = [v for v in ids if meta(v)[1].get('privacyStatus') == 'public']
        v = max(ids, key=lambda x: vids[x]['snippet'].get('publishedAt', ''), default=None)
        return {'id': v, 'title': vids[v]['snippet']['title']} if v else None
    return {'checks': [c.d for c in checks],
            'counts': {'videos': len(up_full), 'shorts': len(up_short), 'playlists': len(lists)},
            'newest': {'video': newest([x[3] for x in up_full]), 'short': newest([x[1] for x in up_short])}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'youtube', 'checkup.json'))
    a = ap.parse_args()
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    prev = load('youtube/checkup.json') if os.path.exists(os.path.join(ROOT, 'youtube', 'checkup.json')) else {}
    failed = False
    try:
        V, S = load('youtube/videos.json'), load('youtube/shorts.json')
        known = {x for v in V.values() for x in (v.get('youtube_ids') or {}).values()} | {s['youtube_id'] for s in S.values() if s.get('youtube_id')}
        BOOKS = books()
        vids, lists = read_channel(known)
        cover = {b['cover'].split('/')[1]: b['cover'] for b in BOOKS if b.get('cover', '').startswith('books/')}
        pairs = []
        for slug, v in V.items():
            for vid in (v.get('youtube_ids') or {}).values():
                if vid in vids and slug in cover:
                    th = vids[vid]['snippet'].get('thumbnails') or {}
                    pairs.append((vid, (th.get('medium') or th.get('default') or {}).get('url'), cover[slug]))
        with tempfile.TemporaryDirectory() as tmp:
            thumbs = thumbnails(pairs, tmp)
        print('thumbnail differences, largest first:', sorted(((round(d, 1), v) for v, d in thumbs.items() if d is not None), reverse=True)[:25])
        out = run_checks(BOOKS, load('audio-state/index.json'), V, S, set(load('youtube/ai_no.json')), vids, lists, thumbs)
        out.update(checked=now, tried=now, error=None)
    except up.QuotaOut:
        out = dict(prev, tried=now, error="Today's YouTube allowance is used up (it resets at 2 AM Central). These are the last results.")
    except (Exception, SystemExit) as e:
        print('checkup failed:', repr(e))
        failed = True
        out = dict(prev, tried=now, error='The checkup could not finish, so these are the last results. Ask Claude to look at it.')
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write('\n')
    for c in out.get('checks', []):
        print('%-4s %s (%d)' % ('ok' if not c['problems'] else len(c['problems']), c['title'], c['total']))
        for p in c['problems'][:15]:
            print('       [%s] %s: %s' % (p['who'], p['book'], p['text']))
    if out.get('error'):
        print('::warning::' + out['error'])
    if failed:
        open(a.out + '.failed', 'w').close()     # the workflow saves the note first, then shows the run as failed


if __name__ == '__main__':
    main()
