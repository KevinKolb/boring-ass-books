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
import json, os, shutil, subprocess, sys, tempfile, urllib.request

REPO = 'KevinKolb/boring-ass-books'
RAW = f'https://raw.githubusercontent.com/{REPO}/main/'
REMOTE = os.environ.get('BAB_REMOTE', f'https://github.com/{REPO}')  # override only for tests


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True, check=True).stdout
    return round(float(out.strip()), 1)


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


SPARSE = ['/audio-state/', '/tools/', '/index.html', '/books/*/audio/progress.json']  # the repo is huge; only these files are ever checked out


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
    import random, time
    st = json.load(open(os.path.join(work, 'state.json'), encoding='utf-8'))
    n = st['chunks'] - 1  # chunk number of the section just made
    strict = os.environ.get('BAB_STRICT') == '1'   # farm mode: refuse if another machine already recorded this section
    lf = os.path.join(work, 'section_label.txt')           # written by make_book_audio.py: the chapter this section covers
    label = open(lf, encoding='utf-8').read().strip() if os.path.exists(lf) else ''
    for attempt in range(6):
        repo = tempfile.mkdtemp(prefix='bab-push-')
        try:
            clone(repo)
            bdir = f'{repo}/books/{slug}/audio'
            pf = f'{bdir}/progress.json'
            if strict:
                have = json.load(open(pf, encoding='utf-8'))['chunks'] if os.path.exists(pf) else 0
                if have != n:
                    sys.exit(f'CONFLICT: the repo already has {have} sections of {slug}, this machine made section {n + 1}. Discarding it.')
            os.makedirs(bdir, exist_ok=True)
            rel = f'books/{slug}/audio/{n:03d}.mp3'
            shutil.copy(section, f'{repo}/{rel}')
            wjson(pf, {'next_para': int(next_para), 'chunks': st['chunks']})

            ix_path = f'{repo}/audio-state/index.json'
            os.makedirs(os.path.dirname(ix_path), exist_ok=True)
            ix = json.load(open(ix_path, encoding='utf-8')) if os.path.exists(ix_path) else {}
            e = ix.setdefault(slug, {'parts': []})
            part = {'u': rel, 'd': duration(section)}
            if label: part['t'] = label
            added = os.path.getsize(section) / 1e6
            if len(e['parts']) > n:
                e['parts'][n] = part
                e['size_mb'] = round(e.get('size_mb', 0) + added, 1)      # a re-recorded section: approximate
            else:
                e['parts'].append(part)  # sections are always added in order, so n == len(parts) here
                e['size_mb'] = round(e.get('size_mb', 0) + added, 1)
            pct = max(1, round(100 * int(next_para) / max(1, int(total))))
            e['note'] = ('Complete recording.' if int(next_para) >= int(total)
                         else f'About {pct}% of the book is recorded so far' + (f' (through {label})' if label else '') + '. One more chapter is added every 12 hours.')
            wjson(ix_path, ix, indent=1)

            g = ['git', '-C', repo, '-c', 'user.name=Boring Ass Books audio', '-c', 'user.email=audio@boringassbooks.com']
            subprocess.run(g + ['add', '--sparse', 'books', 'audio-state'], check=True)
            subprocess.run(g + ['commit', '-q', '-m', f'Audio: {slug} section {n + 1}' + (f' ({label})' if label else '') + f', about {pct}% recorded'], check=True)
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
