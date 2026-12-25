#!/usr/bin/env python3
"""Synthesize seamless-looping sleep ambience beds (rain, thunder, waves, fire...) with numpy/scipy.
Usage: python3 tools/make_ambience.py OUT_DIR [track ...] [--loop SECONDS] [--variants]   (needs ffmpeg)
Every track is LOOP seconds long (default 900 = 15 minutes) and loops with no audible seam: the
generator makes XF seconds extra and crossfades that tail into the head, so the last sample flows
straight into the first. Each written file is decoded back and checked for exact length and a clean seam.
--variants also writes NAME_m.mp3, NAME_q.mp3, NAME_s.mp3 and NAME_w.mp3, the pre-attenuated
Medium/Low/Soft/Faint copies (_m/_q/_s/_w) the site player uses on iPhone/iPad (where web volume control is ignored).
Loudness: each file is levelled to the value in tools/ambience_levels.json (measured from the original
3-minute tracks), so longer loops sound exactly as loud as the ones they replace."""
import sys, os, json, subprocess, tempfile
import numpy as np
from scipy.signal import butter, sosfilt, lfilter, fftconvolve

SR = 44100
LOOP = 900            # seconds per loop (15 minutes; the first tracks were 180)
if '--loop' in sys.argv:
    i = sys.argv.index('--loop'); LOOP = int(sys.argv[i + 1]); del sys.argv[i:i + 2]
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
    # Thunder about every 25-50 s at irregular times (the 3-minute loop had five fixed claps), each a
    # different strength so no single clap stands out as "that one again".
    starts, s = [], rng.uniform(10, 18)
    while s < LOOP - 6:
        starts.append(s); s += rng.uniform(25, 50)
    for chan in range(2):
        rumble = np.zeros(M)
        for start in starts:
            s = start + rng.uniform(-3, 3)
            length = rng.uniform(7, 12)
            idx = (t >= s) & (t < s + length)
            tt = t[idx] - s
            env = (1 - np.exp(-tt * 2.5)) * np.exp(-tt / rng.uniform(2.2, 3.4)) * rng.uniform(0.55, 1.0)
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
    """A log fire heard from an armchair: a low, breathing flame rumble, crackles that come in little flurries
    with quiet stretches between, and now and then a woody log pop that sets off a scatter of small snaps.
    (The first version was an even stream of identical ticks, which sounded like static or light rain.)"""
    r = np.random.default_rng(41)
    fire = np.zeros((M, 2))

    def put(at, sig, pan):
        """Add one sound at sample `at`, placed left (0) to right (1)."""
        sig = sig[:max(0, M - at)]
        fire[at:at + len(sig), 0] += sig * np.cos(pan * np.pi / 2)
        fire[at:at + len(sig), 1] += sig * np.sin(pan * np.pi / 2)

    def snap(f, ms, amp):
        """One crackle: a tiny burst of noise ringing at the pitch of the splitting wood."""
        k = int(SR * ms / 1000 * 7)
        tt = np.arange(k) / SR
        ring = np.sin(2 * np.pi * f * tt + r.uniform(0, 6.28)) + 0.6 * np.sin(2 * np.pi * f * r.uniform(1.4, 1.9) * tt)
        grain = np.convolve(r.standard_normal(k), np.ones(4) / 2, 'same')      # softened so it ticks, not hisses
        return (ring * 0.5 + grain * 0.7) * np.exp(-tt / (ms / 1000)) * (1 - np.exp(-tt / 0.0002)) * amp

    def pop(amp):
        """A log pop: a dull wooden knock under a sharper crack."""
        k = int(SR * 0.16); tt = np.arange(k) / SR
        f = r.uniform(170, 380)
        knock = np.sin(2 * np.pi * f * (tt - 0.25 * tt ** 2)) * np.exp(-tt / r.uniform(0.012, 0.028)) * (1 - np.exp(-tt / 0.0008))
        knock += 0.4 * np.sin(2 * np.pi * f * 2.3 * tt) * np.exp(-tt / 0.009)
        crack = snap(r.uniform(900, 2000), r.uniform(2.5, 5), 0.6)
        knock[:len(crack)] += crack[:k]
        return knock * amp

    # Crackles: flurries at random times, each a fast start that thins out, over a sparse trickle of single ticks.
    mood = slow(20, 0.75, seed=43)                                    # the fire is livelier at some times than others
    events, s = [], 0.0
    while s < LOOP + XF - 1:
        s += r.exponential(0.9) / mood[min(M - 1, int(s * SR))]
        centre, size = r.uniform(0.25, 0.75), 1 + r.geometric(0.16)
        at = s
        for _ in range(size):
            events.append((at, min(0.32, 0.045 * (1 + r.pareto(1.8))), centre + r.uniform(-0.12, 0.12)))
            at += r.exponential(0.055) + 0.004
    for s in r.uniform(0, LOOP + XF - 1, int((LOOP + XF) * 2.5)):
        events.append((s, r.uniform(0.02, 0.06), r.uniform(0.15, 0.85)))
    # Log pops every 6 to 22 seconds, most with a scatter of snaps right after.
    s = r.uniform(3, 8)
    while s < LOOP + XF - 2:
        pan = r.uniform(0.3, 0.7)
        put(int(s * SR), pop(r.uniform(0.12, 0.26)), pan)
        for _ in range(r.integers(0, 9)):
            events.append((s + 0.02 + r.exponential(0.18), r.uniform(0.05, 0.22), pan + r.uniform(-0.15, 0.15)))
        s += r.uniform(6, 22)
    for s, amp, pan in events:
        at = int(s * SR)
        if at < M:
            # quieter crackles are the smaller, higher ones
            put(at, snap(float(np.clip(r.lognormal(np.log(2300 - 1200 * amp), 0.4), 600, 6000)), r.uniform(0.8, 3.0), amp), min(1, max(0, pan)))

    # A little room around the crackles, so they sit in front of you rather than inside the headphones.
    k = int(0.3 * SR); tail = np.exp(-np.arange(k) / (0.06 * SR))
    room = np.stack([lp(r.standard_normal(k) * tail, 2600, 1) for _ in range(2)], axis=1)
    room /= np.sqrt((room ** 2).sum(axis=0))
    wet = np.stack([fftconvolve(fire[:, c], room[:, c])[:M] for c in range(2)], axis=1)
    fire = lp(fire.T, 7000, 1).T + wet * 0.22
    fire = np.tanh(fire / 0.16) * 0.16                                # rounds off the loudest pops: nothing should startle a sleeper

    # Flames: a low rumble that flutters as the flames lick, plus a faint warm breath of air.
    def flames():
        flutter = 0.55 + 0.45 * slow(0.16, 1.0)
        return (hp(lp(noise(color='brown'), 260), 45) * 0.085 * flutter * slow(5, 0.45)
                + bp(noise(color='pink'), 180, 900) * 0.022 * slow(0.5, 0.6) * slow(7, 0.5))
    centre = flames()                                                 # shared by both ears, so the fire has a place
    return fire + np.stack([centre * 0.7 + flames() * 0.7 for _ in range(2)], axis=1)

