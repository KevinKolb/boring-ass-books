#!/usr/bin/env python3
"""Keep audiobook progress in the repo, so scheduled runs (each starts in an empty
sandbox) can pick up where the last one stopped.

Layout, all committed to main:
  books/<slug>/audio/progress.json   {"next_para": N, "chunks": K}   (progress)
  books/<slug>/audio/NNN.mp3      one file per section (one chapter per run) (NNN = chunk number)
  audio-state/index.json          slug -> {parts:[{u,d}], size_mb, note}; the site reads this

  audio_sync.py pull <slug> <workdir>
      Writes <workdir>/state.json from the repo (fresh state if the book has no audio yet).

  audio_sync.py push <slug> <workdir> <section.mp3> <next_para> <total_paras>
      Adds the new section MP3, updates state.json and index.json, commits and pushes to main.

Set BAB_STRICT=1 to refuse a push when another machine has already added that section (the local farm does).

Needs git with push access to KevinKolb/boring-ass-books (plain git push works in
Claude sessions; GitHub release uploads do not).
"""
import json, os, shutil, socket, subprocess, sys, tempfile, urllib.request

REPO = 'KevinKolb/boring-ass-books'
RAW = f'https://raw.githubusercontent.com/{REPO}/main/'
REMOTE = os.environ.get('BAB_REMOTE', f'https://github.com/{REPO}')  # override only for tests


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True, check=True).stdout
    return round(float(out.strip()), 3)  # exact length; the site player builds its timeline from these


def pull(slug, work):
    os.makedirs(work, exist_ok=True)
    try:
        try:
            data = urllib.request.urlopen(RAW + f'books/{slug}/audio/progress.json').read()
        except Exception:
            data = urllib.request.urlopen(RAW + f'audio/books/{slug}/progress.json').read()  # old layout
        open(os.path.join(work, 'state.json'), 'wb').write(data)
        print('restored progress:', data.decode())
    except Exception as e:
        print(f'no saved progress for {slug} ({e}); starting fresh')


MEDIA = os.environ.get('BAB_MEDIA_URL', 'https://media.boringassbooks.com')


def upload_key():
    """Secret that lets this computer upload to the media gate: env BAB_UPLOAD_SECRET, or the file upload.key in the farm folder."""
    k = os.environ.get('BAB_UPLOAD_SECRET', '').strip()
    if k: return k
    for d in (os.environ.get('BAB_WORK_ROOT', ''), os.getcwd()):
        f = os.path.join(d, 'upload.key') if d else ''
        if f and os.path.exists(f):
            return open(f, encoding='utf-8').read().strip()
    return ''


def media_put(key, path, secret):
    """Upload one mp3 to the private bucket through the media gate (retries, because home internet hiccups)."""
    import time, urllib.request
    data = open(path, 'rb').read()
    last = None
    for attempt in range(5):
        try:
            req = urllib.request.Request(f'{MEDIA}/put/{key}', data=data, method='PUT',
                                         headers={'Authorization': f'Bearer {secret}', 'Content-Type': 'audio/mpeg',
                                                  'User-Agent': 'bab-farm/1.0'})
            with urllib.request.urlopen(req, timeout=600) as r:
                if r.status == 200:
                    return
                last = RuntimeError(f'HTTP {r.status}')
        except Exception as e:
            last = e
        print(f'upload of {key} failed ({last}); retrying', flush=True)
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f'upload of {key} failed after 5 tries: {last}')


def make_sample(src, dest, seconds=300):
    """First 5 minutes of a section, fading out over the last 4 seconds. Returns its length in seconds."""
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-t', str(seconds),
                    '-af', f'afade=t=out:st={seconds - 4}:d=4', '-map', '0:a', '-map', '0:v?', '-c:v', 'copy', '-b:a', '96k', dest], check=True)
    return min(float(seconds), duration(src))


SPARSE = ['/audio-state/', '/tools/', '/index.html', '/books/*/audio/progress.json', '/youtube/']  # the repo is huge; only these files are ever checked out


def rmtree(path):
    """Delete a folder even when git left read-only files in it (Windows)."""
    import stat
    def fix(func, p, _):
        os.chmod(p, stat.S_IWRITE); func(p)
    shutil.rmtree(path, onerror=fix)


def clone(dest, remote=None):
    """Small clone: latest commit only, no file contents except the SPARSE paths."""
    remote = remote or REMOTE
    base = ['git', '-c', 'core.autocrlf=false', '-c', 'core.longpaths=true']
    r = subprocess.run(base + ['clone', '-q', '--depth', '1', '--filter=blob:none', '--sparse', '--no-tags', remote, dest])
    if r.returncode != 0:      # server without partial-clone support: fall back to a plain shallow clone
        if os.path.exists(dest): rmtree(dest)
        subprocess.run(base + ['clone', '-q', '--depth', '1', '--no-tags', remote, dest], check=True)
        return
    subprocess.run(['git', '-C', dest, 'sparse-checkout', 'set', '--no-cone'] + SPARSE, check=True)


def wjson(path, obj, **kw):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:   # always LF, so Windows never rewrites the whole file
        json.dump(obj, f, **kw)


def push(slug, work, section, next_para, total):
    """Old entry point (one section after another): the section just made is number chunks-1."""
    st = json.load(open(os.path.join(work, 'state.json'), encoding='utf-8'))
    push_section(slug, work, section, st['chunks'] - 1, None, next_para, total)


