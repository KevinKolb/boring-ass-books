#!/usr/bin/env python3
"""Make a YouTube Short for a book: a vertical clip of the narration's opening, with on-screen
text that says what it is and where the full book is.

Usage:
  python3 tools/make_short.py SLUG [SLUG ...] [--out DIR] [--ambience KEY] [--seconds 59]
  python3 tools/make_short.py --pending      every published book with audio that has no Short yet
                                             (in youtube/shorts.json)
  python3 tools/make_short.py --all          every published book with audio
  add --list to print the books instead of making them
  add --instagram for the Instagram Reel version (tools/reels.py, workflow "Instagram Reels"): the same clip,
                but the end card says "Tap the link in our bio" instead of pointing to the YouTube channel, the
                files are <slug>-reel.mp4/.json, the text is an Instagram caption, and --pending reads
                instagram/reels.json. The bio link is boringassbooks.com/ig/, a page of every book with a Reel.

For each book, in --out (default shorts/):
  <slug>-short.mp4    1080x1920, about a minute: the cover under "Can't sleep?", the book's one-line hook and
                where to hear the whole book, then an end card ("Want the rest? ...") for the last seconds.
  <slug>-short.json   title, description and tags to paste into YouTube, plus the background sound picked.

The audio is the start of the book's first recorded section with the same background sound as the
book's full-length video (random if it has none yet; that video then uses the Short's) under it, mixed the same way as the full-length videos (tools/make_youtube.py). Needs ffmpeg and Pillow.
"""
import argparse, json, os, random, re, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_youtube as yt          # noqa: E402  (book_info, fetch, ambience levels, loudness)
import make_share as share         # noqa: E402  (fonts, wrapping, colors)

ROOT = yt.ROOT
W, H = 1080, 1920
FPS = 30
# Background sound in a Short sits 8 dB below the long videos' level: on a phone speaker, with no time to
# drift off, the voice has to carry (Kevin, 2026-12-07: "the ambience is too loud on all shorts").
SHORT_AMB = 0.4
END = 7                            # seconds of end card
SITE = "boringassbooks.com"
# YouTube's buttons cover the right edge and the bottom (title, channel, comments), and the
# search bar the top, so everything that matters stays between these lines.
TOP, BOTTOM, SIDE = 210, 1540, 70
INSTAGRAM = False                  # --instagram: make the Instagram Reel version


def in_season(b, today=None):
    """A Christmas-tagged book between Nov 15 and Dec 25: made and uploaded ahead of everything else."""
    import datetime
    d = today or datetime.date.today()
    return "Christmas" in (b.get("tags") or []) and ((d.month == 11 and d.day >= 15) or (d.month == 12 and d.day <= 25))


def books():
    """Published books, by the site's own rule: Kevin's cover, and at least one chapter of audio."""
    try:
        recorded = {k for k, v in json.load(open(os.path.join(ROOT, "audio-state", "index.json"), encoding="utf-8")).items()
                    if (v or {}).get("parts")}
    except Exception:
        recorded = set()
    out = {}
    for b in share.books():
        s = share.slug(b["t"])
        if b.get("needsCover") or (b.get("needsAudio") and s not in recorded):
            continue                # not published yet
        out[s] = b
    return out


def hours_text(h):
    if h < 1:
        return "%d minutes" % max(1, round(h * 60))
    return ("%.1f" % h).rstrip("0").rstrip(".") + (" hour" if round(h, 1) == 1 else " hours")


def backdrop(cover, seed):
    bg = share.cover_fill(cover, W, H, 0.4).filter(ImageFilter.GaussianBlur(36))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(0.8)).enhance(0.38)
    navy = Image.new("RGB", (W, H), share.NAVY)
    shade = Image.new("L", (W, H))
    sd = ImageDraw.Draw(shade)
    for y in range(H):           # navy at the top and bottom where the words are
        t = abs(y - H * 0.47) / (H * 0.47)
        sd.line([(0, y), (W, y)], fill=round(80 + 150 * min(1, t ** 1.4)))
    bg = Image.composite(navy, bg, shade).convert("RGBA")
    rnd = random.Random(seed)
    stars = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    st = ImageDraw.Draw(stars)
    for _ in range(60):
        x, y = rnd.randint(10, W - 10), rnd.randint(10, H - 10)
        r = rnd.choice([1, 1.2, 1.6, 2.2])
        st.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, rnd.randint(30, 110)))
    return Image.alpha_composite(bg, stars)


