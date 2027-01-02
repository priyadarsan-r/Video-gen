"""Keeps the best take of each line: right words, clear, human, lively, and in the voice of its character.
pick.py <story folder> <matched folder>      writes assets/voices/<line>.flac"""
import glob, json, os, sys, numpy as np, soundfile as sf; sys.path.insert(0, os.path.dirname(__file__)); from lines import lines
L, D = lines(sys.argv[1]), sys.argv[2]; S, H = {}, {}; os.makedirs('assets/voices', exist_ok=True)
for f in glob.glob(f'{D}/scores-*.json'): S.update(json.load(open(f)))
for f in glob.glob(f'{D}/heard*.json'): H.update(json.load(open(f)))
def brisk(w, sr, most=.24):      # no dead air: trims the ends, and no pause inside a line is longer than this
    h = sr // 100; e = np.array([np.sqrt((w[i:i + h] ** 2).mean()) for i in range(0, len(w) - h, h)]); q = e < max(.004, .035 * e.max()); on = np.flatnonzero(~q); a, b = max(0, on[0] - 4), min(len(e), on[-1] + 12); keep, run = [], 0
    for i in range(a, b):
        run = run + 1 if q[i] else 0; keep.append(i) if run <= most * 100 else None
    o = w[a * h:a * h]; f = np.linspace(0, 1, h); last = None
    for i in keep:
        c = w[i * h:(i + 1) * h].copy()
        if last is not None and i != last + 1: c = c * f + w[(last + 1) * h:(last + 2) * h] * (1 - f)
        o = np.concatenate([o, c]); last = i
    return o
for k, l in L.items():
    T = [(n, v['matched']) for n, v in S.items() if n.startswith(k + '.')]; words = max(1, len(l['text'].split()))
    def score(n, m): r = m['sec'] / words; return 2 * bool(H.get(n, [0])[0]) + m['human'] + .5 * m['clear'] + 1.5 * m['same'] + .06 * min(m['melody'], 6) - .9 * max(0, m['sec'] - .45 - .36 * words) - (.5 if r < .16 else 0)
    n, m = max(T, key=lambda t: score(*t)); w, sr = sf.read(f'{D}/{n}'); a = len(w) / sr; w = brisk(w, sr); sf.write(f'assets/voices/{k}.flac', w, sr); print(f'{a:.1f}>{len(w) / sr:.1f}', 'ok ' if H.get(n, [0])[0] else 'BAD', n, round(score(n, m), 2), m['same'], '|', l['text'], '|', H.get(n, ['', ''])[1])
