#!/usr/bin/env python3
"""Synthesize seamless-looping sleep ambience beds (rain, thunder, waves, fire...) with numpy/scipy.
Usage: python3 tools/make_ambience.py OUT_DIR [track ...] [--loop SECONDS] [--variants]   (needs ffmpeg)
Every track is LOOP seconds long (default 900 = 15 minutes) and loops with no audible seam: most sounds
are built on a circle (everything wraps around), the others make XF seconds extra and crossfade that tail
into the head, so the last sample flows straight into the first. Each written file is decoded back and checked for exact length and a clean seam.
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
    if len(x) == N: return x                          # built on a circle, already loops
    xf = XF * SR
    t = np.linspace(0, np.pi / 2, xf)[:, None]
    out = x[:N].copy()
    out[:xf] = out[:xf] * np.sin(t) + x[N:N + xf] * np.cos(t)
    return out

# ---------------------------------------------------------------- building blocks for the realistic sounds
# These work on a circle of exactly N samples: noise, slow changes and single events all wrap around, so the
# end runs into the start by construction and no crossfade is needed.
def shaped(curve, r):
    """Noise with the spectrum curve(f) (amplitude against frequency), level 1."""
    f = np.fft.rfftfreq(N, 1 / SR); f[0] = f[1]
    spec = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * curve(f)
    spec[0] = 0
    out = np.fft.irfft(spec, N)
    return out / out.std()

def band(lo, hi, tilt=0.5, steep=2):
    """Spectrum curve: 1/f**tilt between lo and hi with soft edges."""
    return lambda f: f ** -tilt / np.sqrt((1 + (lo / f) ** (2 * steep)) * (1 + (f / hi) ** (2 * steep)))

def drift(period, r):
    """Smooth random movement in 0..1 that changes about every `period` seconds."""
    k = max(4, int(round(LOOP / period)))
    pts = r.random(k); pts = np.append(pts, pts[0])
    pos = np.arange(N) * (k / N); i = pos.astype(np.int64); u = pos - i
    u = u * u * (3 - 2 * u)
    return pts[i] * (1 - u) + pts[i + 1] * u

def scatter(out, bank, times, amps, pans, r):
    """Place one randomly chosen grain from the bank at each time, panned left (0) to right (1)."""
    pans = np.clip(np.broadcast_to(pans, len(times)), 0, 1)
    left, right = np.cos(pans * np.pi / 2) * amps, np.sin(pans * np.pi / 2) * amps
    which = r.integers(0, len(bank), len(times))
    at = (np.asarray(times) * SR).astype(np.int64) % N
    for i, g, a, b in zip(at, which, left, right):
        sig = bank[g]; e = i + len(sig)
        if e <= N:
            out[i:e, 0] += sig * a; out[i:e, 1] += sig * b
        else:
            k = N - i
            out[i:, 0] += sig[:k] * a; out[i:, 1] += sig[:k] * b
            out[:e - N, 0] += sig[k:] * a; out[:e - N, 1] += sig[k:] * b
    return out

def wander_times(rate, r, liveliness=None):
    """Random event times averaging `rate` a second, denser where liveliness (0..1 over the loop) is high."""
    t = np.sort(r.uniform(0, LOOP, int(rate * LOOP)))
    if liveliness is None: return t
    keep = liveliness[(t * SR).astype(np.int64) % N]
    return t[r.random(len(t)) < keep]

def space(x, seconds, cutoff, wet, r):
    """The place around a sound: soft diffuse echoes, different in each ear."""
    k = int(seconds * 4 * SR); tail = np.exp(-np.arange(k) / (seconds * SR))
    out = np.empty_like(x)
    for c in range(2):
        ir = lp(r.standard_normal(k) * tail, cutoff, 1); ir /= np.sqrt((ir ** 2).sum())
        out[:, c] = x[:, c] + wet * np.fft.irfft(np.fft.rfft(x[:, c]) * np.fft.rfft(ir, N), N)
    return out

def wide(curve, r, shared=0.5):
    """Stereo noise with part of it common to both ears, so it is spread out but still in front of you."""
    c = shaped(curve, r)
    return np.stack([c * np.sqrt(shared) + shaped(curve, r) * np.sqrt(1 - shared) for _ in range(2)], axis=1)

def tick(r, lo, hi, ms):
    """A drop landing on something solid: a few milliseconds of soft noise with a little pitch."""
    d = r.uniform(*ms) / 1000; k = int(SR * d * 6) + 8; t = np.arange(k) / SR
    f = np.exp(r.uniform(np.log(lo), np.log(hi)))
    x = lp(r.standard_normal(k), min(9000, f * 2.2), 1) * 0.9 + np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * 0.5
    return x * np.exp(-t / d) * (1 - np.exp(-t / 0.0003))

def bubble(r, lo, hi):
    """A drop into water or a bubble in a stream: a small ringing air pocket whose pitch rises as it closes.
    Big bubbles are low and ring longer, small ones are high and brief."""
    f = np.exp(r.uniform(np.log(lo), np.log(hi)))
    d = min(0.05, max(0.004, 9 / f))
    k = int(SR * d * 6); t = np.arange(k) / SR
    rise = r.uniform(0.0, 0.10) / d
    return np.sin(2 * np.pi * f * (t + rise * t ** 2 / 2)) * np.exp(-t / d) * (1 - np.exp(-t / 0.001))

def loud(n, spread, r):
    """Loudness of many similar small events: mostly faint and far, a few close."""
    return np.minimum(3.5, np.exp(r.normal(0, spread, n) - spread ** 2 / 2))

# ---------------------------------------------------------------- tracks
def rain(r, wash, drops, close, drips, trickle):
    """Rain heard from a porch: thousands of far drops blended into a soft wash, nearer drops you can pick out
    on leaves and stone, and drips falling from the eaves, each at its own unhurried pace."""
    swell = 0.8 + 0.2 * drift(11, r)
    out = wide(band(350, 5200, 0.55), r, 0.3) * wash * swell[:, None]
    leaves = [tick(r, 900, 4200, (0.8, 3.5)) for _ in range(2500)]
    t = wander_times(drops, r, swell)
    scatter(out, leaves, t, close * loud(len(t), 0.9, r), r.uniform(0.02, 0.98, len(t)), r)
    plinks = [bubble(r, 700, 2600) for _ in range(60)]
    for _ in range(drips):                                            # each drip has its own spot, pace and pitch
        every = r.uniform(1.6, 5.5); n = int(LOOP / every)
        t = (np.arange(n) + r.normal(0, 0.07, n) + r.random()) * (LOOP / n)
        own = [plinks[r.integers(len(plinks))] for _ in range(4)]
        scatter(out, own, t, r.uniform(0.35, 1.0) * close * loud(n, 0.35, r) * 2.2, r.uniform(0.1, 0.9), r)
    if trickle:                                                       # water running in the gutter
        t = wander_times(70, r, 0.3 + 0.7 * drift(3, r))
        scatter(out, [bubble(r, 450, 2200) for _ in range(1200)], t, trickle * loud(len(t), 0.7, r), 0.75 + r.normal(0, 0.05, len(t)), r)
    return out

def rain_gentle():
    r = np.random.default_rng(101)
    x = rain(r, wash=0.17, drops=110, close=0.30, drips=5, trickle=0)
    return space(x, 0.09, 3500, 0.25, r)

def rain_heavy():
    r = np.random.default_rng(102)
    x = rain(r, wash=0.55, drops=420, close=0.34, drips=4, trickle=0.16)
    x += wide(band(90, 700, 0.7), r, 0.5) * 0.24 * (0.6 + 0.4 * drift(8, r))[:, None]      # the low roar of a downpour
    return space(x, 0.09, 3500, 0.25, r)

def rain_tin_roof():
    """Rain on a metal roof heard from inside: every drop makes the sheet it lands on ring briefly."""
    r = np.random.default_rng(103)
    def ping(sheet):
        d = r.uniform(0.005, 0.016); k = int(SR * d * 7); t = np.arange(k) / SR
        x = lp(r.standard_normal(k), 6000, 1) * np.exp(-t / 0.0015) * 1.3
        for m, f in enumerate(sheet):
            x += np.sin(2 * np.pi * f * r.uniform(0.985, 1.015) * t + r.uniform(0, 6.28)) * np.exp(-t / (d / (1 + 0.35 * m))) * r.uniform(0.2, 1) / (1 + 0.2 * m)
        return x * (1 - np.exp(-t / 0.0004))
    gust = 0.35 + 0.65 * drift(9, r)
    out = wide(band(250, 3000, 0.7), r, 0.4) * 0.16 * (0.7 + 0.3 * gust)[:, None]             # rain outside, through the walls
    for pan in (0.08, 0.27, 0.42, 0.58, 0.73, 0.92):                   # six roof sheets, each with its own ring
        base = r.uniform(330, 560)
        sheet = [base * q * r.uniform(0.96, 1.04) for q in (1, 1.63, 2.41, 3.37, 4.6, 6.2)]
        t = wander_times(75, r, gust * (0.6 + 0.4 * drift(2.5, r)))
        scatter(out, [ping(sheet) for _ in range(80)], t, 0.42 * loud(len(t), 0.95, r), pan + r.normal(0, 0.05, len(t)), r)
    return space(out, 0.12, 2200, 0.45, r)

def thunderstorm():
    """Steady rain with thunder rolling around in the distance: each roll is many overlapping booms arriving
    one after another from along the lightning's path, so it grumbles, swells and dies away."""
    r = np.random.default_rng(104)
    out = rain(r, wash=0.42, drops=260, close=0.28, drips=4, trickle=0.12)
    out = space(out, 0.09, 3500, 0.25, r)
    sky = np.zeros((N, 2))
    s = r.uniform(8, 16)
    while s < LOOP - 14:
        far = r.uniform(0, 1); pan = r.uniform(0.25, 0.75); size = r.uniform(0.5, 1.0) * (1.15 - 0.5 * far)
        length = r.uniform(4, 9) + 3 * far
        for _ in range(int(r.integers(14, 30))):
            late = min(r.exponential(length * 0.38), length)           # most of the booms come early, stragglers follow
            d = r.uniform(0.25, 0.9); k = int(SR * d * 5); tt = np.arange(k) / SR
            boom = lp(np.cumsum(r.standard_normal(k)) * 0.02, r.uniform(55, 120) + 110 * (1 - far) * np.exp(-late / 1.5), 2)
            boom = hp(boom, 28, 2) * np.exp(-tt / d) * (1 - np.exp(-tt / (0.12 + 0.25 * far)))
            boom /= np.sqrt((boom ** 2).mean()) + 1e-9
            boom[-2000:] *= np.linspace(1, 0, 2000)
            scatter(sky, [boom], [s + late], size * np.exp(-late / (length * 0.45)) * min(1, 0.3 + 0.5 * late) * r.uniform(0.3, 1), pan + r.normal(0, 0.12), r)
        s += r.uniform(22, 60)
    sky = np.tanh(sky / 2.2) * 2.2                                     # no single clap should startle a sleeper
    return out + space(sky, 0.5, 180, 0.6, r) * 0.32

