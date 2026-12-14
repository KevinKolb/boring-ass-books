# Boring Ass Books: context and standing decisions

This repo is the single source of truth. The site is served by GitHub Pages at https://boringassbooks.com (domain bought on Cloudflare 2026-11-30, `CNAME` in repo root). Work happens in this repo only, not in any claude.ai artifact.

## What it is
An online shop and sleep-friendly library of public domain books, ebooks and audiobooks. Nighttime theme (stars, moon). Tagline: "Now you can fall asleep to them all over again." Printed copies are sold through Amazon KDP; selling EPUB and audio separately may come later.

## Where things live
- `index.html`: the whole site, single page, no build step. `BOOKS` array lists every title.
- `books/<slug>/`: everything for one book (slug = lowercase title, non-alphanumerics to `-`): `<Title>-cover-with-words.jpg` (the cover with title text), `<Title>-thumb.jpg`, `<Title>-gumroad-thumb.jpg` (600x600 Gumroad thumbnail), `hero.webp` (if any), `<Title>-original-art.png` (cover source art), `read.json` (text for the in-browser reader and audio scripts), `<Title>.pdf/.epub/.mp3` (product files named by title), `*-kdp.pdf/.jpg` files (paperback, 6x9 hardcover, Kindle cover), `audio/` (`NNN.mp3` sections and `progress.json`).
- `assets/`: site icons, logo and night hero only. `audio/ambience/`: looping sleep sounds (rain etc.) chosen in the player, with a sleep timer.
- `tools/`: build scripts (`build_books.py` for PDF/EPUB, `make_book_audio.py` and `make_next_audio.py` for narration, `audio_sync.py` for publishing audio progress).
- `audio-state/`: written by the audiobook automation. `index.json` tells the site which books have audio and where it is hosted.

## Share previews (since 2026-12-03)
- Every book has `books/<slug>/share.jpg` (1200 x 630 card: cover on its own art, title, author, year, one-liner, site name, tagline, address) and `books/<slug>/index.html`, a share page at https://boringassbooks.com/books/<slug>/ with that book's og/twitter tags that redirects to `/#book/<slug>`. Hash URLs can't carry per-book previews, so the popup's Share button hands out the share page link.
- Made by `tools/make_share.py` (fonts in `tools/fonts/`). The "Book share previews" GitHub Action reruns it on any push to main touching `index.html` or cover art and commits the results, so new books get theirs automatically. `--check` fails if any are missing.
- Search (2026-12-11, Kevin: help people find the site on Google): `robots.txt` lets everyone in (admin and /get/ pages carry noindex so Google drops them; only the /get/ PDF and EPUB files are blocked) and points to `sitemap.xml`. Book pages and shelf pages (/christmas/ etc.) are real readable pages with schema.org data, not instant redirects; `/books/` lists every published book; `llms.txt` describes the site for AI assistants. `tools/make_seo.py` writes /books/, sitemap.xml and llms.txt (only published books); the "Book share previews" Action runs it, and daily.

## Rules the owner has set
- Every PDF/ebook front page reads "This public domain work is brought to you by BoringAssBooks.com". Do not put "Boring Ass Books" in running page footers; use the chapter name or book title there.
- Front matter order: cover, Boring Ass Books page, title page, then the book.
- Printed books (paperback and hardcover interiors, `tools/make_kdp.py`) carry the Bedtime Edition note on the Boring Ass Books page: "This is the Bedtime Edition of <Title>. Your copy also comes with the whole book read aloud, with soft background sounds and a sleep timer. To listen, go to boringassbooks.com/bedtime and enter the code <CODE>." One code per book (a secondary character) in `tools/bedtime_codes.json`; a new book needs a code there before its print files are built.
- The sold eBook PDF and EPUB carry the same note on its own page right after the Boring Ass Books page (EPUB: `tools/epub_lib.py`; PDF: `tools/build_books.py`; existing files: `tools/add_bedtime_ebooks.py`). Codes are created automatically for new books (`tools/bedtime_codes.py`).
- Publish only with audio (2026-12-05): a book is not listed on the site until it has at least one chapter of audio. Every new `BOOKS` entry in `index.html` gets `"needsAudio":true`; the site hides it until `audio-state/index.json` lists a section for it, then it appears on its own (the farm records books with no sections first). Leave the flag in place; it does nothing once audio exists.
- Publish only with Kevin's cover (2026-12-05): a book can be fully set up (text, PDF/EPUB, reader, audio) on a placeholder cover, but it is not listed until Kevin provides its cover art (never use AI-generated art from Claude). Give the `BOOKS` entry `"needsCover":true` while it is on a placeholder, and remove that flag in the same change that installs Kevin's cover. A book goes live only when it has both a chapter of audio and Kevin's cover.
- Show readers what each option is, not file formats. Popup options: Read, Listen, Print at home, Order a printed copy ("Download PDF" is an accepted label). Home page buttons by intent: Read now / Read later / Listen now / Listen later, with Buy options under "Read later". Whole home card opens the book popup; open book is reflected in the URL.
- One EPUB per book, used for both the site download and Amazon Kindle.
- Amazon links: any plain Amazon link the owner gives is converted to an affiliate link before it goes in `buy.*` in `index.html`: `https://www.amazon.com/dp/<ASIN>?tag=thegamebureau-20` (a link that already carries a tag is used as given).
- Paper option will offer Hardcover and Paperback buttons linking to Amazon KDP (coming soon until live).
- Always embed the most recent cover art inside every MP3, including automated ones.
- Narration: Kokoro `af_nicole`, speed 1.0 (raised from 0.92 on 2026-12-01 to pick up the pace), quiet female voice. No pause after Mr., Mrs., Dr. and similar.
- Audio is AI-generated; say so. YouTube channel: https://www.youtube.com/@boringbooks (linked in header and from each audio section). Wanted: audiobooks as YouTube videos (cover on screen, optional low thunderstorm ambience).
- Still undecided: whether to require login or newsletter signup before download, and a password gate.

## Audiobook automation
Scheduled task "Audiobook Creation" runs every 12 hours. Each run narrates about 5 pages of one book, starting with a starter section for every book, then a round robin on the book with fewest sections.

Each run starts in an empty sandbox, so progress lives in the repo (GitHub release uploads are blocked from Claude sessions; plain `git push` works):
- `books/<slug>/audio/NNN.mp3`: one ~16 minute section per run. Sections are never merged, so the repo only grows by the new file.
- `books/<slug>/audio/progress.json`: `{next_para, chunks}`. (Not called `state.json`, which `.gitignore` excludes.)
- `audio-state/index.json`: slug -> list of section files with durations, size, and a progress note. The site reads it on load and its player plays the sections back to back as one timeline.
- Run order: `python3 tools/audio_sync.py pull <slug> <dir>`, then `tools/make_book_audio.py <slug> <cover>`, then `python3 tools/audio_sync.py push <slug> <dir> <section mp3> <next_para> <total>`.
- Frankenstein's first section is `books/frankenstein/Frankenstein.mp3` (listed as part 0); its progress was seeded at paragraph 19. `tools/make_next_audio.py` is retired; every book now uses `make_book_audio.py`.
- Size: a full-length novel is hundreds of MB of audio. Watch total repo size (keep well under a few GB) and favor shorter books first.
- If `audio_sync.py push` fails, the run must say so plainly and still send the section MP3 to the owner.

## Contacts and accounts
Project Google account: boringassbooks@gmail.com.