def push_section(slug, work, section, n, first_para, next_para, total):
    """Publish section n (paragraphs first_para..next_para-1). Sections may arrive out of order, because several
    farms can record one book at once: a section that is not the next one in line waits in index.json under
    "ahead" (the site only plays "parts", in order) and moves into "parts" as soon as the sections before it are in.
    first_para=None skips the check that the section starts where the book has got to."""
    import random, time
    strict = os.environ.get('BAB_STRICT') == '1'   # farm mode: refuse if another machine already recorded this section
    lf = os.path.join(work, 'section_label.txt')           # written by make_book_audio.py: the chapter this section covers
    label = open(lf, encoding='utf-8').read().strip() if os.path.exists(lf) else ''
    secret = upload_key()                              # with a key: the mp3 goes to the private bucket, not into the repo
    rkey = f'audio/{slug}/{n:03d}.mp3'
    rel = f'books/{slug}/audio/{n:03d}.mp3'
    sample_len = None
    if secret:
        media_put(rkey, section, secret)
        print('uploaded', rkey)
        if n == 0:
            sp = os.path.join(work, 'sample.mp3')
            sample_len = make_sample(section, sp)
            media_put(f'samples/{slug}.mp3', sp, secret)
            print('uploaded the free sample')
    part = {'r': rkey, 'd': duration(section)} if secret else {'u': rel, 'd': duration(section)}
    if label: part['t'] = label
    added = os.path.getsize(section) / 1e6
    total = int(total)
    for attempt in range(6):
        repo = tempfile.mkdtemp(prefix='bab-push-')
        try:
            clone(repo)
            bdir = f'{repo}/books/{slug}/audio'
            pf = f'{bdir}/progress.json'
            prog = json.load(open(pf, encoding='utf-8')) if os.path.exists(pf) else {'next_para': 0, 'chunks': 0}
            have, at = int(prog['chunks']), int(prog['next_para'])
            ix_path = f'{repo}/audio-state/index.json'
            os.makedirs(os.path.dirname(ix_path), exist_ok=True)
            ix = json.load(open(ix_path, encoding='utf-8')) if os.path.exists(ix_path) else {}
            e = ix.setdefault(slug, {'parts': []})
            if not secret and any('r' in x for x in e['parts']):
                sys.exit(f'{slug} is stored in the bucket; this computer has no upload key.')
            if secret and any('r' not in x for x in e['parts']):
                sys.exit(f'{slug} still has audio stored in the repo. Run migrate.bat once before recording more chapters.')
            ahead = e.get('ahead', {})
            if strict and (n < have or (str(n) in ahead and ahead[str(n)].get('s') == first_para)):
                sys.exit(f'CONFLICT: the repo already has section {n + 1} of {slug}. Discarding this copy.')
            if strict and n == have and first_para is not None and first_para != at:
                sys.exit(f'CONFLICT: section {n + 1} of {slug} should start at paragraph {at}, this one starts at {first_para}. Discarding it.')
            os.makedirs(bdir, exist_ok=True)
            if not secret:
                shutil.copy(section, f'{repo}/{rel}')
            if secret:
                e['sample'] = True
                if sample_len is not None: e['sd'] = round(sample_len)
            e['size_mb'] = round(e.get('size_mb', 0) + added, 1)
            if n > have:                                    # recorded ahead: park it until the sections before it are in
                ahead[str(n)] = dict(part, s=first_para, e=int(next_para))
            else:
                if len(e['parts']) > n:
                    e['parts'][n] = part                    # a re-recorded section
                else:
                    e['parts'].append(part)
                if n == have:
                    have, at = n + 1, int(next_para)
            while str(have) in ahead:                       # sections other farms already recorded follow on now
                x = ahead.pop(str(have))
                if x.get('s') is not None and x['s'] != at:
                    continue                                # made from an older plan of the book: drop it, it gets recorded again
                at = x.pop('e'); x.pop('s', None)
                if len(e['parts']) > have: e['parts'][have] = x    # a book being recorded again replaces its old sections
                else: e['parts'].append(x)
                have += 1
            for k in [k for k in ahead if int(k) < have]:
                del ahead[k]
            if ahead: e['ahead'] = dict(sorted(ahead.items(), key=lambda kv: int(kv[0])))
            else: e.pop('ahead', None)
            wjson(pf, {'next_para': at, 'chunks': have})
            if at >= total:
                del e['parts'][have:]                       # a re-recorded book may end up with fewer sections
                e.pop('redo', None); e.pop('ahead', None)
            last = e['parts'][-1].get('t', '') if e['parts'] else ''
            pct = max(1, round(100 * at / max(1, total)))
            e['note'] = ('Complete recording.' if at >= total
                         else f'About {pct}% of the book is recorded so far' + (f' (through {last})' if last else '') + '. One more chapter is added every 12 hours.')
            wjson(ix_path, ix, indent=1)

            g = ['git', '-C', repo, '-c', 'user.name=Boring Ass Books audio', '-c', 'user.email=audio@boringassbooks.com']
            subprocess.run(g + ['add', '--sparse', f'books/{slug}/audio/progress.json' if secret else 'books', 'audio-state'], check=True)
            msg = f'Audio: {slug} section {n + 1}' + (f' ({label})' if label else '') + (', recorded ahead' if n >= have else '')
            subprocess.run(g + ['commit', '-q', '-m', msg + f', about {pct}% recorded, on {os.environ.get("BAB_NAME") or socket.gethostname()}'], check=True)
            if subprocess.run(['git', '-C', repo, 'push', '-q', 'origin', 'HEAD:main']).returncode == 0:
                print('PUBLISHED', slug, rel, part['d'], 's')
                return
        finally:
            rmtree(repo)
        time.sleep(random.uniform(2, 8))   # somebody else pushed first: start over from a fresh copy and re-apply
    sys.exit('push failed after 6 attempts')


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'pull':
        pull(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 7 and sys.argv[1] == 'push':
        push(*sys.argv[2:7])
    else:
        sys.exit(__doc__)
