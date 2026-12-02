#!/usr/bin/env python3
"""Append the next ~5 pages (~1500 words) of Frankenstein as quiet female narration.
State lives in /home/claude/frank: state.json, chunks/chunk_NNN.flac. Output: frankenstein-sleep-full.mp3
Run:  python3 /home/claude/frank/make_next.py
"""
import os, re, sys, json, glob, subprocess, urllib.request, multiprocessing as mp
from pathlib import Path

COVER_URL = 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/books/frankenstein/Frankenstein-cover-with-words.jpg'
D = '/home/claude/frank'
os.chdir(D)
os.makedirs('chunks', exist_ok=True)
SR = 24000
TXT_URL = 'https://raw.githubusercontent.com/GITenberg/Frankenstein_84/master/84-0.txt'
REL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
TARGET_WORDS = 1500


def cover_file():
    """Always embed the most recent cover art from the repo (resized to 600x900)."""
    from PIL import Image
    urllib.request.urlretrieve(COVER_URL, 'cover_raw.jpg')
    im = Image.open('cover_raw.jpg').convert('RGB'); im.thumbnail((600, 900))
    im.save('cover.jpg', quality=88)
    return 'cover.jpg'


def fetch(url, dest):
    if not os.path.exists(dest) or os.path.getsize(dest) < 1000:
        urllib.request.urlretrieve(url, dest)


def paragraphs():
    fetch(TXT_URL, 'book.txt')
    t = open('book.txt', encoding='utf-8-sig').read()
    body = t[t.index('START OF'):]
    starts = [m.start() for m in re.finditer(r'Letter 1\n', body)]
    body = body[starts[-1]:]
    body = body[body.index('St. Petersburgh'):]
    end = body.find('End of the Project Gutenberg')
    if end == -1:
        end = body.find('END OF THE PROJECT GUTENBERG')
    if end != -1:
        body = body[:end]
    ps = [re.sub(r'\s+', ' ', p).strip() for p in body.split('\n\n')]
    ps = [p.replace('_', '').replace('—', ', ') for p in ps if p.strip()]
    out = []
    for p in ps:
        m = re.fullmatch(r'(Letter|Chapter) (\d+)', p)
        if m:
            p = f'{m.group(1)} {m.group(2)}.'
        out.append(p)
    return out


def load_state():
    if os.path.exists('state.json'):
        return json.load(open('state.json'))
    return {'next_para': 0, 'chunks': 0}


def worker(shard, n, items, outdir):
    import numpy as np, soundfile as sf, onnxruntime as ort
    from kokoro_onnx import Kokoro
    so = ort.SessionOptions(); so.intra_op_num_threads = 1
    k = Kokoro.from_session(ort.InferenceSession('kokoro.onnx', sess_options=so,
                            providers=['CPUExecutionProvider']), 'voices.bin')
    for i, (pi, s) in enumerate(items):
        f = f'{outdir}/{i:04d}_{pi}.wav'
        if i % n != shard or os.path.exists(f):
            continue
        a, _ = k.create(s, voice='af_nicole', speed=0.92, lang='en-us')
        sf.write(f, a, SR)
        print(shard, i, len(items), flush=True)


def main():
    import numpy as np, soundfile as sf
    fetch(REL + 'kokoro-v1.0.int8.onnx', 'kokoro.onnx')
    fetch(REL + 'voices-v1.0.bin', 'voices.bin')
    st = load_state()
    ps = paragraphs()
    if st['next_para'] >= len(ps):
        print('BOOK COMPLETE'); return
    chunk, words, i = [], 0, st['next_para']
    if st['chunks'] == 0:
        chunk = ['Frankenstein, by Mary Shelley.', 'Letter one. To Mrs. Saville, England.']
        i = max(i, 1)  # paragraph 0 is the dateline, skipped like in the first sample
    while i < len(ps) and (words < TARGET_WORDS):
        chunk.append(ps[i]); words += len(ps[i].split()); i += 1
    # finish on a paragraph boundary
    items = []
    for pi, p in enumerate(chunk):
        for s in re.split(r'(?<=[.;?!:])\s+', p):
            if s.strip():
                items.append((pi, s))
    outdir = f'seg_{st["chunks"]:03d}'
    os.makedirs(outdir, exist_ok=True)
    procs = [mp.Process(target=worker, args=(s, 2, items, outdir)) for s in range(2)]
    [p.start() for p in procs]; [p.join() for p in procs]
    sil = lambda s: np.zeros(int(SR * s), dtype=np.float32)
    out, prev = [sil(2 if st['chunks'] == 0 else 1)], None
    for n, (pi, s) in enumerate(items):
        a, _ = sf.read(f'{outdir}/{n:04d}_{pi}.wav', dtype='float32')
        if prev is not None:
            out.append(sil(1.2 if pi != prev else 0.4))
        out.append(a); prev = pi
    out.append(sil(2))
    y = np.concatenate(out)
    y = y / max(abs(y).max(), 1e-6) * 0.3
    sf.write(f'chunks/chunk_{st["chunks"]:03d}.flac', y, SR)
    st['chunks'] += 1
    st['next_para'] = i
    json.dump(st, open('state.json', 'w'))
    # combine every chunk into one file
    files = sorted(glob.glob('chunks/chunk_*.flac'))
    open('list.txt', 'w').write(''.join(f"file '{D}/{f}'\n" for f in files))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'list.txt',
                    '-i', cover_file(), '-map', '0:a', '-map', '1:v', '-c:v', 'copy',
                    '-disposition:v:0', 'attached_pic', '-metadata:s:v:0', 'comment=Cover (front)',
                    '-af', 'lowpass=f=6500,highpass=f=70', '-b:a', '96k',
                    '-metadata', 'title=Frankenstein (sleep reading)', '-metadata', 'artist=Mary Shelley', '-metadata', 'album=Boring Ass Books',
                    'frankenstein-sleep-full.mp3'], check=True)
    print('DONE chunks=%d next_para=%d of %d' % (st['chunks'], st['next_para'], len(ps)))


if __name__ == '__main__':
    main()
