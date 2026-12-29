#!/usr/bin/env python3
# usage: make_book.py <slug> <cover_filename>   (works in /home/claude/audiobooks/<slug>)
# Before: python3 audio_sync.py pull <slug> <dir>.  After 'DONE': python3 audio_sync.py push <slug> <dir> <section.mp3> <next_para> <total>
import os, re, sys, json, glob, subprocess, urllib.request, multiprocessing as mp
slug, cover_name = sys.argv[1], sys.argv[2]
RAW = os.environ.get('BAB_RAW', 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/')  # BAB_RAW only for tests
WORK = os.environ.get('BAB_WORK', '/home/claude/audiobooks')   # the local farm sets this to its own folder
WORKERS = max(1, int(os.environ.get('BAB_WORKERS', '2')))      # parallel voice processes (one per CPU core is a good fit)
D = f'{WORK}/{slug}'
os.makedirs(D + '/chunks', exist_ok=True); os.chdir(D)
SR = 24000; 
REL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'

def fetch(url, dest):
    if not os.path.exists(dest) or os.path.getsize(dest) < 1000:
        urllib.request.urlretrieve(url, dest + '.part')   # download beside it, then rename, so a cut-off download is never mistaken for the model
        os.replace(dest + '.part', dest)

def book():
    urllib.request.urlretrieve(RAW + f'books/{slug}/read.json', 'book.json')
    d = json.load(open('book.json', encoding='utf-8'))
    items = []
    for kind, t in d['items']:
        t = re.sub(r'\s+', ' ', t.replace('_', '').replace('—', ', ')).strip()
        if t:
            items.append(('h' if kind == 'h' else 'p', t))
    return d['t'], d['a'], items

def cover_file():
    from PIL import Image
    import unicodedata
    _t = json.load(open('book.json', encoding='utf-8'))['t']
    _n = re.sub(r'[^A-Za-z0-9]+', '-', unicodedata.normalize('NFKD', _t).encode('ascii', 'ignore').decode()).strip('-') + '-cover-with-words.jpg'
    urllib.request.urlretrieve(RAW + f'books/{slug}/{_n}', 'cover_raw.jpg')
    im = Image.open('cover_raw.jpg').convert('RGB'); im.thumbnail((600, 900)); im.save('cover.jpg', quality=88)
    return 'cover.jpg'

# Words the narrator does not say: the voice drops out for a moment and picks up after them. The printed and on-screen
# text keeps them. (Kevin, 2026-12-29: the ship's cat in The Worst Journey in the World.)
SILENT = {'the-worst-journey-in-the-world': r"\bniggers?\b(?:['\u2019]s?)?"}
DROP_OUT = 0.6   # seconds of silence in place of the word

def spoken_pieces(s):
    """The sentence cut at every silent word; None marks a drop out."""
    if slug not in SILENT: return [s]
    out = []
    for i, part in enumerate(re.split(SILENT[slug], s, flags=re.I)):
        if i: out.append(None)
        part = part.strip(' ,') if i else part.strip()
        if re.search(r'\w', part): out.append(part)
    return out

def worker(shard, n, items, outdir):
    import numpy as np, soundfile as sf, onnxruntime as ort
    from kokoro_onnx import Kokoro
    so = ort.SessionOptions(); so.intra_op_num_threads = 1
    k = Kokoro.from_session(ort.InferenceSession(f'{WORK}/kokoro.onnx', sess_options=so,
                            providers=['CPUExecutionProvider']), f'{WORK}/voices.bin')
    for i, (pi, s) in enumerate(items):
        f = f'{outdir}/{i:04d}_{pi}.wav'
        if i % n != shard or os.path.exists(f): continue
        sound = []
        for piece in spoken_pieces(s):
            if piece is None:
                sound.append(np.zeros(int(SR * DROP_OUT), dtype=np.float32)); continue
            try:
                a, _ = k.create(piece, voice='af_nicole', speed=1.0, lang='en-us')
            except ValueError:                     # nothing speakable, e.g. a divider line of dashes or asterisks
                a = np.zeros(int(SR * 0.3), dtype=np.float32)
            sound.append(a)
        sf.write(f, np.concatenate(sound), SR); print(shard, i, len(items), flush=True)


MAX_WORDS = 6000   # safety cap: a chapter longer than this is recorded in more than one run ("continued")
ABBR = r'(?:Mr|Mrs|Ms|Messrs|Mme|Mlle|Dr|St|Prof|Capt|Col|Gen|Lt|Sgt|Sr|Jr|Rev|Hon|Gov|Mt|Mons|Esq)'
# The voice model pauses after any period, even in "Mrs." or "Dec. 11th", so abbreviations are spoken as whole words.
SPOKEN = {'Mr': 'Mister', 'Mrs': 'Missus', 'Ms': 'Miss', 'Messrs': 'Messieurs', 'Mme': 'Madame', 'Mlle': 'Mademoiselle',
          'Mons': 'Monsieur', 'Dr': 'Doctor', 'St': 'Saint', 'Prof': 'Professor', 'Capt': 'Captain', 'Col': 'Colonel',
          'Gen': 'General', 'Lt': 'Lieutenant', 'Sgt': 'Sergeant', 'Rev': 'Reverend', 'Gov': 'Governor', 'Mt': 'Mount',
          'Esq': 'Esquire', 'Jr': 'Junior', 'Sr': 'Senior'}
MONTHS = {'Jan': 'January', 'Feb': 'February', 'Mar': 'March', 'Apr': 'April', 'Jun': 'June', 'Jul': 'July',
          'Aug': 'August', 'Sept': 'September', 'Sep': 'September', 'Oct': 'October', 'Nov': 'November', 'Dec': 'December'}
NOT_A_NAME = {'To', 'Then', 'And', 'But', 'Said', 'Thus', 'Now', 'For', 'Of', 'By', 'With', 'From', 'Yes', 'No', 'Oh', 'Ah',
              'See', 'Compare', 'Hear', 'Dear', 'Mr', 'Messrs', 'Mrs', 'Sir', 'Good', 'Pray', 'Ask', 'Told', 'Asked', 'Called'}
def _monsieur(m):
    # "M. Myriel" is Monsieur; "James M. Barrie" and "B. M. Simon" are initials and are left alone.
    prev = re.search(r'([A-Za-z]+)\.?\s+$', m.string[:m.start()])
    if prev:
        w = prev.group(1)
        if len(w) == 1 or (w[0].isupper() and w not in NOT_A_NAME and not w.isupper()):
            return m.group(0)
    return 'Monsieur'
def speak(t):
    t = re.sub(r'\b(' + '|'.join(SPOKEN) + r')\.(?=\s)', lambda m: SPOKEN[m.group(1)], t)
    t = re.sub(r'\b(' + '|'.join(MONTHS) + r')\.(?=\s+\d)', lambda m: MONTHS[m.group(1)], t)
    t = re.sub(r'(?<![A-Za-z])M\.(?=\s+[A-Z])(?!\s+D\.)', _monsieur, t)
    t = re.sub(r'\bviz\.(?=\s)', 'namely', t)
    t = re.sub(r'\bNo\.(?=\s+\d)', 'Number', t)
    # a run of initials ("J. M. Barrie", "R. M. Renfield"): no pause after each letter
    t = re.sub(r'\b([A-Z])\.(?=\s+[A-Z]\.)', r'\1', t)
    t = re.sub(r'\b([A-Z]) ([A-Z])\.(?=\s+[A-Z][a-z]{2,})', r'\1 \2', t)
    return t

def split_sentences(p):
    """Split at . ; ? ! : but not after Mr. Mrs. Dr. St. and the like, or after a single initial (J. M. Barrie)."""
    out = []
    for part in re.split(r'(?<=[.;?!:])\s+', p):
        if not part.strip(): continue
        if out and (re.search(r'(?:^|[\s"\u201c\u2018(\[])' + ABBR + r'\.$', out[-1]) or re.search(r'(?:^|[\s"\u201c\u2018(\[])[A-HJ-Z]\.$', out[-1])):
            out[-1] += ' ' + part
        else:
            out.append(part)
    return out

def pick_chapter(paras, i, first_chunk, title, author):
    """Return (texts, new_i, label): the rest of the chapter that starts at paragraph i (a whole chapter when i is its heading)."""
    texts, heads = [], []
    start_is_head = i < len(paras) and paras[i][0] == 'h'
    while i < len(paras) and paras[i][0] == 'h':          # one or more consecutive headings (e.g. a volume title, then a chapter title)
        h = paras[i][1].rstrip('.'); heads.append(h); texts.append(h + '.'); i += 1
    if heads:
        label = ', '.join(heads)
    else:
        prev = [t for k, t in paras[:i] if k == 'h']
        label = prev[-1].rstrip('.') if prev else 'Opening'
        if not first_chunk:
            texts.append(label + ', continued.'); label += ' (continued)'
    words = 0
    while i < len(paras) and paras[i][0] == 'p' and words < MAX_WORDS:
        texts.append(paras[i][1]); words += len(paras[i][1].split()); i += 1
    if first_chunk:
        texts.insert(0, f'{title}, by {author}.')
    return texts, i, label

def plan():
    """--plan: print every section still to record, as JSON [[n, first_para, next_para, label], ...], starting from state.json.
    Sections are fixed by where chapters start, so different farms can record different sections at the same time."""
    title, author, paras = book()
    st = json.load(open('state.json')) if os.path.exists('state.json') else {'next_para': 0, 'chunks': 0}
    i, n, out = st['next_para'], st['chunks'], []
    while i < len(paras):
        _, j, label = pick_chapter(paras, i, n == 0, title, author)
        if j <= i: break
        out.append([n, i, j, label]); i, n = j, n + 1
    print(json.dumps({'total': len(paras), 'sections': out}))

def main():
    if '--plan' in sys.argv: return plan()
    import numpy as np, soundfile as sf
    fetch(REL + 'kokoro-v1.0.int8.onnx', f'{WORK}/kokoro.onnx')
    fetch(REL + 'voices-v1.0.bin', f'{WORK}/voices.bin')
    title, author, paras = book()
    st = json.load(open('state.json')) if os.path.exists('state.json') else {'next_para': 0, 'chunks': 0}
    if st['next_para'] >= len(paras):
        print('BOOK COMPLETE'); return
    chunk, i, label = pick_chapter(paras, st['next_para'], st['chunks'] == 0, title, author)
    items = []
    for pi, p in enumerate(chunk):
        for s in split_sentences(speak(p)):
            items.append((pi, s))
    open('section_label.txt', 'w', encoding='utf-8').write(label)
    print('CHAPTER:', label, '| words:', sum(len(t.split()) for t in chunk), flush=True)
    outdir = f'seg_{st["chunks"]:03d}'; os.makedirs(outdir, exist_ok=True)
    procs = [mp.Process(target=worker, args=(s, WORKERS, items, outdir)) for s in range(WORKERS)]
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
        '-metadata', f'title={title}: {label}', '-metadata', f'artist={author}',
        '-metadata', 'album=Boring Ass Books', '-metadata', f'track={n + 1}', outname], check=True)
    print('DONE chunks=%d next_para=%d of %d chapter=%s' % (st['chunks'], st['next_para'], len(paras), label))
if __name__ == '__main__': main()
