#!/usr/bin/env python3
"""Book farm: record audiobook chapters on this computer, with no Claude involved.

Run it on as many computers as you like, all at once. Each machine:
  1. refreshes a small copy of the repo (no big files),
  2. picks the book that has the fewest recorded sections (and is not being recorded right now),
  3. CLAIMS it, so no other machine picks the same book,
  4. records the next chapter with the Kokoro voice, cover art embedded,
  5. publishes it to main (the live site updates), releases the claim, and repeats.
  0. before recording, it first makes the YouTube video for any finished book that has none yet,
     one at a time (tools/make_youtube.py). Videos are saved in the farm
     folder (videos, one folder per book) and listed in youtube/videos.json, so no two farms make the same one.
     A copy also goes to a temporary GitHub release (yt-<book>) so it can be downloaded anywhere, even on a phone;
     the "YouTube video uploaded" workflow deletes that copy once the video is on YouTube.
  0b. then, if a background sound (rain, creek, fire...) is still a short loop, it remakes one sound as a
     15-minute seamless loop with all its volume copies (tools/make_ambience.py) and publishes it, claim amb-<sound>.
     The daily "Background sounds to 15 minutes" workflow does the same; whichever gets there first does it.

A long book can be recorded by several machines at once: a farm with nothing else to do (or a book.bat farm whose
book another farm holds) records a LATER section of it, claim claim/<book>--sNNN. Sections are fixed by where
chapters start (make_book_audio.py --plan), and one recorded ahead waits in index.json "ahead" until the
sections before it are in (audio_sync.push_section), so the site always plays the book in order.

A claim is a tiny branch named claim/<book> on GitHub. Creating it is atomic, so two machines can
never both get the same book. A claim older than CLAIM_HOURS is treated as abandoned (machine died).

  python farm.py             run forever
  python farm.py --once      record one chapter and stop
  python farm.py --book <slug>   work ONLY on that book, from start to finish, holding its claim the whole time
                             (the other farms see it as occupied and leave it alone; Ctrl+C releases it)
  python farm.py --book 12     the same, by its number in the --list menu
  python farm.py --list        numbered list of every book (book.bat shows it)
  python farm.py --choose F    the list, then wait 15 s for a number (else the unfinished book nearest done); writes it to F
  python farm.py --check     test that this machine can claim and publish (triggers the GitHub sign-in)
  python farm.py --status    show what every book has and who is working on what
  python farm.py --watch     the same, refreshing every 30 seconds
  python farm.py --release-all   remove every claim (use if a machine died mid-chapter)

Settings (environment variables, all optional):
  BAB_WORK      folder for models, scratch files and the repo copy (default: the folder above this script's repo copy)
  BAB_WORKERS   voice processes at once (default: CPU cores - 1, at most 8)
  BAB_NAME      this machine's name in claims (default: the computer name)
  BAB_REMOTE    repo URL (default: https://github.com/KevinKolb/boring-ass-books)
  BAB_CLAIM_HOURS   hours before a claim counts as abandoned (default 12)
  BAB_VIDEOS    set to 0 to stop this computer making YouTube videos
  BAB_AMBIENCE  set to 0 to stop this computer lengthening background sounds
  BAB_GH_TOKEN  GitHub token for the temporary video downloads (default: gh.token in the farm folder, else Git's sign-in)
"""
import json, os, re, socket, subprocess, sys, time, hashlib, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audio_sync as A                                   # the same code the cloud task uses