def ocean():
    """Waves on a sandy beach: each one gathers, breaks along the shore, then hisses up the sand and drains back."""
    r = np.random.default_rng(105)
    t = np.arange(N) / SR
    gather, crash, wash, fizz = (np.zeros((N, 2)) for _ in range(4))
    def add(env, start, shape, amp, pan):
        i = int(start * SR) % N; idx = (i + np.arange(len(shape))) % N
        env[idx, 0] += shape * amp * np.cos(pan * np.pi / 2) * 1.41; env[idx, 1] += shape * amp * np.sin(pan * np.pi / 2) * 1.41
    def hump(up, hold, down):
        a = np.sin(np.linspace(0, np.pi / 2, int(up * SR))) ** 2
        tt = np.arange(int(down * 5 * SR)) / SR
        return np.concatenate([a, np.ones(int(hold * SR)), np.exp(-tt / down) * np.linspace(1, 0, len(tt)) ** 0.5])
    s = 0.0
    while s < LOOP - 5:
        size = r.uniform(0.45, 1.0); pan = r.uniform(0.3, 0.7); run = r.uniform(-0.18, 0.18)
        add(gather, s, hump(r.uniform(2.5, 4), 0.3, 1.6), size, pan)
        brk = s + r.uniform(2.6, 3.6)
        for j in range(r.integers(2, 5)):                             # the break runs along the beach in stages
            add(crash, brk + j * r.uniform(0.25, 0.6), hump(r.uniform(0.25, 0.6), 0.1, r.uniform(0.6, 1.1)), size * r.uniform(0.4, 0.8), pan + run * j / 2)
        add(wash, brk + 0.9, hump(1.2, 0.5, r.uniform(1.6, 2.6)), size ** 1.3, pan + run)
        add(fizz, brk + 1.8, hump(1.4, 0.4, r.uniform(1.8, 3.0)), size ** 1.6, pan + run)
        s += r.uniform(6.5, 12.5)
    x = wide(band(40, 220, 0.8), r, 0.6) * (0.16 + 0.55 * gather)
    x += wide(band(130, 1500, 0.6), r, 0.4) * (0.05 + 0.62 * crash)
    x += wide(band(500, 3800, 0.5), r, 0.3) * (0.02 + 0.26 * wash)
    x += wide(band(2200, 7500, 0.3), r, 0.2) * (0.004 + 0.075 * fizz) * (0.75 + 0.5 * drift(0.05, r))[:, None]
    x += wide(band(60, 600, 0.9), r, 0.3) * 0.13 * (0.7 + 0.3 * drift(9, r))[:, None]          # surf further down the beach
    return x

