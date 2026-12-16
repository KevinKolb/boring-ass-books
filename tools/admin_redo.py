"""Redo a step for one book, from the BAB Dashboard (workflow "Admin redo").

  python tools/admin_redo.py audio <book>   record the whole book again from the start. The old
                                            sections keep playing until each is replaced; the video
                                            is then made again too.
  python tools/admin_redo.py video <book>   make the YouTube video again (a farm picks it up). If the
                                            old one is on YouTube, the page asks you to delete it later.
Edits audio-state/index.json, books/<book>/audio/progress.json and youtube/videos.json in this checkout;
the workflow commits and pushes them.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(rel, default):
    f = os.path.join(ROOT, rel)
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else default


def save(rel, d, indent=1, sort=False):
    """Same format the farms write (audio_sync.wjson), so a redo only changes what it means to."""
    with open(os.path.join(ROOT, rel), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(dict(sorted(d.items())) if sort else d, fh, indent=indent)


def video(slug):
    d = load('youtube/videos.json', {})
    v = d.get(slug)
    if not v:
        print(f'{slug} has no video yet; a farm makes one when the audio is complete.'); return
    v['remake'] = True
    if v.get('uploaded') or v.get('old_on_youtube'):
        v['old_on_youtube'] = True
    save('youtube/videos.json', d, sort=True)
    print('video will be made again:', slug)


def audio(slug):
    ix = load('audio-state/index.json', {})
    if slug not in ix:
        sys.exit(f'{slug} has no audio yet.')
    ix[slug]['note'] = 'Being recorded again from the start. One more chapter is added every 12 hours.'
    ix[slug]['redo'] = True
    ix[slug].pop('ahead', None)                  # sections recorded ahead belong to the old recording
    save('audio-state/index.json', ix)
    pf = f'books/{slug}/audio/progress.json'
    save(pf, {'next_para': 0, 'chunks': 0}, indent=None)
    print('audio will be recorded again:', slug)
    video(slug)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('audio', 'video'):
        sys.exit(__doc__)
    slug = sys.argv[2].strip().lower()
    if not os.path.isdir(os.path.join(ROOT, 'books', slug)):
        sys.exit(f'No book folder books/{slug}/')
    {'audio': audio, 'video': video}[sys.argv[1]](slug)
