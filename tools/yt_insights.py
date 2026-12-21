#!/usr/bin/env python3
"""Pull the channel's YouTube numbers into youtube/insights.json, for the admin page admin/youtube.html.

  python3 tools/yt_insights.py [--out youtube/insights.json]

From the YouTube Data API (scope youtube): every upload on the channel, public or private, with its title,
privacy, publish date, length, views, likes and comments, plus the channel's subscribers and total views.
From the YouTube Analytics API (same sign-in; the API must be switched on in the Google Cloud project):
per video lifetime and last-28-day views and watch time, average view duration and % watched, subscribers
gained, shares; the channel's day-by-day numbers for 90 days; traffic sources, YouTube search terms,
countries and devices for the last 28 days. If Analytics can't be reached, the file says why in
"analytics_error" and the page shows the Data API numbers only.

Each video is matched to its book through youtube/videos.json ("youtube_ids") and youtube/shorts.json
("youtube_id"). Uses a handful of API quota units per run (uploads cost 1,600 each, so this is nothing).
Needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Run by the "YouTube insights" workflow.
"""
import argparse, datetime, json, os, re, sys, urllib.parse, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yt_api_upload as up                          # the Google sign-in

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = 'https://www.googleapis.com/youtube/v3/'
ANALYTICS = 'https://youtubeanalytics.googleapis.com/v2/reports'


def get(url, params):
    req = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                 headers={'Authorization': 'Bearer ' + up.token()})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try:
            msg = json.loads(t)['error']['message']
        except Exception:
            msg = t[:300]
        raise RuntimeError('%s (%s)' % (re.sub(r'<[^>]+>', '', msg)[:400], e.code))


def data(path, params):
    return get(DATA + path, params)


def pages(path, params):
    params = dict(params, maxResults=50)
    while True:
        j = data(path, params)
        yield from j.get('items', [])
        if not j.get('nextPageToken'):
            return
        params['pageToken'] = j['nextPageToken']


def seconds(iso):
    m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def report(start, end, metrics, dimensions=None, sort=None, filters=None, max_results=None):
    p = {'ids': 'channel==MINE', 'startDate': start, 'endDate': end, 'metrics': metrics}
    if dimensions: p['dimensions'] = dimensions
    if sort: p['sort'] = sort
    if filters: p['filters'] = filters
    if max_results: p['maxResults'] = max_results
    j = get(ANALYTICS, p)
    cols = [c['name'] for c in j.get('columnHeaders', [])]
    return [dict(zip(cols, r)) for r in j.get('rows', []) or []]


def book_map():
    """YouTube id -> (book slug, 'video'|'short', part number or None)."""
    m = {}
    def load(f):
        p = os.path.join(ROOT, 'youtube', f)
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    for slug, e in load('videos.json').items():
        files = e.get('files') or []
        for f, vid in (e.get('youtube_ids') or {}).items():
            part = None
            mm = re.search(r'part-?(\d+)', f, re.I)
            if mm: part = int(mm.group(1))
            elif len(files) > 1 and f in files: part = files.index(f) + 1
            m[vid] = (slug, 'video', part)
    for slug, e in load('shorts.json').items():
        if e.get('youtube_id'):
            m[e['youtube_id']] = (slug, 'short', None)
    return m


def read_data_api(out, vids, books):
    ch = data('channels', {'part': 'snippet,statistics,contentDetails', 'mine': 'true'})['items'][0]
    st = ch.get('statistics', {})
    out['channel'] = {'id': ch['id'], 'title': ch['snippet']['title'],
                      'handle': ch['snippet'].get('customUrl', ''),
                      'started': ch['snippet'].get('publishedAt', '')[:10],
                      'subscribers': int(st.get('subscriberCount', 0)), 'views': int(st.get('viewCount', 0)),
                      'videos': int(st.get('videoCount', 0))}
    uploads = ch['contentDetails']['relatedPlaylists']['uploads']
    # The channel's playlists, for the YouTube admin page's Playlists badge (Kevin, 2026-12-18).
    out['playlists'] = sorted(({'id': p['id'], 'title': p['snippet'].get('title', ''),
                                'count': int(p.get('contentDetails', {}).get('itemCount', 0)),
                                'published': (p['snippet'].get('publishedAt') or '')[:10],
                                'thumb': ((p['snippet'].get('thumbnails') or {}).get('medium') or {}).get('url', '')}
                               for p in pages('playlists', {'part': 'snippet,contentDetails', 'mine': 'true'})),
                              key=lambda p: p['title'].lower())
    ids = [it['contentDetails']['videoId'] for it in pages('playlistItems', {'part': 'contentDetails', 'playlistId': uploads})]
    # The uploads playlist can leave videos out (2026-12-17: 5 public Shorts were missing), so also ask for
    # every video and Short we uploaded ourselves (videos.json / shorts.json). Deleted ones just don't come back.
    seen = set(ids)
    ids += [k for k in books if k not in seen]

    for i in range(0, len(ids), 50):
        j = data('videos', {'part': 'snippet,contentDetails,statistics,status', 'id': ','.join(ids[i:i + 50])})
        for v in j.get('items', []):
            s, st = v['snippet'], v.get('statistics', {})
            secs = seconds(v['contentDetails'].get('duration'))
            slug, kind, part = books.get(v['id'], (None, None, None))
            if not kind:
                kind = 'short' if secs <= 180 and '#shorts' in (s.get('title', '') + s.get('description', '')).lower() else 'video'
            th = s.get('thumbnails', {})
            vids[v['id']] = {
                'id': v['id'], 'title': s.get('title', ''), 'book': slug, 'kind': kind, 'part': part,
                'privacy': v.get('status', {}).get('privacyStatus', ''),
                'published': s.get('publishedAt', '')[:10], 'seconds': secs,
                'thumb': (th.get('medium') or th.get('default') or {}).get('url', ''),
                'views': int(st.get('viewCount', 0)), 'likes': int(st.get('likeCount', 0)),
                'comments': int(st.get('commentCount', 0)),
            }
    out['data_updated'] = out['updated']