def wind():
    """Wind around a house at night: gusts that grow brighter as they grow stronger, a low moan at the eaves,
    and leaves stirring only when a gust is strong enough."""
    r = np.random.default_rng(106)
    gust = 0.55 * drift(9, r) + 0.3 * drift(3.5, r) + 0.15 * drift(1.1, r)
    gust = np.clip((gust - 0.2) / 0.6, 0, 1)
    out = np.zeros((N, 2))
    late = np.stack([gust, np.roll(gust, int(0.35 * SR))], axis=1)     # a gust reaches one ear just before the other
    pitch = np.log2(140) + 2.1 * late                                 # where the wind's energy sits: 140 Hz calm, about 600 Hz in a gust
    for c in np.arange(np.log2(70), np.log2(2600), 0.5):
        lo, hi = 2 ** (c - 0.25), 2 ** (c + 0.25)
        weight = np.exp(-((c - pitch) / 1.15) ** 2 / 2)
        out += wide(band(lo, hi, 0.0, 3), r, 0.45) * weight * (0.12 + 0.6 * late ** 1.6)
    for f, pan in ((310, 0.3), (415, 0.72)):                          # the moan: air whistling past an edge, never a pure note
        moan = shaped(lambda q: np.exp(-((q - f) / (f * 0.045)) ** 2 / 2), r) * np.clip(np.roll(gust, int(pan * SR)) - 0.35, 0, 1) ** 1.5
        out += moan[:, None] * np.array([1 - pan, pan]) * 0.30
    rustle = wide(band(1800, 6000, 0.3), r, 0.2) * (np.clip(late - 0.4, 0, 1) ** 1.6) * (0.4 + 0.6 * drift(0.09, r))[:, None]
    return out + rustle * 0.16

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
    """A summer night: a handful of crickets nearby, each chirping three to five quick pulses at its own pitch
    and pace and going quiet now and then, over a far-off chorus and still night air."""
    r = np.random.default_rng(107)
    near = np.zeros((N, 2))
    for i in range(9):
        f = r.uniform(3700, 4700); dist = r.uniform(0.25, 1.0); pan = r.uniform(0.03, 0.97)
        gap = r.uniform(0.026, 0.034); pulses = int(r.integers(3, 6)); every = r.uniform(0.55, 1.15)
        n_c = int(LOOP / every)
        bank = []
        for _ in range(12):                                            # no two chirps exactly alike
            k = int(SR * (gap * pulses + 0.02)); t = np.arange(k) / SR; x = np.zeros(k)
            for p in range(pulses):
                u = np.clip((t - p * gap) / (gap * 0.62), 0, 1)       # one wing stroke
                fp = f * (1 + r.normal(0, 0.002))
                x += np.sin(2 * np.pi * fp * (t - 0.6 * (t - p * gap) ** 2)) * np.sin(np.pi * u) ** 1.2 * (0.55 + 0.45 * min(1, p / 1.5))
            bank.append(x)
        t = (np.arange(n_c) + r.normal(0, 0.05, n_c)) * (LOOP / n_c)
        awake = drift(24, r)[(t * SR).astype(np.int64) % N] > r.uniform(0.2, 0.42)
        t = t[awake]
        scatter(near, bank, t, 0.13 / (0.5 + 1.8 * dist) * loud(len(t), 0.12, r), pan, r)
    near = space(near, 0.22, 5000, 0.35, r)
    chorus = np.zeros((N, 2))
    for f, pan in ((3150, 0.2), (3420, 0.8), (3900, 0.5)):             # many far crickets melt into a shimmer
        c = shaped(lambda q: np.exp(-((q - f) / 75) ** 2 / 2), r) * (0.5 + 0.5 * drift(14, r))
        chorus += c[:, None] * np.array([np.cos(pan * 1.57), np.sin(pan * 1.57)]) * 0.011
    air = wide(band(120, 600, 0.9), r, 0.3) * 0.024 * (0.6 + 0.4 * drift(10, r))[:, None]
    return near + chorus + air + wide(band(1200, 5000, 0.8), r, 0.1) * 0.004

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
    """Box fan on low, a few feet away: rushing air coloured by the plastic housing, the blades' soft beat and motor hum."""
    r = np.random.default_rng(108)
    t = np.arange(N) / SR
    def snap(f): return round(f * LOOP) / LOOP
    housing = lambda f: band(70, 2300, 0.75)(f) * (1 + 0.9 * np.exp(-((f - 235) / 60) ** 2) + 0.6 * np.exp(-((f - 610) / 130) ** 2) + 0.35 * np.exp(-((f - 1250) / 260) ** 2))
    turn = snap(14.6); sway = 0.8 * np.sin(2 * np.pi * snap(0.07) * t) + 0.5 * np.sin(2 * np.pi * snap(0.19) * t)   # speed is never perfectly even
    ph = 2 * np.pi * turn * t + sway
    beat = 1 + 0.05 * np.sin(5 * ph) + 0.035 * np.sin(ph)             # five blades, one of them slightly off
    air = wide(housing, r, 0.45) * beat[:, None] * (0.95 + 0.05 * drift(6, r))[:, None]
    hum = 0.055 * np.sin(5 * ph) + 0.03 * np.sin(10 * ph + 1) + 0.05 * np.sin(2 * np.pi * 120 * t) + 0.014 * np.sin(2 * np.pi * 240 * t + 2)
    return air + hum[:, None] * np.array([1.0, 0.85])

