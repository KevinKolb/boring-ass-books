# Boring Ass Books

A storefront for public domain books, ebooks and audiobooks. Dark, sleepy, nighttime theme.

- `index.html`: the whole site (single page, no build step). Shows 5 starter titles with paperback, ebook and audiobook options and a cart. Checkout is a prototype and charges nothing.
- `books/`: paperback and PDF files. `books/frankenstein.pdf` is the free 201-page PDF of *Frankenstein* built from the Project Gutenberg text (public domain).
- `ebooks/` and `audiobooks/`: homes for ebook and audiobook files as they're added.
- `tools/make_next_audio.py`: appends the next ~5 pages of *Frankenstein* as quiet female narration (Kokoro TTS) and rebuilds one combined MP3. Run on a schedule; state is kept in `state.json` and `chunks/`.
- `tools/build_pdf.py`: builds the PDF from the Gutenberg text (reportlab).

## Starter titles (all public domain)
Pride and Prejudice, Frankenstein, Dracula, Moby-Dick, The Strange Case of Dr Jekyll and Mr Hyde. Source texts: Project Gutenberg.

## Host it
Enable GitHub Pages on the main branch (root) and the site is live.
