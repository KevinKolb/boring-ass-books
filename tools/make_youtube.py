#!/usr/bin/env python3
"""Build a YouTube sleep video for one book: the whole recorded audiobook, a random
background sound faintly under it, and the cover on screen that
slowly fades to black.

Usage:
  python3 tools/make_youtube.py SLUG [--out DIR] [--ambience KEY] [--parts-dir DIR]
                                     [--max-hours 11.5] [--limit-min N]

What it makes in --out (default yt/<slug>/):
  <slug>[-partN].mp4   1920x1080 video. Books over --max-hours are split at chapter
                       boundaries into parts, since YouTube caps uploads at 12 hours.
  <slug>[-partN].txt   Title, description with chapter timestamps, and tags, ready to paste.
  <Book-Title>.jpg     1280x720 thumbnail (the same cover framing as the video), named after the book.
  info.json            which background was picked and the video file names (the farm reads it).

Audio sections are read from --parts-dir if given (files named like audio-state's
"r" paths, e.g. 000.mp3), else downloaded from media.boringassbooks.com.
--limit-min makes a short test render (first N minutes only).
Needs ffmpeg and Pillow.
"""
import argparse, json, os, random, re, subprocess, sys, tempfile, urllib.request, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = "https://media.boringassbooks.com"
RAW = "https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/"

# Same names the site's player shows. "none" is never picked.
AMBIENCE = {
    "rain_gentle": "Rain", "rain_heavy": "Downpour", "rain_tin_roof": "Rain on a tin roof",
    "thunderstorm": "Thunderstorm", "ocean_waves": "Ocean waves", "creek": "Creek",
    "wind": "Wind", "fireplace": "Fireplace", "night_crickets": "Night crickets",
    "night_train": "Night train", "cat_purr": "Purring cat", "fan": "Fan",
    "brown_noise": "Brown noise", "deep_drone": "Deep hum", "outerspace": "Outer Space",
}
TARGET_LUFS = -14.0    # YouTube's playback reference; ads play at about this level, so no jump when one comes on
MEDIUM = 0.32          # the site player's "Medium" background level (ambLevel()[1] in index.html); the Alexa audio uses it
# Background level in the videos and Shorts: about 17 dB under the voice, rain about 23 dB under. At Medium,
# used until 2026-12-25, most sounds were only 3 dB under it (rain 8), nearly as loud as the narration
# (Kevin, 2026-12-25: "background noises are still too loud on youtube videos").
VIDEO_AMB = 0.06
# Rain is broadband hiss: at the same measured loudness it sounds much louder under a voice than crickets
# or a fire, so it sits 6 dB lower (Kevin, 2026-12-07: "the rain in Winnie the Pooh is too loud").
AMB_TRIM = {"rain_gentle": 0.5, "rain_heavy": 0.5, "rain_tin_roof": 0.5, "thunderstorm": 0.5}
HOLD = 45              # seconds the cover is fully visible
FADE = 30              # seconds for the cover to fade to black
INTRO = 90             # length of the rendered intro clip (cover, fade, then black)
BLACK = 60             # length of the black clip that is repeated for the rest
FPS = 24
W, H = 1920, 1080


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:])
        sys.exit("ffmpeg failed: " + " ".join(cmd[:6]) + " ...")
    return r


def book_info(slug):
    s = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    books = json.loads(re.search(r"const BOOKS=(\[.*?\]);\n", s, re.S).group(1))
    for b in books:
        sl = re.sub(r"[^a-z0-9]+", "-", b["t"].lower()).strip("-")
        if sl == slug:
            return b
    sys.exit("No book with slug " + slug)


def amb_prose(amb):
    """The background's name inside a sentence: lower case, except Outer Space, which is always written that way (Kevin, 2026-12-07)."""
    return AMBIENCE[amb] if amb == "outerspace" else AMBIENCE[amb].lower()


def thumb_name(title):
    """The thumbnail's file name: the book's title, like the other book files (Dracula.jpg, The-Time-Machine.jpg)."""
    import unicodedata
    t = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-") + ".jpg"