def from_files(books):
    """No Data API at all yet: list the uploads we know from videos.json / shorts.json."""
    vids = {}
    def load(f):
        p = os.path.join(ROOT, 'youtube', f)
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    v, sh = load('videos.json'), load('shorts.json')
    for vid, (slug, kind, part) in books.items():
        if kind == 'short':
            e = sh.get(slug, {}); t = (e.get('paste') or {}).get('title', slug); when = e.get('uploaded_on') or e.get('made', '')
        else:
            e = v.get(slug, {}); f = next((f for f, i in (e.get('youtube_ids') or {}).items() if i == vid), '')
            t = ((e.get('paste') or {}).get(f) or {}).get('title', slug); when = e.get('uploaded_on') or e.get('made', '')
        vids[vid] = {'id': vid, 'title': t, 'book': slug, 'kind': kind, 'part': part, 'privacy': '',
                     'published': str(when)[:10], 'seconds': None, 'thumb': 'https://i.ytimg.com/vi/%s/mqdefault.jpg' % vid,
                     'views': None, 'likes': None, 'comments': None}
    return vids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'youtube', 'insights.json'))
    ap.add_argument('--prev', default=os.path.join(ROOT, 'youtube', 'insights.json'), help='last run, kept if the Data API is out')
    a = ap.parse_args()
    today = datetime.date.today()
    out = {'updated': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'channel': {}, 'videos': [],
           'daily': [], 'traffic': [], 'search': [], 'countries': [], 'devices': [], 'analytics_error': None}

    books = book_map()
    vids = {}
    try:
        read_data_api(out, vids, books)
    except Exception as e:
        # Usually the day's Data API quota, used up by the nightly uploads (it resets at midnight Pacific).
        # Keep the last numbers we had and still refresh Analytics, which has its own quota.
        prev = {}
        if os.path.exists(a.prev):
            prev = json.load(open(a.prev, encoding='utf-8'))
        if prev.get('videos'):
            out['channel'] = prev.get('channel', {})
            out['playlists'] = prev.get('playlists', [])
            vids.update((v['id'], v) for v in prev['videos'])
            since = prev.get('data_updated') or prev.get('updated')
        else:
            vids.update(from_files(books))
            since = None
        out['data_updated'] = since
        out['data_error'] = str(e)[:400]
        out['data_quota'] = 'quota' in str(e).lower()
        print('Data API:', e)
    # ---- Public subscribers (Kevin 2026-12-21: wants their names). The Data API lists only people who made their
    # subscriptions public; everyone else is just a number. One quota unit per 50 names.
    try:
        subs = []
        got = list(pages('subscriptions', {'part': 'subscriberSnippet,snippet', 'mySubscribers': 'true'}))
        if not got:     # 2026-12-21 this came back empty with 9 subscribers; the older filter sometimes lists more
            try:
                got = list(pages('subscriptions', {'part': 'subscriberSnippet,snippet', 'myRecentSubscribers': 'true'}))
            except Exception as e:
                print('myRecentSubscribers:', e)
        out['subscriber_lookup'] = len(got)
        for it in got:
            ss, sn = it.get('subscriberSnippet') or {}, it.get('snippet') or {}
            th = (ss.get('thumbnails') or {})
            subs.append({'name': ss.get('title') or '', 'id': ss.get('channelId') or '',
                         'thumb': ((th.get('default') or th.get('medium') or {}).get('url') or ''),
                         'since': (sn.get('publishedAt') or '')[:10]})
        out['subscriber_list'] = sorted(subs, key=lambda x: x['since'], reverse=True)
    except Exception as e:
        prev = json.load(open(a.prev, encoding='utf-8')) if os.path.exists(a.prev) else {}
        if prev.get('subscriber_list') is not None:
            out['subscriber_list'] = prev['subscriber_list']
        out['subscriber_error'] = str(e)[:300]
        print('Subscribers:', e)
    # ---- Analytics (optional) ----
    start = out['channel'].get('started') or '2020-01-01'
    end = today.isoformat()
    d28 = (today - datetime.timedelta(days=28)).isoformat()
    d90 = (today - datetime.timedelta(days=90)).isoformat()
    errs = []

    def tryit(name, fn):
        try:
            fn()
        except Exception as e:
            errs.append('%s: %s' % (name, e))

    def per_video():
        keys = list(vids)
        for i in range(0, len(keys), 200):
            f = 'video==' + ','.join(keys[i:i + 200])
            for r in report(start, end, 'views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,'
                            'subscribersGained,shares', 'video', '-views', f, 200):
                v = vids.get(r['video'])
                if v:
                    if v.get('views') is None:
                        v['views'] = int(r['views'])
                    v.update(watch_min=round(r['estimatedMinutesWatched']), avg_sec=round(r['averageViewDuration']),
                             avg_pct=round(r['averageViewPercentage'], 1), subs=int(r['subscribersGained']),
                             shares=int(r['shares']))
            for r in report(d28, end, 'views,estimatedMinutesWatched', 'video', '-views', f, 200):
                v = vids.get(r['video'])
                if v:
                    v.update(views28=int(r['views']), watch28_min=round(r['estimatedMinutesWatched']))

    def daily():
        out['daily'] = [{'date': r['day'], 'views': int(r['views']), 'watch_min': round(r['estimatedMinutesWatched']),
                         'subs': int(r['subscribersGained']), 'lost': int(r['subscribersLost'])}
                        for r in report(d90, end, 'views,estimatedMinutesWatched,subscribersGained,subscribersLost',
                                        'day', 'day')]

    def traffic():
        out['traffic'] = [{'source': r['insightTrafficSourceType'], 'views': int(r['views']),
                           'watch_min': round(r['estimatedMinutesWatched'])}
                          for r in report(d28, end, 'views,estimatedMinutesWatched', 'insightTrafficSourceType', '-views')]

    def search():
        out['search'] = [{'term': r['insightTrafficSourceDetail'], 'views': int(r['views']),
                          'watch_min': round(r['estimatedMinutesWatched'])}
                         for r in report(d28, end, 'views,estimatedMinutesWatched', 'insightTrafficSourceDetail',
                                         '-views', 'insightTrafficSourceType==YT_SEARCH', 25)]

    def countries():
        out['countries'] = [{'country': r['country'], 'views': int(r['views']),
                             'watch_min': round(r['estimatedMinutesWatched'])}
                            for r in report(d28, end, 'views,estimatedMinutesWatched', 'country', '-views', None, 50)]

    def devices():
        out['devices'] = [{'device': r['deviceType'], 'views': int(r['views']),
                           'watch_min': round(r['estimatedMinutesWatched'])}
                          for r in report(d28, end, 'views,estimatedMinutesWatched', 'deviceType', '-views')]

    tryit('per video', per_video)
    if not errs:            # the same failure would repeat for every report
        for n, fn in (('daily', daily), ('traffic', traffic), ('search', search),
                      ('countries', countries), ('devices', devices)):
            tryit(n, fn)
    if errs:
        out['analytics_error'] = ' | '.join(errs)[:1200]
        print('Analytics:', out['analytics_error'])

    out['videos'] = sorted(vids.values(), key=lambda v: v.get('published') or '', reverse=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('%d videos, channel %s subscribers, %s views' % (len(vids), out['channel'].get('subscribers'), out['channel'].get('views')))


if __name__ == '__main__':
    try:
        main()
    except RuntimeError as e:
        if 'quota' not in str(e).lower():
            raise
        # The day's YouTube API limit is shared with the uploads; keep the last numbers and try again next run.
        print("YouTube's daily API limit is used up; insights keep their last numbers until the next run.")
        out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
        old = os.path.join(ROOT, 'youtube', 'insights.json')
        if out and out != old:
            if os.path.exists(old):
                import shutil
                shutil.copyfile(old, out)
            else:
                with open(out, 'w', encoding='utf-8', newline='\n') as f:
                    json.dump({'channel': {}, 'videos': [], 'analytics_error':
                               "YouTube's daily API limit was used up; numbers come with the next run."}, f, indent=1)
                    f.write('\n')