def creek():
    """A small stream over stones: the babble is thousands of bubbles, gathered at a few spots where the water
    drops over a rock, each spot with its own pitch and its own changing flow."""
    r = np.random.default_rng(109)
    out = wide(band(300, 2600, 0.75), r, 0.25) * 0.085 * (0.8 + 0.2 * drift(5, r))[:, None]
    for pan, lo, hi, rate, amp in ((0.15, 700, 2800, 150, 0.15), (0.38, 380, 1300, 90, 0.24), (0.55, 900, 3600, 170, 0.11),
                                   (0.72, 260, 800, 38, 0.32), (0.9, 600, 2200, 120, 0.15)):
        flow = np.clip(0.25 + 0.45 * drift(0.35, r) + 0.45 * drift(2.2, r), 0, 1)
        t = wander_times(rate, r, flow)
        scatter(out, [bubble(r, lo, hi) for _ in range(1200)], t, amp * loud(len(t), 0.75, r), pan + r.normal(0, 0.05, len(t)), r)
    return space(out, 0.07, 3500, 0.3, r)

def night_train():
    """Lying in a sleeper car: the deep roll of the wheels through the floor, the car swaying, and the soft
    da-dum of the wheels over each rail joint, answered by the wheels at the far end of the car."""
    r = np.random.default_rng(110)
    t = np.arange(N) / SR
    speed = 1 + 0.05 * np.sin(2 * np.pi * 2 * t / LOOP + 1) + 0.03 * np.sin(2 * np.pi * 5 * t / LOOP)      # eases and gathers over minutes
    joints = int(LOOP / 1.45)
    where = np.cumsum(speed); where *= joints / where[-1]              # joints passed so far; a whole number per loop
    when = lambda q: np.interp(np.asarray(q) % joints, where, t)
    def clunk(low):
        k = int(SR * 0.22); tt = np.arange(k) / SR; x = np.zeros(k)
        for f, d, a in ((r.uniform(58, 72), 0.045, 1.0), (r.uniform(118, 150), 0.028, 0.7), (r.uniform(270, 340), 0.014, 0.45), (r.uniform(560, 760), 0.008, 0.22)):
            x += np.sin(2 * np.pi * f * tt + r.uniform(0, 0.6)) * np.exp(-tt / d) * a
        x += lp(r.standard_normal(k), 900, 2) * np.exp(-tt / 0.010) * 0.5
        return lp(x * (1 - np.exp(-tt / 0.0015)), low, 1)
    hits = np.zeros((N, 2)); q = np.arange(joints)
    for off, amp, pan, low in ((0.0, 1.0, 0.42, 900), (0.105, 0.85, 0.44, 900), (0.62, 0.38, 0.66, 420), (0.725, 0.33, 0.67, 420)):
        scatter(hits, [clunk(low) for _ in range(60)], when(q + off + r.normal(0, 0.004, joints)), amp * loud(joints, 0.22, r), pan, r)
    hits = space(hits, 0.10, 700, 0.35, r)
    sway = 0.85 + 0.15 * np.sin(2 * np.pi * round(LOOP / 4.3) / LOOP * t)
    roll = wide(band(34, 130, 0.9), r, 0.7) * 0.19 * (sway * (0.75 + 0.25 * drift(3, r)))[:, None]
    steel = wide(band(160, 850, 0.9), r, 0.4) * 0.12 * (0.55 + 0.45 * drift(5, r))[:, None]        # wheels on steel, muffled by the walls
    air = wide(band(500, 2500, 0.8), r, 0.2) * 0.016
    creaks = np.zeros((N, 2))
    s = r.uniform(5, 20)
    while s < LOOP - 3:                                               # the wooden panelling, now and then
        k = int(SR * r.uniform(0.12, 0.35)); tt = np.arange(k) / SR; f = r.uniform(260, 480)
        x = np.sin(2 * np.pi * f * (tt + 0.25 * tt ** 2)) * (np.sin(2 * np.pi * r.uniform(28, 45) * tt) > 0.3) * np.sin(np.pi * tt / tt[-1]) ** 2
        scatter(creaks, [lp(x, 900, 2)], [s], r.uniform(0.02, 0.05), r.uniform(0.1, 0.9), r)
        s += r.uniform(12, 45)
    return roll + steel + air + hits * 1.15 + space(creaks, 0.1, 900, 0.4, r)

