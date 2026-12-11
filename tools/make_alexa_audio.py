#!/usr/bin/env python3
"""Make the Alexa copies of every recorded chapter: the narration with the book's background sound
mixed in underneath, uploaded to the private bucket as alexa/<slug>/<NNN>.mp3.

Alexa can play only one stream at a time, so the background sound can't be layered on the device the
way the site player does it. Kevin (2026-12-11) chose to bake it in: each book gets the same sound as
its YouTube video (youtube/videos.json, else its Short in youtube/shorts.json, else one picked from the
book's name so it never changes), at the same level and loudness as the videos (make_youtube.py).

Chapters already in the bucket are skipped, so every run only does what's new (new books, new chapters).
The Alexa skill (tools/media-worker/worker.js, /alexa) falls back to the plain narration for any chapter
that has no Alexa copy yet.

Usage:
  BAB_UPLOAD_SECRET=... python3 tools/make_alexa_audio.py [--book SLUG] [--minutes 170] [--jobs 4] [--dry-run]
Needs ffmpeg.
"""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_youtube import AMBIENCE, AMB_TRIM, MEDIUM, TARGET_LUFS, MEDIA, ROOT   # same mix as the videos
from audio_sync import upload_key, media_put

BITRATE = "80k"        # stereo; a 61-minute chapter (the longest) is about 37 MB, under the 100 MB upload cap
UA = {"User-Agent": "bab-alexa/1.0"}


def load(rel, default):
    try:
        return json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
    except (OSError, ValueError):
        return default


def ambience_for(slug, videos, shorts):
    for src in (videos, shorts):
        amb = (src.get(slug) or {}).get("ambience")
        if amb in AMBIENCE:
            return amb
    keys = sorted(AMBIENCE)
    return keys[int(hashlib.sha1(slug.encode()).hexdigest(), 16) % len(keys)]