REMOTE = A.REMOTE
NAME = os.environ.get('BAB_NAME') or socket.gethostname()
CLAIM_HOURS = float(os.environ.get('BAB_CLAIM_HOURS', '12'))
RAW = os.environ.get('BAB_RAW', A.RAW)
WORK = os.path.abspath(os.environ.get('BAB_WORK') or os.path.join(HERE, '..', '..'))
# Programs setup.bat downloads itself when winget is missing: ffmpeg in <farm>\bin, Git in the user's Programs folder.
for _d in (os.path.join(WORK, 'bin'), os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Git', 'cmd')):
    if os.path.isdir(_d) and _d not in os.environ.get('PATH', ''):
        os.environ['PATH'] = _d + os.pathsep + os.environ.get('PATH', '')
os.environ.setdefault('BAB_WORK_ROOT', WORK)
REPO = os.path.join(WORK, 'repo')
SCRATCH = os.path.join(WORK, 'audiobooks')
WORKERS = int(os.environ.get('BAB_WORKERS') or max(1, min(8, (os.cpu_count() or 2) - 1)))
BOOK_DONE = 3                                            # --book: the book is finished (book.bat moves on)
VIDEOS = os.environ.get('BAB_VIDEOS', '1') != '0'
VIDEO_DIR = os.path.join(WORK, 'videos')
AMBIENCE = os.environ.get('BAB_AMBIENCE', '1') != '0'
RESTART_CODE = 42                                        # run.bat starts the script again on this code (self-update)
G = ['git', '-C', REPO, '-c', 'core.autocrlf=false', '-c', 'core.longpaths=true',
     '-c', 'user.name=Book farm', '-c', 'user.email=farm@boringassbooks.com']


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def git(*args, check=True, capture=False):
    return subprocess.run(G + list(args), check=check, capture_output=capture, text=True, encoding='utf-8')


def refresh():
    """Get the newest main (small, sparse). Creates the repo copy the first time."""
    if not os.path.isdir(os.path.join(REPO, '.git')):
        os.makedirs(WORK, exist_ok=True)
        A.clone(REPO, REMOTE)
    git('sparse-checkout', 'set', '--no-cone', *A.SPARSE)
    git('fetch', '-q', '--depth', '1', '--no-tags', 'origin', 'main')
    git('reset', '-q', '--hard', 'origin/main')


def books():
    """(slug, title) for every book on the site, in the order the site lists them (new ones last)."""
    h = open(os.path.join(REPO, 'index.html'), encoding='utf-8').read()
    data = json.loads(re.search(r'const BOOKS=(\[.*?\]);\n', h, re.S).group(1))
    out = []
    for b in data:
        m = re.match(r'books/([^/]+)/', b.get('cover', ''))
        out.append((m.group(1) if m else re.sub(r'[^a-z0-9]+', '-', b['t'].lower()).strip('-'), b['t']))
    return out


def progress(slug):
    f = os.path.join(REPO, 'books', slug, 'audio', 'progress.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {'next_para': 0, 'chunks': 0}


def index():
    f = os.path.join(REPO, 'audio-state', 'index.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}


def total_paras(slug):
    """Number of speakable paragraphs in the book (same count make_book_audio.py uses)."""
    os.makedirs(os.path.join(WORK, 'cache'), exist_ok=True)
    f = os.path.join(WORK, 'cache', f'{slug}-read.json')
    if not os.path.exists(f):
        urllib.request.urlretrieve(RAW + f'books/{slug}/read.json', f)
    d = json.load(open(f, encoding='utf-8'))
    return sum(1 for _, t in d['items'] if re.sub(r'\s+', ' ', t.replace('_', '').replace('—', ', ')).strip())


# ---- claims -------------------------------------------------------------------------------------

def claims():
    """slug -> (owner text, age in hours) for every live claim on GitHub."""
    r = git('ls-remote', '--heads', 'origin', 'refs/heads/claim/*', capture=True)
    refs = [l.split('\t')[1] for l in r.stdout.splitlines() if '\t' in l]
    if not refs:
        return {}
    git('fetch', '-q', '--depth', '1', '--no-tags', 'origin', *[f'+{x}:refs/remotes/claims/{x[len("refs/heads/claim/"):]}' for x in refs])
    out = {}
    for x in refs:
        slug = x[len('refs/heads/claim/'):]
        o = git('log', '-1', '--format=%ct|%s', f'refs/remotes/claims/{slug}', capture=True).stdout.strip()
        ts, _, msg = o.partition('|')
        out[slug] = (msg, (time.time() - int(ts)) / 3600)
    return out


def claim(slug):
    """Try to take the book. True if we got it, False if someone else has it."""
    git('commit', '-q', '--allow-empty', '-m', f'{NAME} is recording {slug} ({time.strftime("%Y-%m-%d %H:%M:%S")})')
    r = subprocess.run(G + ['push', '-q', 'origin', f'HEAD:refs/heads/claim/{slug}'], capture_output=True, text=True, encoding='utf-8')
    git('reset', '-q', '--hard', 'origin/main')            # drop our empty claim commit locally
    return r.returncode == 0


def refresh_claim(slug):
    """Pinned mode: keep our claim young so it is never mistaken for abandoned (force-push a fresh commit onto it)."""
    git('commit', '-q', '--allow-empty', '-m', f'{NAME} is recording {slug} ({time.strftime("%Y-%m-%d %H:%M:%S")}) [pinned]')
    r = subprocess.run(G + ['push', '-q', '-f', 'origin', f'HEAD:refs/heads/claim/{slug}'], capture_output=True, text=True, encoding='utf-8')
    git('reset', '-q', '--hard', 'origin/main')
    return r.returncode == 0


def release(slug):
    subprocess.run(G + ['push', '-q', 'origin', '--delete', f'claim/{slug}'], capture_output=True)


def heartbeat():
    """An idle farm has no claim and makes no commits, so it would look switched off on /admin/.
    Every idle check force-pushes a tiny branch alive/<name> whose commit time says 'still running'."""
    try:
        ref = re.sub(r'[^A-Za-z0-9._-]+', '-', NAME).strip('-.') or 'farm'
        git('commit', '-q', '--allow-empty', '-m', f'{NAME} is idle ({time.strftime("%Y-%m-%d %H:%M:%S")})')
        subprocess.run(G + ['push', '-q', '-f', 'origin', f'HEAD:refs/heads/alive/{ref}'], capture_output=True, text=True, encoding='utf-8')
        git('reset', '-q', '--hard', 'origin/main')
    except Exception:
        pass                                              # a missed heartbeat only makes the admin page less sure


# ---- choosing and recording ---------------------------------------------------------------------

def priority():
    """Slugs listed in tools/farm_priority.txt (one per line, # comments): these get recorded before anything else."""
    f = os.path.join(REPO, 'tools', 'farm_priority.txt')
    if not os.path.exists(f):
        return []
    return [l.split('#')[0].strip() for l in open(f, encoding='utf-8') if l.split('#')[0].strip()]


def pick(skip):
    """Next book to record: books in farm_priority.txt first, then fewest sections, ties in site order;
    skips finished books, claimed books and `skip`."""
    ix, live, pri = index(), claims(), priority()
    rows = []
    for order, (slug, title) in enumerate(books()):
        if slug in skip:
            continue
        e = ix.get(slug, {})
        if e.get('note', '').startswith('Complete'):
            continue
        if A.upload_key() and any('r' not in x for x in e.get('parts', [])):
            continue                                      # its audio is still in the repo: migrate.bat first
        if not A.upload_key() and any('r' in x for x in e.get('parts', [])):
            continue                                      # its audio lives in the bucket: needs this computer's upload key
        if slug in live and live[slug][1] < CLAIM_HOURS:
            continue
        rows.append((slug not in pri, len(e.get('parts', [])), order, slug, title, slug in live))
    rows.sort()
    return [r[1:] for r in rows]


def sec_claim(slug, n):
    """Claim name for one section: several farms can record one book at once, each holding a different section."""
    return f'{slug}--s{n:03d}'


def book_of(name):
    """The book a claim is for (claims on single sections end in --sNNN)."""
    return re.sub(r'--s\d+$', '', name)


def section_plan(slug, st):
    """Every section still to record: [(n, first_para, next_para, label)], fixed by where chapters start."""
    d = os.path.join(SCRATCH, '_plan')
    os.makedirs(os.path.join(d, slug), exist_ok=True)
    A.wjson(os.path.join(d, slug, 'state.json'), st)
    env = dict(os.environ, BAB_WORK=d, BAB_RAW=RAW, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'make_book_audio.py'), slug, 'cover.jpg', '--plan'],
                       env=env, capture_output=True, text=True, encoding='utf-8', check=True)
    return [tuple(x) for x in json.loads(r.stdout.strip().splitlines()[-1])['sections']]


def record(slug, title, helper=False):
    """Record one section of the book and publish it. Returns True on success, 'done' when the book is
    finished, 'busy' when every section that is left is already taken.
    The farm holding the book's claim takes the first unrecorded section; helpers (farms with nothing else to do,
    helper=True) take later ones, so a long book is recorded by several computers at once. Each section is
    claimed on its own (claim/<book>--sNNN); a section recorded ahead waits in index.json until the ones
    before it are in (audio_sync.push_section)."""
    refresh()                                             # state may have moved on while we were claiming
    st = progress(slug)
    total = total_paras(slug)
    if st['next_para'] >= total:
        log(f'{title} is already complete'); return 'done'
    plan = section_plan(slug, st)
    ahead = index().get(slug, {}).get('ahead', {})
    live = claims()
    got = None
    for n, first, nxt, label in plan[1 if helper else 0:]:
        x = ahead.get(str(n))
        if x and x.get('s') == first:
            continue                                      # another farm already recorded it
        c = live.get(sec_claim(slug, n))
        if c and c[1] < CLAIM_HOURS:
            continue                                      # another farm is recording it now
        if c:
            release(sec_claim(slug, n))                   # abandoned
        if claim(sec_claim(slug, n)):
            got = (n, first, nxt, label); break
    if not got:
        return 'busy'
    n, first, nxt, label = got
    try:
        work = os.path.join(SCRATCH, slug)
        marker = os.path.join(work, '.chunk')
        tag = f'{n}:{first}'
        if os.path.isdir(work) and (not os.path.exists(marker) or open(marker).read().strip() not in (tag, str(n) if n == st['chunks'] else tag)):
            A.rmtree(work)                                # leftovers from a different section: start clean
        os.makedirs(work, exist_ok=True)
        open(marker, 'w').write(tag)
        A.wjson(os.path.join(work, 'state.json'), {'next_para': first, 'chunks': n})
        env = dict(os.environ, BAB_WORK=SCRATCH, BAB_WORKERS=str(WORKERS), BAB_RAW=RAW, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
        log(f'recording {title}: section {n + 1} ({label})' + (', helping out' if helper else '') + f', {WORKERS} voice processes')
        t0 = time.time()
        r = subprocess.run([sys.executable, os.path.join(HERE, 'make_book_audio.py'), slug, 'cover.jpg'], env=env)
        if r.returncode != 0:
            log('recording failed (finished sentences are kept, it will resume next time)'); return False
        new = json.load(open(os.path.join(work, 'state.json'), encoding='utf-8'))
        if new['chunks'] != n + 1 or new['next_para'] != nxt:
            log('nothing was recorded'); return False
        section = os.path.join(work, f'{slug}-section-{n:03d}.mp3')
        log(f'recorded in {(time.time() - t0) / 60:.0f} min, publishing')
        os.environ['BAB_STRICT'] = '1'
        try:
            A.push_section(slug, work, section, n, first, nxt, total)
        except SystemExit as e:
            log(str(e)); A.rmtree(work); return False
        A.rmtree(work)
        return True
    finally:
        release(sec_claim(slug, n))


def help_out(skip=()):
    """Nothing of our own to record: help with a book another farm holds by recording a later section of it.
    The book nearest to finished goes first. Returns record()'s answer, or None when there is nothing to help with."""
    ix, live, key = index(), claims(), A.upload_key()
    rows = []
    for order, (slug, title) in enumerate(books()):
        e = ix.get(slug, {})
        if slug in skip or e.get('note', '').startswith('Complete') or not e.get('parts'):
            continue
        if not (slug in live and live[slug][1] < CLAIM_HOURS):
            continue                                      # nobody has it: the normal pick takes it instead
        if key and any('r' not in x for x in e['parts']) or not key and any('r' in x for x in e['parts']):
            continue
        rows.append((-pct_done(e), order, slug, title))
    for _, _, slug, title in sorted(rows):
        res = record(slug, title, helper=True)
        if res != 'busy':
            return res
    return None


# ---- YouTube videos ------------------------------------------------------------------------------

def videos_made():
    f = os.path.join(REPO, 'youtube', 'videos.json')
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}


def publish_video(slug, entry):
    """Add the book to youtube/videos.json on main (same fresh-clone-and-retry dance as audio_sync.push)."""
    import tempfile, random
    for attempt in range(6):
        tmp = tempfile.mkdtemp(prefix='bab-yt-')
        try:
            A.clone(tmp)
            f = os.path.join(tmp, 'youtube', 'videos.json')
            os.makedirs(os.path.dirname(f), exist_ok=True)
            d = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
            d[slug] = entry
            A.wjson(f, dict(sorted(d.items())), indent=1)
            g = ['git', '-C', tmp, '-c', 'user.name=Book farm', '-c', 'user.email=farm@boringassbooks.com']
            subprocess.run(g + ['add', '--sparse', 'youtube'], check=True)
            subprocess.run(g + ['commit', '-q', '-m', f'YouTube video: {slug} ({entry["ambience"]}), on {NAME}'], check=True)
            if subprocess.run(g + ['push', '-q', 'origin', 'HEAD:main']).returncode == 0:
                return True
        finally:
            A.rmtree(tmp)
        time.sleep(random.uniform(2, 8))
    log('could not record the video in youtube/videos.json (it is still saved on this computer)')
    return False


# Where ChatGPT's scheduled tasks may save files on this computer: Documents/Codex/<date>/<run>/outputs/
COVERS_GLOB = os.environ.get('BAB_COVERS') or os.path.join(os.path.expanduser('~'), 'Documents', 'Codex', '*', '*', 'outputs', '*.png')
COVERS_HOURS = 20                                        # older pictures are left alone, so an old one never comes back
COVERS_SEEN = set()                                      # files already dealt with since the farm started


def cover_ready(path):
    """A finished 1024x1536 PNG that nothing is still writing."""
    age = time.time() - os.path.getmtime(path)
    if age < 60 or age > COVERS_HOURS * 3600 or os.path.getsize(path) < 1000:
        return False
    with open(path, 'rb') as f:
        head = f.read(24)
        f.seek(-12, os.SEEK_END)
        end = f.read()
    return (head[:8] == b'\x89PNG\r\n\x1a\n' and end[4:8] == b'IEND'
            and int.from_bytes(head[16:20], 'big') == 1024 and int.from_bytes(head[20:24], 'big') == 1536)


def send_covers():
    """Send cover art that Kevin's nightly ChatGPT task saved on this computer (2026-12-25).
    That task can make the pictures but may not upload to GitHub unattended (and may only write to its own
    outputs folder), so it saves <slug>.png there and the farm commits it to covers/inbox/. Only covers that
    covers/new.txt asks for are sent, and nothing already in the inbox is replaced.
    Never stops the farm: a problem is logged and tried again next time round."""
    import glob, shutil, tempfile
    try:
        found = {}
        for p in sorted(glob.glob(COVERS_GLOB), key=os.path.getmtime):      # the newest picture of a book wins
            if p not in COVERS_SEEN and re.fullmatch(r'[a-z0-9-]+\.png', os.path.basename(p)) and cover_ready(p):
                found[os.path.basename(p)[:-4]] = p
        if not found:
            return
        for attempt in range(4):
            tmp = tempfile.mkdtemp(prefix='bab-cover-')
            try:
                A.clone(tmp)
                g = ['git', '-C', tmp, '-c', 'user.name=Book farm', '-c', 'user.email=farm@boringassbooks.com']
                show = lambda *a: subprocess.run(g + list(a), check=True, capture_output=True, text=True, encoding='utf-8').stdout
                asked = set(re.findall(r'^SAVE AS: covers/inbox/([a-z0-9-]+)\.png', show('show', 'HEAD:covers/new.txt'), re.M))
                there = set(show('ls-tree', '--name-only', 'HEAD', 'covers/inbox/').split())
                send = [s for s in found if s in asked and f'covers/inbox/{s}.png' not in there]
                if send:
                    os.makedirs(os.path.join(tmp, 'covers', 'inbox'), exist_ok=True)
                    for s in send:
                        shutil.copyfile(found[s], os.path.join(tmp, 'covers', 'inbox', s + '.png'))
                    subprocess.run(g + ['add', '--sparse'] + [f'covers/inbox/{s}.png' for s in send], check=True)
                    subprocess.run(g + ['commit', '-q', '-m', 'Cover art: ' + ', '.join(send)], check=True)
                    if subprocess.run(g + ['push', '-q', 'origin', 'HEAD:main']).returncode:
                        time.sleep(5); continue
                    log('sent cover art:', ', '.join(send))
                COVERS_SEEN.update(found.values())
                return
            finally:
                A.rmtree(tmp)
        log('could not send the cover art; trying again later')
    except Exception as e:
        log(f'cover art: {e}; trying again later')


def paste_texts(out, files):
    """Title, description and tags of each video file, read from the .txt make_youtube.py wrote next to it,
    so the stats page (admin/book.html) can offer them with copy buttons."""
    res = {}
    for f in files:
        try:
            txt = open(os.path.join(out, os.path.splitext(f)[0] + '.txt'), encoding='utf-8').read()
            head, _, rest = txt.partition('--- DESCRIPTION ---')
            desc, _, tags = rest.partition('--- TAGS ---')
            res[f] = {'title': head.strip(), 'description': desc.strip(), 'tags': tags.strip()}
        except OSError:
            pass
    return res


# ---- temporary download copies (so Kevin can get a video to YouTube from his phone) ------------

GH_API = 'https://api.github.com/repos/KevinKolb/boring-ass-books'
GH_UPLOADS = 'https://uploads.github.com/repos/KevinKolb/boring-ass-books'
MAX_ASSET = 2 * 1024 ** 3 - 1                            # GitHub's limit per release file


def gh_token():
    """A GitHub token: BAB_GH_TOKEN, or gh.token in the farm folder, or the one Git already signed in with."""
    t = os.environ.get('BAB_GH_TOKEN')
    f = os.path.join(WORK, 'gh.token')
    if not t and os.path.exists(f):
        t = open(f, encoding='utf-8').read().strip()
    if not t:
        try:
            r = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                               capture_output=True, text=True, timeout=60,
                               env=dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never'))
            m = re.search(r'^password=(.+)$', r.stdout, re.M)
            t = m and m.group(1).strip()
        except Exception:
            t = None
    return t


def gh(method, url, token, body=None, data=None, ctype='application/json', size=None, timeout=60):
    import urllib.request
    h = {'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json', 'User-Agent': 'bab-farm/1.0'}
    if body is not None:
        data = json.dumps(body).encode()
    if data is not None:
        h['Content-Type'] = ctype
        h['Content-Length'] = str(size if size is not None else len(data))
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        txt = r.read()
        return json.loads(txt) if txt else None


def upload_video(slug, title, folder, files, replace=False, thumb='thumbnail.jpg'):
    """Put the video files and thumbnail on a temporary GitHub release named yt-<slug>.
    Returns {file name: download link}; empty if it could not (the video is still on this computer)."""
    token = gh_token()
    if not token:
        log('no GitHub token found, so the video stays on this computer only'); return {}
    tag = 'yt-' + slug
    try:
        try:
            rel = gh('GET', f'{GH_API}/releases/tags/{tag}', token)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            rel = gh('POST', f'{GH_API}/releases', token, {
                'tag_name': tag, 'target_commitish': 'main', 'name': f'YouTube video: {title}', 'prerelease': True,
                'body': 'Temporary copy for uploading to YouTube. Deleted automatically once the video is marked uploaded.'})
        have = {a['name']: a for a in rel.get('assets', [])}
        links = {}
        for f in list(files) + [thumb]:
            path = os.path.join(folder, f)
            if not os.path.exists(path):
                continue
            size = os.path.getsize(path)
            if size > MAX_ASSET:
                log(f'{f} is over 2 GB, too big for a GitHub download; it stays on this computer'); continue
            if f in have and have[f]['size'] == size and have[f]['state'] == 'uploaded' and not replace:
                links[f] = have[f]['browser_download_url']; continue
            if f in have:
                gh('DELETE', f'{GH_API}/releases/assets/{have[f]["id"]}', token)
            log(f'uploading {f} ({size / 1e6:.0f} MB) for download from anywhere')
            for attempt in range(3):
                try:
                    with open(path, 'rb') as fh:
                        a = gh('POST', f'{GH_UPLOADS}/releases/{rel["id"]}/assets?name={urllib.request.quote(f)}', token,
                               data=fh, size=size, ctype='video/mp4' if f.endswith('.mp4') else 'image/jpeg', timeout=3600)
                    links[f] = a['browser_download_url']; break
                except Exception as e:
                    log(f'upload of {f} failed ({e}); retrying')
                    time.sleep(30 * (attempt + 1))
                    try:   # a half-finished upload leaves a broken file behind: remove it before retrying
                        for x in gh('GET', f'{GH_API}/releases/{rel["id"]}/assets', token) or []:
                            if x['name'] == f:
                                gh('DELETE', f'{GH_API}/releases/assets/{x["id"]}', token)
                    except Exception:
                        pass
        return links
    except Exception as e:
        log(f'could not put the video online ({e}); it is still on this computer')
        return {}


def thumb_name(title):
    import unicodedata
    t = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '-', t).strip('-') + '.jpg'


