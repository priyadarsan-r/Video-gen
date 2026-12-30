"""Build the whole soundtrack from code: rain, drone, effects and the spoken lines. Writes build/audio.wav (stereo)."""
import json, sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; ep = json.load(open(sys.argv[1])); B = sys.argv[2]; N = int(SR * ep["duration"]); rng = np.random.default_rng(3)
T = lambda d: np.arange(int(SR * d)) / SR
sin = lambda f, t: np.sin(2 * np.pi * f * t)
def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, "hp", fs=SR, output="sos"), x)
    if hi: x = sosfilt(butter(o, hi, "lp", fs=SR, output="sos"), x)
    return x
noise = lambda d: rng.standard_normal(int(SR * d))
def hall(x, secs=1.6, mix=.35):
    n = int(SR * secs); ir = flt(rng.standard_normal(n), 120, 5000) * np.exp(-6.5 * np.arange(n) / n); ir /= np.sqrt((ir ** 2).sum()); x = np.r_[x, np.zeros(n)]; return x + mix * fftconvolve(x, ir)[: len(x)]
unit = lambda x: x / np.abs(x).max()
def note(f, d, dec, parts=((1, 1), (2, .35), (3.01, .15))): t = T(d); return sum(a * sin(f * m, t) for m, a in parts) * np.exp(-t * dec) * np.minimum(1, t * 400)

def buzz(_): t = T(.5); return .5 * unit(flt(np.sign(sin(165, t)) * (.7 + .3 * sin(27, t)), 90, 900) * np.minimum(1, np.minimum(t * 60, (.5 - t) * 40)))
def message(_): x = np.zeros(SR); a, b = note(1318, .5, 9), note(1760, .7, 8); x[: len(a)] += a; x[5000: 5000 + len(b)] += b; return .28 * unit(hall(x, .8, .2))
def hit(_): t = T(2.2); return .75 * unit(hall(sin(48 + 40 * np.exp(-t * 14), t) * np.exp(-t * 3) + .25 * flt(noise(2.2), 200, 1800) * np.exp(-t * 16) + .12 * (sin(622, t) + sin(659, t)) * np.exp(-t * 2.4)))
def boom(_): t = T(2.6); return .95 * unit(sin(36 + 50 * np.exp(-t * 9), t) * np.exp(-t * 1.9) + .3 * flt(noise(2.6), 40, 500) * np.exp(-t * 6))
def thunder(_): t = T(4.5); return .6 * unit(flt(noise(4.5), 30, 260) * (np.exp(-t * 1.1) + .6 * np.exp(-((t - 1.1) / .35) ** 2)) * np.minimum(1, t * 9))
def doorbell(_): x = np.zeros(int(SR * 2.4)); P = ((1, 1), (2.76, .3), (5.4, .12)); a, b = note(659, 1.5, 2.6, P), note(523, 1.7, 2.2, P); x[: len(a)] += a; x[int(.55 * SR): int(.55 * SR) + len(b)] += b; return .5 * unit(hall(x, 1.3, .3))
def heartbeat(s):
    x = np.zeros(int(SR * s["dur"])); p = 0
    while p < s["dur"] - .6:
        for o, g in ((0, 1), (.2, .7)): t = T(.26); q = int((p + o) * SR); x[q: q + len(t)] += g * sin(52 + 30 * np.exp(-t * 30), t) * np.exp(-t * 15) * np.minimum(1, t * 200)
        p += .78
    return .85 * unit(x)
def ringtone(s):
    x = np.zeros(int(SR * s["dur"]))
    for i, f in enumerate([784, 988, 1175, 988, 1319, 1175, 988, 784] * 4):
        q, n = int(i * .15 * SR), note(f, .4, 8); m = min(len(n), len(x) - q)
        if m <= 0: break
        x[q: q + m] += n[:m]
    return .32 * unit(x) * np.minimum(1, (s["dur"] - T(s["dur"])) * 20)