def cat_purr():
    """A cat purring against you: about 25 soft throat pulses a second, slightly deeper breathing out than in,
    with the tiny catch between breaths and a breath of air from the nose."""
    r = np.random.default_rng(111)
    def pulse(shift):
        k = int(SR * 0.075); tt = np.arange(k) / SR; x = np.zeros(k)
        for f, d, a in ((52, 0.020, 0.3), (98, 0.016, 0.65), (178, 0.011, 0.95), (300, 0.007, 0.7), (520, 0.004, 0.35)):
            x += np.sin(2 * np.pi * f * shift * r.uniform(0.86, 1.14) * tt + r.uniform(-0.4, 0.4)) * np.exp(-tt / d) * a
        x += lp(r.standard_normal(k), 750, 1) * np.exp(-tt / 0.006) * 0.35
        return x * (1 - np.exp(-tt / 0.0015))
    body = np.zeros((N, 2)); nose = np.zeros(N)
    n = int(LOOP / 2.9); edges = (np.arange(n) + r.normal(0, 0.045, n)) * (LOOP / n)
    edges = np.append(edges, edges[0] + LOOP)
    banks = {0: [pulse(0.94) for _ in range(80)], 1: [pulse(1.06) for _ in range(80)]}
    for b in range(n):
        start, length = edges[b], edges[b + 1] - edges[b]; split = r.uniform(0.52, 0.58); deep = r.uniform(0.8, 1.1)
        for half, (a, z, rate, amp) in enumerate(((0.0, split - 0.02, 23.5, 1.0), (split + 0.02, 0.975, 26.5, 0.72))):
            t0, t1 = start + a * length, start + z * length
            times = np.arange(t0, t1, 1 / (rate * r.uniform(0.97, 1.03)))
            times = times + r.normal(0, 0.0012, len(times))
            u = (times - t0) / (t1 - t0)
            env = np.clip(np.minimum(u / 0.18, (1 - u) / 0.3), 0, 1) ** 0.8
            scatter(body, banks[half], times, env * amp * deep * loud(len(times), 0.13, r), 0.5 + 0.04 * (half - 0.5), r)
            i = int(t0 * SR); k = int((t1 - t0) * SR)
            nose[(i + np.arange(k)) % N] += np.sin(np.pi * np.arange(k) / k) ** 2 * (0.8 if half else 1.0)
    body = space(body, 0.03, 900, 0.3, r)
    return body * 0.5 + wide(band(500, 2600, 0.6), r, 0.6) * nose[:, None] * 0.018 + wide(band(50, 300, 1.0), r, 0.3) * 0.012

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
