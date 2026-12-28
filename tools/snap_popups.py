#!/usr/bin/env python3
"""Copy each book's popup from the home page:  python3 tools/snap_popups.py   (run from the repo root)

Kevin (2026-12-17): the book page at /books/<slug>/ (the one link previews and Google read) should look
like the book's popup on the home page (/#book/<slug>) and change whenever the popup changes.
So instead of redrawing the popup by hand, this opens the real home page in a headless Chrome, opens
every book's popup with the site's own openBook(), and saves what it shows into
tools/popup-snapshots.json. tools/make_share.py then builds each book page from that copy, styled
with the home page's own stylesheet. Since 2026-12-28 people stay on that page too (no jump to
/#book/<slug>); its buttons open the player, reader and menus on the home page.

The "Book share previews" Action runs this before make_share.py, so any change to index.html
(or the daily run, when a book's audio arrives) refreshes the copies. Needs:
  pip install playwright   and Chrome (GitHub's ubuntu runners have it), or `playwright install chromium`.
If it can't run, make_share.py keeps using the last saved copies.
"""
import functools, http.server, json, os, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tools', 'popup-snapshots.json')

GRAB = """async () => {
  const out = {};
  await adaptFor(BOOKS[0]);  // load the Amazon "Other adaptations" list once, so each popup can add it
  await storeInfo();  // and whether the book bundle is on sale, so its card lands too
  for (let i = 0; i < BOOKS.length; i++) {
    const b = BOOKS[i];
    try {
      openBook(i, null, true);
      await new Promise(r => setTimeout(r, 0));  // let the adaptations section land
      out[slug(b.t)] = document.getElementById('dbody').innerHTML;
    } catch (e) { console.log('popup failed: ' + b.t + ': ' + e); }
    try { dlg.close(); } catch (e) {}
  }
  return out;
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    from playwright.sync_api import sync_playwright
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            try:
                br = p.chromium.launch(channel='chrome')
            except Exception:
                br = p.chromium.launch()
            pg = br.new_page(viewport={'width': 1280, 'height': 900})
            pg.goto(f'http://127.0.0.1:{srv.server_port}/')
            # The audio list arrives after the page loads; the popups depend on it.
            pg.wait_for_function("typeof audioLoaded !== 'undefined' && audioLoaded", timeout=60000)
            snaps = pg.evaluate(GRAB)
            br.close()
    finally:
        srv.shutdown()
    if not snaps:
        sys.exit('no popups captured')
    text = json.dumps(dict(sorted(snaps.items())), ensure_ascii=False, indent=0) + '\n'
    old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    if text != old:
        open(OUT, 'w', encoding='utf-8').write(text)
        print(f'updated {os.path.relpath(OUT, ROOT)} ({len(snaps)} popups)')
    else:
        print(f'{len(snaps)} popups, no change')


if __name__ == '__main__':
    main()
