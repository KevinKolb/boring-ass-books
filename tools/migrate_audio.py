#!/usr/bin/env python3
"""One-time move of audio that is stored in the repo into the private bucket.

For every book in audio-state/index.json whose chapters are plain repo files ("u"):
  - download each chapter from GitHub, upload it to the bucket (audio/<book>/NNN.mp3),
  - make the free 5-minute sample from chapter 1 and upload it (samples/<book>.mp3),
  - rewrite the book's entry to point at the bucket ("r") and publish the new index.json.
The mp3 files stay in the repo until you decide to delete them.  Safe to run again: books already moved are skipped.

Needs the upload secret (upload.key in the farm folder, or BAB_UPLOAD_SECRET).   Run via migrate.bat.
"""
import json, os, random, subprocess, sys, tempfile, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audio_sync as A

os.environ.setdefault('BAB_WORK_ROOT', os.path.abspath(os.path.join(HERE, '..', '..')))
RAW = os.environ.get('BAB_RAW', A.RAW)


def main():
    key = A.upload_key()
    if not key:
        sys.exit('No upload key (upload.key in the farm folder).')
    tmp = tempfile.mkdtemp(prefix='bab-migrate-')
    repo = tempfile.mkdtemp(prefix='bab-migrate-repo-')
    try:
        A.clone(repo)
        ix = json.load(open(f'{repo}/audio-state/index.json', encoding='utf-8'))
        new = {}
        for slug, e in ix.items():
            parts = e.get('parts', [])
            if not parts or all('r' in p for p in parts):
                continue
            out = []
            for k, p in enumerate(parts):
                if 'r' in p:
                    out.append(p); continue
                f = os.path.join(tmp, f'{slug}-{k:03d}.mp3')
                print(f'{slug} part {k + 1}/{len(parts)}: downloading', flush=True)
                req = urllib.request.Request(RAW + urllib.parse.quote(p['u']), headers={'User-Agent': 'bab-farm/1.0'})
                with urllib.request.urlopen(req, timeout=600) as r, open(f, 'wb') as w:
                    w.write(r.read())
                rk = f'audio/{slug}/{k:03d}.mp3'
                A.media_put(rk, f, key)
                q = {'r': rk, 'd': p['d']}
                if p.get('t'): q['t'] = p['t']
                out.append(q)
                if k == 0:
                    sp = os.path.join(tmp, f'{slug}-sample.mp3')
                    sd = A.make_sample(f, sp)
                    A.media_put(f'samples/{slug}.mp3', sp, key)
                    new.setdefault(slug, {})['sd'] = round(sd)
                os.remove(f)
            new.setdefault(slug, {})['parts'] = out
            print(slug, 'moved', flush=True)
        if not new:
            print('Nothing to move: every book is already in the bucket.'); return
    finally:
        A.rmtree(repo)
    for attempt in range(6):
        repo = tempfile.mkdtemp(prefix='bab-migrate-repo-')
        try:
            A.clone(repo)
            path = f'{repo}/audio-state/index.json'
            ix = json.load(open(path, encoding='utf-8'))
            for slug, n in new.items():
                e = ix[slug]
                e['parts'] = n['parts']; e['sample'] = True; e['sd'] = n['sd']
            A.wjson(path, ix, indent=1)
            g = ['git', '-C', repo, '-c', 'user.name=Boring Ass Books audio', '-c', 'user.email=audio@boringassbooks.com']
            subprocess.run(g + ['add', 'audio-state'], check=True)
            subprocess.run(g + ['commit', '-q', '-m', 'Audio: moved to the private bucket with a free 5-minute sample: ' + ', '.join(sorted(new))], check=True)
            if subprocess.run(['git', '-C', repo, 'push', '-q', 'origin', 'HEAD:main']).returncode == 0:
                print('PUBLISHED. Moved:', ', '.join(sorted(new))); return
        finally:
            A.rmtree(repo)
        time.sleep(random.uniform(2, 8))
    sys.exit('push failed')


if __name__ == '__main__':
    main()
