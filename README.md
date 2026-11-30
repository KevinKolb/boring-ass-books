# Boring Ass Books

A storefront for public domain books, ebooks and audiobooks. Dark, sleepy, nighttime theme.

- `index.html`: the whole site (single page, no build step). Shows 5 starter titles with paperback, ebook and audiobook options and a cart. Checkout is a prototype and charges nothing.
- `library/`: every product file in one folder, named by title (e.g. `Frankenstein.pdf`). The file extension says what it is: `.pdf` or `.epub` for books and ebooks, `.mp3` for audiobooks. `library/Frankenstein.pdf` is the free 201-page PDF built from the Project Gutenberg text.
- `tools/make_next_audio.py`: appends the next ~5 pages of *Frankenstein* as quiet female narration (Kokoro TTS) and rebuilds one combined MP3. Run on a schedule; state is kept in `state.json` and `chunks/`.
- `tools/build_pdf.py`: builds the PDF from the Gutenberg text (reportlab).

## Starter titles (all public domain)
Pride and Prejudice, Frankenstein, Dracula, Moby-Dick, The Strange Case of Dr Jekyll and Mr Hyde. Source texts: Project Gutenberg.

## Host it
Enable GitHub Pages on the main branch (root) and the site is live.
