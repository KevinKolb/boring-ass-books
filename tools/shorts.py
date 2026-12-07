#!/usr/bin/env python3
"""Bookkeeping for YouTube Shorts (tools/make_short.py makes them). Run by the "YouTube Shorts" workflow.

  python3 tools/shorts.py publish DIR     put each DIR/<slug>.mp4 on the GitHub release "shorts" (a temporary
                                          download, phone friendly) and record it in youtube/shorts.json
  python3 tools/shorts.py uploaded BOOK   mark BOOK's Short uploaded and delete its download

Needs the gh CLI and GH_TOKEN with contents: write.
"""
import difflib, glob, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, "youtube", "shorts.json")
TAG = "shorts"
REPO = os.environ.get("GITHUB_REPOSITORY", "KevinKolb/boring-ass-books")


def load():
    return json.load(open(F, encoding="utf-8")) if os.path.exists(F) else {}


def save(d):
    with open(F, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(sorted(d.items())), f, indent=1, ensure_ascii=False)
        f.write("\n")


def gh(*args, check=True):
    return subprocess.run(["gh"] + list(args), check=check, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def ensure_release():
    if gh("release", "view", TAG, "-R", REPO, check=False).returncode:
        gh("release", "create", TAG, "-R", REPO, "--prerelease", "--title", "YouTube Shorts (temporary downloads)",
           "--notes", "Temporary copies for uploading to YouTube. Each one is deleted once its Short is marked uploaded.")


def publish(folder):
    d = load()
    files = sorted(glob.glob(os.path.join(folder, "*.mp4")))
    if files:
        ensure_release()
    for mp4 in files:
        slug = os.path.basename(mp4)[:-4]
        info = json.load(open(mp4[:-4] + ".json", encoding="utf-8"))
        gh("release", "upload", TAG, mp4, "--clobber", "-R", REPO)
        old = d.get(slug, {})
        d[slug] = {"made": time.strftime("%Y-%m-%d"), "ambience": info["ambience"], "seconds": info["seconds"],
                   "download": "https://github.com/%s/releases/download/%s/%s.mp4" % (REPO, TAG, slug),
                   "paste": {k: info[k] for k in ("title", "description", "tags")}, "uploaded": False}
        if old.get("uploaded") or old.get("old_on_youtube"):
            d[slug]["old_on_youtube"] = True          # a remake: the earlier Short is still on YouTube
        print("published", slug, flush=True)
    save(d)


def find(d, want):
    norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
    titles = {}
    try:
        h = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        for b in json.loads(re.search(r"const BOOKS=(\[.*?\]);\n", h, re.S).group(1)):
            titles[re.sub(r"[^a-z0-9]+", "-", b["t"].lower()).strip("-")] = b["t"]
    except Exception:
        pass
    w = norm(want)
    hits = [s for s in d if w in (norm(s), norm(titles.get(s, "")))]
    if not hits:
        hits = [s for s in d if w in norm(s) or w in norm(titles.get(s, ""))]
    if not hits:   # typos: the closest name if it is clearly the one
        names = {norm(titles.get(s, "")) or norm(s): s for s in d}
        names.update({norm(s): s for s in d})
        best = difflib.get_close_matches(w, list(names), n=2, cutoff=0.75)
        if best and (len(best) == 1 or names[best[0]] == names[best[1]]):
            hits = [names[best[0]]]
    if len(hits) != 1:
        sys.exit('"%s" matches %d Shorts%s. Use the book name as in youtube/shorts.json, e.g. peter-pan.'
                 % (want, len(hits), (": " + ", ".join(hits)) if hits else ""))
    return hits[0]


def uploaded(want):
    d = load()
    s = find(d, want)
    d[s]["uploaded"] = True
    d[s]["uploaded_on"] = time.strftime("%Y-%m-%d")
    for k in ("download", "old_on_youtube", "remake"):
        d[s].pop(k, None)
    save(d)
    gh("release", "delete-asset", TAG, s + ".mp4", "-y", "-R", REPO, check=False)
    print("marked uploaded:", s)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("publish", "uploaded"):
        sys.exit(__doc__)
    (publish if sys.argv[1] == "publish" else uploaded)(" ".join(sys.argv[2:]).strip())
