#!/usr/bin/env python3
"""The Boring Books podcast host: a TCM-style host who is getting ready for bed while he introduces the book.

Kevin (2026-12-17): "a podcast feed with the TCM-style intro and outro, which points listeners back to the site and
comical version of it. host is getting ready for bed and climbs into bed."

Makes short MP3 clips in podcast/host/ that the media Worker (tools/media-worker/worker.js, /podcast/...) joins to
each recorded chapter, so a podcast episode is   host intro + chapter + host outro   in one file, with no re-encoding
of the 1,400+ hours of narration:

  first episode of a book (chapter 000):  book/<slug>-first.mp3                          + chapter + outro-N
  every later chapter:                    open-N + book/<slug>-more.mp3 + settle-N        + chapter + outro-N

open-N, settle-N and outro-N are small shared pools; which one a chapter gets is pick() below (the Worker and
tools/make_podcast.py use the same rule). Clips are encoded exactly like the narration (24 kHz mono, 96 kbps CBR, no
Xing header, no tags) so the joined file is one clean MP3 stream.

Usage:
  python3 tools/podcast_host.py --generic          # the shared pools (rarely; after changing their lines)
  python3 tools/podcast_host.py --missing          # book clips for every published book that has none yet
  python3 tools/podcast_host.py --book frankenstein [--force]
Needs ffmpeg and the Kokoro voice (pip install kokoro-onnx soundfile; model files are downloaded to $BAB_KOKORO,
default ~/.cache/bab-kokoro).
"""
import argparse, json, os, re, subprocess, sys, tempfile, urllib.request

try:
    import numpy as np      # only needed to make clips; make_podcast.py imports this file without it
except ImportError:
    np = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seo_common import ROOT, books, audio, published, slug as slugify

HOST = 'Lionel Nodsworth'
VOICE = 'am_michael'      # the narrator is af_nicole; the host is a different (male) voice so the two never blur
SHOW = 'Boring Books'
SITE_SPOKEN = 'boring ass books dot com'
SR = 24000
OUT = os.path.join(ROOT, 'podcast', 'host')
MANIFEST = os.environ.get('BAB_PODCAST_MANIFEST') or os.path.join(OUT, 'manifest.json')
KOKORO = os.environ.get('BAB_KOKORO', os.path.expanduser('~/.cache/bab-kokoro'))
REL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'

# ── Scripts ──────────────────────────────────────────────────────────────────────────────────────────────────────
# Steps: ('say', text[, speed, gain])  ('fx', sound, seconds)  ('under', sound, seconds) = plays beneath what follows
#        ('gap', seconds).  No "free" anywhere (Kevin, 2026-12-07).

OPEN = [   # later chapters: the host is mid-bedtime when we join him
    [('under', 'brush', 3.2), ('gap', 2.2), ('say', "Oh. Evening. Sorry, mid-brush."), ('gap', .3),
     ('say', f"Welcome back to {SHOW}. I'm {HOST}.")],
    [('under', 'rustle', 2.0), ('gap', 1.0), ('say', "Oh, you're here. I'm already in bed. I got a head start."),
     ('say', f"Welcome back to {SHOW}. I'm {HOST}.")],
    [('say', "Good evening. I've just had an entire glass of warm milk, which I do not recommend."),
     ('say', f"{HOST} here, with {SHOW}.")],
    [('say', f"Welcome back. I'm {HOST}. I've set three alarms for the morning, and I fully intend to sleep through all of them."),
     ('say', f"This is {SHOW}.")],
    [('fx', 'thump', .45), ('say', "Fluffing the pillow."), ('fx', 'thump', .45), ('say', "Fluffing the other pillow."),
     ('gap', .2), ('say', f"Good evening. This is {SHOW}, and I'm {HOST}.")],
    [('say', "Good evening. I'm wearing my sleep mask, so I can't actually see the script. I'll do my best."),
     ('say', f"This is {SHOW}. I'm {HOST}.")],
    [('say', "Ah, good evening. I've just put the cat out. We don't have a cat. Someone is going to be very confused in the morning."),
     ('say', f"This is {SHOW}. I'm {HOST}.")],
    [('under', 'brush', 2.6), ('gap', 1.8), ('say', "Good evening. I'm brushing for the full two minutes tonight."), ('gap', .3),
     ('say', "Well. Forty seconds."), ('say', f"Welcome to {SHOW}. I'm {HOST}.")],
]

