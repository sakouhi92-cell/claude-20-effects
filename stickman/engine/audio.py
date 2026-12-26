#!/usr/bin/env python3
"""Sound for stickman stories: sound effects + a small music bed, all synthesised (no downloads, no licences).

Usage: python3 audio.py events.json out.wav
events.json: {"total": s, "from": s, "to": s, "music": "playful|calm|none", "events": [{t, s, v}], "moods": [{t0, t1, mood}]}
Moods per scene: null (default), "sad" (minor, no drums), "tense" (low pulse + ticking), "happy" (full drums).
"""
import json, math, sys, wave
import numpy as np

SR = 48000
RNG = np.random.default_rng(7)


def t_axis(d): return np.arange(int(d * SR)) / SR
def env_exp(d, k): return np.exp(-t_axis(d) * k)


def onepole_lp(x, cut):
    """Low-pass with a cutoff (Hz) that may change per sample."""
    cut = np.broadcast_to(np.asarray(cut, float), x.shape)
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a[i]) * x[i] + a[i] * s
        y[i] = s
    return y


def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def sweep(f0, f1, d, curve=1.0):
    t = t_axis(d); k = (t / d) ** curve
    f = f0 * (f1 / f0) ** k
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


# ---------------- sound effects ----------------
def sfx_pop():
    d = 0.09; return norm(sweep(950, 320, d, 0.6) * env_exp(d, 38) + RNG.normal(0, 0.15, int(d * SR)) * env_exp(d, 220))
def sfx_pop2():
    d = 0.14; return norm(sweep(700, 210, d, 0.5) * env_exp(d, 24) + 0.6 * sweep(1400, 420, d, 0.5) * env_exp(d, 40) + RNG.normal(0, 0.2, int(d * SR)) * env_exp(d, 160))
def sfx_whoosh(d=0.42, lo=500, hi=4500):
    n = int(d * SR); t = t_axis(d)
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.6
    cut = lo + (hi - lo) * np.sin(np.pi * t / d)
    x = onepole_lp(RNG.normal(0, 1, n), cut)
    x = x - onepole_lp(x, 250)
    return norm(x * e, 0.8)
def sfx_swish(): return sfx_whoosh(0.22, 1200, 7000)
def sfx_riser():
    d = 0.9; t = t_axis(d); e = (t / d) ** 2 * (1 - np.clip((t - d + 0.06) / 0.06, 0, 1))
    x = onepole_lp(RNG.normal(0, 1, len(t)), 600 + 5000 * (t / d) ** 2) * 0.7 + 0.35 * sweep(300, 1400, d, 1.5)
    return norm(x * e, 0.7)
def sfx_thud():
    d = 0.32; x = sweep(150, 48, d, 0.4) * env_exp(d, 14) + 0.5 * onepole_lp(RNG.normal(0, 1, int(d * SR)), 900) * env_exp(d, 40)
    x += 0.35 * np.sin(2 * np.pi * 210 * t_axis(d)) * env_exp(d, 45)  # cardboard knock
    return norm(x)
def sfx_stamp():
    d = 0.7; x = sweep(120, 38, d, 0.35) * env_exp(d, 7) * 1.2 + onepole_lp(RNG.normal(0, 1, int(d * SR)), 1800) * env_exp(d, 18)
    x += RNG.normal(0, 1, int(d * SR)) * env_exp(d, 260) * 0.8
    return norm(np.tanh(x * 2.2))
def bell(f, d, k, parts=((1, 1), (2.76, .45), (5.4, .25), (8.9, .12))):
    t = t_axis(d); return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k * (1 + m * 0.35)) for m, a in parts)
def sfx_ding(): return norm(bell(1318, 1.3, 3.2), 0.7)
def sfx_notif():
    a = bell(1568, 0.22, 14, ((1, 1), (2, .3))); b = bell(2093, 0.4, 9, ((1, 1), (2, .3)))
    x = np.zeros(int(0.5 * SR)); x[:len(a)] += a; o = int(0.09 * SR); x[o:o + len(b)] += b[:len(x) - o]
    return norm(x, 0.65)