def crickets():
    def one():
        out = np.zeros(M)
        t = np.arange(M) / SR
        for _ in range(7):
            f = rng.uniform(4200, 5400)
            pulse = round(rng.uniform(26, 36) * LOOP) / LOOP  # chirps per second (whole cycles per loop)
            chirp_every = LOOP / round(LOOP / rng.uniform(0.9, 1.6))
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
        period = LOOP / round(LOOP / 1.9)                                # one rail joint every ~1.9 s (divides the loop)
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
        breath_p = LOOP / round(LOOP / 2.6)                  # ~2.6 s, a whole number of breaths per loop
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

def write_mp3(x, path, kbps=112):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-codec:a', 'libmp3lame', '-b:a', '%dk' % kbps, path], input=pcm, check=True)

def file_lufs(path):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True)
    return float(r.stderr.decode().split('Integrated loudness:')[-1].split('I:')[1].split('LUFS')[0])

def decode(path):
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<i2').reshape(-1, 2).astype(float) / 32768

def quiet_start(x):
    """Rotate the finished loop so the file starts (and ends) where both channels are near silence.
    Rotating a seamless loop keeps it seamless, and the mp3 encoder can then begin and end the file
    without the tiny edge click it makes when a file starts on a loud low rumble (outerspace did this)."""
    lvl = np.abs(x).sum(axis=1) + np.abs(np.diff(x, axis=0, append=x[:1])).sum(axis=1) * 20
    return np.roll(x, -int(np.argmin(lvl)), axis=0)