def airport(s):
    d = s["dur"]; t = T(d); x = .5 * unit(flt(noise(d), 200, 1500) * (1 + .4 * sin(.9, t) + .3 * sin(2.3, t))); 
    for i, f in enumerate([880, 698, 784]): n = note(f, 1.1, 2.6); q = int((.15 + i * .32) * SR); n = n[: max(0, len(x) - q)]; x[q: q + len(n)] += .22 * n
    return .2 * x * np.minimum(1, np.minimum(t * 6, (d - t) * 25))
def riser(s): d = s["dur"]; t = T(d); k = t / d; f = 110 * 2 ** (k * 1.6); ph = 2 * np.pi * np.cumsum(f) / SR; return .42 * unit((np.sin(ph) + np.sin(ph * 1.059) + .6 * np.sin(ph * 2.01)) * k ** 2 + .5 * flt(noise(d), 1200, 6000) * k ** 3) * np.minimum(1, (d - t) * 60)
def creak(_): t = T(1.1); f = 210 + 90 * np.sin(t * 4) + 25 * np.sin(t * 31); return .3 * unit(hall(flt(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (rng.random(len(t)) > .35) * np.sin(np.pi * t / 1.1) ** 2, 300, 2600), .8, .3))
def lock(_): 
    x = np.zeros(int(.5 * SR))
    for o, g in ((0, .6), (.07, 1)): t = T(.12); q = int(o * SR); x[q: q + len(t)] += g * (flt(noise(.12), 900, 7000) * np.exp(-t * 70) + sin(2100, t) * np.exp(-t * 55) * .7 + sin(190, t) * np.exp(-t * 30))
    return .85 * unit(hall(x, .7, .25))

fx, amb = np.zeros(N + SR * 6), np.zeros((N, 2)); t = T(ep["duration"])[:N]
for s in ep["sfx"]: x = globals()[s["name"]](s); q = int(s["t"] * SR); m = min(len(x), len(fx) - q); fx[q: q + m] += x[:m]
fx = fx[:N]
# bed: rain on glass in stereo, plus a slow beating drone
for c in (0, 1):
    r = unit(flt(noise(ep["duration"])[:N], 500, 7000, 1)) * .10; d = np.zeros(N); at = rng.integers(0, N - 900, 1500); drop = np.exp(-np.arange(900) / 90) * np.sin(np.arange(900) * .35)
    for a in at: d[a: a + 900] += drop * rng.random()
    amb[:, c] = r + .035 * d + .085 * (sin(55 + .2 * c, t) + .7 * sin(58.27, t) + .5 * sin(82.4, t)) * (.6 + .4 * sin(.07, t)) * np.minimum(1, t / 2)
g = np.ones(N); ramp = int(.35 * SR)
def dip(a, b, lvl):
    k = np.ones(N); i, j = int(a * SR), min(int(b * SR), N); k[i:j] = lvl; k[max(i - ramp, 0): i] = np.linspace(1, lvl, ramp)[-min(i, ramp):] if i else []
    m = min(ramp, N - j); k[j: j + m] = np.linspace(lvl, 1, ramp)[:m]; return k
if ep.get("silence"): g *= dip(*ep["silence"], .22)
for s in ep["shots"]:
    if s["type"] == "call": e = min(x["start"] for x in ep["shots"] if x["start"] > s["start"]); g *= dip(s["start"], e, .15)
    if s["type"] == "end": g[int(s["start"] * SR):] *= .12
vo, duck = np.zeros(N), np.ones(N)
for l in ep["lines"]:
    x, _ = sf.read(f"{B}/{l['id']}.wav"); q = int(l["t"] * SR); m = min(len(x), N - q); vo[q: q + m] += x[:m] * {"whisper": 0.6}.get(l["who"], 1.25); duck *= dip(l["t"], l["t"] + len(x) / SR, .5)
mix = amb * (g * duck)[:, None] + (fx * (1 - .55 * (1 - duck) * 2 * .7))[:, None] * .8 + vo[:, None] * 1.5
mix[-SR // 2:] *= np.linspace(1, 0, SR // 2)[:, None]
sf.write(f"{B}/audio.wav", (np.tanh(mix * 1.1) * .9).astype("float32"), SR)