def sfx_fail():
    notes = [(392, .32), (370, .32), (349, .32), (330, .9)]; out = []
    for i, (f, d) in enumerate(notes):
        t = t_axis(d); vib = 1 + (0.012 * np.sin(2 * np.pi * 6 * t) if i == 3 else 0)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        tone = sum(np.sin(ph * h) / h for h in range(1, 7))
        e = np.minimum(1, t / 0.02) * np.exp(-t * (1.2 if i == 3 else 2.5))
        out.append(onepole_lp(tone * e, 1400))
    return norm(np.concatenate(out), 0.6)
def sfx_blip():
    out = []
    for i in range(4):
        d = 0.055; f = 380 + 260 * RNG.random()
        t = t_axis(d); out.append(np.sign(np.sin(2 * np.pi * f * t)) * 0.4 * np.sin(np.pi * t / d)); out.append(np.zeros(int(0.025 * SR)))
    return norm(onepole_lp(np.concatenate(out), 2500), 0.4)
def sfx_cash():
    d = 1.0; x = np.zeros(int(d * SR))
    click = RNG.normal(0, 1, int(0.03 * SR)) * env_exp(0.03, 120); x[:len(click)] += click
    b = bell(2637, 0.9, 4) + bell(3322, 0.9, 5) * 0.7; o = int(0.08 * SR); x[o:o + len(b)] += b[:len(x) - o]
    return norm(x, 0.7)
def sfx_boing():
    d = 0.6; t = t_axis(d); f = 210 + 90 * np.sin(2 * np.pi * 11 * t) * np.exp(-t * 4)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5), 0.7)
def sfx_tick():
    d = 0.05; return norm(band(RNG.normal(0, 1, int(d * SR)), 1800, 4200) * env_exp(d, 140), 0.6)
def sfx_scratch():
    d = 0.4; t = t_axis(d); cut = 900 + 2500 * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t))
    return norm(onepole_lp(RNG.normal(0, 1, len(t)), cut) * np.sin(np.pi * t / d), 0.7)
def sfx_sparkle():
    d = 0.7; x = np.zeros(int(d * SR))
    for i in range(9):
        f = 2400 + 2800 * RNG.random(); b = bell(f, 0.25, 18, ((1, 1),)) * 0.5; o = int(i * 0.06 * SR); x[o:o + len(b)] += b[:len(x) - o]
    return norm(x, 0.5)
def sfx_typing():
    d = 0.7; x = np.zeros(int(d * SR))
    for i in range(9):
        c = band(RNG.normal(0, 1, int(0.02 * SR)), 1500, 6000) * env_exp(0.02, 200); o = int((i * 0.07 + RNG.random() * 0.02) * SR); x[o:o + len(c)] += c[:len(x) - o]
    return norm(x, 0.5)
def sfx_heartbeat():
    d = 0.9; x = np.zeros(int(d * SR)); b = sweep(70, 45, 0.18) * env_exp(0.18, 20)
    x[:len(b)] += b; o = int(0.22 * SR); x[o:o + len(b)] += 0.7 * b
    return norm(x, 0.8)

SFX = {k[4:]: v for k, v in globals().items() if k.startswith('sfx_')}


# ---------------- music ----------------
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def midi(name, octave): return 12 * (octave + 1) + NOTE[name]
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def pluck(f, d=0.5, bright=1.0):
    t = t_axis(d)
    x = sum((0.6 ** (h - 1)) * np.sin(2 * np.pi * f * h * t * (1 + 0.0007 * h)) * np.exp(-t * (5 + h * 2.2 / bright)) for h in range(1, 7))
    return x * np.minimum(1, t / 0.004)

def bass(f, d=0.45):
    t = t_axis(d); return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 4) * np.minimum(1, t / 0.01)

def kick():
    d = 0.3; return sweep(130, 45, d, 0.5) * env_exp(d, 12)

def snare():
    d = 0.18; return band(RNG.normal(0, 1, int(d * SR)), 1200, 7000) * env_exp(d, 26) * 0.6 + np.sin(2 * np.pi * 190 * t_axis(d)) * env_exp(d, 30) * 0.3

