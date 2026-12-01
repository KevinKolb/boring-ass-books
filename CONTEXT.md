# Boring Ass Books: context and standing decisions

This repo is the single source of truth. The site is served by GitHub Pages at https://boringassbooks.com (domain bought on Cloudflare 2026-11-30, `CNAME` in repo root). Work happens in this repo only, not in any claude.ai artifact.

## What it is
An online shop and sleep-friendly library of public domain books, ebooks and audiobooks. Nighttime theme (stars, moon). Tagline: "Now you can fall asleep to them all over again." Everything is currently free direct download; selling printed copies (and possibly EPUB and audio separately) comes later.

## Where things live
- `index.html`: the whole site, single page, no build step. `BOOKS` array lists every title.
- `library/`: product files named by title; the extension says the type (`.pdf`, `.epub`, `.mp3`).
- `read/<slug>.json`: book text used by the in-browser reader and the audio scripts.
- `assets/`: covers and hero art. `audio/ambience/`: looping sleep sounds (rain etc.) chosen in the player, with a sleep timer.
- `kdp/`: Amazon KDP paperback, hardcover and Kindle files (Frankenstein first).
- `tools/`: build scripts (`build_books.py` for PDF/EPUB, `make_book_audio.py` and `make_next_audio.py` for narration, `audio_sync.py` for publishing audio progress).
- `audio-state/`: written by the audiobook automation. `index.json` tells the site which books have audio and where it is hosted.

## Rules the owner has set
- Every PDF/ebook front page reads "This public domain work is brought to you by BoringAssBooks.com". Do not put "Boring Ass Books" in running page footers; use the chapter name or book title there.
- Front matter order: cover, Boring Ass Books page, title page, then the book.
- Show readers what each option is, not file formats. Popup options: Read, Listen, Print at home, Order a printed copy ("Download PDF" is an accepted label). Home page buttons by intent: Read now / Read later / Listen now / Listen later, with Buy options under "Read later". Whole home card opens the book popup; open book is reflected in the URL.
- One EPUB per book, used for both the site download and Amazon Kindle.
- Paper option will offer Hardcover and Paperback buttons linking to Amazon KDP (coming soon until live).
- Always embed the most recent cover art inside every MP3, including automated ones.
- Narration: Kokoro `af_nicole`, speed 0.92 (gentler but steadier than the original), quiet female voice.
- Audio is AI-generated; say so. YouTube channel: https://www.youtube.com/@boringbooks (linked in header and from each audio section). Wanted: audiobooks as YouTube videos (cover on screen, optional low thunderstorm ambience).
- Still undecided: whether to require login or newsletter signup before download, and a password gate.

## Audiobook automation
Scheduled task "Audiobook Creation" runs every 12 hours. Each run narrates about 5 pages of one book, starting with a starter section for every book, then a round robin on the book with fewest sections.

Each run starts in an empty sandbox, so progress is kept in GitHub:
- Release `audio` holds `<slug>.mp3` (the full audiobook so far) and `<slug>-progress.tar.gz` (state.json and chunks).
- `python3 tools/audio_sync.py pull <slug> <workdir>` restores progress before a run; `... push <slug> <workdir> <mp3> <next_para> <total>` publishes after it.
- `audio-state/index.json` is committed to `main`; the site reads it on load.
- Frankenstein's first section is committed directly as `library/Frankenstein.mp3`. The automation does not yet have its saved progress, so the first Frankenstein run after this change starts over unless its chunks are uploaded.

Requirement: the scheduled task's environment must have push access to this repo. If `audio_sync.py push` fails, the run must say so plainly and still send the MP3 to the owner.

## Contacts and accounts
Project Google account: boringassbooks@gmail.com.