def frame(cover, size):
    """Cover centered on a dark, blurred copy of itself."""
    from PIL import Image, ImageFilter, ImageEnhance
    w, h = size
    im = Image.open(cover).convert("RGB")
    bg = im.copy()
    s = max(w / bg.width, h / bg.height)
    bg = bg.resize((int(bg.width * s) + 1, int(bg.height * s) + 1))
    bg = bg.crop(((bg.width - w) // 2, (bg.height - h) // 2, (bg.width - w) // 2 + w, (bg.height - h) // 2 + h))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(40))).enhance(0.35)
    fh = int(h * 0.9)
    fg = im.resize((int(im.width * fh / im.height), fh), Image.LANCZOS)
    bg.paste(fg, ((w - fg.width) // 2, (h - fh) // 2))
    return bg


def hms(t):
    t = int(t)
    return "%d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60) if t >= 3600 else "%d:%02d" % (t // 60, t % 60)


def fetch(part, parts_dir, cache):
    name = os.path.basename(part["r"])
    if parts_dir:
        p = os.path.join(parts_dir, name)
        if os.path.exists(p):
            return p
    local = os.path.join(ROOT, "books", part["r"].split("/")[1], "audio", name)
    if os.path.exists(local):
        return local
    p = os.path.join(cache, name)
    if not os.path.exists(p):
        print("  downloading", part["r"], flush=True)
        url = MEDIA + "/" + part["r"]
        try:   # the book's bedtime code, so this keeps working if free streaming is ever turned off
            code = json.load(open(os.path.join(ROOT, "tools", "bedtime_codes.json"))).get(part["r"].split("/")[1])
            url += "?t=" + urllib.request.quote(code) if code else ""
        except (OSError, ValueError):
            pass
        req = urllib.request.Request(url, headers={"User-Agent": "bab-youtube/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r, open(p + ".tmp", "wb") as f:
            shutil.copyfileobj(r, f)
        os.replace(p + ".tmp", p)
    return p


def repo_file(rel, cache):
    """A file from the repo; the farm's copy is sparse, so fetch it from GitHub when it isn't there."""
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        return p
    p = os.path.join(cache, os.path.basename(rel))
    if not os.path.exists(p):
        req = urllib.request.Request(RAW + urllib.request.quote(rel), headers={"User-Agent": "bab-youtube/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r, open(p + ".tmp", "wb") as f:
            shutil.copyfileobj(r, f)
        os.replace(p + ".tmp", p)
    return p


def short_ambience(slug):
    """The background sound of the book's YouTube Short, if it has one: a book's Short and video sound the same
    (Kevin, 2026-12-07). Read from youtube/shorts.json, or from GitHub on a farm whose copy doesn't have it."""
    try:
        p = os.path.join(ROOT, "youtube", "shorts.json")
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
        else:
            req = urllib.request.Request(RAW + "youtube/shorts.json", headers={"User-Agent": "bab-youtube/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read())
        amb = (d.get(slug) or {}).get("ambience")
        return amb if amb in AMBIENCE else None
    except Exception:
        return None


def cpath(p):
    """A path for an ffmpeg concat list (forward slashes work on Windows too)."""
    return os.path.abspath(p).replace("\\", "/").replace("'", "'\\''")


def loudness_gain(alist, ambwav, mix, seconds):
    """dB to add so the mix lands on TARGET_LUFS, measured on its first `seconds` (the narration is even throughout)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "concat", "-safe", "0", "-i", alist,
                        "-f", "concat", "-safe", "0", "-i", alist,    # placeholder so input numbers match the real mix
                        "-stream_loop", "-1", "-i", ambwav, "-t", "%.2f" % seconds,
                        "-filter_complex", mix + ",ebur128=framelog=quiet[o]", "-map", "[o]", "-f", "null", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    if r.returncode or not m:
        sys.stderr.write(r.stderr[-2000:]); sys.exit("loudness measurement failed")
    gain = max(0.0, min(30.0, TARGET_LUFS - float(m[-1])))
    print("  measured %.1f LUFS, raising by %.1f dB" % (float(m[-1]), gain), flush=True)
    return gain


def split(parts, max_s):
    groups, cur, t = [], [], 0
    for p in parts:
        if cur and t + p["d"] > max_s:
            groups.append(cur); cur, t = [], 0
        cur.append(p); t += p["d"]
    if cur:
        groups.append(cur)
    return groups


def signature(x):
    """A bare short name in capitals ("VAN HELSING", "HASTIE LANYON"): a letter's signature, not a chapter."""
    return (x.isupper() and len(x.split()) <= 3 and not re.search(r"[\d,.:;]", x)
            and not re.match(r"(CHAPTER|BOOK|PART|LETTER|VOLUME|THE|A|AN|PREFACE|INTRODUCTION|EPILOGUE|PROLOGUE|CONCLUSION)\b|[IVXLC]+$", x))


def chapter_name(label):
    """Section label -> chapter name for the YouTube chapter list. A short signature line that the narration
    labels picked up as a heading ("HASTIE LANYON, HENRY JEKYLL'S FULL STATEMENT...") is dropped."""
    segs = [x.strip() for x in label.split(",")]
    if len(segs) > 1:
        if signature(segs[0]):
            segs = segs[1:]
    return ", ".join(segs)


def video_title(b, gi, ngroups, complete, amb):
    """The YouTube title, at most 100 characters (YouTube's limit). A whole book in one video always says
    "Full Audiobook" (Kevin, 2026-12-21); when the title is too long, the extras go first: "Black Screen",
    then the author, then the sound. Parts of a split book and unfinished books say just "Audiobook"."""
    t, a, sound = b["t"], b["a"], AMBIENCE[amb]
    if ngroups > 1:
        t = "%s (Part %d of %d)" % (t, gi, ngroups)
    kind = "Full Audiobook for Sleep" if complete and ngroups == 1 else "Audiobook for Sleep"
    tries = ["%s by %s | %s | %s | Black Screen" % (t, a, kind, sound),
             "%s by %s | %s | %s" % (t, a, kind, sound),
             "%s | %s | %s" % (t, kind, sound),
             "%s | %s" % (t, kind)]
    if ngroups > 1:           # parts never had "Black Screen"
        tries = tries[1:]
    for x in tries:
        if len(x) <= 100:
            return x
    return tries[-1][:100]


def write_text(b, slug, g, gi, ngroups, total, complete, amb, path):
    """Title, description with chapters, tags, ready to paste into YouTube."""
    # Title, description with chapters, tags.
    title = video_title(b, gi, ngroups, complete, amb)
    page = "https://boringassbooks.com/books/%s/" % slug
    lines = [title, "", "--- DESCRIPTION ---", "",
             "Listen, read, or get the book: " + page,
             "More sleepy books: https://boringassbooks.com", "",
             "%s by %s (%s), read slowly by a quiet voice with %s softly in the background. "
             "The cover fades to black after a minute so the screen stays dark while you fall asleep."
             % (b["t"], b["a"], b["y"] if b["y"] > 0 else "%d BC" % -b["y"], amb_prose(amb)),
             "", b.get("h", ""), "",
             "On the website you can read along, pick your own background sound, set a sleep timer,"
             " or order a printed copy: " + page,
             "", "The narration is AI-generated. The text is in the public domain.", "", "Chapters:"]
    t, last = 0.0, None
    for p in g:
        name = chapter_name(p.get("t", ""))
        if re.match(r"THE END\b", name, re.I):
            break                # anything after is the old edition's back pages (publisher ads)
        # A chapter recorded over several sections shows up once, at its start ("(continued)" sections are skipped).
        cont = re.search(r"\s*\(continued\)\s*$", name, re.I)
        if t == 0 and cont:      # YouTube needs a chapter at 0:00: a part that starts mid-chapter names that chapter
            lines.append("0:00 " + name[:cont.start()])
        elif t < total and name and name != last and not cont and not (t > 0 and signature(name)):
            lines.append("%s %s" % (hms(t), name))
        if name:
            last = re.sub(r"\s*\(continued\)\s*$", "", name, flags=re.I)
        t += p["d"]
    lines += ["", "--- TAGS ---", ", ".join([b["t"], b["a"], "audiobook", "sleep audiobook",
              "bedtime story", "audiobook for sleep", "black screen", amb_prose(amb),
              "public domain", "boring books for sleep"] + [x.lower() for x in b.get("tags", [])])]
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def write_texts(a, b, parts, complete, amb, out):
    groups = split(parts, a.max_hours * 3600)
    for gi, g in enumerate(groups, 1):
        name = a.slug + ("-part%d" % gi if len(groups) > 1 else "")
        total = sum(p["d"] for p in g)
        write_text(b, a.slug, g, gi, len(groups), total, complete, amb, os.path.join(out, name + ".txt"))
        print("wrote", os.path.join(out, name + ".txt"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--out")
    ap.add_argument("--ambience", choices=sorted(AMBIENCE))
    ap.add_argument("--parts-dir")
    ap.add_argument("--max-hours", type=float, default=11.5)
    ap.add_argument("--limit-min", type=float)
    ap.add_argument("--text-only", action="store_true", help="only (re)write the .txt files (use with --ambience)")
    a = ap.parse_args()

    b = book_info(a.slug)
    idx = json.load(open(os.path.join(ROOT, "audio-state", "index.json")))
    st = idx.get(a.slug) or sys.exit("No audio yet for " + a.slug)
    parts = st["parts"]
    complete = "Complete" in st.get("note", "")
    out = a.out or os.path.join(ROOT, "yt", a.slug)
    os.makedirs(out, exist_ok=True)
    cache = os.path.join(out, "sections"); os.makedirs(cache, exist_ok=True)
    amb = a.ambience or short_ambience(a.slug) or random.choice(sorted(AMBIENCE))
    print("%s: %d sections, %.1f h, background: %s" % (b["t"], len(parts), sum(p["d"] for p in parts) / 3600, AMBIENCE[amb]))

    tmp = tempfile.mkdtemp(prefix="bab-yt-")
    if a.text_only:
        return write_texts(a, b, parts, complete, amb, out)
    cover = repo_file(b["cover"], cache)
    frame(cover, (W, H)).save(os.path.join(tmp, "frame.png"))
    thumb = thumb_name(b["t"])
    frame(cover, (1280, 720)).save(os.path.join(out, thumb), quality=92)
    if os.path.exists(os.path.join(out, "thumbnail.jpg")):
        os.remove(os.path.join(out, "thumbnail.jpg"))       # the old name, from before thumbnails were named after the book

    # Video: an intro clip (cover holds, fades to black) plus one black clip repeated by
    # stream copy, so a 12-hour video costs about as much to make as a 3-minute one.
    x264 = ["-c:v", "libx264", "-preset", "medium", "-tune", "stillimage", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2), "-video_track_timescale", "12288"]
    intro, black = os.path.join(tmp, "intro.mp4"), os.path.join(tmp, "black.mp4")
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(tmp, "frame.png"),
         "-vf", "fade=t=in:st=0:d=3,fade=t=out:st=%d:d=%d" % (HOLD, FADE), "-t", str(INTRO)] + x264 + [intro])
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=%dx%d:r=%d" % (W, H, FPS), "-t", str(BLACK)] + x264 + [black])

    # Background: decode once to WAV so the background loop repeats with no gap.
    ambwav = os.path.join(tmp, "amb.wav")
    run(["ffmpeg", "-y", "-i", repo_file("audio/ambience/%s.mp3" % amb, cache), "-ac", "2", "-ar", "44100", ambwav])

    groups = split(parts, a.max_hours * 3600)
    made = []
    for gi, g in enumerate(groups, 1):
        name = a.slug + ("-part%d" % gi if len(groups) > 1 else "")
        total = sum(p["d"] for p in g)
        if a.limit_min:
            total = min(total, a.limit_min * 60)
        need, t = [], 0.0
        for p in g:
            if t < total:
                need.append(p)
            t += p["d"]
        files = [fetch(p, a.parts_dir, cache) for p in need]
        alist = os.path.join(tmp, name + "-a.txt")
        with open(alist, "w") as f:
            for p in files:
                f.write("file '%s'\n" % cpath(p))
        vlist = os.path.join(tmp, name + "-v.txt")
        n_black = int(max(0, total - INTRO) // BLACK) + 2
        with open(vlist, "w") as f:
            f.write("file '%s'\n" % cpath(intro))
            f.write(("file '%s'\n" % cpath(black)) * n_black)
        fade_out = max(0, total - 15)
        # Voice lightly compressed, background faintly under it, then the whole mix raised together
        # (so the background stays the same amount quieter than the voice) to YouTube's -14 LUFS,
        # with a limiter so nothing peaks above -2 dB.
        mix = ("[1:a]aformat=sample_rates=44100:channel_layouts=stereo,"
               "acompressor=threshold=0.03:ratio=3:attack=5:release=150[n];"
               "[2:a]volume=%s,afade=t=in:d=8[b];"
               "[n][b]amix=inputs=2:duration=first:normalize=0" % (VIDEO_AMB * AMB_TRIM.get(amb, 1.0)))
        gain = loudness_gain(alist, ambwav, mix, min(total, 900))
        af = mix + (",volume=%.2fdB,alimiter=limit=0.79:attack=5:release=100:level=false,"
                    "afade=t=out:st=%.2f:d=15[o]" % (gain, fade_out))
        mp4 = os.path.join(out, name + ".mp4")
        print("  rendering", mp4, "(%s)" % hms(total), flush=True)
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", vlist,
             "-f", "concat", "-safe", "0", "-i", alist,
             "-stream_loop", "-1", "-i", ambwav,
             "-filter_complex", af, "-map", "0:v", "-map", "[o]",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", "%.2f" % total,
             "-movflags", "+faststart", mp4])

        write_text(b, a.slug, g, gi, len(groups), total, complete, amb, os.path.join(out, name + ".txt"))
        made.append(name + ".mp4")
    json.dump({"slug": a.slug, "ambience": amb, "files": made, "thumbnail": thumb, "sections": len(parts),
               "complete": complete}, open(os.path.join(out, "info.json"), "w"), indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print("done:", out)


if __name__ == "__main__":
    main()