def shaker():
    d = 0.06; return band(RNG.normal(0, 1, int(d * SR)), 5000, 11000) * np.sin(np.pi * t_axis(d) / d) * 0.25

def place(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0: return
    j = min(len(buf), i + len(x)); buf[max(0, i):j] += g * x[max(0, -i):j - i]

def music_track(total, kind='major', drums=True, bpm=104):
    buf = np.zeros(int((total + 2) * SR)); beat = 60 / bpm
    prog = {
        'major': [('C', 'E', 'G'), ('G', 'B', 'D'), ('A', 'C', 'E'), ('F', 'A', 'C')],
        'minor': [('A', 'C', 'E'), ('F', 'A', 'C'), ('D', 'F', 'A'), ('E', 'G', 'B')],
        'tense': [('A', 'C', 'E'), ('A', 'C', 'E'), ('F', 'A', 'C'), ('E', 'G', 'B')],
    }[kind]
    bar = 0; t = 0.0
    while t < total + 1:
        ch = prog[bar % 4]
        root = midi(ch[0], 2)
        if kind != 'tense':
            pattern = [0, 1, 2, 1, 0, 2, 1, 2]
            for k, idx in enumerate(pattern):
                n = ch[idx]; m = midi(n, 4) + (12 if (k == 5 and kind == 'major') else 0)
                place(buf, pluck(hz(m), 0.55, 1.0 if kind == 'major' else 0.6), t + k * beat / 2, 0.22 if kind == 'major' else 0.16)
            place(buf, bass(hz(root)), t, 0.5); place(buf, bass(hz(root)), t + 2 * beat, 0.4)
        else:
            for k in range(8): place(buf, bass(hz(root), 0.25), t + k * beat / 2, 0.35)
            for k in range(4): place(buf, sfx_tick() * 0.5, t + k * beat, 0.25)
        if drums and kind == 'major':
            for k in range(4):
                if k in (0, 2): place(buf, kick(), t + k * beat, 0.55)
                if k in (1, 3): place(buf, snare(), t + k * beat, 0.35)
            for k in range(8): place(buf, shaker(), t + k * beat / 2, 0.5 if k % 2 else 0.3)
        t += 4 * beat; bar += 1
    return buf[:int(total * SR)]


def mood_mask(total, moods, name, fade=0.35):
    m = np.zeros(int(total * SR))
    for seg in moods:
        if seg.get('mood') == name: m[int(seg['t0'] * SR):int(seg['t1'] * SR)] = 1
    k = int(fade * SR)
    if k > 1: m = np.convolve(m, np.ones(k) / k, mode='same')
    return m


def main():
    spec = json.load(open(sys.argv[1], encoding='utf-8'))
    total = spec['total']; frm = spec.get('from', 0); to = spec.get('to', total)
    out = np.zeros(int(total * SR) + SR)
    cache = {}
    for e in spec['events']:
        name = e['s']
        if name not in SFX: print('unknown sfx:', name); continue
        if name not in cache: cache[name] = SFX[name]()
        place(out, cache[name], e['t'], 0.55 * e.get('v', 1))
    if spec.get('music', 'playful') != 'none':
        moods = spec.get('moods', [])
        base = music_track(total, 'major', drums=spec.get('music') != 'calm')
        sad = music_track(total, 'minor', drums=False)
        tense = music_track(total, 'tense', drums=False)
        ms, mt = mood_mask(total, moods, 'sad'), mood_mask(total, moods, 'tense')
        mb = np.clip(1 - ms - mt, 0, 1)
        bed = base * mb + sad * ms + tense * mt
        bed = norm(bed, 1.0) * 0.27
        fade = np.minimum(1, np.minimum(t_axis(total) / 0.3, (total - t_axis(total)) / 0.8))
        out[:len(bed)] += bed * fade
    out = out[int(frm * SR):int(to * SR)]
    out = np.tanh(out * 1.1) * 0.92
    st = np.stack([out, out], 1)
    with wave.open(sys.argv[2], 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())
    print(f'audio: {sys.argv[2]} ({len(out) / SR:.2f} s, {len(spec["events"])} sfx)')


if __name__ == '__main__':
    main()
