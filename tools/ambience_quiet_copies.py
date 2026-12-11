#!/usr/bin/env python3
"""Write the iPhone Hush (_s) and Whisper (_w) copies of background sounds from the main NAME.mp3 already
in audio/ambience, without re-synthesizing. Used once (2026-12-11) when those two levels were added; from
then on make_ambience.py --variants writes them along with the other copies.
Usage: python3 tools/ambience_quiet_copies.py [track ...]   (needs ffmpeg, numpy, scipy)"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ambience as ma

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio', 'ambience')
levels = json.load(open(ma.LEVELS))
names = sys.argv[1:] or list(ma.TRACKS)
for name in names:
    x = ma.decode(os.path.join(DIR, name + '.mp3'))
    ma.N = len(x)                         # seam_check compares against the file's own length (180 s or 900 s)
    for suf, key, kbps in ma.VARIANTS:
        if key not in ('s', 'w'):
            continue
        path = os.path.join(DIR, name + suf + '.mp3')
        got, g = ma.write_levelled(x, path, levels[name][key], kbps)
        ratio = ma.seam_check(path, x * g)
        print('wrote %s (%.0f s, %.1f LUFS, seam %.2fx)' % (os.path.basename(path), len(x) / ma.SR, got, ratio), flush=True)
