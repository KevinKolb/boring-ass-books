"""Hourly snapshots of audiobook recording, for the stats page (admin/dashboard.html).

  python tools/audio_stats.py snapshot          append one snapshot of now to stats/audio-snapshots.json
  python tools/audio_stats.py backfill <git-dir> rebuild hourly history from audio-state/index.json's git history
                                                 (a --filter=blob:none clone is enough; blobs are fetched as needed)

Each snapshot: t (UTC time), h (hours of audio recorded), s (sections), c (books complete),
p (books in progress), f (farms holding a claim: [computer, book, hours held]),
n (sections each book gained since the previous snapshot), v (YouTube videos made), u (videos uploaded),
r (estimated hours of audio still to record for the site's unfinished books, from their text length),
b (unfinished books counted in r).
A farm making a video holds a claim on 'yt-<book>', so those show in f with that prefix.
The GitHub Action "Audio stats snapshot" runs `snapshot` every hour.
"""
import json, os, re, subprocess, sys, time
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'stats', 'audio-snapshots.json')
CLAIM_HOURS = 12


def summary(ix):
    secs = sections = complete = started = 0
    counts = {}
    for slug, e in ix.items():
        parts = e.get('parts', [])
        counts[slug] = len(parts)
        sections += len(parts)
        secs += sum(p.get('d', 0) for p in parts)
        if e.get('note', '').startswith('Complete'):
            complete += 1
        elif parts:
            started += 1
    return {'h': round(secs / 3600, 2), 's': sections, 'c': complete, 'p': started}, counts


def speakable(slug):
    """Character count of each speakable paragraph, the same list make_book_audio.py reads (None if no text)."""
    try:
        d = json.load(open(os.path.join(ROOT, 'books', slug, 'read.json'), encoding='utf-8'))
    except (FileNotFoundError, ValueError):
        return None
    out = []
    for _, t in d.get('items', []):
        t = re.sub(r'\s+', ' ', t.replace('_', '').replace('—', ', ')).strip()
        if t:
            out.append(len(t))
    return out


def remaining(ix):
    """(hours of audio left to record, books left) for every unfinished book on the site.
    Each book's own seconds-per-character so far sets its pace; books not started use the overall pace."""
    try:
        h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        site = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', h, re.S).group(1))
    except (FileNotFoundError, AttributeError, ValueError):
        return None, None
    slugs = []
    for b in site:
        m = re.match(r'books/([^/]+)/', b.get('cover', ''))
        slugs.append(m.group(1) if m else re.sub(r'[^a-z0-9]+', '-', b['t'].lower()).strip('-'))
    rows, all_s, all_c = [], 0, 0
    for slug in slugs:
        e = ix.get(slug, {})
        paras = speakable(slug)
        if not paras:
            continue
        secs = sum(p.get('d', 0) for p in e.get('parts', []))
        if e.get('note', '').startswith('Complete'):
            all_s += secs; all_c += sum(paras)
            continue
        try:
            nxt = int(json.load(open(os.path.join(ROOT, 'books', slug, 'audio', 'progress.json'), encoding='utf-8'))['next_para'])
        except (FileNotFoundError, ValueError, KeyError):
            nxt = 0
        done = sum(paras[:nxt])
        if done and secs:
            all_s += secs; all_c += done
        rows.append((sum(paras) - done, secs / done if done > 20000 and secs else None))
    if not rows:
        return 0, 0
    pace = all_s / all_c if all_c else 0.095
    return round(sum(left * (own or pace) for left, own in rows) / 3600, 1), len(rows)


def load():
    try:
        return json.load(open(OUT, encoding='utf-8'))
    except FileNotFoundError:
        return {'about': 'Hourly audio recording snapshots. Written by tools/audio_stats.py.', 'snapshots': []}


