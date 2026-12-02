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


def push(slug, work, section, next_para, total):
    st = json.load(open(os.path.join(work, 'state.json')))
    n = st['chunks'] - 1  # chunk number of the section just made
    repo = tempfile.mkdtemp()
    subprocess.run(['git', 'clone', '--depth', '1', REMOTE, repo], check=True)
    bdir = f'{repo}/books/{slug}/audio'
    os.makedirs(bdir, exist_ok=True)
    rel = f'books/{slug}/audio/{n:03d}.mp3'
    shutil.copy(section, f'{repo}/{rel}')
    json.dump({'next_para': int(next_para), 'chunks': st['chunks']}, open(f'{bdir}/progress.json', 'w'))

    ix_path = f'{repo}/audio-state/index.json'
    os.makedirs(os.path.dirname(ix_path), exist_ok=True)
    ix = json.load(open(ix_path)) if os.path.exists(ix_path) else {}
    e = ix.setdefault(slug, {'parts': []})
    part = {'u': rel, 'd': duration(section)}
    lf = os.path.join(work, 'section_label.txt')           # written by make_book_audio.py: the chapter this section covers
    label = open(lf, encoding='utf-8').read().strip() if os.path.exists(lf) else ''
    if label: part['t'] = label
    if len(e['parts']) > n:
        e['parts'][n] = part
    else:
        e['parts'].append(part)  # sections are always added in order, so n == len(parts) here
    size = sum(os.path.getsize(f'{repo}/{p["u"]}') for p in e['parts'] if os.path.exists(f'{repo}/{p["u"]}'))
    e['size_mb'] = round(size / 1e6, 1)
    pct = max(1, round(100 * int(next_para) / max(1, int(total))))
    e['note'] = ('Complete recording.' if int(next_para) >= int(total)
                 else f'About {pct}% of the book is recorded so far' + (f' (through {label})' if label else '') + '. One more chapter is added every 12 hours.')
    json.dump(ix, open(ix_path, 'w'), indent=1)

    subprocess.run(['git', '-C', repo, 'add', 'books', 'audio-state'], check=True)
    subprocess.run(['git', '-C', repo, 'commit', '-m', f'Audio: {slug} section {n + 1}' + (f' ({label})' if label else '') + f', about {pct}% recorded'], check=True)
    for attempt in range(3):
        r = subprocess.run(['git', '-C', repo, 'push', 'origin', 'HEAD:main'])
        if r.returncode == 0:
            break
        subprocess.run(['git', '-C', repo, 'pull', '--rebase', 'origin', 'main'], check=True)
    else:
        sys.exit('push failed after 3 attempts')
    print('PUBLISHED', slug, rel, part['d'], 's')


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'pull':
        pull(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 7 and sys.argv[1] == 'push':
        push(*sys.argv[2:7])
    else:
        sys.exit(__doc__)
