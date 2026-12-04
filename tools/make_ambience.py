#!/usr/bin/env python3
"""Synthesize seamless-looping sleep ambience beds (rain, thunder, waves, fire...) with numpy/scipy.
Usage: python3 tools/make_ambience.py OUT_DIR [track ...]   (needs ffmpeg for mp3 encoding)
Every track is LOOP seconds long and loops with no audible seam (the tail is crossfaded into the head)."""
import sys, os, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, lfilter

SR = 44100
LOOP = 180            # seconds per loop
XF = 6                # crossfade seconds used to make the loop seamless
N = LOOP * SR
M = (LOOP + XF) * SR  # generate a little extra, fold the tail onto the head
rng = np.random.default_rng(7)

def noise(n=M, color='white'):
    w = rng.standard_normal(n)
    if color == 'white': return w
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
    spec = np.fft.rfft(w)
    spec = spec / (f ** (0.5 if color == 'pink' else 1.0))   # pink: 1/sqrt(f) amplitude, brown: 1/f
    out = np.fft.irfft(spec, n)
    return out / out.std()

def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, fc, order=2): return sosfilt(butter(order, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, order=2): return sosfilt(butter(order, fc, 'high', fs=SR, output='sos'), x)

def slow(period, depth=1.0, n=M, seed=None):
    """Smooth random modulation in [1-depth, 1], correlation time ~ period seconds."""
    r = np.random.default_rng(seed) if seed is not None else rng
    k = max(2, int(n / (period * SR)) + 2)
    pts = r.random(k)
    x = np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
    return 1 - depth * (1 - x)

def impulses(rate, n=M, amp_spread=1.0):
    """Poisson impulse train, rate per second, random amplitudes."""
    a = np.zeros(n)
    idx = np.nonzero(rng.random(n) < rate / SR)[0]
    a[idx] = rng.random(len(idx)) ** (1 + amp_spread)
    return a

def stereo(make):
    return np.stack([make(), make()], axis=1)

def seamless(x):
    """Fold the extra tail onto the head with an equal-power crossfade -> perfectly loopable."""
    x = np.asarray(x)
    xf = XF * SR
    t = np.linspace(0, np.pi / 2, xf)[:, None]
    out = x[:N].copy()
    out[:xf] = out[:xf] * np.sin(t) + x[N:N + xf] * np.cos(t)
    return out

# ---------------------------------------------------------------- tracks
def rain_bed(bright=1.0, low=0.5, drops=0.0):
    def one():
        w = noise(color='white')
        body = bp(w, 700, 7500 * bright) * 0.9 + bp(noise(color='pink'), 120, 700) * low
        hiss = hp(noise(), 6000, 1) * 0.12 * bright
        x = (body + hiss) * slow(9, 0.18)
        if drops:
            d = impulses(drops * 40)
            x = x + bp(d * 6, 2500, 6500) * 0.5
        return x
    return stereo(one)

def rain_gentle(): return rain_bed(bright=0.85, low=0.35, drops=0.4)
def rain_heavy(): return rain_bed(bright=1.0, low=1.1, drops=0.9)

def rain_tin_roof():
    def one():
        base = bp(noise(), 1500, 6500) * 0.5 * slow(11, 0.15)
        hits = impulses(260, amp_spread=1.5)
        ring = bp(hits * 40, 2800, 3600, 3) + bp(hits * 30, 1100, 1500, 3) * 0.6
        return base + ring + lp(noise(color='brown'), 300) * 0.25
    return stereo(one)

def thunderstorm():
    rain = rain_heavy() * 0.9
    out = rain.copy()
    t = np.arange(M) / SR
    for chan in range(2):
        rumble = np.zeros(M)
        for start in (14, 47, 83, 121, 158):
            s = start + rng.uniform(-3, 3)
            length = rng.uniform(7, 12)
            idx = (t >= s) & (t < s + length)
            tt = t[idx] - s
            env = (1 - np.exp(-tt * 2.5)) * np.exp(-tt / rng.uniform(2.2, 3.4))
            env *= 0.6 + 0.4 * slow(0.7, 1.0, n=len(tt))
            rumble[idx] += env * lp(noise(len(tt), 'brown'), rng.uniform(90, 160), 3)
        out[:, chan] += rumble / (np.abs(rumble).max() + 1e-9) * 3.5
    return out

def ocean():
    def one():
        n = M
        swell = slow(5.5, 1.0, seed=int(rng.integers(1e6))) ** 1.8
        hissy = hp(noise(color='pink'), 400, 1) * 0.5
        body = lp(noise(color='pink'), 900, 2)
        x = body * (0.3 + 0.9 * swell) + hissy * swell ** 1.4
        return x + lp(noise(color='brown'), 200) * 0.5
    return stereo(one)

def wind():
    def one():
        cut = slow(7, 1.0, seed=int(rng.integers(1e6)))
        x = noise(color='pink')
        lo, hi = bp(x, 150, 500, 2), bp(x, 500, 1600, 2)
        out = lo * (0.5 + 0.4 * cut) + hi * (cut ** 2.2) * 1.3
        return out * slow(13, 0.6)
    return stereo(one)

def fireplace():
    def one():
        bed = lp(noise(color='brown'), 500, 2) * 0.6 + bp(noise(color='pink'), 300, 1500) * 0.07 * slow(3, 0.8)
        cr = impulses(55, amp_spread=2.5)
        cr = lfilter([1], [1, -0.985], cr)          # short decaying tick tails
        crackle = hp(bp(cr * 9, 1500, 9000), 1000, 1) * 0.5
        pops = impulses(1.6, amp_spread=0.5)
        pops = bp(lfilter([1], [1, -0.995], pops) * 12, 200, 1800, 2) * 1.2
        return bed + crackle + pops
    return stereo(one)

def crickets():
    def one():
        out = np.zeros(M)
        t = np.arange(M) / SR
        for _ in range(7):
            f = rng.uniform(4200, 5400)
            pulse = rng.uniform(26, 36)                       # chirps per second
            chirp_every = rng.uniform(0.9, 1.6)
            phase = rng.uniform(0, 1)
            gate = (((t / chirp_every + phase) % 1) < rng.uniform(0.35, 0.55)).astype(float)
            gate = lp(gate, 12, 1)
            trill = (np.sin(2 * np.pi * pulse * t + rng.uniform(0, 6)) > 0.2).astype(float)
            trill = lp(trill, 160, 1)
            out += np.sin(2 * np.pi * f * t) * gate * trill * rng.uniform(0.08, 0.22) * slow(15, 0.8)
        return out * 1.0 + lp(noise(color='pink'), 700) * 0.12 + bp(noise(), 2000, 6000) * 0.02
    return stereo(one)

def brown_noise():
    return stereo(lambda: hp(lp(noise(color='brown'), 1800, 1), 45, 2) + lp(noise(color='pink'), 2500, 1) * 0.35)

def deep_drone():
    """Warm sleep pad. Frequencies/LFOs sit on exact multiples of 1/LOOP so it loops perfectly."""
    t = np.arange(M) / SR
    def snap(f): return round(f * LOOP) / LOOP
    out = np.zeros((M, 2))
    for ch in range(2):
        for f0, a in ((55, 1.0), (82.5, 0.6), (110, 0.5), (165, 0.25), (220, 0.12)):
            for det in (-0.35, 0.0, 0.4):
                f = snap(f0 + det * (1 if ch == 0 else -1))
                lfo = 0.6 + 0.4 * np.sin(2 * np.pi * snap(rng.uniform(0.02, 0.07)) * t + rng.uniform(0, 6.28))
                out[:, ch] += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * a * lfo * 0.15
        out[:, ch] += lp(noise(color='brown'), 250) * 0.05
    return out

def outerspace():
    """Spaceship cruising through deep space: soft engine rumble, air-handler hush, faint console blips and slow cold pads."""
    t = np.arange(M) / SR
    def snap(f): return round(f * LOOP) / LOOP
    def one(ch):
        x = lp(noise(color='brown'), 140) * 0.9 * slow(14, 0.25)                       # engine rumble
        x += np.sin(2 * np.pi * snap(41 + 0.3 * ch) * t) * 0.35 * (0.8 + 0.2 * np.sin(2 * np.pi * snap(0.11) * t + ch))  # core hum
        x += np.sin(2 * np.pi * snap(82.2 + 0.4 * ch) * t) * 0.12
        x += bp(noise(color='pink'), 200, 1400) * 0.07 * slow(18, 0.5)                   # ventilation hush
        for f0, a in ((660, 0.020), (990, 0.012), (1320, 0.008)):                        # cold shimmering pad
            for det in (-0.6, 0.5):
                f = snap(f0 + det * (1 if ch == 0 else -1))
                lfo = 0.5 + 0.5 * np.sin(2 * np.pi * snap(rng.uniform(0.02, 0.05)) * t + rng.uniform(0, 6.28))
                x += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * a * lfo
        # sparse soft console blips and slow sweeps
        for _ in range(int(LOOP / 7)):
            at = int(rng.uniform(0, LOOP) * SR); kind = rng.random()
            if kind < 0.7:
                f = rng.choice([880, 1175, 1568, 1760, 2349]); dur = rng.uniform(0.07, 0.16); n = int(dur * SR)
                env = np.sin(np.pi * np.arange(n) / n) ** 2
                tone = np.sin(2 * np.pi * f * np.arange(n) / SR) * env * rng.uniform(0.012, 0.03)
                for rep in range(rng.integers(1, 3)):
                    o = at + rep * int(0.22 * SR)
                    if o + n < M: x[o:o + n] += tone
            else:
                dur = rng.uniform(2.5, 5); n = int(dur * SR); env = np.sin(np.pi * np.arange(n) / n) ** 2
                f = np.linspace(rng.uniform(300, 500), rng.uniform(700, 1100), n)
                if at + n < M: x[at:at + n] += np.sin(2 * np.pi * np.cumsum(f) / SR) * env * 0.02
        return x
    return np.stack([one(0), one(1)], axis=1)


def fan():
    """Box fan on low: steady airy whoosh, a soft motor hum and a faint blade flutter."""
    t = np.arange(M) / SR
    def snap(f): return round(f * LOOP) / LOOP
    def one(ch):
        air = lp(noise(color='pink'), 2200, 2) * 0.8 + bp(noise(), 300, 1200) * 0.15
        flutter = 1 + 0.06 * np.sin(2 * np.pi * snap(14.2 + 0.1 * ch) * t)          # blade pass
        hum = np.sin(2 * np.pi * snap(60) * t) * 0.05 + np.sin(2 * np.pi * snap(120) * t) * 0.025
        return air * flutter * slow(20, 0.06) + hum + hp(lp(noise(color='brown'), 120), 35, 2) * 0.3
    return np.stack([one(0), one(1)], axis=1)

def creek():
    """Small stream over stones: a bed of water noise plus lots of tiny bubbling resonances."""
    def one():
        bed = bp(noise(color='pink'), 250, 3500) * 0.5 * slow(4, 0.25)
        out = bed + lp(noise(color='brown'), 250) * 0.25
        # bubbles: short sine blips with a rising pitch, the sound of water dripping and gurgling
        n_b = int(LOOP * 30)
        for _ in range(n_b):
            at = int(rng.uniform(0, LOOP + XF - 0.1) * SR)
            dur = rng.uniform(0.012, 0.05); k = int(dur * SR)
            f0 = rng.uniform(350, 1400); f = f0 * (1 + np.linspace(0, rng.uniform(0.3, 1.2), k))
            env = np.exp(-np.arange(k) / (k / 4)) * (1 - np.exp(-np.arange(k) / 30))
            if at + k < M: out[at:at + k] += np.sin(2 * np.pi * np.cumsum(f) / SR) * env * rng.uniform(0.05, 0.25)
        return out
    return stereo(one)

def night_train():
    """Sleeper car at night: deep rolling rumble, gentle sway, and a soft clack-clack over each rail joint."""
    t = np.arange(M) / SR
    def one(ch):
        rumble = hp(lp(noise(color='brown'), 160, 3), 35, 2) * 1.0 * (0.85 + 0.15 * np.sin(2 * np.pi * (1 / 9) * t + ch))
        body = bp(noise(color='pink'), 120, 600) * 0.25 * slow(6, 0.3)
        clacks = np.zeros(M)
        period = LOOP / 95                                               # one rail joint every ~1.9 s (divides the loop)
        for k in range(int((LOOP + XF) / period)):
            for off in (0.0, 0.13, 1.05, 1.18):                           # two axles per joint pair
                at = max(0, int((k * period + off + rng.uniform(-0.01, 0.01)) * SR))
                n = int(0.09 * SR)
                if at + n < M:
                    env = np.exp(-np.arange(n) / (0.018 * SR))
                    clacks[at:at + n] += env * rng.uniform(0.7, 1.0)
        clack = bp(lfilter([1], [1, -0.97], clacks), 80, 900, 2) * 0.12
        return rumble + body + clack
    return np.stack([one(0), one(1)], axis=1)

def cat_purr():
    """A cat purring on the bed: a ~26 Hz buzzy rumble that swells with each slow breath."""
    t = np.arange(M) / SR
    def one(ch):
        breath_p = 2.6
        ph = (t / breath_p) % 1
        breath = np.where(ph < 0.45, np.sin(np.pi * ph / 0.45), 0.55 * np.sin(np.pi * (ph - 0.45) / 0.55)) ** 1.5
        pulses = (np.sin(2 * np.pi * 26 * t) > 0.6).astype(float)
        pulses = lp(pulses, 300, 2)
        purr = bp(noise(color='pink') * pulses, 60, 900, 2) * breath
        return purr * 1.2 + lp(noise(color='brown'), 200) * 0.05
    return np.stack([one(0), one(1)], axis=1)

TRACKS = dict(rain_gentle=rain_gentle, rain_heavy=rain_heavy, rain_tin_roof=rain_tin_roof, thunderstorm=thunderstorm,
              ocean_waves=ocean, wind=wind, fireplace=fireplace, night_crickets=crickets,
              brown_noise=brown_noise, deep_drone=deep_drone, outerspace=outerspace,
              fan=fan, creek=creek, night_train=night_train, cat_purr=cat_purr)

def lufs(x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
    r = subprocess.run(['ffmpeg', '-nostats', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'],
                       input=pcm, capture_output=True)
    return float(r.stderr.decode().split('Integrated loudness:')[-1].split('I:')[1].split('LUFS')[0])

def finish(x, target_lufs=-28.0, peak_db=-1.5):
    """Loop-fold, then level every bed to the same perceived loudness (quiet enough to sit under narration)."""
    x = seamless(x)
    x = x - x.mean(axis=0)
    peak = 10 ** (peak_db / 20)
    x = x / np.abs(x).max() * 0.5
    for _ in range(3):
        x = x * 10 ** ((target_lufs - lufs(np.tanh(x / peak) * peak)) / 20)
    return np.tanh(x / peak) * peak

def write_mp3(x, path):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-codec:a', 'libmp3lame', '-b:a', '112k', path], input=pcm, check=True)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    names = sys.argv[2:] or list(TRACKS)
    for name in names:
        x = finish(TRACKS[name]())
        write_mp3(x, os.path.join(out, name + '.mp3'))
        print('wrote', name)