def seam_check(path, x):
    """Decode the mp3 and play its end straight into its start, as a looping player does, and compare the
    10 ms around that seam with the same 10 ms of the uncompressed loop x (continuous by construction).
    A click shows as extra sample-to-sample roughness, a gap as lost level. Returns the roughness ratio."""
    y = decode(path)
    if abs(len(y) - N) > SR // 100:
        raise SystemExit('%s: decoded %d samples, expected %d' % (path, len(y), N))
    w = SR // 200
    rough = lambda z: np.sqrt((np.diff(z, axis=0) ** 2).mean())
    rms = lambda z: np.sqrt((z ** 2).mean())
    k = rms(y) / rms(x)                                            # level difference between x and the mp3
    ys, xs = np.concatenate([y[-w:], y[:w]]), np.concatenate([x[-w:], x[:w]]) * k
    typical = np.median([rough(y[i:i + 2 * w]) for i in range(0, len(y) - 2 * w, len(y) // 3000)])
    if rough(ys) > rough(xs) * 1.5 + typical * 0.5:
        raise SystemExit('%s: click at the loop point (%.5f, source %.5f)' % (path, rough(ys), rough(xs)))
    if rms(ys) < rms(xs) * 0.6 - 1e-5:
        raise SystemExit('%s: gap or dip at the loop point (%.5f, source %.5f)' % (path, rms(ys), rms(xs)))
    return rough(ys) / max(rough(xs), 1e-9)

LEVELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ambience_levels.json')
# 15-minute files at the old 112k/96k would add ~400 MB to the site and push GitHub Pages deploys back
# toward the 10-minute timeout, so: 80k for the main file (desktop/Android player, YouTube videos and
# Shorts), 56k for the iPhone Medium/Quiet copies, which always play quietly under the narration.
# Soft (_s) and Faint (_w) (first called Hush/Whisper), added 2026-12-11 when Kevin asked for quieter choices, sit 6 and 12 dB
# under Quiet and play so softly that 40k is plenty (keeps the site artifact small).
VARIANTS = (('', 'full', 80), ('_m', 'm', 56), ('_q', 'q', 56), ('_s', 's', 40), ('_w', 'w', 40))

def write_levelled(x, path, target, kbps):
    """Encode, measure the mp3 itself, and nudge the gain until it lands within 0.15 LU of target."""
    g = 1.0
    for _ in range(4):
        write_mp3(x * g, path, kbps)
        got = file_lufs(path)
        if abs(got - target) <= 0.15: break
        g *= 10 ** ((target - got) / 20)
    return got, g

if __name__ == '__main__':
    variants = '--variants' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--variants']
    out = args[0]; os.makedirs(out, exist_ok=True)
    names = args[1:] or list(TRACKS)
    levels = json.load(open(LEVELS)) if os.path.exists(LEVELS) else {}
    for name in names:
        x = quiet_start(finish(TRACKS[name]()))
        lv = levels.get(name, {})
        for suf, key, kbps in (VARIANTS if variants else VARIANTS[:1]):
            path = os.path.join(out, name + suf + '.mp3')
            if key in lv:
                got, g = write_levelled(x, path, lv[key], kbps)
            elif key == 'full':
                write_mp3(x, path, kbps); got, g = file_lufs(path), 1.0
            else:
                raise SystemExit('no level for %s %s in %s' % (name, key, LEVELS))
            ratio = seam_check(path, x * g)
            print('wrote %s (%d s, %.1f LUFS, seam %.2fx as rough as the source)' % (os.path.basename(path), LOOP, got, ratio), flush=True)
