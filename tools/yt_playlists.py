#!/usr/bin/env python3
"""Keep the channel's playlists complete, through the YouTube Data API.

  python3 tools/yt_playlists.py [--dry-run]

For every full-length video and Short that is on the channel (public or private), makes sure it is in:
  - its sound's playlist, "<Sound> Ambience" (e.g. "Rain on a Tin Roof Ambience"), made if missing;
  - the book's own playlist (e.g. "Dracula"), parts in order; every book, even one with a single video;
  - for Shorts, "Can't Sleep? Try a Boring Book".
It finds the videos by their YouTube id in youtube/videos.json / shorts.json, or else by title in the
channel's uploads, so videos Kevin uploaded by hand count too. It only adds, except that a sound playlist
drops a book's old copy once the book has a newer upload; it never reorders. Playlist descriptions it writes never say "free", and it takes "free" out of
the Shorts playlist's description.

Also sets every video's languages to English (United States) and turns YouTube's AI-use label to No
(Kevin's calls, 2026-12-10).

Needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN with the "youtube" scope (youtube.upload alone
can't edit playlists). Run by the "YouTube upload (private)" workflow after the uploads.
"""
import argparse, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_youtube import AMBIENCE, amb_prose      # same sound names as the video titles
import yt_api_upload as up                          # the Google sign-in

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://www.googleapis.com/youtube/v3/'
SHORTS_PLAYLIST = "Can't Sleep? Try a Boring Book"
SHORTS_DESC = ("One-minute tastes of classic books read slowly for sleep. Each Short gives you the opening of a "
               "public-domain classic over rain, thunder or a deep hum. If it starts to work, the full audiobook "
               "is on this channel and at https://boringassbooks.com.")
SMALL = {'a', 'an', 'the', 'on', 'of', 'in', 'and', 'to', 'at', 'for'}


class NoScope(Exception):
    pass


def call(method, path, params=None, body=None):
    for attempt in range(4):
        try:
            return _call(method, path, params, body)
        except RuntimeError as e:
            # 429 = YouTube's short-term limit (it hits when making several playlists in a row): wait it out.
            if ' 429' not in str(e) or attempt == 3:
                raise
            time.sleep(30 * (attempt + 1))


def _call(method, path, params=None, body=None):
    url = API + path + '?' + urllib.parse.urlencode(params or {})
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + up.token(),
                                          'Content-Type': 'application/json; charset=UTF-8'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        if e.code == 403 and ('insufficient' in t.lower() or 'ACCESS_TOKEN_SCOPE_INSUFFICIENT' in t):
            raise NoScope(t[:300])
        if up.is_quota(t):
            raise up.QuotaOut(t[:300])
        raise RuntimeError('%s %s failed %s: %s' % (method, path, e.code, t[:400]))


def pages(path, params):
    params = dict(params, maxResults=50)
    while True:
        j = call('GET', path, params)
        yield from j.get('items', [])
        if not j.get('nextPageToken'):
            return
        params['pageToken'] = j['nextPageToken']


def title_case(s):
    w = s.split()
    return ' '.join(x if (i and x.lower() in SMALL) else x[:1].upper() + x[1:] for i, x in enumerate(w))


def norm(s):
    return re.sub(r'\s+', ' ', s.replace('’', "'")).strip().lower()


def book_title(paste_title):
    """'Dracula (Part 1 of 2) by Bram Stoker | ...' -> 'Dracula'."""
    t = paste_title.split(' | ')[0]
    t = re.split(r' \(Part \d+ of \d+\)', t)[0]
    return t.split(' by ')[0].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true', help='say what would change, change nothing')
    a = ap.parse_args()
    for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'):
        if not os.environ.get(k):
            print('::warning::%s secret is not set yet, so playlists were not checked.' % k)
            return
    try:
        run(a.dry_run)
    except NoScope:
        print('::warning::Playlists not updated: the YouTube sign-in can only upload. Make a new refresh token '
              'with the "https://www.googleapis.com/auth/youtube" scope too, and put it in YT_REFRESH_TOKEN.')
    except up.QuotaOut:
        print("Today's YouTube API limit is used up; playlists get finished on the next run.")