SETTLE = [  # later chapters: into bed, lamp off
    [('under', 'rustle', 2.2), ('say', "Climbing in. Blanket up to the chin."), ('say', "Lamp off."), ('fx', 'click', .7)],
    [('say', "Toes under the covers. All ten. I counted."), ('say', "Lamp off."), ('fx', 'click', .7)],
    [('under', 'rustle', 2.0), ('say', "Okay. Getting horizontal. Here we go."), ('fx', 'click', .7)],
    [('fx', 'thump', .45), ('say', "One last pillow adjustment. Perfect."), ('say', "Lamp off."), ('fx', 'click', .7)],
]

OUTRO = [   # end of every episode: softer and slower, the listener is probably asleep
    [('say', "And that's where we'll stop for tonight.", .9, .75),
     ('say', "If you're still awake, that's between you and the book.", .9, .75),
     ('say', f"The rest of it is at {SITE_SPOKEN}, along with a whole shelf of other very long books.", .9, .7),
     ('say', "Goodnight.", .85, .65)],
    [('say', f"That's the chapter. I'm {HOST}, and I am almost certainly asleep.", .9, .75),
     ('say', f"More of this, and plenty of others, at {SITE_SPOKEN}.", .9, .7),
     ('say', "Sleep well.", .85, .65)],
    [('say', "We'll stop there.", .9, .75),
     ('say', "If you missed the last part, that's fine. You were busy sleeping.", .9, .75),
     ('say', f"Pick up where you dozed off at {SITE_SPOKEN}.", .9, .7),
     ('say', "Goodnight.", .85, .65)],
    [('say', "That's all for this one.", .9, .75),
     ('say', f"The whole book is at {SITE_SPOKEN}, to listen to or to read.", .9, .7),
     ('say', "And if you nodded off halfway through, it worked. Goodnight.", .85, .65)],
]

PREP = [    # first episode: what the host is doing before he climbs in (one per book, picked by name)
    "Now, if you'll excuse me, I'm changing into my good pajamas. The ones with the little moons on them.",
    "Now, if you'll excuse me, I have to put my socks somewhere I'll never find them again.",
    "Now, if you'll excuse me, I'm setting a glass of water on the nightstand that I will knock over at three in the morning.",
    "Now, if you'll excuse me, I'm going to check that the door is locked. And then check again. And once more, for luck.",
    "Now, if you'll excuse me, I'm putting my phone face down, across the room, where it can't judge me.",
    "Now, if you'll excuse me, my slippers have to be lined up just so. Left. Right. Lovely.",
]


def spoken_year(y):
    if y < 0:
        return f"written around {-y} B.C."
    if y < 1000:
        return f"written around the year {y}"
    return f"first published in {y}"


def first_script(b, s):
    hook = re.sub(r'\s+', ' ', b.get('h', '')).strip()
    return [('under', 'brush', 3.4), ('gap', 2.4), ('say', "Oh! Good evening. Pardon the toothbrush."), ('gap', .4),
            ('say', f"I'm {HOST}, and this is {SHOW}, where we read you a great old book, slowly, until one of us falls asleep."),
            ('say', "Usually me."), ('gap', .3),
            ('say', f"Tonight's feature is {b['t']}, by {b['a']}, {spoken_year(b['y'])}."),
            *([('say', hook)] if hook else []), ('gap', .3),
            ('say', PREP[pick(s, 0, len(PREP), 11)]), ('fx', 'rustle', 1.6),
            ('say', "There. Now I'm climbing in."), ('fx', 'rustle', 2.0), ('say', "Oh. Oh, that's the stuff."), ('gap', .3),
            ('say', f"If you'd like to read along, or find your place after you doze off, the whole book is at {SITE_SPOKEN}."),
            ('say', "All right. Lamp off."), ('fx', 'click', .8),
            ('say', f"Here's {b['t']}.", .95, .85), ('gap', .4)]


