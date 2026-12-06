BOOK FARM (Windows)

Setup, once per computer:
  1. Put this folder anywhere with plenty of room, for example C:\bab-farm
  2. Double-click setup.bat. If it installs programs, close it and run it again.
  3. Sign in to GitHub when asked. The last line should say OK.

Run:
  Double-click run.bat and leave the window open. It records one chapter at a time, publishes it to the site, and picks the next book. Closing the window stops it; the half-finished chapter resumes next time.

Many computers at once: do the same on each. They never record the same book at the same time.

See what every book has and who is working on what: double-click status.bat.

If a computer died mid-chapter, its book frees up by itself after 12 hours. To free it now: venv\Scripts\python.exe repo\tools\farm.py --release-all

Updates: the farm updates its own scripts from the repo; nothing to reinstall.
To bring every .bat file on a computer up to date (run.bat too), close run.bat and double-click setup.bat; it pulls the latest versions.

Live view of all computers (refreshes every 30 seconds): double-click watch.bat.

One time only, on ONE computer: double-click migrate.bat to move the existing audio into the bucket.
The upload secret goes in a file named upload.key in this folder (setup.bat asks for it).

WORK ON ONE BOOK ONLY (book.bat)
  Double-click book.bat. It lists every book with a number; type the number and press Enter.
  This computer then records only that book, chapter after chapter, until it is finished.
  The whole time it holds the book's claim, so every other farm sees it as "being recorded" and skips it.
  Closing the window or pressing Ctrl+C releases the book so the others can take it again.
  If another computer is already on that book, it waits and tries again every 10 minutes.
  From a command window you can also type:  book.bat moby-dick   (or the book's number:  book.bat 12)

YOUTUBE VIDEOS
  Before recording more chapters, run.bat and book.bat first make the YouTube video for every finished book
  that has no video yet, one at a time. Only complete books get one, and no two farms make the same book.
  The video is saved on that computer in the farm folder: videos\<book>\  (the .mp4, a .txt with the title,
  description, chapter times and tags to paste, and <Book-Title>.jpg thumbnail). Books over 11.5 hours come out in parts.
  status.bat shows which computer has each book's video.
  A copy of each video (and its thumbnail) is also put online as a temporary GitHub download, so it can be
  uploaded to YouTube from a phone or anywhere: the stats page (admin/audio.html) links it under Upload to YouTube.
  After the video is on YouTube, run the "YouTube video uploaded" workflow in GitHub Actions with the book name:
  it marks it uploaded and deletes the temporary copy. Videos over 2 GB stay on the computer only. Each video gets a random background sound at medium volume, under the voice.
  The whole video is set to YouTube's standard loudness, so ads don't jump out louder than the book.
  To stop a computer making videos, set BAB_VIDEOS=0 before starting run.bat.
