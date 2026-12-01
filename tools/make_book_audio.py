#!/usr/bin/env python3
# usage: make_book.py <slug> <cover_filename>   (works in /home/claude/audiobooks/<slug>)
# Before: python3 audio_sync.py pull <slug> <dir>.  After 'DONE': python3 audio_sync.py push <slug> <dir> <section.mp3> <next_para> <total>
import os, re, sys, json, glob, subprocess, urllib.request, multiprocessing as mp
slug, cover_name = sys.argv[1], sys.argv[2]
RAW = 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/'
D = f'/home/claude/audiobooks/{slug}'
os.makedirs(D + '/chunks', exist_ok=True); os.chdir(D)
SR = 24000; TARGET_WORDS = 1500
REL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'

def fetch(url, dest):
    if not os.path.exists(dest) or os.path.getsize(dest) < 1000:
        urllib.request.urlretrieve(url, dest)

def book():
    urllib.request.urlretrieve(RAW + f'read/{slug}.json', 'book.json')
    d = json.load(open('book.json', encoding='utf-8'))
    items = []
    for kind, t in d['items']:
        t = re.sub(r'\s+', ' ', t.replace('_', '').replace('—', ', ')).strip()
        if t:
            items.append(('h' if kind == 'h' else 'p', t))
    return d['t'], d['a'], items

def cover_file():
    from PIL import Image
    urllib.request.urlretrieve(RAW + 'assets/' + cover_name, 'cover_raw.jpg')
    im = Image.open('cover_raw.jpg').convert('RGB'); im.thumbnail((600, 900)); im.save('cover.jpg', quality=88)
    return 'cover.jpg'

def worker(shard, n, items, outdir):
    import soundfile as sf, onnxruntime as ort
    from kokoro_onnx import Kokoro
    so = ort.SessionOptions(); so.intra_op_num_threads = 1
    k = Kokoro.from_session(ort.InferenceSession('/home/claude/audiobooks/kokoro.onnx', sess_options=so,
                            providers=['CPUExecutionProvider']), '/home/claude/audiobooks/voices.bin')
    for i, (pi, s) in enumerate(items):
        f = f'{outdir}/{i:04d}_{pi}.wav'
        if i % n != shard or os.path.exists(f): continue
        a, _ = k.create(s, voice='af_nicole', speed=0.92, lang='en-us')
        sf.write(f, a, SR); print(shard, i, len(items), flush=True)

def main():
    import numpy as np, soundfile as sf
    fetch(REL + 'kokoro-v1.0.int8.onnx', '/home/claude/audiobooks/kokoro.onnx')
    fetch(REL + 'voices-v1.0.bin', '/home/claude/audiobooks/voices.bin')
    title, author, paras = book()
    st = json.load(open('state.json')) if os.path.exists('state.json') else {'next_para': 0, 'chunks': 0}
    if st['next_para'] >= len(paras):
        print('BOOK COMPLETE'); return
    chunk, words, i = [], 0, st['next_para']
    if st['chunks'] == 0:
        chunk = [f'{title}, by {author}.']
    while i < len(paras) and words < TARGET_WORDS:
        kind, t = paras[i]
        chunk.append(t if kind == 'p' else t.rstrip('.') + '.'); words += len(t.split()); i += 1
    items = []
    for pi, p in enumerate(chunk):
        for s in re.split(r'(?<=[.;?!:])\s+', p):
            if s.strip(): items.append((pi, s))
    outdir = f'seg_{st["chunks"]:03d}'; os.makedirs(outdir, exist_ok=True)
    procs = [mp.Process(target=worker, args=(s, 2, items, outdir)) for s in range(2)]
    [p.start() for p in procs]; [p.join() for p in procs]
    sil = lambda s: np.zeros(int(SR * s), dtype=np.float32)
    out, prev = [sil(2 if st['chunks'] == 0 else 1)], None
    for n, (pi, s) in enumerate(items):
        a, _ = sf.read(f'{outdir}/{n:04d}_{pi}.wav', dtype='float32')
        if prev is not None: out.append(sil(1.2 if pi != prev else 0.4))
        out.append(a); prev = pi
    out.append(sil(2))
    y = np.concatenate(out); y = y / max(abs(y).max(), 1e-6) * 0.3
    sf.write(f'chunks/chunk_{st["chunks"]:03d}.flac', y, SR)
    st['chunks'] += 1; st['next_para'] = i; json.dump(st, open('state.json', 'w'))
    n = st['chunks'] - 1
    outname = f'{slug}-section-{n:03d}.mp3'  # just this run's ~16 min section; earlier sections are in the repo
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'chunks/chunk_{n:03d}.flac',
        '-i', cover_file(), '-map', '0:a', '-map', '1:v', '-c:v', 'copy', '-disposition:v:0', 'attached_pic',
        '-metadata:s:v:0', 'comment=Cover (front)', '-af', 'lowpass=f=6500,highpass=f=70', '-b:a', '96k',
        '-metadata', f'title={title} (sleep reading, part {n + 1})', '-metadata', f'artist={author}',
        '-metadata', 'album=Boring Ass Books', '-metadata', f'track={n + 1}', outname], check=True)
    print('DONE chunks=%d next_para=%d of %d' % (st['chunks'], st['next_para'], len(paras)))
if __name__ == '__main__': main()