def rename_thumbs(done):
    """Videos this computer made before thumbnails were named after the book: thumbnail.jpg -> <Title>.jpg,
    on disk and in the temporary download. Once per run."""
    if done:
        return False
    done.add(1)
    titles = dict(books())
    for slug, v in videos_made().items():
        if v.get('computer') != NAME or v.get('uploaded'):
            continue
        new = v.get('thumbnail') or thumb_name(titles.get(slug, slug))
        old_path, new_path = os.path.join(v.get('folder', ''), 'thumbnail.jpg'), os.path.join(v.get('folder', ''), new)
        if os.path.exists(old_path):
            os.replace(old_path, new_path)
        if v.get('thumbnail') and 'thumbnail.jpg' not in (v.get('download') or {}):
            continue                                       # already renamed online (YouTube thumbnails workflow)
        dl = dict(v.get('download') or {})
        if 'thumbnail.jpg' in dl:
            try:
                token = gh_token()
                rel = gh('GET', f'{GH_API}/releases/tags/yt-{slug}', token)
                for a in rel.get('assets', []):
                    if a['name'] == 'thumbnail.jpg':
                        a = gh('PATCH', f'{GH_API}/releases/assets/{a["id"]}', token, {'name': new})
                        dl[new] = a['browser_download_url']
                dl.pop('thumbnail.jpg', None)
            except Exception as e:
                log(f'could not rename the thumbnail of {slug} online ({e})'); continue
        publish_video(slug, dict(v, download=dl, thumbnail=new))
        log(f'{slug}: thumbnail is now {new}')
    return False


