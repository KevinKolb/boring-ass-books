#!/usr/bin/env python3
"""The Boring Books podcast feed: https://boringassbooks.com/podcast.xml

One show, one season per book, one episode per recorded chapter. Each episode's audio is served by the media Worker
at https://media.boringassbooks.com/podcast/<slug>/<NNN>.mp3, which joins the host's intro and outro clips
(tools/podcast_host.py, podcast/host/) to the chapter on the fly.

A chapter is in the feed once
  - its book is published on the site (same rule as the site) and has host clips in podcast/host/manifest.json, and
  - it has a date in podcast/dates.json (written by --stamp, run by the "Podcast" workflow), so episodes keep the
    same date forever and new chapters show up as new episodes.
Books are ordered by the site's Popularity list (POP in index.html); the feed stops at MAX_EPISODES so podcast apps,
which download the whole feed on every refresh, aren't slowed down. Raise it if the directories cope.

Usage:
  python3 tools/make_podcast.py --stamp        # give new chapters a date (commit podcast/dates.json)
  python3 tools/make_podcast.py [--out podcast.xml]   # write the feed (run by "Publish site"; not committed)
"""
import argparse, datetime as dt, email.utils, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_common import ROOT, SITE, books, audio, published, slug as slugify, year
from podcast_host import load_manifest, pick, HOST, SHOW

MEDIA = 'https://media.boringassbooks.com'
FEED = f'{SITE}/podcast.xml'
DATES = os.path.join(ROOT, 'podcast', 'dates.json')
MAX_EPISODES = 2000
# Off for now (2026-12-24): Kevin will record Lionel himself, so no feed is published until his recordings are in
# podcast/host/. Set True here and PODCAST_LIVE = true in tools/media-worker/worker.js (then redeploy it) to go live.
LIVE = False
OWNER_EMAIL = ''           # Kevin: the address Apple/Spotify send the "is this your show?" code to. Empty = left out.
TITLE = f'{SHOW}: Classic Audiobooks for Sleep'
SUMMARY = ("Great old books, read slowly in a calm, quiet voice so you can fall asleep. Every night your host, "
           f"{HOST}, gets ready for bed, introduces the book and climbs in, and then the reading begins. "
           "One season per book, one chapter per episode. Read along, or find your place after you drift off, at "
           "boringassbooks.com. The audio is AI-generated.")
CHAPTER_BYTES = 12000      # 96 kbps narration = 12,000 bytes a second (for the enclosure length; the Worker sends the real one)

e = lambda s: html.escape(str(s), quote=True)


def pop_order():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return json.loads(re.search(r'const POP=(\[.*?\]);', s, re.S).group(1))


def candidates():
    """(slug, book, parts) for books that can be in the feed, most popular first."""
    rec, clips = audio(), load_manifest()['clips']
    pop = pop_order()
    out = []
    for b in books():
        s = slugify(b['t'])
        if s in rec and published(b, rec) and f'book/{s}-first.mp3' in clips and f'book/{s}-more.mp3' in clips:
            out.append((s, b, rec[s]['parts']))
    out.sort(key=lambda x: pop.index(x[1]['t']) if x[1]['t'] in pop else len(pop))
    return out