def save(d):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('{"about": ' + json.dumps(d['about']) + ',\n"snapshots": [\n')
        f.write(',\n'.join(json.dumps(s, separators=(',', ':'), ensure_ascii=False) for s in d['snapshots']))
        f.write('\n],\n"counts": ' + json.dumps(d.get('counts', {}), separators=(',', ':')) + '}\n')


def gained(prev, counts):
    return {k: v - prev.get(k, 0) for k, v in counts.items() if v > prev.get(k, 0)}


def claims():
    """[[computer, book, hours held]] for every claim branch (the farm's 'I am recording this' marker)."""
    g = ['git', '-C', ROOT]
    r = subprocess.run(g + ['ls-remote', '--heads', 'origin', 'refs/heads/claim/*'], capture_output=True, text=True)
    refs = [l.split('\t')[1] for l in r.stdout.splitlines() if '\t' in l]
    if not refs:
        return []
    subprocess.run(g + ['fetch', '-q', '--depth', '1', '--no-tags', 'origin'] +
                   [f'+{x}:refs/remotes/claims/{x[len("refs/heads/claim/"):]}' for x in refs], check=True)
    out = []
    for x in refs:
        slug = x[len('refs/heads/claim/'):]
        o = subprocess.run(g + ['log', '-1', '--format=%ct|%s', f'refs/remotes/claims/{slug}'],
                           capture_output=True, text=True).stdout.strip()
        ts, _, msg = o.partition('|')
        out.append([msg.split(' is recording')[0], slug.split('--s')[0], round((time.time() - int(ts)) / 3600, 2)])
    return sorted(out)


def snapshot():
    d = load()
    ix = json.load(open(os.path.join(ROOT, 'audio-state', 'index.json'), encoding='utf-8'))
    s, counts = summary(ix)
    prev = d.get('counts', {})
    try:
        vids = json.load(open(os.path.join(ROOT, 'youtube', 'videos.json'), encoding='utf-8'))
    except FileNotFoundError:
        vids = {}
    s = {'t': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), **s, 'f': claims(), 'n': gained(prev, counts),
         'v': len(vids), 'u': sum(1 for v in vids.values() if v.get('uploaded'))}
    left, nb = remaining(ix)
    if left is not None:
        s['r'], s['b'] = left, nb
    d['snapshots'].append(s)
    d['counts'] = counts
    save(d)
    print(json.dumps(s))


def backfill(gitdir):
    """One snapshot per hour since the first recorded section, from the history of audio-state/index.json."""
    g = ['git', '--git-dir', gitdir]
    log = subprocess.run(g + ['log', '--reverse', '--format=%H %ct', 'HEAD', '--', 'audio-state/index.json'],
                         capture_output=True, text=True, check=True).stdout.split('\n')
    commits = [(int(l.split()[1]), l.split()[0]) for l in log if l.strip()]
    t = datetime.fromtimestamp(commits[0][0], timezone.utc).replace(minute=0, second=0) + timedelta(hours=1)
    end = datetime.now(timezone.utc)
    snaps, prev, i, last = [], {}, 0, None
    while t <= end:
        while i < len(commits) and commits[i][0] <= t.timestamp():
            last = commits[i][1]; i += 1
        if last:
            raw = subprocess.run(g + ['show', f'{last}:audio-state/index.json'], capture_output=True, text=True, check=True).stdout
            s, counts = summary(json.loads(raw))
            snaps.append({'t': t.strftime('%Y-%m-%dT%H:%MZ'), **s, 'f': [], 'n': gained(prev, counts)})
            prev = counts
        t += timedelta(hours=1)
    d = load()
    d['snapshots'] = snaps
    d['counts'] = prev
    save(d)
    print(f'{len(snaps)} snapshots, {snaps[0]["t"]} to {snaps[-1]["t"]}')


if __name__ == '__main__':
    if sys.argv[1:2] == ['snapshot']:
        snapshot()
    elif sys.argv[1:2] == ['backfill'] and len(sys.argv) > 2:
        backfill(sys.argv[2])
    else:
        sys.exit(__doc__)