def run(dry):
    videos, shorts = up.load(up.VIDEOS), up.load(up.SHORTS)

    # What's on the channel (private too, since we are signed in as the owner).
    ch = call('GET', 'channels', {'part': 'contentDetails', 'mine': 'true'})['items'][0]
    uploads = ch['contentDetails']['relatedPlaylists']['uploads']
    on_yt = {}                                   # id -> title
    for it in pages('playlistItems', {'part': 'snippet', 'playlistId': uploads}):
        on_yt[it['snippet']['resourceId']['videoId']] = it['snippet']['title']
    by_title = {}
    for vid, t in on_yt.items():
        by_title.setdefault(norm(t), []).append(vid)
    print('%d videos and Shorts on the channel' % len(on_yt))
    for t, vs in sorted(by_title.items()):      # report only; Kevin decides what to delete
        if len(vs) > 1:
            print('::warning::DUPLICATE on YouTube (%d copies): %s -> %s' % (len(vs), t, ' '.join(vs)))
    if not any(len(vs) > 1 for vs in by_title.values()):
        print('No duplicate titles on the channel.')

    def find(known, title, book=None, part=None):
        if known:   # recorded by the uploader: trust it, even if the uploads list hasn't caught up yet
            on_yt.setdefault(known, title)
            return known
        hit = by_title.get(norm(title))
        if hit:
            return hit[0]
        if book:   # Kevin may have edited the title in Studio: match the book (and part) instead
            for vid, t in on_yt.items():
                n = norm(t)
                if '#shorts' in n or not n.startswith(norm(book)):
                    continue
                if (part and 'part %d of' % part in n) or (not part and 'part ' not in n):
                    return vid
        return None

    want = {}            # playlist title -> (description, [video ids in order])
    retitle = []         # (video id, right title)
    full_check = []      # (video id, right title) of whole books, to check for the old title without "Full"
    learned = []         # ids of hand-uploaded videos and Shorts, written back so the admin page can link them
    book_pl = {}         # book playlist title -> (slug, parts, parts found on YouTube)
    pl_done = []         # books whose playlist holds every part: videos.json "playlist": true (dashboard)

    def add(pl, desc, vid, pos=None):
        want.setdefault(pl, (desc, []))[1].append((vid, pos))

    for slug, v in sorted(videos.items()):
        files, paste, ids = v.get('files') or [], v.get('paste') or {}, v.get('youtube_ids') or {}
        if not files or not v.get('ambience') in AMBIENCE:
            continue
        found = []
        for i, f in enumerate(files):
            p = paste.get(f) or {}
            if not p.get('title'):
                continue
            vid = find(ids.get(f), p['title'], book_title(p['title']), i + 1 if len(files) > 1 else None)
            if vid:
                found.append(vid)
                if not ids.get(f):
                    learned.append(('video', slug, f, vid))
                # Fix titles that lost their "(Part N of M)" to an old bug (PR #152); leaves Kevin's own edits alone.
                bare = re.sub(r' \(Part \d+ of \d+\)', '', p['title'])
                if len(files) > 1 and bare != p['title'] and on_yt.get(vid) == bare:
                    retitle.append((vid, p['title']))
                # Whole books that lost "Full Audiobook" (and the author) to the old length rule (Kevin,
                # 2026-12-21). Old titles were "<Book> | Audiobook for Sleep | <Sound>", maybe cut at 100;
                # again only while YouTube still has that, never a title Kevin typed.
                # The uploads list can leave a video out, so its live title is read below with videos.list.
                if len(files) == 1 and 'Full Audiobook' in p['title']:
                    full_check.append((vid, p['title']))
        if not found:
            continue
        sound = AMBIENCE[v['ambience']]
        desc = ('Classic books read slowly by a quiet voice, with %s softly in the background, made to help '
                'you fall asleep. Public-domain classics from start to finish, and nothing exciting happens. '
                'Press play, turn off the light, and let it do the rest.' % amb_prose(v['ambience']))
        for vid in found:
            add(title_case(sound) + ' Ambience', desc, vid)
        # Every book gets its own playlist, even a one-video book (Kevin, 2026-12-18; before, multi-part only).
        bt = book_title((paste.get(files[0]) or {}).get('title', slug))
        if len(files) > 1:
            bdesc = ('%s, read slowly for sleep in %d parts, with %s softly in the background. Play the parts in order. '
                     'Listen, read, or get the book: https://boringassbooks.com/books/%s/'
                     % (bt, len(files), amb_prose(v['ambience']), slug))
        else:
            bdesc = ('%s, read slowly for sleep from start to finish, with %s softly in the background. '
                     'Listen, read, or get the book: https://boringassbooks.com/books/%s/'
                     % (bt, amb_prose(v['ambience']), slug))
        if norm(bt) != norm(SHORTS_PLAYLIST) and not norm(bt).endswith(' ambience'):
            book_pl[bt] = (slug, len(files), len(found))
            for i, vid in enumerate(found):
                add(bt, bdesc, vid, i)     # parts in order, even when a later part went up first

    for slug, s in sorted(shorts.items()):
        t = (s.get('paste') or {}).get('title')
        vid = find(s.get('youtube_id'), t) if t else None
        if vid and not s.get('youtube_id'):
            learned.append(('short', slug, None, vid))
        if vid:
            add(SHORTS_PLAYLIST, SHORTS_DESC, vid)
    for vid, t in list(on_yt.items()):          # Shorts uploaded by hand, not in shorts.json (Kevin, 2026-12-10)
        if '#shorts' in t.lower():
            add(SHORTS_PLAYLIST, SHORTS_DESC, vid)

    for i in range(0, len(full_check), 50):
        chunk = dict(full_check[i:i + 50])
        for it in call('GET', 'videos', {'part': 'snippet', 'id': ','.join(chunk)}).get('items', []):
            cur, title = it['snippet'].get('title', ''), chunk[it['id']]
            if cur != title and norm(cur).startswith(norm(book_title(title)) + ' | audiobook for sleep'):
                on_yt[it['id']] = cur
                retitle.append((it['id'], title))
            elif cur != title:
                print('title left alone (edited by hand?): %s | ours: %s' % (cur, title))

    for vid, title in retitle:
        print('retitle: %s -> %s' % (on_yt[vid], title))
        if dry:
            continue
        sn = call('GET', 'videos', {'part': 'snippet', 'id': vid})['items'][0]['snippet']
        keep = {k: sn[k] for k in ('description', 'tags', 'categoryId', 'defaultLanguage', 'defaultAudioLanguage') if k in sn}
        call('PUT', 'videos', {'part': 'snippet'}, {'id': vid, 'snippet': dict(keep, title=title)})

    # The channel's playlists now.
    have = {}
    for p in pages('playlists', {'part': 'snippet', 'mine': 'true'}):
        have[norm(p['snippet']['title'])] = p

    added, made, removed, skipped = 0, 0, 0, 0
    create_blocked = False
    book_ids = {}        # book title -> every YouTube id videos.json lists for it (all parts)
    for slug, v in videos.items():
        ids = set((v.get('youtube_ids') or {}).values()) | {vid for k, sl, _, vid in learned if k == 'video' and sl == slug}
        t = ((v.get('paste') or {}).get((v.get('files') or [None])[0]) or {}).get('title')
        if ids and t:
            book_ids.setdefault(norm(book_title(t)), set()).update(ids)
    # Shorts playlist first, then the rest: playlists go before the language / AI-label edits, which use
    # most of the day's API units, so a busy upload day still leaves room to file every new video and Short.
    for title, (desc, vids) in sorted(want.items(), key=lambda kv: kv[0] != SHORTS_PLAYLIST):
        p = have.get(norm(title))
        if not p and create_blocked:
            skipped += 1     # YouTube stopped new playlists for today: the next run makes the rest
            continue
        if not p:
            print('new playlist: %s' % title)
            made += 1
            if dry:
                pid, inside = None, set()
            else:
                try:
                    p = call('POST', 'playlists', {'part': 'snippet,status'}, {
                        'snippet': {'title': title, 'description': desc},
                        'status': {'privacyStatus': 'public'}})
                except RuntimeError as e:
                    made -= 1
                    print('::warning::could not make playlist %s (%s); next run tries again' % (title, str(e).split(':')[0]))
                    # 429 here = YouTube's cap on new playlists (2026-12-18: it stopped after 12 in a row and every
                    # retry after that failed too). Stop making new ones this run so time and API units go to the rest.
                    if ' 429' in str(e):
                        create_blocked = True
                        print('YouTube is not taking more new playlists today; the rest get made on the next run.')
                    continue
                pid, inside = p['id'], set()
                time.sleep(10)     # YouTube needs a moment before a new playlist takes videos
        else:
            pid = p['id']
            items = list(pages('playlistItems', {'part': 'snippet', 'playlistId': pid}))
            inside = {it['snippet']['resourceId']['videoId'] for it in items}
            # A video listed twice comes out once (2026-12-17: the Shorts playlist held 37 Shorts twice, 141 for 104).
            seen = set()
            for it in list(items):
                vid = it['snippet']['resourceId']['videoId']
                if vid not in seen:
                    seen.add(vid)
                    continue
                print('%s: - %s (%s, listed twice)' % (title, it['snippet'].get('title', ''), vid))
                removed += 1
                if not dry:
                    try:
                        call('DELETE', 'playlistItems', {'id': it['id']})
                    except RuntimeError as e:
                        print('::warning::%s: could not take out the second %s (%s)' % (title, vid, str(e).split(':')[0]))
                        continue
                items.remove(it)
            # A sound playlist keeps only a book's current upload: when a book was remade or relaunched, its old
            # copy (an id videos.json no longer lists for that book) comes out (Kevin, 2026-12-17).
            if title.endswith(' Ambience'):
                for it in items:
                    vid, vt = it['snippet']['resourceId']['videoId'], it['snippet'].get('title', '')
                    cur = book_ids.get(norm(book_title(vt)))
                    if not cur or vid in cur or '#shorts' in vt.lower():
                        continue
                    print('%s: - %s (%s, replaced by a newer upload)' % (title, vt, vid))
                    removed += 1
                    if not dry:
                        try:
                            call('DELETE', 'playlistItems', {'id': it['id']})
                        except RuntimeError as e:
                            print('::warning::%s: could not take out %s (%s)' % (title, vid, str(e).split(':')[0]))
                            continue
                    inside.discard(vid)
            old = p['snippet'].get('description', '')
            if re.search(r'\bfree\b', old, re.I):
                new = desc if title != SHORTS_PLAYLIST else SHORTS_DESC
                print('%s: taking "free" out of the description' % title)
                if not dry:
                    call('PUT', 'playlists', {'part': 'snippet'}, {
                        'id': pid, 'snippet': {'title': p['snippet']['title'], 'description': new}})
        for vid, pos in vids:
            if vid in inside:
                continue
            print('%s: + %s' % (title, on_yt.get(vid, vid)))
            added += 1
            if not dry:
                sn = {'playlistId': pid, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}
                if pos is not None:     # a book's part that went up late goes in front of the later parts
                    earlier = [v for v, q in vids if q is not None and q < pos and v in inside]
                    later = [v for v, q in vids if q is not None and q > pos and v in inside]
                    if later:
                        sn['position'] = len(earlier)
                for attempt in range(4):
                    try:
                        call('POST', 'playlistItems', {'part': 'snippet'}, {'snippet': sn})
                        break
                    except RuntimeError as e:
                        # A brand-new playlist answers 409 for a little while; wait and try again.
                        if ' 409' not in str(e) or attempt == 3:
                            print('::warning::%s: could not add %s (%s)' % (title, vid, str(e).split(':')[0]))
                            break
                        time.sleep(10 * (attempt + 1))
            inside.add(vid)
        bp = book_pl.get(title)
        if bp and bp[1] == bp[2] and pid and all(vid in inside for vid, _ in vids) \
                and not videos.get(bp[0], {}).get('playlist'):
            pl_done.append(bp[0])
    print('Playlists: %d made, %d videos added, %d old copies or doubles taken out%s%s' % (made, added, removed,
          ', %d new playlists left for the next run' % skipped if skipped else '', ' (dry run, nothing changed)' if dry else ''))

    if (learned or pl_done) and not dry:
        def write():
            v, sh = up.load(up.VIDEOS), up.load(up.SHORTS)
            for slug in pl_done:      # every part is in the book's playlist: the dashboard's Playlist step is done
                if slug in v:
                    v[slug]['playlist'] = True
            for kind, slug, f, vid in learned:
                if kind == 'video' and slug in v:
                    v[slug].setdefault('youtube_ids', {})[f] = vid
                elif kind == 'short' and slug in sh:
                    sh[slug]['youtube_id'] = vid
            up.save_videos(v)
            up.save_shorts(sh)
        write()
        if learned:
            print('recorded %d YouTube ids of videos uploaded by hand' % len(learned))
        if pl_done:
            print('book playlists complete: %s' % ', '.join(pl_done))
        up.commit('YouTube: record ids of videos uploaded by hand' if learned else
                  'YouTube: book playlists complete (%d)' % len(pl_done), write)

    # Every video and Short: languages English (United States), and the AI-use label No (Kevin, 2026-12-10).
    ids = list(on_yt)
    aistat = {}
    ai_file = os.path.join(ROOT, 'youtube', 'ai_no.json')
    ai_done = set(json.load(open(ai_file))) if os.path.exists(ai_file) else set()
    ai_new = []

    def save_ai_new():
        if not ai_new or dry:
            return
        def save_ai():
            have = set(json.load(open(ai_file))) if os.path.exists(ai_file) else set()
            with open(ai_file, 'w', newline='\n') as f:
                json.dump(sorted(have | set(ai_new)), f, indent=1)
                f.write('\n')
        save_ai()
        up.commit('YouTube: AI-use label set to No on %d videos' % len(ai_new), save_ai)
    for i in range(0, len(ids), 50):
        for it in call('GET', 'videos', {'part': 'snippet,status', 'id': ','.join(ids[i:i + 50])}).get('items', []):
            sn = it.get('snippet', {})
            if sn.get('defaultLanguage') != up.LANG or sn.get('defaultAudioLanguage') != up.LANG:
                print('language -> en-US: %s' % sn.get('title', it['id']))
                if not dry:
                    keep = {k: sn[k] for k in ('title', 'description', 'tags', 'categoryId') if k in sn}
                    call('PUT', 'videos', {'part': 'snippet'}, {'id': it['id'], 'snippet': dict(
                        keep, defaultLanguage=up.LANG, defaultAudioLanguage=up.LANG)})
            st = it.get('status', {})
            aistat[str(st.get('containsSyntheticMedia', 'missing'))] = aistat.get(str(st.get('containsSyntheticMedia', 'missing')), 0) + 1
            # YouTube doesn't report the label back, so set No once on every video not yet done (youtube/ai_no.json).
            if 'containsSyntheticMedia' not in st and (it['id'] not in ai_done or os.environ.get('YT_FORCE_AI_NO')):
                st['containsSyntheticMedia'] = True
            ai, kids = st.get('containsSyntheticMedia'), st.get('selfDeclaredMadeForKids') or st.get('madeForKids')
            if not ai and not kids:
                continue
            print('%s%s: %s' % ('AI-use label -> No ' if ai else '', 'made for kids -> No' if kids else '',
                                on_yt.get(it['id'], it['id'])))
            if dry:
                continue
            keep = {k: st[k] for k in ('privacyStatus', 'embeddable', 'license', 'publicStatsViewable', 'publishAt')
                    if k in st}
            try:
                call('PUT', 'videos', {'part': 'status'}, {'id': it['id'], 'status': dict(
                    keep, containsSyntheticMedia=False, selfDeclaredMadeForKids=False)})
            except up.QuotaOut:
                save_ai_new()      # keep what got done, so the next run carries on from there
                raise
            ai_new.append(it['id'])

    print('AI-use label as YouTube reports it: %s' % aistat)
    save_ai_new()


if __name__ == '__main__':
    main()