def load_dates():
    try:
        return json.load(open(DATES, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def stamp():
    """Date every chapter that has none yet. Each gets its own second, in book-then-chapter order, so apps that sort
    by date still list a book's chapters in order."""
    d = load_dates()
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    i = 0
    for s, b, parts in candidates():
        for n in range(len(parts)):
            k = f'{s}/{n:03d}'
            if k not in d:
                d[k] = (now + dt.timedelta(seconds=i)).isoformat().replace('+00:00', 'Z')
                i += 1
    os.makedirs(os.path.dirname(DATES), exist_ok=True)
    json.dump(dict(sorted(d.items())), open(DATES, 'w', encoding='utf-8'), indent=0)
    open(DATES, 'a').write('\n')
    print(f'{i} new episode dates, {len(d)} in all')


def pieces(s, n, m):
    """Host clips around chapter n of book s, in order: (before, after). Same as podPieces() in worker.js."""
    p = m['pools']
    before = [f'book/{s}-first.mp3'] if n == 0 else [
        f'open-{pick(s, n, p["open"])}.mp3', f'book/{s}-more.mp3', f'settle-{pick(s, n, p["settle"], 3)}.mp3']
    return before, [f'outro-{pick(s, n, p["outro"], 5)}.mp3']


def rfc822(iso):
    return email.utils.format_datetime(dt.datetime.fromisoformat(iso.replace('Z', '+00:00')))


def feed():
    m, dates = load_manifest(), load_dates()
    clips = m['clips']
    items, season, newest = [], 0, None
    for s, b, parts in candidates():
        eps = [(n, p) for n, p in enumerate(parts) if f'{s}/{n:03d}' in dates]
        if not eps:
            continue
        if len(items) + len(eps) > MAX_EPISODES:
            break
        season += 1
        page = f'{SITE}/books/{s}/'
        hook = b.get('h', '')
        for n, p in eps:
            before, after = pieces(s, n, m)
            host = [clips[c] for c in before + after]
            secs = p['d'] + sum(c['d'] for c in host)
            size = int(p['d'] * CHAPTER_BYTES) + sum(c['b'] for c in host)
            label = p.get('t') or f'Part {n + 1}'
            if label.isupper():   # "CHAPTER XXIII" -> "Chapter XXIII"
                label = ' '.join(w if re.fullmatch(r'[IVXLCDM]+\.?', w) else w.capitalize() for w in label.split())
            when = dates[f'{s}/{n:03d}']
            newest = max(newest or when, when)
            desc = (f'{b["t"]} by {b["a"]} ({year(b["y"])}), {label}. {hook} '
                    f'Read along, or listen to the whole book in order, at {page}')
            items.append(
                '<item>'
                f'<title>{e(b["t"])}: {e(label)}</title>'
                f'<itunes:title>{e(label)}</itunes:title>'
                f'<itunes:season>{season}</itunes:season><itunes:episode>{n + 1}</itunes:episode>'
                '<itunes:episodeType>full</itunes:episodeType>'
                f'<guid isPermaLink="false">boringbooks-{s}-{n:03d}</guid>'
                f'<link>{e(page)}</link>'
                f'<pubDate>{rfc822(when)}</pubDate>'
                f'<description>{e(desc)}</description>'
                f'<enclosure url="{MEDIA}/podcast/{s}/{n:03d}.mp3" length="{size}" type="audio/mpeg"/>'
                f'<itunes:duration>{round(secs)}</itunes:duration>'
                '<itunes:explicit>false</itunes:explicit>'
                '</item>')
    owner = f'<itunes:owner><itunes:name>Boring Ass Books</itunes:name><itunes:email>{e(OWNER_EMAIL)}</itunes:email></itunes:owner>' if OWNER_EMAIL else ''
    last = rfc822(newest) if newest else email.utils.format_datetime(dt.datetime.now(dt.timezone.utc))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" '
            'xmlns:atom="http://www.w3.org/2005/Atom" xmlns:podcast="https://podcastindex.org/namespace/1.0">\n<channel>'
            f'<title>{e(TITLE)}</title><link>{SITE}/</link><language>en-us</language>'
            f'<atom:link href="{FEED}" rel="self" type="application/rss+xml"/>'
            f'<description>{e(SUMMARY)}</description><itunes:summary>{e(SUMMARY)}</itunes:summary>'
            f'<itunes:subtitle>Great old books, read slowly, for falling asleep.</itunes:subtitle>'
            '<itunes:author>Boring Ass Books</itunes:author>'
            f'<itunes:image href="{SITE}/podcast/cover.jpg"/>'
            f'<image><url>{SITE}/podcast/cover.jpg</url><title>{e(TITLE)}</title><link>{SITE}/</link></image>'
            '<itunes:category text="Arts"><itunes:category text="Books"/></itunes:category>'
            '<itunes:category text="Health &amp; Fitness"><itunes:category text="Mental Health"/></itunes:category>'
            '<itunes:explicit>false</itunes:explicit><itunes:type>serial</itunes:type>'
            f'{owner}<copyright>Narration and host © Boring Ass Books. The books are in the public domain.</copyright>'
            '<podcast:locked>no</podcast:locked><podcast:medium>podcast</podcast:medium>'
            f'<lastBuildDate>{last}</lastBuildDate>\n' + '\n'.join(items) + '\n</channel>\n</rss>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stamp', action='store_true')
    ap.add_argument('--out', default=os.path.join(ROOT, 'podcast.xml'))
    a = ap.parse_args()
    if a.stamp:
        return stamp()
    if not LIVE:
        print('Podcast is switched off (LIVE = False in tools/make_podcast.py): no feed written.')
        return
    x = feed()
    open(a.out, 'w', encoding='utf-8').write(x)
    print(f'{a.out}: {x.count("<item>")} episodes, {len(x) // 1024} KB')


if __name__ == '__main__':
    main()
