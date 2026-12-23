#!/usr/bin/env python3
"""Make the cover art listed in covers/new.txt with OpenAI's image API, on a schedule.

Why (Kevin, 2026-12-23): art was meant to come from his ChatGPT scheduled task, which reads
covers/new.txt, but it arrived late or not at all (nothing on 12-22 or 12-23). This does the
same job inside GitHub, every night right after the daily suggestions, so Working on and
Suggested books get their art without waiting on ChatGPT.

For each "SAVE AS: covers/inbox/<slug>.png" entry in covers/new.txt whose file isn't there yet:
  - builds the prompt from the entry (Kevin's cover rules header, book, scene). When the entry
    links the book's text (covers/texts/<slug>.txt) instead of giving a scene, the opening of
    that text goes into the prompt, so the scene and people's looks come from the book itself.
  - asks the image API for one 1024x1536 picture and saves it as covers/inbox/<slug>.png.
The "Apply new covers" workflow then puts art in place for books on the site; art for suggested
books waits in the inbox, as ChatGPT's did.

Needs the repository secret OPENAI_API_KEY. Without it this prints a note and does nothing.
Optional repository variables: COVER_MODELS (comma list tried in order, default below),
COVER_QUALITY (low / medium / high, default medium), COVER_MAX (covers per run, default 12).

python3 tools/make_cover_art.py            make what's missing
python3 tools/make_cover_art.py --dry-run  print what it would make, with prompt lengths
"""
import base64, io, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COV = ROOT / 'covers'
RAW = 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/'
MODELS = [m.strip() for m in (os.environ.get('COVER_MODELS') or 'gpt-image-2,gpt-image-1.5,gpt-image-1').split(',') if m.strip()]
QUALITY = os.environ.get('COVER_QUALITY') or 'medium'
MAX = int(os.environ.get('COVER_MAX') or 12)
EXCERPT = 14000      # characters of the book's opening put in the prompt


def entries():
    """(slug, prompt text) for every cover in covers/new.txt."""
    s = (COV / 'new.txt').read_text(encoding='utf-8')
    out = []
    for m in re.finditer(r'^SAVE AS: covers/inbox/([a-z0-9-]+)\.png\n(.*?)(?=\n--- |\n\nPART |\Z)', s, re.S | re.M):
        out.append((m.group(1), m.group(2).strip()))
    return out


def with_text(prompt, size):
    """Swap the "Book text: <url>" line for the opening of the text itself."""
    m = re.search(r'^Book text[^\n]*?(https://\S+/covers/texts/([a-z0-9-]+)\.txt)\s*$', prompt, re.M)
    if not m:
        return prompt
    f = COV / 'texts' / (m.group(2) + '.txt')
    if not f.exists():
        return prompt.replace(m.group(0), '').strip()
    t = f.read_text(encoding='utf-8', errors='ignore')
    t = t.split('=' * 70, 1)[-1].strip()          # drop the file's own header line
    t = t[:size].rsplit('\n\n', 1)[0] if len(t) > size else t
    return prompt.replace(m.group(0), "The opening of the book's own text follows. Choose ONE calm, "
                          "specific moment from it and draw the people and places exactly as it describes "
                          "them:\n<<<\n" + t + '\n>>>')


def generate(prompt, key):
    last = None
    for model in MODELS:
        body = json.dumps({'model': model, 'prompt': prompt, 'size': '1024x1536',
                           'quality': QUALITY, 'n': 1}).encode()
        for attempt in range(3):
            req = urllib.request.Request('https://api.openai.com/v1/images/generations', data=body,
                                         headers={'Authorization': 'Bearer ' + key,
                                                  'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    d = json.loads(r.read())['data'][0]
                if d.get('b64_json'):
                    return base64.b64decode(d['b64_json']), model
                with urllib.request.urlopen(d['url'], timeout=120) as r:
                    return r.read(), model
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors='ignore')[:400]
                last = model + ': HTTP ' + str(e.code) + ' ' + msg
                print('  ', last)
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(20 * (attempt + 1))
                    continue
                if e.code == 400 and ('length' in msg or 'too long' in msg or 'maximum' in msg):
                    raise ValueError('prompt too long')
                break          # model not available on this account, or refused: try the next model
            except Exception as e:
                last = model + ': ' + str(e)
                print('  ', last)
                time.sleep(10)
    raise RuntimeError(last or 'no model worked')


def to_png(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert('RGB')
    if im.size != (1024, 1536):
        im = im.resize((1024, 1536), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, 'PNG')
    return b.getvalue()


def main():
    dry = '--dry-run' in sys.argv
    key = os.environ.get('OPENAI_API_KEY', '').strip()
    todo = [(s, p) for s, p in entries() if not any((COV / 'inbox' / (s + e)).exists() for e in ('.png', '.jpg', '.jpeg', '.webp'))]
    print(len(todo), 'cover(s) listed in covers/new.txt without art')
    if not todo:
        return
    if not key and not dry:
        print('::notice::OPENAI_API_KEY is not set, so no cover art was made. Add it under Settings > Secrets and variables > Actions.')
        return
    made, failed = [], []
    for slug, p in todo[:MAX]:
        prompt = with_text(p, EXCERPT)
        print(slug, len(prompt), 'characters of prompt')
        if dry:
            continue
        try:
            try:
                data, model = generate(prompt, key)
            except ValueError:
                data, model = generate(with_text(p, 4000), key)
            (COV / 'inbox' / (slug + '.png')).write_bytes(to_png(data))
            print('  saved covers/inbox/' + slug + '.png with', model)
            made.append(slug)
        except Exception as e:
            print('::warning::no art for', slug + ':', e)
            failed.append(slug)
    print('MADE:', ' '.join(made))
    if failed and not made:
        sys.exit(1)


if __name__ == '__main__':
    main()