def paste_cover(im, cover, ch, cx_center, cy):
    cw = round(cover.width * ch / cover.height)
    x = cx_center - cw // 2
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([x - 90, cy + 60, x + cw + 90, cy + ch - 60], fill=(242, 208, 140, 60))
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(80)))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x + 10, cy + 22, x + cw + 14, cy + ch + 18], 14, fill=(0, 0, 0, 210))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(24)))
    c = cover.resize((cw, ch), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], 12, fill=255)
    im.paste(c, (x, cy), mask)
    return im


def brand(im, d, y):
    logo = Image.open(os.path.join(ROOT, "assets", "logo.png")).convert("RGBA")
    lh = 58
    logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
    f = share.inter(30, 650)
    tw = logo.width + 16 + d.textlength("BORING ASS BOOKS", font=f)
    x = round((W - tw) / 2)
    im.paste(logo, (x, y), logo)
    d.text((x + logo.width + 16, y + lh / 2), "BORING ASS BOOKS", font=f, fill=share.GOLD, anchor="lm")


def centered(d, lines, font, y, fill, lead):
    for l in lines:
        d.text((W / 2, y), l, font=font, fill=fill, anchor="ma")
        y += lead
    return y


def main_frame(b, sl, cover, hrs, complete):
    im = backdrop(cover, sl)
    d = ImageDraw.Draw(im)
    brand(im, d, TOP)
    d.text((W / 2, TOP + 96), "Can't sleep?", font=share.fraunces(92, 700), fill=share.INK, anchor="ma")
    ch = 760
    im = paste_cover(im, cover, ch, W // 2, TOP + 240)
    d = ImageDraw.Draw(im)
    y = TOP + 240 + ch + 46
    tw = W - 2 * SIDE
    f, lines, s = share.fit(d, b["h"], lambda s: share.inter(s, 400), range(40, 28, -2), tw, 3)
    y = centered(d, lines, f, y, share.MUTE, round(s * 1.36))
    y = max(y + 30, BOTTOM - 150)
    d.line([(W / 2 - 40, y - 22), (W / 2 + 40, y - 22)], fill=share.GOLD, width=3)
    d.text((W / 2, y), "The whole audiobook:" if complete else "Keep listening at:", font=share.inter(40, 500), fill=share.INK, anchor="ma")
    d.text((W / 2, y + 60), SITE, font=share.inter(54, 700), fill=share.GOLD, anchor="ma")
    return im.convert("RGB")


# Instagram shows a Reel uncropped only full-screen on a phone. The profile grid and the feed crop it to the middle
# (about 3:4 and 4:5) and the desktop viewer to the middle square, so on Reels every word and the cover sit inside
# the middle square (Kevin's first Reel, 2026-12-17: the bottom line was cut off on the computer).
SQ0, SQ1 = (H - W) // 2 + 50, (H + W) // 2 - 50      # y 470..1450


def ig_main_frame(b, sl, cover, hrs, complete):
    im = backdrop(cover, sl)
    d = ImageDraw.Draw(im)
    brand(im, d, SQ0 - 150)
    d.text((W / 2, SQ0), "Can't sleep?", font=share.fraunces(80, 700), fill=share.INK, anchor="ma")
    ch = 560
    im = paste_cover(im, cover, ch, W // 2, SQ0 + 115)
    d = ImageDraw.Draw(im)
    y = SQ0 + 115 + ch + 26
    f, lines, s = share.fit(d, b["h"], lambda s: share.inter(s, 400), range(34, 24, -2), W - 2 * SIDE, 2)
    y = centered(d, lines, f, y, share.MUTE, round(s * 1.3))
    y = max(y + 22, SQ1 - 100)
    d.text((W / 2, y), "The whole audiobook:" if complete else "Keep listening at:", font=share.inter(34, 500), fill=share.INK, anchor="ma")
    d.text((W / 2, y + 46), SITE, font=share.inter(48, 700), fill=share.GOLD, anchor="ma")
    return im.convert("RGB")


def ig_end_frame(b, sl, cover, hrs, complete):
    im = backdrop(cover, sl + "-end")
    d = ImageDraw.Draw(im)
    brand(im, d, SQ0 - 150)
    d.text((W / 2, SQ0), "Want the rest?", font=share.fraunces(84, 700), fill=share.INK, anchor="ma")
    line = ("All %s of %s, read slowly to help you fall asleep." % (hours_text(hrs), b["t"]) if complete else
            "%s, read slowly to help you fall asleep. More is recorded every day." % b["t"])
    f, lines, s = share.fit(d, line, lambda s: share.inter(s, 450), range(38, 26, -2), W - 2 * SIDE, 2)
    y = centered(d, lines, f, SQ0 + 125, share.MUTE, round(s * 1.3))
    ch = 400
    im = paste_cover(im, cover, ch, W // 2, y + 30)
    d = ImageDraw.Draw(im)
    y = max(y + 30 + ch + 40, SQ1 - 200)
    d.text((W / 2, y), "Listen at", font=share.inter(36, 500), fill=share.INK, anchor="ma")
    d.text((W / 2, y + 50), SITE, font=share.inter(56, 700), fill=share.GOLD, anchor="ma")
    d.text((W / 2, y + 140), "Tap the link in our bio", font=share.inter(36, 500), fill=share.MUTE, anchor="ma")
    return im.convert("RGB")


def story_frame(b, sl, cover, complete):
    """A 9:16 Instagram Story picture for the book. Kevin adds a Link sticker (boringassbooks.com/books/<slug>/) in the
    empty band above the bottom; Instagram's own buttons cover the top ~250 and bottom ~250 px."""
    im = backdrop(cover, sl + "-story")
    d = ImageDraw.Draw(im)
    brand(im, d, 270)
    d.text((W / 2, 370), "Can't sleep?", font=share.fraunces(96, 700), fill=share.INK, anchor="ma")
    ch = 700
    im = paste_cover(im, cover, ch, W // 2, 520)
    d = ImageDraw.Draw(im)
    f, lines, s = share.fit(d, b["h"], lambda s: share.inter(s, 400), range(38, 26, -2), W - 2 * SIDE, 2)
    y = centered(d, lines, f, 520 + ch + 40, share.MUTE, round(s * 1.3))
    d.text((W / 2, max(y + 30, 1380)), ("The whole audiobook, read slowly" if complete else "Read slowly, more every day"),
           font=share.inter(42, 600), fill=share.GOLD, anchor="ma")
    d.text((W / 2, max(y + 30, 1380) + 64), "Tap the link below  \u2193", font=share.inter(36, 500), fill=share.INK, anchor="ma")
    return im.convert("RGB")


def end_frame(b, sl, cover, hrs, complete):
    im = backdrop(cover, sl + "-end")
    d = ImageDraw.Draw(im)
    brand(im, d, TOP)
    d.text((W / 2, TOP + 120), "Want the rest?", font=share.fraunces(96, 700), fill=share.INK, anchor="ma")
    tw = W - 2 * SIDE
    line = ("All %s of %s, read slowly to help you fall asleep." % (hours_text(hrs), b["t"]) if complete else
            "%s, read slowly to help you fall asleep. More is recorded every day." % b["t"])
    f, lines, s = share.fit(d, line, lambda s: share.inter(s, 450), range(46, 30, -2), tw, 3)
    y = centered(d, lines, f, TOP + 290, share.MUTE, round(s * 1.36))
    ch = 520
    im = paste_cover(im, cover, ch, W // 2, y + 50)
    d = ImageDraw.Draw(im)
    y += 50 + ch + 70
    d.text((W / 2, y), "Listen at", font=share.inter(42, 500), fill=share.INK, anchor="ma")
    d.text((W / 2, y + 62), SITE, font=share.inter(62, 700), fill=share.GOLD, anchor="ma")
    d.text((W / 2, y + 170), "Tap the link in our bio" if INSTAGRAM else "Full-length sleep videos on this channel",
           font=share.inter(36, 400), fill=share.MUTE, anchor="ma")
    return im.convert("RGB")


def paste_text(b, sl, hrs, complete, amb):
    page = "https://%s/books/%s/" % (SITE, sl)
    whole = ("the whole book (%s)" % hours_text(hrs)) if complete else "the book (more is recorded all the time)"
    title = "Can't sleep? %s by %s, read slowly #shorts" % (b["t"], b["a"])
    if len(title) > 100:
        title = "Can't sleep? %s, read slowly #shorts" % b["t"]
    if len(title) > 100:
        title = title[:90].rsplit(" ", 1)[0] + " #shorts"
    desc = "\n".join([
        "Listen to %s: %s" % (whole, page),
        "More sleepy books: https://%s" % SITE, "",
        "The opening of %s by %s, read slowly by a quiet voice with %s in the background. %s"
        % (b["t"], b["a"], yt.amb_prose(amb), b.get("h", "")), "",
        "On the website you can listen to the whole thing, read along, pick your own background sound and set a sleep timer.",
        "The full-length black-screen version is on this channel.", "",
        "The narration is AI-generated. The text is in the public domain.", "",
        "#sleep #audiobook #bedtimestory #shorts"])
    tags = ", ".join([b["t"], b["a"], "audiobook", "sleep audiobook", "bedtime story", "can't sleep",
                      "audiobook for sleep", "shorts", "public domain", "boring books for sleep"])
    return {"title": title, "description": desc, "tags": tags}


def reel_caption(b, sl, hrs, complete, amb):
    """The Instagram caption. Links in captions aren't clickable on Instagram, so it points to the bio link
    (boringassbooks.com/ig/, every book with a Reel) and also spells out the book's own address."""
    whole = ("The whole audiobook (%s)" % hours_text(hrs)) if complete else "The audiobook (more is recorded every day)"
    cap = "\n".join([
        "Can't sleep? The opening of %s by %s, read slowly, with %s in the background." % (b["t"], b["a"], yt.amb_prose(amb)), "",
        b.get("h", ""), "",
        "%s is on our website: tap the link in our bio and pick %s." % (whole, b["t"]),
        "Or type %s/books/%s" % (SITE, sl), "",
        "The narration is AI-generated. The text is in the public domain.", "",
        "#sleep #audiobook #bedtimestory #insomnia #bookstagram"])
    return {"caption": cap}


def video_ambience(slug):
    """The background sound of the book's full-length YouTube video: a book's Short sounds the same (Kevin, 2026-12-07).
    Books with no video yet get a random one, and make_youtube.py then uses the Short's for the video."""
    try:
        v = json.load(open(os.path.join(ROOT, "youtube", "videos.json"), encoding="utf-8")).get(slug) or {}
    except (OSError, ValueError):
        return None
    return v.get("ambience") if v.get("ambience") in yt.AMBIENCE else None


def make(sl, b, st, out, amb, seconds, tmp):
    parts = st["parts"]
    hrs = sum(p["d"] for p in parts) / 3600
    complete = "Complete" in st.get("note", "")
    cache = os.path.join(tmp, "sections"); os.makedirs(cache, exist_ok=True)
    cover = Image.open(yt.repo_file(b["cover"], cache)).convert("RGB")
    a_png, e_png = os.path.join(tmp, sl + "-a.png"), os.path.join(tmp, sl + "-e.png")
    (ig_main_frame if INSTAGRAM else main_frame)(b, sl, cover, hrs, complete).save(a_png)
    (ig_end_frame if INSTAGRAM else end_frame)(b, sl, cover, hrs, complete).save(e_png)

    # Audio: the opening sections (enough to fill the clip), background under it, same mix as the long videos.
    need, t = [], 0.0
    for p in parts:
        if t >= seconds:
            break
        need.append(p); t += p["d"]
    seconds = min(seconds, t)
    alist = os.path.join(tmp, sl + "-a.txt")
    with open(alist, "w") as f:
        for p in need:
            f.write("file '%s'\n" % yt.cpath(yt.fetch(p, None, cache)))
    ambwav = os.path.join(tmp, "amb-%s.wav" % amb)
    if not os.path.exists(ambwav):
        yt.run(["ffmpeg", "-y", "-i", yt.repo_file("audio/ambience/%s.mp3" % amb, cache), "-ac", "2", "-ar", "44100", ambwav])
    mix = ("[1:a]aformat=sample_rates=44100:channel_layouts=stereo,"
           "acompressor=threshold=0.03:ratio=3:attack=5:release=150[n];"
           "[2:a]volume=%s,afade=t=in:d=2[b];"
           "[n][b]amix=inputs=2:duration=first:normalize=0" % (yt.MEDIUM * yt.AMB_TRIM.get(amb, 1.0) * SHORT_AMB))
    gain = yt.loudness_gain(alist, ambwav, mix, seconds)
    af = mix + (",volume=%.2fdB,alimiter=limit=0.79:attack=5:release=100:level=false,"
                "afade=t=out:st=%.2f:d=3[o]" % (gain, seconds - 3))

    # Picture: the main card with a slow push-in, then a soft cross-fade to the end card. No fade-in from black:
    # YouTube uses a Short's first frame as its thumbnail, so frame one is the full cover card (Kevin, 2026-12-10).
    main_len = seconds - END
    frames = int(main_len * FPS) + FPS
    vf = ("[3:v]scale=%d:%d,zoompan=z='1+0.03*on/%d':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=%d:s=%dx%d:fps=%d,"
          "trim=duration=%.2f,setpts=PTS-STARTPTS[a];"
          "[4:v]scale=%d:%d,fps=%d,trim=duration=%.2f,setpts=PTS-STARTPTS[e];"
          "[a][e]xfade=transition=fade:duration=1:offset=%.2f,format=yuv420p[v]"
          % (W * 2, H * 2, frames, frames, W, H, FPS, main_len + 1, W, H, FPS, END, main_len))
    kind = "-reel" if INSTAGRAM else "-short"
    mp4 = os.path.join(out, sl + kind + ".mp4")
    yt.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", alist,
            "-f", "concat", "-safe", "0", "-i", alist,
            "-stream_loop", "-1", "-i", ambwav,
            "-i", a_png,                                  # one frame: zoompan makes the clip from it
            "-loop", "1", "-framerate", str(FPS), "-t", str(END), "-i", e_png,
            "-filter_complex", vf + ";" + af,
            "-map", "[v]", "-map", "[o]", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "160k", "-t", "%.2f" % seconds, "-movflags", "+faststart", mp4])
    if INSTAGRAM:
        story_frame(b, sl, cover, complete).save(os.path.join(out, sl + "-story.jpg"), quality=90)
    text = reel_caption(b, sl, hrs, complete, amb) if INSTAGRAM else paste_text(b, sl, hrs, complete, amb)
    info = dict(text, ambience=amb, seconds=round(seconds, 1), t=b["t"], a=b["a"], cover=b["cover"])
    json.dump(info, open(os.path.join(out, sl + kind + ".json"), "w"), indent=1)
    print("made", mp4, flush=True)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*")
    ap.add_argument("--out", default=os.path.join(ROOT, "shorts"))
    ap.add_argument("--ambience", choices=sorted(yt.AMBIENCE))
    ap.add_argument("--seconds", type=float, default=59)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--pending", action="store_true")
    ap.add_argument("--list", action="store_true", help="only print the slugs that would be made")
    ap.add_argument("--instagram", action="store_true", help="make the Instagram Reel version")
    a = ap.parse_args()
    global INSTAGRAM
    INSTAGRAM = a.instagram
    bk = books()
    idx = json.load(open(os.path.join(ROOT, "audio-state", "index.json")))
    have = [s for s in bk if (idx.get(s) or {}).get("parts")]
    if a.all:
        slugs = have
    elif a.pending:
        try:
            done = json.load(open(os.path.join(ROOT, "instagram" if a.instagram else "youtube",
                                               "reels.json" if a.instagram else "shorts.json")))
        except (OSError, ValueError):
            done = {}
        slugs = [s for s in have if s not in done or done[s].get("remake")]
        # In season (Nov 15 to Dec 25) Christmas books go first, so their Shorts are ready in time.
        slugs.sort(key=lambda s: not in_season(bk[s]))
    else:
        slugs = []
        for s in a.slugs:
            if s not in bk:
                sys.exit("No published book with slug " + s)
            if s not in have:
                sys.exit("No audio yet for " + s)
            slugs.append(s)
    if a.list:
        print("\n".join(slugs)); return
    if not slugs:
        print("nothing to make"); return
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="bab-short-")
    try:
        for s in slugs:
            make(s, bk[s], idx[s], a.out, a.ambience or video_ambience(s) or random.choice(sorted(yt.AMBIENCE)), a.seconds, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
