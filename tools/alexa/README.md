# Boring Books on Alexa

Listeners say **"Alexa, open boring books"** and then **"play Frankenstein"**, or say it all at once:
**"Alexa, ask boring books to play Frankenstein."** The book plays chapter after chapter with its
background sound mixed in, the same sound as its YouTube video. Alexa remembers where each listener
stopped in each book. Pause, resume, next, previous and Alexa's own sleep timer all work.

How it fits together:

- **Endpoint:** `POST https://media.boringassbooks.com/alexa`, in the media Worker (`tools/media-worker/worker.js`).
  It checks Amazon's signature on every request, reads the book list from the site (index.html `BOOKS` plus
  `audio-state/index.json`, so new books show up by themselves), and keeps each listener's place in the
  bucket under `alexa-users/`.
- **Audio:** `alexa/<slug>/<NNN>.mp3` in the bucket, made by `tools/make_alexa_audio.py` (workflow
  "Alexa audio", every 3 hours, only new chapters). Until a chapter has its Alexa copy, the skill plays
  the plain narration.
- **Interaction model:** `interaction-model.json` (spoken name "boring books").
- **Icons:** `icon-108.png` and `icon-512.png` (the site icon).

## Kevin's one-time setup (about 30 minutes)

1. **Upload secret for the mixing job.** GitHub repo > Settings > Secrets and variables > Actions >
   New repository secret. Name `BAB_UPLOAD_SECRET`, value: the same text as `upload.key` in a farm folder.
2. **Redeploy the media Worker** (`bab-media-gate`) in Cloudflare with the new `tools/media-worker/worker.js`,
   the usual way. Then run Actions > "Alexa audio" > Run workflow once (or wait for the next 3-hour run).
3. **Make an Amazon developer account** at https://developer.amazon.com (sign in with your Amazon account).
4. **Create the skill:** https://developer.amazon.com/alexa/console/ask > Create Skill.
   - Name: Boring Ass Books (if Amazon objects to the name, use Boring Books). Locale: English (US).
   - Type of experience: Other. Model: **Custom**. Hosting: **Provide your own**. Template: Start from scratch.
5. **Build tab:**
   - Interaction Model > JSON Editor: paste all of `interaction-model.json`, then Save and Build Skill.
   - Interfaces: turn on **Audio Player**, Save.
   - Endpoint: HTTPS, Default Region `https://media.boringassbooks.com/alexa`, and pick
     "My development endpoint has a certificate from a trusted certificate authority". Save.
   - Copy the Skill ID shown at the top of the Endpoint page (starts `amzn1.ask.skill.`).
6. **Optional but good:** in Cloudflare, Worker `bab-media-gate` > Settings > Variables, add a plain
   variable `ALEXA_SKILL_ID` with that Skill ID, so only your skill can use the endpoint.
7. **Test:** Test tab > set "Skill testing is enabled in" to Development. Your own Echo devices (same Amazon
   account) can now use it: "Alexa, open boring books."
8. **Distribution tab** (the store page), then Certification > Submit. Review usually takes a few days.

## Store listing (paste into the Distribution tab)

- **Public name:** Boring Ass Books
- **One sentence description:** Classic books read slowly, with a quiet background sound, to help you fall asleep.
- **Detailed description:**

  Can't sleep? Let a boring book do the work.

  Boring Ass Books reads classic literature slowly and calmly, with a soft background sound like rain,
  a crackling fire or a fan mixed in underneath. Frankenstein, Moby-Dick, Walden, Sherlock Holmes,
  Winnie-the-Pooh and close to a hundred more, with new books added all the time.

  Say "Alexa, open boring books" and name a book, or say "surprise me." The book plays chapter after
  chapter, and Alexa remembers where you stopped, so tomorrow night you can say "continue" and pick up
  right where you drifted off.

  Pair it with Alexa's sleep timer: "Alexa, set a sleep timer for thirty minutes."

  Read along, print a copy, or get the paperback at boringassbooks.com.

- **What's new:** First release.
- **Example phrases:**
  1. Alexa, open boring books
  2. Alexa, ask boring books to play Frankenstein
  3. Alexa, ask boring books to surprise me
- **Small and large icons:** `icon-108.png`, `icon-512.png`
- **Category:** Health & Fitness (or Novelty & Humor)
- **Keywords:** sleep, bedtime, audiobook, classic books, sleep stories, insomnia, rain sounds, relax
- **Privacy & Compliance:** no purchases, no personal information collected, not directed to children
  under 13, no advertising. Export compliance: check the box.
- **Testing instructions (for Amazon's reviewers):** No account needed. Say "open boring books", then
  "play Frankenstein". Use pause, resume, next and previous while it plays. "What books do you have" lists
  a few titles. Audio is served from media.boringassbooks.com.

## Notes

- Amazon doesn't allow ads or unrequested "visit our site" lines in what Alexa says. The site is mentioned
  only when someone asks what books there are, on the card in the Alexa app ("Read along at ..."), and on
  the store page.
- Selling ebooks inside the skill would have to go through Amazon's in-skill purchasing. Selling stays on the site.
- Amazon's own skill hosting (Alexa-hosted) stopped taking new skills on 2026-12-08, which is why the
  endpoint lives in the Cloudflare Worker.
