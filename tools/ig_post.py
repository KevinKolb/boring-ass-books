#!/usr/bin/env python3
"""Post Instagram Reels by themselves (Kevin, 2026-12-21: "There must be a way to do the Instagram via iPhone easier").
Run by the workflow "Instagram auto-post" every evening. Uses the Instagram API with Instagram Login.

  python3 tools/ig_post.py next [N]       post the next N Reels not posted yet (default 1)
  python3 tools/ig_post.py book BOOK      post this book's Reel now
  python3 tools/ig_post.py merge FILE     (workflow) put the posts recorded in FILE into the newest reels.json
  python3 tools/ig_post.py check          is the key working? (prints the account name and when the key runs out)

Order: Christmas books first between Nov 15 and Dec 25, then by POP in index.html (most popular in the USA first).
After a post: instagram/reels.json gets posted, posted_on, ig_id, ig_link (tools/reels.posted, which also deletes the
download), so the bio-link page /ig/ puts it first. Each run also renews the key and writes instagram/key.json
(when it runs out), which /admin/instagram.html shows.

Needs the secret IG_TOKEN: a long-lived Instagram user token (Meta developer app -> Instagram -> API setup with
Instagram login -> Generate token) with instagram_business_basic and instagram_business_content_publish.
The Reel's video goes up straight from the GitHub release "reels" (resumable upload), so no public video link is needed.
Link stickers can't be added through the API: Stories with a link stay a phone job.
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reels                         # noqa: E402

ROOT = reels.ROOT
IGG = "https://graph.instagram.com/v23.0"     # keys from Instagram login / Unified login (start with "IG")
FBG = "https://graph.facebook.com/v23.0"      # keys from Facebook login (start with "EAA")


def fb_key():
    return tok().startswith("EAA")


class _G:
    def __radd__(self, other):
        return (FBG if fb_key() else IGG) + other

    def __add__(self, other):
        return (FBG if fb_key() else IGG) + other


G = _G()
KEY_FILE = os.path.join(ROOT, "instagram", "key.json")


def tok():
    t = os.environ.get("IG_TOKEN", "").strip()
    if not t:
        sys.exit("No IG_TOKEN secret yet: see the steps on /admin/instagram.html (Automatic posting).")
    return t


def call(method, url, params=None, data=None, headers=None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise SystemExit("Instagram said %s: %s" % (e.code, body[:600]))


ACCOUNT = "boringassbooks"   # the only account this may ever post to (the key also reaches Kevin's other accounts)


def me():
    """The Instagram account to post to, checked by name: refuses anything that isn't @boringassbooks."""
    m = _me()
    name = m.get("username") or call("GET", G + "/" + m["user_id"], {"fields": "username", "access_token": tok()}).get("username")
    if name != ACCOUNT:
        sys.exit("Refusing: the key points at @%s, not @%s. Nothing posted." % (name, ACCOUNT))
    m["username"] = name
    return m


def _me():
    """The Instagram account id. A Facebook key reaches it through the Facebook Page it is linked to."""
    if not fb_key():
        return call("GET", G + "/me", {"fields": "user_id,username", "access_token": tok()})
    fixed = os.environ.get("IG_USER_ID", "").strip()
    if not fixed:   # instagram/account.json {"id": "...", "username": "boringassbooks"}: the account id is not a secret
        try:
            fixed = str(json.load(open(os.path.join(ROOT, "instagram", "account.json"))).get("id") or "")
        except (OSError, ValueError):
            fixed = ""
    if fixed:
        return {"user_id": fixed}
    # The key's own grants name the Instagram account it may post to (works with only instagram_* permissions).
    dbg = call("GET", G + "/debug_token", {"input_token": tok(), "access_token": tok()}).get("data", {})
    for g in dbg.get("granular_scopes", []):
        if g.get("scope") in ("instagram_content_publish", "instagram_basic") and g.get("target_ids"):
            for t in g["target_ids"]:
                u = call("GET", G + "/" + t, {"fields": "username", "access_token": tok()})
                if u.get("username") == ACCOUNT:
                    return {"user_id": t, "username": ACCOUNT}
    try:
        pages = call("GET", G + "/me/accounts", {"fields": "name,instagram_business_account{id,username}", "access_token": tok()})
    except SystemExit as e:
        sys.exit("The key is fine but can't list Pages (%s). Put the Instagram account id in instagram/account.json." % e)
    igs = [p["instagram_business_account"] for p in pages.get("data", []) if p.get("instagram_business_account")]
    want = [a for a in igs if a.get("username") == ACCOUNT]   # never fall back to another account
    if not want:
        sys.exit("No Instagram account found through the key's Pages. Put the Instagram account id in instagram/account.json.")
    return {"user_id": want[0]["id"], "username": want[0].get("username")}