def upload_pending(tried):
    """Videos this computer made that have no download link yet (made before this existed, or the upload failed)."""
    for slug, v in videos_made().items():
        if v.get('uploaded') or v.get('download') or v.get('remake') or v.get('computer') != NAME or slug in tried:
            continue
        tried.add(slug)
        if not all(os.path.exists(os.path.join(v.get('folder', ''), f)) for f in v.get('files', [])):
            continue
        links = upload_video(slug, dict(books()).get(slug, slug), v['folder'], v['files'], thumb=v.get('thumbnail', 'thumbnail.jpg'))
        if links:
            publish_video(slug, dict(v, download=links))
            return True
    return False


def make_video(skip):
    """Make the YouTube video for one finished book that has none yet. True if one was made."""
    import shutil
    if not VIDEOS or not shutil.which('ffmpeg'):
        return False
    ix, live, made = index(), claims(), videos_made()
    got = None
    for slug, title in books():
        e = ix.get(slug, {})
        if (slug in made and not made[slug].get('remake')) or slug in skip or not e.get('note', '').startswith('Complete'):
            continue
        if not e.get('parts') or any('r' not in x for x in e['parts']):
            continue
        c = live.get('yt-' + slug)
        if c and c[1] < CLAIM_HOURS:
            continue
        if c:
            release('yt-' + slug)
        if claim('yt-' + slug):
            got = (slug, title); break
    if not got:
        return False
    slug, title = got
    out = os.path.join(VIDEO_DIR, slug)
    try:
        log(f'making the YouTube video for {title}')
        t0 = time.time()
        remake = made.get(slug, {}).get('remake')       # set by hand (or Claude) after the audio changed
        amb = ['--ambience', made[slug]['ambience']] if remake and made[slug].get('ambience') else []
        r = subprocess.run([sys.executable, os.path.join(HERE, 'make_youtube.py'), slug, '--out', out] + amb,
                           env=dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8'))
        A.rmtree(os.path.join(out, 'sections')) if os.path.isdir(os.path.join(out, 'sections')) else None
        if r.returncode != 0:
            log(f'video for {title} failed; this computer will not try it again until restarted')
            skip.add(slug); return False
        info = json.load(open(os.path.join(out, 'info.json'), encoding='utf-8'))
        log(f'video done in {(time.time() - t0) / 60:.0f} min: {out}')
        thumb = info.get('thumbnail', 'thumbnail.jpg')
        links = upload_video(slug, title, out, info['files'], replace=bool(remake), thumb=thumb)
        publish_video(slug, {'computer': NAME, 'folder': out, 'ambience': info['ambience'],
                             'files': info['files'], 'made': time.strftime('%Y-%m-%d'), 'uploaded': False,
                             'paste': paste_texts(out, info['files']), 'download': links, 'thumbnail': thumb,
                             **({'old_on_youtube': True} if made.get(slug, {}).get('old_on_youtube') else {})})
        return True
    finally:
        release('yt-' + slug)


# ---- background sounds --------------------------------------------------------------------------
# A 15-minute main file (80k) is ~9 MB; the old 3-minute ones (112k) are ~2.5 MB. The farm's repo copy
# has no audio files, so the sizes come from the GitHub API instead of measuring the files.
AMB_LONG_BYTES = 6_000_000
_amb = {'next': 0, 'done': False}


def short_sounds():
    """Background sounds whose main file is still a short loop (checked at most once an hour)."""
    if _amb['done'] or time.time() < _amb['next']:
        return []
    _amb['next'] = time.time() + 3600
    token = gh_token()
    try:
        if token:
            ls = gh('GET', GH_API + '/contents/audio/ambience?ref=main', token)
        else:
            with urllib.request.urlopen(urllib.request.Request(GH_API + '/contents/audio/ambience?ref=main',
                                        headers={'User-Agent': 'bab-farm/1.0'}), timeout=60) as r:
                ls = json.loads(r.read())
    except Exception as e:
        log(f'could not list the background sounds: {e}'); return []
    names = [f['name'][:-4] for f in ls if f['name'].endswith('.mp3') and not re.search(r'_[a-z]\.mp3$', f['name'])]
    short = [n for n in names for f in ls if f['name'] == n + '.mp3' and f['size'] < AMB_LONG_BYTES]
    if not short:
        _amb['done'] = True
    return short


def lengthen_sound(skip):
    """Remake one short background sound as a 15-minute seamless loop and publish it. True if one was made."""
    import shutil, tempfile, random
    if not AMBIENCE or not shutil.which('ffmpeg'):
        return False
    todo = [n for n in short_sounds() if n not in skip]
    if not todo:
        return False
    live = claims()
    got = None
    for name in todo:
        c = live.get('amb-' + name)
        if c and c[1] < CLAIM_HOURS:
            continue
        if c:
            release('amb-' + name)
        if claim('amb-' + name):
            got = name; break
    if not got:
        return False
    _amb['next'] = 0                                    # look again straight after, for the next one
    try:
        try:
            import scipy  # noqa: F401
        except ImportError:
            log('installing scipy (needed to make background sounds)')
            if subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', 'scipy']).returncode != 0:
                log('could not install scipy; this computer will not lengthen background sounds'); skip.update(todo); return False
        log(f'making a 15-minute loop of the background sound {got}')
        t0 = time.time()
        out = tempfile.mkdtemp(prefix='bab-amb-')
        try:
            r = subprocess.run([sys.executable, os.path.join(HERE, 'make_ambience.py'), out, got, '--variants'],
                               env=dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8'))
            if r.returncode != 0:                       # includes the click/gap check failing: nothing is published
                log(f'{got} failed; this computer will not try it again until restarted')
                skip.add(got); return False
            files = sorted(f for f in os.listdir(out) if f.endswith('.mp3'))
            log(f'{got} made in {(time.time() - t0) / 60:.0f} min; publishing {len(files)} files')
            for attempt in range(6):
                tmp = tempfile.mkdtemp(prefix='bab-ambrepo-')
                try:
                    A.clone(tmp)
                    d = os.path.join(tmp, 'audio', 'ambience'); os.makedirs(d, exist_ok=True)
                    for f in files:
                        shutil.copyfile(os.path.join(out, f), os.path.join(d, f))
                    g = ['git', '-C', tmp, '-c', 'user.name=Book farm', '-c', 'user.email=farm@boringassbooks.com']
                    subprocess.run(g + ['add', '--sparse'] + ['audio/ambience/' + f for f in files], check=True)
                    if subprocess.run(g + ['diff', '--cached', '--quiet']).returncode == 0:
                        log(f'{got} was already 15 minutes long'); return True
                    subprocess.run(g + ['commit', '-q', '-m', f'Background sounds: 15-minute loop for {got}, on {NAME}'], check=True)
                    if subprocess.run(g + ['push', '-q', 'origin', 'HEAD:main']).returncode == 0:
                        log(f'{got} is now a 15-minute loop on the site'); return True
                finally:
                    A.rmtree(tmp)
                time.sleep(random.uniform(2, 8))
            log(f'could not publish {got}; will try again later'); skip.add(got); return False
        finally:
            A.rmtree(out)
    finally:
        release('amb-' + got)


def ago(hours):
    m = int(hours * 60)
    return f'{m} min' if m < 120 else f'{hours:.1f} h'


def status(watch=False):
    while True:
        refresh()
        if watch:
            git('fetch', '-q', '--depth', '40', '--no-tags', 'origin', 'main')
        ix, live = index(), claims()
        out = []
        if watch:
            os.system('cls' if os.name == 'nt' else 'clear')
        working = {s: v for s, v in live.items() if v[1] < CLAIM_HOURS}
        made = videos_made()
        names = sorted({v[0].split(' is recording')[0] for v in working.values()})
        out.append(f'{time.strftime("%H:%M:%S")}   {len(names)} computer(s) recording now' + (f': {", ".join(names)}' if names else ''))
        out.append('')
        out.append(f'{"book":44} sections  {"video":14} working now')
        for slug, title in books():
            e = ix.get(slug, {})
            c = ''
            if slug in live:
                who = live[slug][0].split(' is recording')[0]
                c = f'{who} for {ago(live[slug][1])}' + ('  (STALE, will be taken over)' if live[slug][1] >= CLAIM_HOURS else '')
            secs = [v[0].split(' is recording')[0] for k, v in working.items() if k != slug and book_of(k) == slug]
            if secs:
                c = (c + ', ' if c else '') + f'{len(secs)} section(s) by ' + ', '.join(sorted(set(secs)))
            if 'yt-' + slug in live and live['yt-' + slug][1] < CLAIM_HOURS:
                c = live['yt-' + slug][0].split(' is recording')[0] + ' is making the video'
            done = ' (complete)' if e.get('note', '').startswith('Complete') else ''
            v = ('on ' + made[slug].get('computer', '?')) if slug in made else ''
            out.append(f'{title[:43]:44} {len(e.get("parts", [])):>8}{done}  {v[:14]:14} {c}')
        if watch:
            r = git('log', 'origin/main', '--grep=^Audio:', '-8', '--format=%cr  %s', capture=True)
            out += ['', 'Latest published:'] + ['  ' + l for l in r.stdout.splitlines()]
            out += ['', 'Refreshes every 30 seconds. Close this window to stop watching.']
        print('\n'.join(out), flush=True)
        if not watch:
            return
        time.sleep(30)


def book_menu():
    """Numbered list of every book for book.bat: type the number to pick one."""
    refresh()
    ix, live = index(), claims()
    print(f'{"#":>3}  {"book":44} sections  status')
    for n, (slug, title) in enumerate(books(), 1):
        e = ix.get(slug, {})
        st = ''
        if e.get('note', '').startswith('Complete'):
            st = 'complete'
        elif slug in live and live[slug][1] < CLAIM_HOURS:
            st = 'being recorded by ' + live[slug][0].split(' is recording')[0]
        print(f'{n:>3}  {title[:43]:44} {len(e.get("parts", [])):>8}  {st}')
    print(flush=True)


def pct_done(e):
    """Percent recorded, read from the book's progress note (0 when it has no number yet)."""
    if e.get('note', '').startswith('Complete'):
        return 100
    m = re.search(r'About (\d+)%', e.get('note', ''))
    return int(m.group(1)) if m else 0


def auto_choice():
    """The book an idle book.bat takes: the unfinished book nearest to complete that no other farm is
    recording (ties go to the book listed first). Books in farm_priority.txt come before all others.
    None when there is nothing to take."""
    ix, live, key, pri = index(), claims(), A.upload_key(), priority()
    best = None
    for order, (slug, title) in enumerate(books()):
        e = ix.get(slug, {})
        parts = e.get('parts', [])
        if e.get('note', '').startswith('Complete'):
            continue
        if key and any('r' not in x for x in parts):
            continue
        if not key and any('r' in x for x in parts):
            continue
        busy = slug in live and live[slug][1] < CLAIM_HOURS   # another farm has it: this one can still help with later sections
        rank = (busy, slug not in pri, -pct_done(e), order)
        if best is None or rank < best[0]:
            best = (rank, slug, title)
    return best and (best[1], best[2])


def timed_input(prompt, seconds):
    """input() that gives up after `seconds` if nothing has been typed (returns '')."""
    print(prompt, end='', flush=True)
    end = time.time() + seconds
    if os.name == 'nt':
        import msvcrt
        typed = ''
        while True:
            if msvcrt.kbhit():
                c = msvcrt.getwche()
                if c in '\r\n':
                    print(); return typed.strip()
                if c == '\b':
                    typed = typed[:-1]; print(' \b', end='', flush=True)
                else:
                    typed += c
                end = float('inf')                    # someone is typing: no time limit any more
            elif time.time() > end:
                print(); return ''
            else:
                time.sleep(0.05)
    import select
    r, _, _ = select.select([sys.stdin], [], [], seconds)
    return sys.stdin.readline().strip() if r else (print() or '')


def choose(out_file, seconds=15):
    """book.bat's picker: numbered list, then wait `seconds` for a number; nothing typed means the
    farm takes the unfinished book nearest to complete and records it to the end. Writes the choice to out_file."""
    book_menu()
    auto = auto_choice()
    if auto:
        print(f'If nothing is typed in {seconds} seconds, this computer records "{auto[1]}" to the end'
              + (' (helping the computer already on it).' if auto[0] in claims() else '.'))
    ans = timed_input('Type the number of the book this computer should work on, then press Enter: ', seconds)
    if not ans:
        auto = auto_choice()                          # fresh look, in case another farm just took it
        if not auto:
            print('Every book is finished. Close this window.'); return 1
        print(f'Nothing typed: recording "{auto[1]}".')
        ans = auto[0]
    open(out_file, 'w', encoding='utf-8').write(ans)
    return 0


def update_launchers():
    """Copy newer .bat files from the repo into the farm folder (the farm folder's own copies came from the setup zip).
    Never touches run.bat, which is running while this happens."""
    import shutil
    src = os.path.join(REPO, 'tools', 'farm')
    for name in ('book.bat', 'status.bat', 'watch.bat', 'migrate.bat', 'setup.bat', 'README.txt'):
        a, b = os.path.join(src, name), os.path.join(WORK, name)
        try:
            if os.path.exists(a) and (not os.path.exists(b) or open(a, 'rb').read() != open(b, 'rb').read()):
                shutil.copyfile(a, b); log(f'updated {name}')
        except OSError:
            pass


def check():
    refresh()
    import shutil
    if not shutil.which('ffmpeg'):
        log('FAILED: ffmpeg is missing. Run setup.bat again.'); return 1
    ok = claim('_test')
    release('_test')
    if not ok:
        log('FAILED: could not push to GitHub. Sign in with the GitHub account that owns the repo and try again.'); return 1
    log('GitHub: OK')
    key = A.upload_key()
    if not key:
        log('FAILED: no upload key. Put the upload secret in a file named upload.key in this folder (setup.bat asks for it).'); return 1
    try:
        tmp = os.path.join(WORK, 'check.mp3')
        open(tmp, 'wb').write(b'ID3' + b'\0' * 1000)
        A.media_put('samples/zz-test.mp3', tmp, key)
        req = urllib.request.Request(f'{A.MEDIA}/sample/zz-test.mp3', headers={'User-Agent': 'bab-farm/1.0'})
        urllib.request.urlopen(req, timeout=60).read()
    except Exception as e:
        log(f'FAILED: media upload test did not work ({e}). Check the upload secret.'); return 1
    log(f'OK: {NAME} can claim, upload audio and publish. Ready.'); return 0


def release_all():
    refresh()
    for slug in claims():
        release(slug); log('released', slug)


def self_changed(start_hash):
    return hashlib.md5(open(os.path.abspath(__file__), 'rb').read()).hexdigest() != start_hash


def pinned(slug, once=False):
    """Work on one chosen book until it is finished. The claim is held between chapters, so no other farm can take it."""
    os.environ['BAB_WORK_ROOT'] = WORK
    refresh()
    order = books()
    titles = dict(order)
    if slug.isdigit() and 1 <= int(slug) <= len(order):
        slug = order[int(slug) - 1][0]                    # a number from book.bat's list
    if slug not in titles:
        norm = lambda x: re.sub(r'[^a-z0-9]', '', x.lower())
        w = norm(slug)
        hits = [k for k, t in titles.items() if w and w in (norm(k), norm(t))]
        if not hits:
            hits = [k for k, t in titles.items() if w and (norm(k).startswith(w) or norm(t).startswith(w) or w in norm(t))]
        if len(hits) == 1:
            slug = hits[0]
        else:
            sys.exit(f'No single book matches "{slug}"' + (': ' + ', '.join(hits) if hits else '') + '. Run status.bat to see the book names (the first column).')
    title = titles[slug]
    ix = index().get(slug, {})
    key = A.upload_key()
    if key and any('r' not in x for x in ix.get('parts', [])):
        sys.exit(f'{title}: its audio is still stored in the repo. Run migrate.bat first.')
    if not key and any('r' in x for x in ix.get('parts', [])):
        sys.exit(f'{title}: its audio lives in the bucket, so this computer needs its upload key (upload.key).')
    log(f'pinned farm on {NAME}: working only on {title}')
    start_hash = hashlib.md5(open(os.path.abspath(__file__), 'rb').read()).hexdigest()
    held, fails, vskip, vtried, vrenamed, askip = False, 0, set(), set(), set(), set()
    try:
        while True:
            try:
                refresh()
                if self_changed(start_hash):
                    log('farm script updated, restarting'); sys.exit(RESTART_CODE)
                if not once: send_covers()
                if ix and index().get(slug, {}).get('note', '').startswith('Complete'):
                    log(f'{title} is complete.'); return 'complete'
                if not held:
                    live = claims().get(slug)
                    if live and live[1] < CLAIM_HOURS:
                        res = record(slug, title, helper=True)   # help: record a later section while the other machine does the next one
                        if res == 'done':
                            log(f'{title} is complete.'); return 'complete'
                        if res == 'busy':
                            log(f'{title} is being recorded by another machine ({live[0]}) and every section left is taken; checking again in 10 minutes')
                            if once: return
                            time.sleep(600); continue
                        fails = 0 if res else fails + 1
                        if once: return
                        if fails:
                            wait = min(1800, 120 * fails)
                            log(f'waiting {wait // 60} min before trying again'); time.sleep(wait)
                        continue
                    if live:
                        release(slug)                     # abandoned claim
                    if not claim(slug):
                        log('someone else just took it; trying again shortly'); time.sleep(30); continue
                    held = True
                    log(f'{title} is now marked as occupied for the other farms')
                if not once:
                    rename_thumbs(vrenamed)
                if not once and (upload_pending(vtried) or make_video(vskip) or lengthen_sound(askip)):   # videos and sounds come first here too
                    if held and not refresh_claim(slug):
                        log('lost the claim; re-checking'); held = False
                    continue
                res = record(slug, title)
                if res == 'done':
                    log(f'{title} is complete.'); return 'complete'
                if res == 'busy':
                    log('every section left is being recorded by other farms; checking again in 10 minutes')
                    if once: return
                    time.sleep(600); res = True
                fails = 0 if res else fails + 1
                if held and not refresh_claim(slug):
                    log('lost the claim; re-checking'); held = False
                if once: return
                if fails:
                    wait = min(1800, 120 * fails)
                    log(f'waiting {wait // 60} min before trying again'); time.sleep(wait)
            except KeyboardInterrupt:
                log('stopped'); return
            except SystemExit:
                raise
            except Exception as e:
                fails += 1
                wait = min(1800, 120 * fails)
                log(f'problem: {e}; waiting {wait // 60} min'); time.sleep(wait)
                if once: return
    finally:
        if held:
            release(slug); log(f'released {title}')


def main():
    args = sys.argv[1:]
    if '--check' in args: sys.exit(check())
    if '--status' in args: return status()
    if '--watch' in args: return status(watch=True)
    if '--release-all' in args: return release_all()
    if '--list' in args: return book_menu()
    if '--choose' in args:
        i = args.index('--choose')
        sys.exit(choose(args[i + 1] if i + 1 < len(args) else os.path.join(WORK, 'book.choice')))
    once = '--once' in args
    os.environ['BAB_WORK_ROOT'] = WORK
    if '--book' in args:
        i = args.index('--book')
        if i + 1 >= len(args): sys.exit('Usage: farm.py --book <book-name>')
        name = ' '.join(a for a in args[i + 1:] if not a.startswith('--'))
        if pinned(name.strip().strip('"').lower(), once) == 'complete':
            sys.exit(BOOK_DONE)                           # book.bat then picks the next book by itself
        return
    if not A.upload_key():
        log('No upload key found: books whose audio is in the bucket will be skipped. Put the upload secret in a file named upload.key in the farm folder (setup.bat asks for it).')
    start_hash = hashlib.md5(open(os.path.abspath(__file__), 'rb').read()).hexdigest()
    skip, vskip, vtried, vrenamed, askip, fails = set(), set(), set(), set(), set(), 0
    log(f'book farm starting on {NAME}; work folder {WORK}')
    while True:
        try:
            refresh()
            if self_changed(start_hash):                  # the repo has a newer farm.py: let run.bat start it again
                log('farm script updated, restarting'); sys.exit(RESTART_CODE)
            update_launchers()
            if not once:
                send_covers()
                rename_thumbs(vrenamed)
            if not once and upload_pending(vtried):
                continue
            if not once and make_video(vskip):               # videos for finished books come before more chapters
                continue
            if not once and lengthen_sound(askip):           # then short background sounds, one at a time
                continue
            rows = pick(skip)
            got = None
            for _, _, slug, title, stale in rows:
                if stale:
                    release(slug)                         # abandoned claim from a machine that stopped
                if claim(slug):
                    got = (slug, title); break
            if not got:
                res = help_out(skip)
                if res is not None:
                    fails = 0 if res else fails + 1
                    if once: return
                    if fails:
                        wait = min(1800, 120 * fails)
                        log(f'waiting {wait // 60} min before trying again'); time.sleep(wait)
                    continue
                if once: log('nothing available right now'); return
                log('every book is finished or being recorded by another machine; checking again in 10 minutes')
                heartbeat()
                time.sleep(600); continue
            try:
                res = record(*got)
            finally:
                release(got[0])
            if res == 'done':
                skip.add(got[0])
            if res == 'busy':
                res = True                                # helpers have every section left; plenty to do elsewhere next time
            fails = 0 if res else fails + 1
            if once: return
            if fails:
                wait = min(1800, 120 * fails)
                log(f'waiting {wait // 60} min before trying again'); time.sleep(wait)
        except KeyboardInterrupt:
            log('stopped'); return
        except SystemExit:
            raise
        except Exception as e:                            # network down, git hiccup...: wait and carry on
            fails += 1
            wait = min(1800, 120 * fails)
            log(f'problem: {e}; waiting {wait // 60} min'); time.sleep(wait)
            if once: return


if __name__ == '__main__':
    main()
