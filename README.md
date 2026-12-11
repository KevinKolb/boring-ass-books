# Boring Ass Books

https://boringassbooks.com

Now you can fall asleep to them all over again. Free classic books. Modern dark "night sky" homepage with live search and format filters. Everything here is public domain and free to download.

- `index.html`: the whole site (single page, no build step). Search by title, author or mood; every book can be read in the browser, downloaded as an ebook or PDF, and some have audio.
- `books/<slug>/`: one folder per book with all its files: cover, thumbnail, hero, reader text (`read.json`), `<Title>.pdf/.epub/.mp3`, `kdp/` and `audio/`.
- `assets/`: site icons and logo.
- `tools/build_books.py`: builds the PDF and EPUB for every title from public domain plain text.
- `tools/make_next_audio.py`: appends the next ~5 pages of Frankenstein as quiet female narration (Kokoro TTS).
- `robots.txt` welcomes search engines (except /admin/ and /get/) and points to `sitemap.xml`; `llms.txt` describes the site for AI assistants. Both, and /books/, are written by `tools/make_seo.py`.

## Titles
Pride and Prejudice, Frankenstein, Dracula, Moby-Dick, The Strange Case of Dr Jekyll and Mr Hyde, Walden, Wuthering Heights, Peter Pan, Great Expectations, The Picture of Dorian Gray, The Wonderful Wizard of Oz, Carmilla, The Time Machine, Alice’s Adventures in Wonderland, The Wind in the Willows, The Secret Garden, Grimms’ Fairy Tales, The Adventures of Sherlock Holmes, A Christmas Carol, Treasure Island, The Great Gatsby, Winnie-the-Pooh, Tarzan of the Apes, The Adventures of Tom Sawyer, Adventures of Huckleberry Finn, Meditations, Don Quixote, Around the World in 80 Days, The Count of Monte Cristo, Crime and Punishment, War and Peace, Gulliver’s Travels, Les Misérables, The Scarlet Letter, Heidi, Anne of Green Gables, Jane Eyre, Robinson Crusoe, The Jungle Book, The Autobiography of Benjamin Franklin, The Science of Getting Rich, The Art of War, The Prince, The Art of Public Speaking, The Interpretation of Dreams, The Crowd. Audio is AI-generated; only the first part of Frankenstein is recorded so far.

## Add a book
Add the plain text to a source folder, add an entry in `tools/build_books.py` and in the `BOOKS` list in `index.html`, run the build, and drop the files in `books/<slug>/`.

**Share preview.** Every book gets a share card (`books/<slug>/share.jpg`, 1200 x 630) and a share page (`https://boringassbooks.com/books/<slug>/`) whose link preview shows that card, then opens the book. The "Book share previews" GitHub Action makes them automatically when a book lands on `main`; to make them by hand run `python3 tools/make_share.py` (`--check` reports anything missing). The book popup's Share button hands out the share page link.

**Rate it for sleep.** Every new book must also be placed in the `FEAT` list in `index.html` (the default "Featured" sort: best for sleep first, worst last). Slot it by how slow, gentle and calm it is, then run `python3 tools/check_featured.py`, which fails if any book is unrated.
