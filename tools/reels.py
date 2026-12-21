#!/usr/bin/env python3
"""Bookkeeping for Instagram Reels (tools/make_short.py --instagram makes them). Run by the "Instagram Reels" workflow.

  python3 tools/reels.py publish DIR     put each DIR/<slug>-reel.mp4 on the GitHub release "reels" (a temporary
                                         download, phone friendly) and record it in instagram/reels.json
  (each Reel also gets <slug>-story.jpg, a Story picture to post with a Link sticker to the book's page)
  python3 tools/reels.py story BOOK      Kevin posted BOOK's Story with the Link sticker (admin then shows it as done)
  python3 tools/reels.py posted BOOK     Kevin posted BOOK's Reel on Instagram: records the date (the bio-link
                                         page boringassbooks.com/ig/ puts it first) and deletes the download

instagram/reels.json is read by the bio-link page /ig/ and the admin page /admin/instagram.html.
Needs the gh CLI and GH_TOKEN with contents: write.
"""
import glob, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shorts                       # noqa: E402  (gh, find)

ROOT = shorts.ROOT
F = os.path.join(ROOT, "instagram", "reels.json")
TAG = "reels"
REPO = shorts.REPO


def load():
    return json.load(open(F, encoding="utf-8")) if os.path.exists(F) else {}


def save(d):
    os.makedirs(os.path.dirname(F), exist_ok=True)
    with open(F, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(sorted(d.items())), f, indent=1, ensure_ascii=False)
        f.write("\n")


def url(slug):
    return "https://github.com/%s/releases/download/%s/%s-reel.mp4" % (REPO, TAG, slug)


def publish(folder):
    d = load()
    files = sorted(glob.glob(os.path.join(folder, "*-reel.mp4")))
    if files and shorts.gh("release", "view", TAG, "-R", REPO, check=False).returncode:
        shorts.gh("release", "create", TAG, "-R", REPO, "--prerelease", "--title", "Instagram Reels (temporary downloads)",
                  "--notes", "Temporary copies for posting to Instagram. Each one is deleted once its Reel is marked posted.")
    for mp4 in files:
        slug = os.path.basename(mp4)[:-len("-reel.mp4")]
        info = json.load(open(mp4[:-4] + ".json", encoding="utf-8"))
        story = mp4[:-len("-reel.mp4")] + "-story.jpg"
        shorts.gh("release", "upload", TAG, mp4, "--clobber", "-R", REPO)
        if os.path.exists(story):
            shorts.gh("release", "upload", TAG, story, "--clobber", "-R", REPO)
        old = d.get(slug, {})
        d[slug] = {"made": time.strftime("%Y-%m-%d"), "t": info["t"], "a": info["a"], "cover": info["cover"],
                   "ambience": info["ambience"], "seconds": info["seconds"], "download": url(slug),
                   "caption": info["caption"], "posted": False,
                   "link": "https://boringassbooks.com/books/%s/" % slug}
        if os.path.exists(story):
            d[slug]["story"] = "https://github.com/%s/releases/download/%s/%s-story.jpg" % (REPO, TAG, slug)
        for k in ("posted_on", "ig_id", "ig_link", "story_on"):   # a remake: the earlier Reel (and Story) is still up
            if old.get(k):
                d[slug][k] = old[k]
        print("published", slug, flush=True)
    save(d)


def posted(want):
    d = load()
    s = shorts.find(d, want)
    d[s]["posted"] = True
    d[s]["posted_on"] = time.strftime("%Y-%m-%d %H:%M")
    d[s].pop("download", None)
    save(d)
    shorts.gh("release", "delete-asset", TAG, s + "-reel.mp4", "-y", "-R", REPO, check=False)
    print("marked posted:", s)


def story(want):
    """Kevin posted BOOK's Story (with the Link sticker): only then does the admin page count it as posted."""
    d = load()
    s = shorts.find(d, want)
    d[s]["story_on"] = time.strftime("%Y-%m-%d %H:%M")
    save(d)
    print("story posted:", s)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("publish", "posted", "story"):
        sys.exit(__doc__)
    {"publish": publish, "posted": posted, "story": story}[sys.argv[1]](" ".join(sys.argv[2:]).strip())
