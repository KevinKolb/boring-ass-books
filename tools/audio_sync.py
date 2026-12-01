#!/usr/bin/env python3
"""Keep audiobook progress and finished MP3s in the GitHub repo, so scheduled runs
(which start in a fresh sandbox every time) can pick up where the last one stopped.

  audio_sync.py pull <slug> <workdir>
      Restore <workdir>/state.json and <workdir>/chunks/ from the release asset
      <slug>-progress.tar.gz (does nothing if there is no saved progress yet).

  audio_sync.py push <slug> <workdir> <mp3 path> <next_para> <total_paras>
      1. Uploads the MP3 to the 'audio' release as <slug>.mp3
      2. Uploads state.json + chunks/ as <slug>-progress.tar.gz
      3. Commits audio-state/<slug>.json and the book's 'audio' fields in index.html to main.

Needs `gh` and `git` signed in with push access to KevinKolb/boring-ass-books.
Uses only the REST API (GraphQL is blocked in these sessions).
"""
import json, os, re, subprocess, sys, tarfile, tempfile, urllib.request

REPO = 'KevinKolb/boring-ass-books'
TAG = 'audio'


def gh(*args, inp=None):
    r = subprocess.run(['gh', 'api', *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'gh api {" ".join(args)} failed: {r.stderr.strip()[:400]}')
    return json.loads(r.stdout) if r.stdout.strip() else None


def release():
    try:
        return gh(f'repos/{REPO}/releases/tags/{TAG}')
    except RuntimeError:
        return gh(f'repos/{REPO}/releases', '-X', 'POST', '-f', f'tag_name={TAG}',
                  '-f', 'name=Audiobooks', '-f',
                  'body=Narrated audiobooks and the progress files used to extend them. Managed by tools/audio_sync.py.')


def upload(rel, path, name, ctype):
    for a in rel.get('assets', []):
        if a['name'] == name:
            gh(f'repos/{REPO}/releases/assets/{a["id"]}', '-X', 'DELETE')
    r = subprocess.run(['gh', 'api', '-X', 'POST', f'https://uploads.github.com/repos/{REPO}/releases/{rel["id"]}/assets?name={name}',
                        '-H', f'Content-Type: {ctype}', '--input', path], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'upload {name} failed: {r.stderr.strip()[:400]}')
    return json.loads(r.stdout)['browser_download_url']


def pull(slug, work):
    url = f'https://github.com/{REPO}/releases/download/{TAG}/{slug}-progress.tar.gz'
    os.makedirs(work, exist_ok=True)
    tmp = os.path.join(tempfile.mkdtemp(), 'p.tgz')
    try:
        urllib.request.urlretrieve(url, tmp)
    except Exception as e:
        print(f'no saved progress for {slug} ({e}); starting fresh'); return
    with tarfile.open(tmp) as t:
        t.extractall(work)
    print('restored progress:', open(os.path.join(work, 'state.json')).read())


def push(slug, work, mp3, next_para, total):
    st = json.load(open(os.path.join(work, 'state.json')))
    rel = release()
    mp3_url = upload(rel, mp3, f'{slug}.mp3', 'audio/mpeg')
    rel = release()  # refresh asset list
    tgz = os.path.join(tempfile.mkdtemp(), 'p.tgz')
    with tarfile.open(tgz, 'w:gz') as t:
        t.add(os.path.join(work, 'state.json'), 'state.json')
        t.add(os.path.join(work, 'chunks'), 'chunks')
    upload(rel, tgz, f'{slug}-progress.tar.gz', 'application/gzip')

    repo = tempfile.mkdtemp()
    subprocess.run(['git', 'clone', '--depth', '1', f'https://github.com/{REPO}', repo], check=True)
    os.makedirs(f'{repo}/audio-state', exist_ok=True)
    info = {'slug': slug, 'sections': st['chunks'], 'next_para': int(next_para), 'total_paras': int(total),
            'mp3': mp3_url, 'size_mb': round(os.path.getsize(mp3) / 1e6, 1)}
    json.dump(info, open(f'{repo}/audio-state/{slug}.json', 'w'), indent=1)
    # index.json is what the site reads: slug -> mp3 url, size and a progress note
    ix_path = f'{repo}/audio-state/index.json'
    ix = json.load(open(ix_path)) if os.path.exists(ix_path) else {}
    pct = max(1, round(100 * int(next_para) / max(1, int(total))))
    done = int(next_para) >= int(total)
    ix[slug] = {'mp3': mp3_url, 'size_mb': info['size_mb'],
                'note': 'Complete recording.' if done else f'About {pct}% of the book is recorded so far. More is added every 12 hours.'}
    json.dump(ix, open(ix_path, 'w'), indent=1)
    subprocess.run(['git', '-C', repo, 'add', 'audio-state'], check=True)
    subprocess.run(['git', '-C', repo, 'commit', '-m', f'Audio progress: {slug} now {st["chunks"]} sections'], check=True)
    subprocess.run(['git', '-C', repo, 'push', 'origin', 'HEAD:main'], check=True)
    print('PUBLISHED', json.dumps(info))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'pull':
        pull(sys.argv[2], sys.argv[3])
    elif cmd == 'push':
        push(*sys.argv[2:7])
    else:
        sys.exit(__doc__)
