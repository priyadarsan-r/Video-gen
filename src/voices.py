"""Speak every line of an episode with the free Kokoro voice model, then save a loudness curve for lip-sync."""
import json, sys, pathlib, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly, lfilter, fftconvolve
from kokoro_onnx import Kokoro

SR = 48000
ep = json.load(open("build/ep.json")); out = pathlib.Path("build"); out.mkdir(parents=True, exist_ok=True)
models = pathlib.Path(sys.argv[1])
kokoro = None if all(l.get('take') for l in ep['lines']) else Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
rng = np.random.default_rng(7)

def band(x, lo=None, hi=None, order=4):
    if lo: x = sosfilt(butter(order, lo, "hp", fs=SR, output="sos"), x)
    if hi: x = sosfilt(butter(order, hi, "lp", fs=SR, output="sos"), x)
    return x

def reverb(x, secs, mix, hi=4000):
    n = int(SR * secs); ir = rng.standard_normal(n) * np.exp(-6 * np.arange(n) / n)
    ir = band(ir, 150, hi); ir /= np.sqrt((ir ** 2).sum())
    return np.concatenate([x, np.zeros(n)]) + mix * fftconvolve(np.concatenate([x, np.zeros(n)]), ir)[: len(x) + n]

def whisper(x):
    """Swap the voice's buzz for breath: LPC analysis at 16 kHz, resynthesis with noise."""
    y = resample_poly(x, 1, 3); y = lfilter([1, -.95], [1], y); N, hop, p = 480, 120, 18
    w = np.hanning(N); o = np.zeros(len(y) + N)
    for i in range(0, len(y) - N, hop):
        f = y[i:i + N] * w; r = np.correlate(f, f, "full")[N - 1: N + p]
        if r[0] < 1e-6: continue
        R = np.array([[r[abs(a - b)] for b in range(p)] for a in range(p)]) + np.eye(p) * r[0] * 1e-3
        a = np.linalg.solve(R, r[1:]); g = np.sqrt(max(r[0] - a @ r[1:], 0) / N)
        o[i:i + N] += lfilter([g], np.r_[1, -a], rng.standard_normal(N)) * w
    b = resample_poly(o, 3, 1)[: len(x)]; b = np.pad(b, (0, len(x) - len(b)))
    b *= np.sqrt((x ** 2).mean() / (b ** 2).mean())
    return .38 * x + .75 * band(b, 250)

FX = {
    None: lambda x: reverb(x, .35, .12),
    "whisper": lambda x: reverb(whisper(x), .3, .08),
    "door": lambda x: reverb(band(x, 120, 2600, 2), .7, .28, 2500),
    "door_dark": lambda x: reverb(band(resample_poly(x, 113, 100), 70, 2300, 2), 1.1, .4, 2000),
    "call": lambda x: np.tanh(band(x, 280, 5200, 2) * 2.2) / 1.6,
}
# Recorded takes are already acted: they only get the sound of the place.
LIVE = {
    None: lambda x: reverb(band(x, 70), .30, .07),
    "whisper": lambda x: reverb(band(x, 90), .28, .06),
    "door": FX["door"], "door_dark": FX["door_dark"],
    "call": lambda x: np.tanh(band(x, 220, 6500, 2) * 1.3) / 1.2,
}
meta = {}
for ln in ep["lines"]:
    v = ep["voices"][ln["who"]]
    if ln.get("take"):
        a, sr = sf.read(ln["take"], dtype="float64"); a = resample_poly(a, SR, sr)
        e = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, "same")); loud = np.where(e > e.max() * .03)[0]; a = a[max(loud[0] - 1400, 0): loud[-1] + 3400]; a[:240] *= np.linspace(0, 1, 240); a[-1200:] *= np.linspace(1, 0, 1200)
    else:
        a, sr = kokoro.create(ln.get("say", ln["text"]), voice=v["voice"], speed=v["speed"], lang="en-us"); a = resample_poly(np.asarray(a, float), 2, 1)
        loud = np.where(np.abs(a) > .02)[0]; a = a[max(loud[0] - 900, 0): loud[-1] + 2400]
    spoken = len(a) / SR
    a = (LIVE if ln.get("take") else FX)[v.get("fx")](a / np.abs(a).max()); a *= .1 / np.sqrt((a ** 2).mean())
    sf.write(out / f"{ln['id']}.wav", a.astype("float32"), SR)
    hop = SR // ep["fps"]; env = np.array([np.sqrt((a[i:i + hop] ** 2).mean()) for i in range(0, len(a), hop)])
    meta[ln["id"]] = {"dur": len(a) / SR, "spoken": spoken, "env": [round(float(e), 3) for e in np.clip(env / (env.max() * .8), 0, 1)]}
    print(ln["id"], round(len(a) / SR, 2), ln["text"])
json.dump(meta, open(out / "voices.json", "w"))
