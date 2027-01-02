"""Makes our four characters from the two recorded bases: own face shapes, skin, hair and clothes. Output: assets/film/<name>.json + .bin + .jpg
Model space: metres, Y up, facing -Z, the character's left is -X, arms straight out (the same as the anime models, so all acting code fits)."""
import sys, json, pickle, os, math, numpy as np
from PIL import Image, ImageFilter
HERE = '/tmp/work/film'; OUT = f'{HERE}/assets/film'; os.makedirs(OUT, exist_ok=True)
def cv(a): a = np.asarray(a, float); return np.stack([-a[..., 0], a[..., 2], a[..., 1]], -1)      # Blender -> model space
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); ss = lambda a, b, x: sm((x - a) / (b - a)); unit = lambda v: v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))
JN = ['hips', 'spine', 'chest', 'upperChest', 'neck', 'head'] + [s + b for s in ('left', 'right') for b in ['Shoulder', 'UpperArm', 'LowerArm', 'Hand'] + [f + p for f in ('Index', 'Middle', 'Ring', 'Little') for p in ('Proximal', 'Intermediate', 'Distal')] + ['ThumbMetacarpal', 'ThumbProximal', 'ThumbDistal']]
def parent(n):
    c = {'spine': 'hips', 'chest': 'spine', 'upperChest': 'chest', 'neck': 'upperChest', 'head': 'neck'}
    if n in c: return c[n]
    for s in ('left', 'right'):
        if n.startswith(s):
            b = n[len(s):]
            for a, p in (('Shoulder', 'upperChest'), ('UpperArm', s + 'Shoulder'), ('LowerArm', s + 'UpperArm'), ('Hand', s + 'LowerArm')):
                if b == a: return p
            for a, p in (('Proximal', 'Hand'), ('Intermediate', 'Proximal'), ('Distal', 'Intermediate')):
                if b.endswith(a) and not b.startswith('Thumb'): return s + (p if p == 'Hand' else b.replace(a, p))
            return s + {'ThumbMetacarpal': 'Hand', 'ThumbProximal': 'ThumbMetacarpal', 'ThumbDistal': 'ThumbProximal'}[b]
def joint_of(g):   # which of our joints a bone of the original rig belongs to
    s = {'L': 'left', 'R': 'right'}.get(g[-1]) if g[-2:-1] == '.' else None; b = g[4:].split('.')[0].replace('Finger_', '')
    if s:
        if 'Clavicle' in b or b.startswith('Shoulder'): return s + 'Shoulder'
        if 'pperarm' in b or 'pperArm' in b: return s + 'UpperArm'
        if 'orearm' in b or 'lbow' in b: return s + 'LowerArm'
        for o, k in (('Index', 'Index'), ('Middle', 'Middle'), ('Ring', 'Ring'), ('Pinky', 'Little')):
            if b.startswith(o) and not b.startswith('Ring_'): 
                if 'Carpal' in b: return s + 'Hand'
                i = int(b[len(o)]) - RAIN; return s + 'Hand' if i < 1 else s + k + ['Proximal', 'Intermediate', 'Distal'][min(2, i - 1)]
        if 'Thumb' in b: return s + 'Thumb' + ['Metacarpal', 'Proximal', 'Distal'][min(2, int(b.split('Thumb')[1].strip('_')[0]) - 1)]
        if 'Hand' in b or 'Wrist' in b: return s + 'Hand'
        if any(q in b for q in ('Thigh', 'Shin', 'Foot', 'Toe', 'Knee', 'Hips')): return 'hips'
        return 'head'
    return {'Pelvis': 'hips', 'Hips': 'hips', 'Spine1': 'spine', 'Spine': 'spine', 'Spine2': 'chest', 'RibCage': 'chest', 'Spine3': 'upperChest', 'Chest': 'upperChest', 'Neck': 'neck', 'Scarf1': 'neck', 'Scarf2': 'upperChest', 'Scarf3': 'upperChest'}.get(b, 'head')