def more_script(b):
    return [('say', f"We're back with {b['t']}, by {b['a']}. Let's pick up where we left off.")]


def pick(s, n, size, salt=0):
    """Which pool clip a chapter gets. Same rule in worker.js (podPick) and make_podcast.py."""
    return (sum(ord(c) for c in s) + n * 7 + salt) % size


# ── Sounds (made here, so there is nothing to license) ──────────────────────────────────────────────────────────────
rng = np.random.default_rng(7) if np is not None else None


def _band(x, lo, hi):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    f[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(f, len(x))


def _norm(x, peak):
    return x / max(np.abs(x).max(), 1e-9) * peak


def sound(name, dur):
    n = int(SR * dur)
    t = np.arange(n) / SR
    if name == 'brush':      # bristles: bright noise scrubbing back and forth about four times a second
        x = _band(rng.standard_normal(n), 1800, 7000)
        env = (0.5 + 0.5 * np.sin(2 * np.pi * 4.3 * t + 0.6 * np.sin(2 * np.pi * 0.7 * t))) ** 2
        x = _norm(x * env, .11)
    elif name == 'rustle':   # bedclothes: soft noise that swells and settles
        x = _band(rng.standard_normal(n), 250, 3500)
        k = rng.random(max(4, int(dur * 6)))
        env = np.interp(np.linspace(0, len(k) - 1, n), np.arange(len(k)), k) ** 2
        x = _norm(x * env, .09)
    elif name == 'thump':    # a pillow being punched into shape
        x = np.sin(2 * np.pi * 75 * t) * np.exp(-t * 28) + _band(rng.standard_normal(n), 60, 400) * np.exp(-t * 35) * .5
        x = _norm(x, .28)
    elif name == 'click':    # lamp switch: a tiny click, then the room
        x = np.zeros(n)
        m = int(SR * .012)
        x[:m] = _band(rng.standard_normal(m), 1500, 9000) * np.exp(-np.arange(m) / (SR * .002))
        x = _norm(x, .3)
    else:
        raise ValueError(name)
    fade = min(n // 4, int(SR * .15))
    if name in ('brush', 'rustle') and fade:
        x[:fade] *= np.linspace(0, 1, fade)
        x[-fade:] *= np.linspace(1, 0, fade)
    return x.astype(np.float32)


# ── Voice ──────────────────────────────────────────────────────────────────────────────────────────────────────────
_k = None


def voice():
    global _k
    if _k is None:
        os.makedirs(KOKORO, exist_ok=True)
        for src, dst in (('kokoro-v1.0.int8.onnx', 'kokoro.onnx'), ('voices-v1.0.bin', 'voices.bin')):
            p = os.path.join(KOKORO, dst)
            if not os.path.exists(p) or os.path.getsize(p) < 1000:
                urllib.request.urlretrieve(REL + src, p + '.part')
                os.replace(p + '.part', p)
        from kokoro_onnx import Kokoro
        _k = Kokoro(os.path.join(KOKORO, 'kokoro.onnx'), os.path.join(KOKORO, 'voices.bin'))
    return _k


def say(text, speed=1.0):
    a, sr = voice().create(text, voice=VOICE, speed=speed, lang='en-us')
    assert sr == SR
    return np.asarray(a, dtype=np.float32)


def render(steps):
    """Lay the steps on a timeline. Voice is scaled like the narration (peak 0.3) so levels match the chapter."""
    voice_parts, fx = [], []      # (start, samples)
    cur = int(SR * .3)
    for st in steps:
        kind = st[0]
        if kind == 'gap':
            cur += int(SR * st[1])
        elif kind in ('fx', 'under'):
            x = sound(st[1], st[2])
            fx.append((cur, x))
            if kind == 'fx':
                cur += len(x)
        elif kind == 'say':
            speed = st[2] if len(st) > 2 else 1.0
            gain = st[3] if len(st) > 3 else 1.0
            a = say(st[1], speed)
            voice_parts.append((cur, a, gain))
            cur += len(a) + int(SR * .28)
    end = max([cur] + [s + len(x) for s, x in fx]) + int(SR * .5)
    v = np.zeros(end, np.float32)
    for s, a, g in voice_parts:
        v[s:s + len(a)] += a * g
    peak = max((np.abs(a).max() for _, a, _ in voice_parts), default=1)
    v *= 0.3 / max(peak, 1e-6)
    for s, x in fx:
        v[s:s + len(x)] += x
    return np.clip(v, -0.95, 0.95)


def encode(y, rel):
    import soundfile as sf
    dst = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        w = os.path.join(td, 'a.wav')
        sf.write(w, y, SR)
        # Same as the chapters (make_book_audio.py): 24 kHz mono, 96 kbps CBR, same filter. No Xing/Info frame and no
        # tags, so the Worker can put this straight in front of a chapter and players see one steady stream.
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-af', 'lowpass=f=6500,highpass=f=70',
                        '-ac', '1', '-ar', str(SR), '-c:a', 'libmp3lame', '-b:a', '96k', '-write_xing', '0',
                        '-id3v2_version', '0', '-write_id3v1', '0', '-map_metadata', '-1', '-f', 'mp3', dst], check=True)
    return dst


def duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True, check=True)
    return round(float(r.stdout.strip()), 3)


def load_manifest():
    try:
        return json.load(open(MANIFEST, encoding='utf-8'))
    except (OSError, ValueError):
        return {'clips': {}}


def save_manifest(m):
    m['pools'] = {'open': len(OPEN), 'settle': len(SETTLE), 'outro': len(OUTRO)}
    m['clips'] = dict(sorted(m['clips'].items()))
    json.dump(m, open(MANIFEST, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    open(MANIFEST, 'a').write('\n')


def make(m, rel, steps):
    p = encode(render(steps), rel)
    m['clips'][rel] = {'d': duration(p), 'b': os.path.getsize(p)}
    print(rel, m['clips'][rel], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--generic', action='store_true')
    ap.add_argument('--missing', action='store_true')
    ap.add_argument('--book', action='append', default=[])
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--limit', type=int, default=0, help='stop after this many books (0 = no limit)')
    a = ap.parse_args()
    m = load_manifest()
    if a.generic:
        for name, pool in (('open', OPEN), ('settle', SETTLE), ('outro', OUTRO)):
            for i, steps in enumerate(pool):
                make(m, f'{name}-{i}.mp3', steps)
        save_manifest(m)
    rec = audio()
    todo = []
    for b in books():
        s = slugify(b['t'])
        if a.book and s not in a.book:
            continue
        if not a.book and not (a.missing and published(b, rec) and s in rec):
            continue
        if not a.force and f'book/{s}-first.mp3' in m['clips'] and f'book/{s}-more.mp3' in m['clips']:
            continue
        todo.append((s, b))
    for i, (s, b) in enumerate(todo):
        if a.limit and i >= a.limit:
            break
        make(m, f'book/{s}-first.mp3', first_script(b, s))
        make(m, f'book/{s}-more.mp3', more_script(b))
        save_manifest(m)      # after every book, so a cut-off run keeps what it made
    save_manifest(m)


if __name__ == '__main__':
    main()