def renew():
    """Long-lived keys last 60 days; renewing (allowed once the key is a day old) pushes that back to 60."""
    if fb_key():   # Facebook keys can't be renewed without the app secret; note when it was last seen working
        me()
        json.dump({"checked": time.strftime("%Y-%m-%d %H:%M"), "kind": "facebook"}, open(KEY_FILE, "w"), indent=1)
        return
    try:
        r = call("GET", "https://graph.instagram.com/refresh_access_token",
                 {"grant_type": "ig_refresh_token", "access_token": tok()})
    except SystemExit as e:
        print("could not renew the key:", e)
        return
    ends = (datetime.datetime.utcnow() + datetime.timedelta(seconds=int(r.get("expires_in", 0)))).strftime("%Y-%m-%d")
    same = r.get("access_token") == tok()
    info = {"checked": time.strftime("%Y-%m-%d %H:%M"), "runs_out": ends, "same_key": same}
    if not same:
        print("::warning::Instagram gave a new key. It runs out %s; paste it as the IG_TOKEN secret before then." % ends)
    json.dump(info, open(KEY_FILE, "w"), indent=1)
    print("key runs out", ends)


def order(d):
    h = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    pop = json.loads(re.search(r"const POP=(\[.*?\]);\n", h, re.S).group(1))
    books = json.loads(re.search(r"const BOOKS=(\[.*?\]);\n", h, re.S).group(1))
    tags = {b["t"]: b.get("tags") or [] for b in books}
    today = datetime.date.today()
    season = (today.month == 11 and today.day >= 15) or (today.month == 12 and today.day <= 25)
    rank = {t: i for i, t in enumerate(pop)}
    todo = [s for s, v in d.items() if not v.get("posted_on") and v.get("download")]
    return sorted(todo, key=lambda s: (not (season and "Christmas" in tags.get(d[s]["t"], [])),
                                       rank.get(d[s]["t"], 9999), d[s]["t"]))


def post(slug):
    d = reels.load()
    v = d[slug]
    uid = me()["user_id"]
    # 1. a container for the Reel: upload the video ourselves (resumable); if Instagram refuses the upload,
    #    let it fetch the video from the release's direct (signed) download link instead
    base = {"media_type": "REELS", "caption": v["caption"], "share_to_feed": "true", "access_token": tok()}
    vid = urllib.request.urlopen(v["download"], timeout=300).read()
    try:
        c = call("POST", G + "/%s/media" % uid, dict(base, upload_type="resumable"))
        cid = c["id"]
        print("container", cid, "uploading", len(vid), "bytes", flush=True)
        call("POST", c["uri"], data=vid, headers={"Authorization": "OAuth " + tok(), "offset": "0",
                                                  "file_size": str(len(vid)), "Content-Type": "application/octet-stream"})
    except SystemExit as e:
        print("upload refused (%s); trying the video link instead" % e, flush=True)
        with urllib.request.urlopen(v["download"], timeout=60) as r:
            direct = r.geturl()            # GitHub redirects to a signed link that works for 30 minutes
        cid = call("POST", G + "/%s/media" % uid, dict(base, video_url=direct))["id"]
        print("container", cid, "from link", flush=True)
    # 2. wait for Instagram to finish processing it
    for _ in range(60):
        st = call("GET", G + "/" + cid, {"fields": "status_code,status", "access_token": tok()})
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise SystemExit("Instagram could not process %s: %s" % (slug, st))
        time.sleep(10)
    else:
        raise SystemExit("Instagram was still processing %s after 10 minutes" % slug)
    # 3. publish
    m = call("POST", G + "/%s/media_publish" % uid, {"creation_id": cid, "access_token": tok()})
    link = call("GET", G + "/" + m["id"], {"fields": "permalink", "access_token": tok()}).get("permalink", "")
    reels.posted(slug)
    d = reels.load()
    d[slug]["ig_id"], d[slug]["ig_link"] = m["id"], link
    reels.save(d)
    print("posted", slug, link, flush=True)


def merge(ours_file):
    """Put this run's posts (from a saved copy of reels.json) into the newest reels.json."""
    ours, d = json.load(open(ours_file, encoding="utf-8")), reels.load()
    for s, v in ours.items():
        if v.get("ig_id") and s in d and d[s].get("ig_id") != v["ig_id"]:
            for k in ("posted", "posted_on", "ig_id", "ig_link"):
                d[s][k] = v.get(k)
            d[s].pop("download", None)
    reels.save(d)


def main():
    a = sys.argv[1:] or ["next"]
    if a[0] == "merge":
        merge(a[1]); return
    if a[0] == "check":
        if fb_key():   # say what the key can see (no secrets), to help when it reaches no account
            d = call("GET", G + "/debug_token", {"input_token": tok(), "access_token": tok()}).get("data", {})
            print("key type:", d.get("type"), "| valid:", d.get("is_valid"), "| app:", d.get("application"),
                  "| expires:", d.get("expires_at"), "| scopes:", d.get("scopes"))
            for g in d.get("granular_scopes", []):
                print("  grant", g.get("scope"), "->", g.get("target_ids"))
            try:
                pg = call("GET", G + "/me/accounts", {"fields": "name,instagram_business_account{id,username}", "access_token": tok()})
                for p in pg.get("data", []):
                    print("  page", p.get("name"), "->", p.get("instagram_business_account"))
            except SystemExit as e:
                print("  pages:", e)
        print(me()); renew(); return
    renew()
    if a[0] == "book":
        post(reels.shorts.find(reels.load(), " ".join(a[1:])))
        return
    n = int(a[1]) if len(a) > 1 else 1
    for s in order(reels.load())[:n]:
        post(s)


if __name__ == "__main__":
    main()