def exists(key):
    req = urllib.request.Request(f"{MEDIA}/{key}", method="HEAD", headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def download(key, path):
    req = urllib.request.Request(f"{MEDIA}/{key}", headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r, open(path + ".tmp", "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    os.replace(path + ".tmp", path)


def ff(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg failed: " + r.stderr[-1500:])
    return r


def mix_chapter(src, ambwav, amb, dur, out):
    """Voice lightly compressed, background at Medium under it (rain 6 dB lower), then the whole mix raised to
    -14 LUFS with a limiter at -2 dB: exactly the YouTube video mix, one chapter at a time."""
    mix = ("[0:a]aformat=sample_rates=44100:channel_layouts=stereo,"
           "acompressor=threshold=0.03:ratio=3:attack=5:release=150[n];"
           "[1:a]volume=%s,afade=t=in:d=4[b];"
           "[n][b]amix=inputs=2:duration=first:normalize=0" % (MEDIUM * AMB_TRIM.get(amb, 1.0)))
    probe = min(dur, 900)
    r = ff(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-stream_loop", "-1", "-i", ambwav, "-t", "%.2f" % probe,
            "-filter_complex", mix + ",ebur128=framelog=quiet[o]", "-map", "[o]", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    if not m:
        raise RuntimeError("loudness measurement failed")
    gain = max(0.0, min(30.0, TARGET_LUFS - float(m[-1])))
    fade = max(0.0, dur - 3)
    af = mix + (",volume=%.2fdB,alimiter=limit=0.79:attack=5:release=100:level=false,"
                "afade=t=out:st=%.2f:d=3[o]" % (gain, fade))
    ff(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", src, "-stream_loop", "-1", "-i", ambwav,
        "-filter_complex", af, "-map", "[o]", "-c:a", "libmp3lame", "-b:a", BITRATE, "-ar", "44100",
        "-map_metadata", "-1", "-id3v2_version", "0", out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", help="only this book (slug)")
    ap.add_argument("--minutes", type=float, default=170, help="stop starting new chapters after this many minutes")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--dry-run", action="store_true", help="only list what is missing")
    a = ap.parse_args()
    t0 = time.time()

    index = load("audio-state/index.json", {})
    videos, shorts = load("youtube/videos.json", {}), load("youtube/shorts.json", {})
    secret = upload_key()
    if not secret and not a.dry_run:
        print("::warning::No BAB_UPLOAD_SECRET set, so nothing can be uploaded. Add it under Settings > Secrets > Actions "
              "(the same text as upload.key on the farm computers).")
        return 0

    # Books with a YouTube video first (finished, and the ones people already know), then the rest.
    slugs = sorted(index, key=lambda s: (s not in videos, s))
    if a.book:
        slugs = [a.book] if a.book in index else []
        if not slugs:
            sys.exit(f"{a.book}: no recorded audio in audio-state/index.json")

    # Find the missing chapters (HEAD is cheap; a few thousand of them take a minute or two).
    todo = []
    with ThreadPoolExecutor(16) as pool:
        futs = {}
        for slug in slugs:
            for p in index[slug].get("parts", []):
                if not p.get("r", "").startswith("audio/"):
                    continue
                key = "alexa/" + p["r"][len("audio/"):]
                futs[pool.submit(exists, key)] = (slug, p, key)
        missing = {}
        for f in as_completed(futs):
            slug, p, key = futs[f]
            try:
                if not f.result():
                    missing[key] = (slug, p, key)
            except Exception as e:
                print(f"  could not check {key}: {e}", flush=True)
    order = {s: i for i, s in enumerate(slugs)}
    todo = sorted(missing.values(), key=lambda x: (order[x[0]], x[2]))
    hours = sum(p.get("d", 0) for _, p, _ in todo) / 3600
    print(f"{len(todo)} chapters ({hours:.1f} hours) still need an Alexa copy", flush=True)
    if a.dry_run or not todo:
        return 0

    tmp = tempfile.mkdtemp(prefix="alexa-")
    ambwav = {}
    for amb in sorted({ambience_for(s, videos, shorts) for s, _, _ in todo}):
        w = os.path.join(tmp, amb + ".wav")
        src = os.path.join(ROOT, "audio", "ambience", amb + ".mp3")
        if not os.path.exists(src):
            src = os.path.join(tmp, amb + ".mp3")
            with urllib.request.urlopen(urllib.request.Request(
                    "https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/audio/ambience/" + amb + ".mp3", headers=UA),
                    timeout=120) as r:
                open(src, "wb").write(r.read())
        ff(["ffmpeg", "-y", "-hide_banner", "-i", src, "-ac", "2", "-ar", "44100", w])
        ambwav[amb] = w

    done, failed, stop = [0], [], [False]

    def work(item):
        slug, p, key = item
        if stop[0] or time.time() - t0 > a.minutes * 60:
            return None
        amb = ambience_for(slug, videos, shorts)
        name = key.replace("/", "_")
        src, out = os.path.join(tmp, name + ".in.mp3"), os.path.join(tmp, name)
        try:
            download(p["r"], src)
            mix_chapter(src, ambwav[amb], amb, float(p.get("d") or 0) or 3600, out)
            media_put(key, out, secret)
            done[0] += 1
            print(f"  {key}  ({amb}, {p.get('d', 0) / 60:.0f} min)  [{done[0]}/{len(todo)}]", flush=True)
        except Exception as e:
            failed.append(key)
            print(f"  FAILED {key}: {e}", flush=True)
            if "bad key" in str(e) or "HTTP Error 400" in str(e) or "403" in str(e):
                stop[0] = True   # the media gate doesn't take alexa/ uploads yet (old Worker) or the secret is wrong
        finally:
            for f in (src, out):
                if os.path.exists(f):
                    os.remove(f)
        return key

    with ThreadPoolExecutor(max(1, a.jobs)) as pool:
        list(pool.map(work, todo))

    left = len(todo) - done[0]
    print(f"made {done[0]}, failed {len(failed)}, {left} still to do ({(time.time() - t0) / 60:.0f} min)", flush=True)
    if stop[0]:
        print("::error::Uploads were refused. Redeploy the media Worker (tools/media-worker/worker.js) so it accepts "
              "alexa/ files, and check BAB_UPLOAD_SECRET matches its UPLOAD_SECRET.")
        return 1
    return 1 if failed and not done[0] else 0


if __name__ == "__main__":
    sys.exit(main())
