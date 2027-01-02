"""Gives every take the one fixed voice of its character (Chatterbox voice conversion, MIT) and measures sound quality, likeness and melody.
match.py <folder with takes> <out> <who>"""
import glob, json, os, sys, numpy as np, torch, librosa, soundfile as sf
from chatterbox.vc import ChatterboxVC; from speechmos import dnsmos
src, out, who = sys.argv[1:4]; os.makedirs(out, exist_ok=True); torch.set_num_threads(os.cpu_count()); vc = ChatterboxVC.from_pretrained('cpu')
def emb(w, sr): e = vc.s3gen.embed_ref(torch.from_numpy(w).float(), sr, device='cpu')['embedding'].flatten(); return torch.nn.functional.normalize(e, dim=0)
def melody(x, s=16000):
    n = 640; w = np.hanning(n); o = []
    for i in range(0, len(x) - n, 160):
        f = np.fft.rfft(x[i:i + n] * w, 2048); c = np.fft.irfft(abs(f) ** 2)[:n]; j = 27 + int(np.argmax(c[27:267]))
        if c[0] > .05 and c[j] > .5 * c[0]: o.append(s / j)
    return np.array(o)
HEARD = {}; [HEARD.update(json.load(open(h))) for h in glob.glob(f'{src}/heard*.json')]      # word check: {take: [said correctly, what was heard]}
def measure(f, ref):
    w, sr = librosa.load(f, sr=24000); w = w / max(1, abs(w).max()); x = librosa.resample(w, orig_sr=24000, target_sr=16000); f0 = melody(x); d = dnsmos.run((x / max(1, abs(x).max())), 16000)
    return dict(sec=round(len(w) / 24000, 2), clear=round(float(d['sig_mos']), 2), human=round(float(d['p808_mos']), 2), pitch=round(float(np.median(f0))) if len(f0) else 0, melody=round(float(np.std(12 * np.log2(f0 / np.median(f0)))), 1) if len(f0) else 0, same=round(float(emb(w, 24000) @ ref), 2))
R = {}
with torch.inference_mode():
    F = sorted(glob.glob(f'{src}/ref-{who}.*.wav')); z = torch.zeros(192); M = {f: measure(f, z) for f in F}; best = max(M, key=lambda f: M[f]['human'] + M[f]['clear']); print(who, 'voice from', best, M, flush=True); w, sr = librosa.load(best, sr=24000); ref = emb(w, sr); sf.write(f'{out}/ref-{who}.wav', w, sr); vc.set_target_voice(best)
    done = {}
    for f in sorted(glob.glob(f'{src}/{who}-*.wav')):
        n = os.path.basename(f); k = n.split('.')[0]
        if HEARD and not HEARD.get(n, [0])[0] or done.get(k, 0) >= 3: continue      # only takes with the right words, three for each line
        done[k] = done.get(k, 0) + 1
        if not os.path.exists(f'{out}/{n}'): sf.write(f'{out}/{n}', vc.generate(f)[0].numpy(), vc.sr)
        R[n] = dict(acted=measure(f, ref), matched=measure(f'{out}/{n}', ref)); print(n, json.dumps(R[n]), flush=True)
json.dump(R, open(f'{out}/scores-{who}.json', 'w'), indent=1)
