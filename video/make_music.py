"""Original soundtrack for the demo: warm pads, a plucked arpeggio, soft drums. Pure numpy, deterministic, no samples.
Usage: python make_music.py out.wav   (needs numpy). Ducks under the voiceover windows listed in VOICE."""
import sys, wave
import numpy as np

SR, DUR, BPM = 48000, 42.0, 100
BEAT = 60 / BPM; BAR = BEAT * 4
VOICE = [(0.7, 3.2), (5.8, 9.8), (11.6, 16.5), (18.4, 22.5), (27.0, 30.8), (33.0, 36.3), (37.3, 41.8)]   # seconds where the narrator speaks
N = int(SR * DUR); t = np.arange(N) / SR
rng = np.random.default_rng(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [55, 60, 64]), (43, [55, 59, 62])]   # Am F C G: (bass, triad)

def add(buf, start, sig, gain=1.0, pan=0.0):
    i = int(start * SR); j = min(N, i + len(sig))
    if i >= N or j <= i: return
    buf[0, i:j] += sig[:j - i] * gain * (1 - max(0, pan)); buf[1, i:j] += sig[:j - i] * gain * (1 + min(0, pan))

def env(n, a, d, sus=0.0):
    x = np.arange(n) / SR; return np.minimum(x / a, 1) * (sus + (1 - sus) * np.exp(-x / d))

def tone(f, n, harm=(1, .5, .25, .12)):
    x = np.arange(n) / SR; return sum(h * np.sin(2 * np.pi * f * (k + 1) * x) for k, h in enumerate(harm))

dry = np.zeros((2, N)); wet = np.zeros((2, N))
for bar in range(int(DUR / BAR) + 1):
    t0 = bar * BAR; bass, tri = CH[bar % 4]
    # pad: three detuned voices per note, slow swell
    n = int(BAR * 1.15 * SR); x = np.arange(n) / SR
    pad_env = np.minimum(x / .9, 1) * np.minimum((BAR * 1.15 - x) / .6, 1)
    for m in tri:
        for d in (-.07, 0, .07):
            f = hz(m) * 2 ** (d / 12); v = tone(f, n, (1, .35, .15)) * pad_env
            add(wet, t0, v, .045, d * 6)
    if t0 >= 4.6:   # bass on the beat, kick on 1 and 3
        for h in range(2):
            ts = t0 + h * 2 * BEAT; nb = int(1.6 * BEAT * SR); add(dry, ts, tone(hz(bass - 12), nb, (1, .3)) * env(nb, .01, .5), .22)
            k = int(.28 * SR); xk = np.arange(k) / SR; add(dry, ts, np.sin(2 * np.pi * (45 * xk + 75 * (1 - np.exp(-xk * 28)) / 28 * 1)) * np.exp(-xk * 14), .55)
    # arpeggio: 8th notes, wider once the app appears
    if t0 >= 1.0:
        pat = [0, 1, 2, 1, 2, 1, 0, 1] if t0 < 4.6 else [0, 1, 2, 3, 2, 1, 2, 3]
        notes = tri + [tri[0] + 12]
        for s in range(8):
            ts = t0 + s * BEAT / 2; nn = int(.55 * SR); m = notes[pat[s] % 4] + (12 if t0 > 20 else 0)
            v = tone(hz(m + 12), nn, (1, .45, .2, .08)) * env(nn, .004, .16)
            add(wet, ts, v, .055, -.5 if s % 2 else .5); add(dry, ts, v, .02, .3 if s % 2 else -.3)
    # hats and a soft clap from the dashboard scene on
    if t0 >= 10.0:
        for s in range(8):
            ts = t0 + s * BEAT / 2 + (BEAT / 4 if s % 2 else 0) * 0
            nh = int(.04 * SR); hat = rng.standard_normal(nh) * env(nh, .001, .008); hat = np.diff(hat, prepend=0)
            add(dry, ts, hat, .05 if s % 2 else .03, .2)
        for s in (1, 3):
            ts = t0 + s * BEAT; nc = int(.16 * SR); clap = rng.standard_normal(nc) * env(nc, .002, .04); add(dry, ts, clap, .05)

# reverb: exponentially decaying noise impulse, FFT convolution on the wet bus
ir_n = int(1.6 * SR); ir = rng.standard_normal((2, ir_n)) * np.exp(-np.arange(ir_n) / SR / .45); ir[:, :int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))
L = N + ir_n; F = lambda a: np.fft.rfft(a, L)
rev = np.stack([np.fft.irfft(F(wet[c]) * F(ir[c]), L)[:N] for c in (0, 1)]) * .06
mix = dry + wet * .6 + rev

# duck under the narrator, fade in and out
g = np.ones(N)
for a, b in VOICE: g[int(a * SR):int(b * SR)] = .38
k = int(.25 * SR); g = np.convolve(g, np.ones(k) / k, mode="same")
g *= np.clip(t / 1.5, 0, 1) * np.clip((DUR - t) / 1.6, 0, 1)
mix *= g
mix = np.tanh(mix * 1.3) / 1.3; mix *= .85 / np.abs(mix).max()
pcm = (mix.T * 32767).astype("<i2")
with wave.open(sys.argv[1], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
