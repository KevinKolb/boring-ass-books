# Boring Ass Books

https://boringassbooks.com

Now you can fall asleep to them all over again. Free classic books. Modern dark "night sky" homepage with live search and format filters. Everything here is public domain and free to download.

- `index.html`: the whole site (single page, no build step). Search by title, author or mood; every book can be read in the browser, downloaded as an ebook or PDF, and some have audio.
- `assets/`: images such as book covers (`frankenstein-cover.jpg`).
- `library/`: all product files in one folder, named by title. The extension says what it is: `.pdf`, `.epub` (ebook), `.mp3` (audiobook).
- `tools/build_books.py`: builds the PDF and EPUB for every title from public domain plain text.
- `tools/make_next_audio.py`: appends the next ~5 pages of Frankenstein as quiet female narration (Kokoro TTS).
- `robots.txt` and a `noindex` tag ask search engines not to list the site.

## Titles
Pride and Prejudice, Frankenstein, Dracula, Moby-Dick, The Strange Case of Dr Jekyll and Mr Hyde, Walden, Wuthering Heights, Peter Pan, Great Expectations, The Picture of Dorian Gray, The Wonderful Wizard of Oz, Carmilla, The Time Machine, Alice’s Adventures in Wonderland, The Wind in the Willows, The Secret Garden, Grimms’ Fairy Tales, The Adventures of Sherlock Holmes, A Christmas Carol, Treasure Island, The Great Gatsby, Winnie-the-Pooh, Tarzan of the Apes, The Adventures of Tom Sawyer, Adventures of Huckleberry Finn, Meditations, Don Quixote, Around the World in 80 Days, The Count of Monte Cristo, Crime and Punishment, War and Peace, Gulliver’s Travels, Les Misérables, The Scarlet Letter. Audio is AI-generated; only the first part of Frankenstein is recorded so far.

## Add a book
Add the plain text to a source folder, add an entry in `tools/build_books.py` and in the `BOOKS` list in `index.html`, run the build, and drop the files in `library/`.