def load(n):
    global RAIN; RAIN = n == 'mia'; d = pickle.load(open(f'{HERE}/{n}.pkl', 'rb')); R, D = d['R'], d['D']
    for k, r in R.items():
        r['v'] = cv(r['v']); W = np.zeros((len(r['v']), len(JN)))
        for i, w in enumerate(r['w']):
            for g, x in w: W[i, JN.index(joint_of(g))] += x
        t = W.sum(1); W[:, JN.index('head')] += np.clip(1 - t, 0, 1) if k in ('head',) else (t < 1e-3); r['W'] = W / W.sum(1, keepdims=True)
    for k in D: D[k] = {a: cv(q) for a, q in D[k].items()}
    q = {k: (cv(a), cv(b)) for k, (a, b) in d['J'].items()}; P = {}
    g = (lambda *a: next(q[x] for x in a if x in q))
    P |= dict(hips=g('DEF-Pelvis', 'DEF-Hips')[0], spine=g('DEF-Spine1', 'DEF-Spine')[0] + [0, .06, 0], chest=g('DEF-Spine2', 'DEF-RibCage')[0], upperChest=g('DEF-Spine3', 'DEF-Chest')[0], neck=g('DEF-Neck')[0], head=g('DEF-Head')[0])
    for s, l in (('left', 'L'), ('right', 'R')):
        P[s + 'Shoulder'] = g(f'DEF-Clavicle.{l}', f'DEF-Shoulder.{l}')[0]; P[s + 'UpperArm'] = g(f'DEF-Upperarm1.{l}', f'DEF-UpperArm_1.{l}')[0]; P[s + 'LowerArm'] = g(f'DEF-Forearm1.{l}', f'DEF-Forearm_1.{l}')[0]; P[s + 'Hand'] = g(f'DEF-Hand.{l}', f'DEF-Wrist.{l}')[0]
        for o, k in (('Index', 'Index'), ('Middle', 'Middle'), ('Ring', 'Ring'), ('Pinky', 'Little')):
            for i, p in enumerate(('Proximal', 'Intermediate', 'Distal')): P[s + k + p] = g(f'DEF-{o}{i + 2}.{l}' if RAIN else f'DEF-Finger_{o}{i + 1}.{l}')[0]
        for i, p in enumerate(('Metacarpal', 'Proximal', 'Distal')): P[s + 'Thumb' + p] = g(f'DEF-Thumb{i + 1}.{l}', f'DEF-Finger_Thumb{i + 1}.{l}')[0]
    eye = [q['DEF-Eye.L'][0], q['DEF-Eye.R'][0]]; er = (R['eyes']['v'][:, 1].max() - R['eyes']['v'][:, 1].min()) / 2
    return dict(R=R, D=D, P=P, eye=eye, er=er * (.985 if RAIN else 1))
class Pack:
    def __init__(s, name): s.name = name; s.b = bytearray(); s.h = dict(meshes={})
    def arr(s, a, t):
        a = np.ascontiguousarray(a, t); 
        while len(s.b) % 4: s.b.append(0)
        o = len(s.b); s.b += a.tobytes(); return dict(o=o, n=int(a.size), t=t)
    def mesh(s, name, v, F, W, uvl=None, loops=None, D=None, mat='skin', col=None, **kw):
        """Base vertices drive the movement; drawn vertices are split where the texture is cut."""
        v = np.asarray(v); tri = []; tl = []; i = 0
        for f in F:
            for k in range(1, len(f) - 1): tri.append((f[0], f[k], f[k + 1])); tl.append((i, i + k, i + k + 1))
            i += len(f)
        tri = np.array(tri); tl = np.array(tl); m = dict(mat=mat, **kw); w4 = np.argsort(-W, 1)[:, :4]; x = np.take_along_axis(W, w4, 1); x /= x.sum(1, keepdims=True)
        m |= dict(pos=s.arr(v, 'f4'), tri=s.arr(tri, 'u4'), si=s.arr(w4, 'u1'), sw=s.arr(x, 'f4'))
        if uvl is not None:
            lv = np.concatenate([np.asarray(f) for f in F]); key = np.round(np.column_stack([lv, uvl * 8192])).astype('i8'); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); m |= dict(map=s.arr(lv[first], 'u4'), uv=s.arr(uvl[first], 'f4'), idx=s.arr(inv[tl], 'u4'))
        if col is not None: m['col'] = s.arr(np.clip(col, 0, 1) * 255, 'u1')
        if D:
            m['morph'] = {}
            for k, d in D.items():
                i = np.nonzero(np.abs(d).max(1) > 4e-5)[0]
                if len(i): m['morph'][k] = dict(i=s.arr(i, 'u4'), d=s.arr(np.round(d[i] * 2e5), 'i2'))
        s.h['meshes'][name] = m
    def save(s):
        open(f'{OUT}/{s.name}.bin', 'wb').write(s.b); json.dump(s.h, open(f'{OUT}/{s.name}.json', 'w'), separators=(',', ':')); print(s.name, len(s.b) // 1000, 'kB')
