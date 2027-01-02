"""Hair, brows, moustache, clothes and glasses for the four characters."""
from build import *; from scipy.spatial import cKDTree
lin = lambda h: tuple((np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2)
def normals(v, F):
    n = np.zeros_like(v); 
    for f in F:
        a = v[f]; q = np.cross(a[2 % len(f)] - a[0], a[-1] - a[1]); n[f] += q
    return unit(n)
class Solid:   # distance to a surface, good enough for combing
    def __init__(s, v, F, N=None): s.v = v; s.n = normals(v, F) if N is None else N; s.t = cKDTree(v)
    def d(s, p): dd, i = s.t.query(p, k=3); w = 1 / (dd + 1e-5); w /= w.sum(1, keepdims=True); n = unit((s.n[i] * w[..., None]).sum(1)); c = (s.v[i] * w[..., None]).sum(1); return ((p - c) * n).sum(1), n
def sample(v, F, mask, N, r, skip=None):
    T = np.array([(f[0], f[k], f[k + 1]) for i, f in enumerate(F) for k in range(1, len(f) - 1) if skip is None or not skip[i]]); a = v[T]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1); c = a.mean(1); ar = ar * mask(c); i = r.choice(len(T), N, p=ar / ar.sum()); u = r.random((N, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); b = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); return (a[i] * b[..., None]).sum(1), T[i], b
def grow(root, d0, S, L, target, solid, off, stiff=.35, jitter=.0):
    """Combs strands step by step. target(p, t, i) gives the wished direction; strands stay `off` above the skin."""
    N = len(root); P = np.zeros((N, S, 3)); P[:, 0] = root; d = unit(d0); p = root.copy(); ds = (L / (S - 1))[:, None]; M = 3
    for k in range(1, S):
        for m in range(M):
            t = (k - 1 + m / M) / (S - 1); w = unit(target(p, t)); d = unit(d * (1 - stiff / M * 1.6) + w * (stiff / M * 1.6)); p = p + d * ds / M; h, n = solid.d(p); need = off * min(1, t * 5 + .15); q = np.clip(need - h, 0, .02)[:, None]; p = p + n * q; d = unit(d - n * np.minimum(0, (d * n).sum(1, keepdims=True)) * (h < need + .004)[:, None])
        P[:, k] = p
    return P
def clump(P, n, r, pull=.55, pw=1.3, keep=None):
    N, S, _ = P.shape; c = r.choice(N, n, replace=False); _, j = cKDTree(P[c, 0] * 1.0).query(P[:, 0]); t = np.linspace(0, 1, S)[None, :, None] ** pw; C = P[c][j]; rel = P - C; f = pull * (.75 + .5 * r.random((N, 1, 1))); return P - rel * t * np.clip(f, 0, .97), j
def add(k, name, P, N, w, r, o, **kw):
    ns, S, _ = P.shape; g = k.h['meshes']; g[name] = dict(hair=1, seg=S, p=k.arr(P, 'f4'), nr=k.arr(np.clip(N * 127, -127, 127), 'i1'), w=k.arr(np.broadcast_to(w, ns), 'f4'), r=k.arr(r.integers(0, 256, ns), 'u1'), o=o, **kw)
def vol(P, c, solid=None, mix=.55):   # a soft overall direction for shading, instead of noisy single hairs
    a = unit(P - c); t = unit(np.gradient(P, axis=1)); a = unit(a - t * (a * t).sum(-1, keepdims=True) * .6); return a
def groom(n, c, b, k):
    r = np.random.default_rng(11); R, P0 = b['R'], b['P']; h = R['head']; V, F = h['v'], h['f']; so = Solid(V, F); ex, ey, ez = abs(b['eye'][0][0]), b['eye'][0][1], b['eye'][0][2]; top = V[:, 1].max(); back = V[V[:, 1] > ey - .02][:, 2].max(); cz = (back + ez) / 2 + .01; C = np.array([0, ey + .035, cz]); hair = dict(c1=c['hair'][0], c2=c['hair'][1], gloss=c.get('gloss', 1)); W = lambda a, q: q * (a if np.ndim(a) else 1)
    low, high = ey - .055, top
    def line(p, f=0, side=0, nape=0, male=0):   # inside the hairline?
        x, y, z = abs(p[:, 0]), p[:, 1], p[:, 2]; q = (z - ez) / (back - ez); hl = np.interp(q, [-.3, 0, .10, .20, .30, .36, .44, .62, 1.2], [ey + .078 + f, ey + .070 + f, ey + .060 + f, ey + .040, ey + .012, ey - .030, ey - .034, ey - .060 + nape, ey - .085 + nape]) if male else np.interp(q, [-.3, .05, .22, .42, .52, .62, 1.2], [ey + .078 + f, ey + .070 + f, ey + .050 + side, ey + .012 + side, ey - .012, ey - .060 + nape, ey - .085 + nape]); return ss(hl - .004, hl + .004, y + .002 * np.sin(x * 900))
    if n == 'mia':
        part = -.026; N = 17000; S = 22; root, _, _ = sample(V, F, line, N, r, h['ear']); sd = np.where(root[:, 0] > part + .004 * np.sin(root[:, 2] * 160), 1., -1.); lay = r.random(N) ** .7; off = .003 + .019 * lay * (.45 + .55 * ss(ey - .02, top - .01, root[:, 1])); q = (root[:, 2] - ez) / (back - ez); end = ey - .125 + c.get('short', 0) + .018 * np.clip(1 - q, 0, 1) * -1 + .016 * r.random(N) ** 2; front = 1 - ss(.10, .42, q)
        L = (root[:, 1] - end) * 1.10 + .085 * ss(ey + .05, top, root[:, 1]) + .02 * front
        def tg(p, t): y = p[:, 1]; out = np.stack([sd * (1.0 + .3 * front), np.full(N, -.55) - 1.5 * t, .55 * front + .25 * (q - .5)], 1); dn = np.stack([sd * (.10 - .55 * ss(.72, 1, t) * np.ones(N)), np.full(N, -1.), np.where(q < .45, -.10 * ss(.5, 1., t), .12 - .55 * ss(.7, 1., t))], 1); a = ss(.12, .42, t + .25 * ss(top - .01, ey, root[:, 1]))[:, None]; o = out * (1 - a) + dn * a; fz = (1 - ss(ez - .01, ez + .05, p[:, 2])) * (1 - ss(.080, .094, abs(p[:, 0]))) * (1 - ss(ey + .055, ey + .085, p[:, 1])); o[:, 0] += sd * 4.5 * fz; return o
        d0 = so.d(root)[1] * .30 + np.stack([sd * .9, np.zeros(N), .2 * front], 1); P = grow(root, d0, S, L, tg, so, off, .5); bad = ((abs(P[..., 0]) < .070) & (P[..., 2] < ez - .0) & (P[..., 1] < ey + .050)).any(1); ok = ~bad; P = P[ok]; N = len(P); sd = sd[ok]; P, j = clump(P, 420, r, .5); P += np.stack([np.sin(np.linspace(0, 5, S)[None] + j[:, None]) * .0016, 0 * P[..., 1], np.cos(np.linspace(0, 4.4, S)[None] + j[:, None] * 2) * .0016], -1) * np.linspace(0, 1, S)[None, :, None]; bad = ((abs(P[..., 0]) < .074) & (P[..., 2] < ez + .035) & (P[..., 1] < ey + .045)).any(1) | ((abs(P[..., 0]) < .066) & (P[..., 2] < ez + .075) & (P[..., 1] < ey - .06)).any(1); P = P[~bad]; N = len(P); add(k, 'hair', P, vol(P, C), np.full(N, .00052), r, hair)
    elif n == 'lily':
        N = 9000; S = 12; root, _, _ = sample(V, F, lambda p: line(p, .012, .006), N, r, h['ear']); sid = np.sign(root[:, 0]); tp = ss(ey + .05, ey + .11, root[:, 1]); L = .010 + .016 * tp * r.random(N); swirl = lambda p, t: np.stack([sid * .5 + .5 * np.sin(root[:, 2] * 60), -.25 - .6 * (1 - tp), .1 - .6 * tp * (1 - t)], 1); P = grow(root, so.d(root)[1] * .6 + swirl(root, 0) * .7, S, L, swirl, so, .0015 + .004 * r.random(N), .5); P, j = clump(P, 260, r, .75); add(k, 'hair', P, vol(P, C), np.full(N, .00040), r, hair)
    elif n == 'nora':
        part = .020; N = 15000; S = 20; root, _, _ = sample(V, F, lambda p: line(p, .004), N, r, h['ear']); sd = np.where(root[:, 0] > part, 1., -1.); root[:, 0] -= sd * .004 * (abs(root[:, 0] - part) < .008); bun = np.array([0, ey - .012, back + .030]); lay = r.random(N); off = .003 + .013 * lay * (.5 + .5 * ss(ey, top, root[:, 1])); dist = np.linalg.norm(root - bun, axis=1); L = dist * 1.16
        q = (root[:, 2] - ez) / (back - ez); front = 1 - ss(.05, .55, q)
        def tg(p, t): to = unit(bun - p); w = np.stack([sd * (1.1 * front + .2), -.9 * front - .1, .45 + 0 * front], 1); a = ss(.05, .55, t + .0 * q)[..., None] if np.ndim(t) else ss(.05, .5, t); return w * (1 - a) + to * (.6 + a)
        P = grow(root, so.d(root)[1] * .35 + np.stack([sd * .8, 0 * sd, .4 + 0 * sd], 1), S, L, tg, so, off, .55); ev = V[np.unique(np.concatenate([f for f, q0 in zip(F, h['ear']) if q0]))]; dd = cKDTree(ev).query(P.reshape(-1, 3))[0].reshape(P.shape[:2]); lo = (P[..., 1] < ey + .012) & (P[..., 2] < ez + .085); P = P[~(lo | ((dd < .007) & (P[..., 1] < ey + .03))).any(1)]; N = len(P); P, j = clump(P, 300, r, .35); add(k, 'hair', P, vol(P, C), np.full(N, .00050), r, hair)
        M = 5200; a = r.random(M) * 6.283; rr = .019 * r.random(M) ** .5; ph = r.random(M) * 6.283; t = np.linspace(0, 1, S)[None]; A = a[:, None] + t * 2.6; rad = .020; u = ph[:, None] + t * 2.2; x = (rad + rr[:, None] * np.cos(u)) * np.cos(A); y = (rad + rr[:, None] * np.cos(u)) * np.sin(A); z = rr[:, None] * np.sin(u) * 1.1; B = np.stack([x, y, z + .006], -1) * 1.12 + bun; add(k, 'bun', B, unit(B - bun + [0, 0, -.004]), np.full(M, .0005), r, hair)
    elif n == 'leo':
        N = 17000; S = 14; root, _, _ = sample(V, F, lambda p: line(p, .004, .004, .006, 1), N, r, h['ear']); q = (root[:, 2] - ez) / (back - ez); tp = ss(ey + .060, ey + .095, root[:, 1]); front = 1 - ss(.15, .75, q); nn = so.d(root)[1]; sid = np.sign(root[:, 0]); L = .010 + .012 * ss(ey, ey + .06, root[:, 1]) + tp * (.030 + .022 * front) * (.8 + .35 * r.random(N)); off = .002 + tp * (.006 + .010 * r.random(N))
        def tg(p, t): up = np.stack([.16 + .30 * np.sin(root[:, 2] * 90 + root[:, 0] * 40), .95 - 1.5 * t * (.4 + .6 * (1 - front)), -.55 * front + .55 * (1 - front) + 1.0 * t * front], 1); sdn = np.stack([sid * .12, -1 + 0 * sid, .75 + 0 * sid], 1); return up * tp[:, None] + sdn * (1 - tp[:, None])
        P = grow(root, nn * .9 + tg(root, 0) * .6, S, L, tg, so, off, .5); P, j = clump(P, 420, r, .70, 1.); add(k, 'hair', P, vol(P, C), np.full(N, .00055), r, hair)
    else:
        N = 15000; S = 14; root, _, _ = sample(V, F, lambda p: line(p, .012, .006, .008, 1), N, r, h['ear']); q = (root[:, 2] - ez) / (back - ez); tp = ss(ey + .060, ey + .095, root[:, 1]); front = 1 - ss(.15, .75, q); nn = so.d(root)[1]; sid = np.sign(root[:, 0]); L = .013 + .010 * ss(ey, ey + .06, root[:, 1]) + tp * (.034 + .010 * front) * (.85 + .3 * r.random(N)); off = .002 + tp * (.004 + .008 * r.random(N))
        def tg(p, t): up = np.stack([.55 + 0 * front, .62 - 1.2 * t + 0 * front, -.25 * front + .55 + .5 * t], 1); sdn = np.stack([sid * .15, -1 + 0 * sid, .9 + 0 * sid], 1); return up * tp[:, None] + sdn * (1 - tp[:, None])
        P = grow(root, nn * .7 + tg(root, 0) * .7, S, L, tg, so, off, .5); P, j = clump(P, 300, r, .7); add(k, 'hair', P, vol(P, C), np.full(N, .00055), r, hair)
    brows(n, c, b, k, r, so)
def brows(n, c, b, k, r, so):
    R = b['R']; B = R['brows']; v = B['v']; D = b['D']['brows']; fine = dict(mia=.62, nora=.46, leo=.95, dad=1.0, lily=.34)[n]
    k.mesh('brows', v, B['f'], B['W'] * 0 + np.eye(len(JN))[JN.index('head')], D=D, mat='none'); N = 2600; S = 6; root, T, bc = sample(v, B['f'], lambda p: 1 + 0 * p[:, 0], N, r)
    for s in (1, -1):
        m = np.sign(root[:, 0]) == s; x = abs(root[m, 0]); lo, hi = x.min(), x.max(); g = v[np.sign(v[:, 0]) == s]; bi = np.linspace(lo, hi, 9); mid = np.array([[g[np.argsort(abs(abs(g[:, 0]) - q))[:24], a].mean() for a in (1, 2)] for q in bi]); u = (x - lo) / (hi - lo); y0 = np.interp(x, bi, mid[:, 0]); th = fine * (1 - .55 * u); root[m, 1] = y0 + (root[m, 1] - y0) * th
    x = abs(root[:, 0]); u = (x - x.min()) / (x.max() - x.min()); sd = np.sign(root[:, 0]); nn = so.d(root)[1]; L = (.0085 if n != 'dad' else .0115) * (.7 + .5 * r.random(N)); d = np.stack([sd * (.55 + .6 * u), .95 - 1.25 * u, .25 + 0 * u], 1); d = unit(d - nn * (d * nn).sum(1, keepdims=True) + nn * .22); t = np.linspace(0, 1, S)[None, :, None]; h0 = so.d(root)[0]; root = root - nn * (h0 - .0006)[:, None]; P = root[:, None] + d[:, None] * L[:, None, None] * t + np.stack([sd * .2, -.5 + 0 * u, 0 * u], 1)[:, None] * L[:, None, None] * t ** 2 * .5
    add(k, 'browhair', P, np.repeat(nn[:, None], S, 1), np.full(N, .00042), r, dict(c1=c['brow'], c2=tuple(np.array(c['brow']) * 1.5), gloss=.35), face=1, ride='brows', rt=k.arr(T, 'u4'), rb=k.arr(bc, 'f4'))
    if n in ('mia', 'nora'):      # wide eyes: the lashes stay on the lid edge
        hv = R['head']['v']; lv = R['lashes']['v']; dq, iq = cKDTree(hv).query(lv, k=6); wq = 1 / (dq + 1e-4) ** 2; wq /= wq.sum(1, keepdims=True)
        for sd_ in 'LR': b['D']['lashes']['wide' + sd_] = (b['D']['head']['wide' + sd_][iq] * wq[..., None]).sum(1) * 1.0 + np.array([0, .0, -.0035]) * (np.sign(lv[:, :1]) == (-1 if sd_ == 'L' else 1))
    if n in ('mia', 'nora'): k.mesh('lashes', R['lashes']['v'], R['lashes']['f'], np.repeat(np.eye(len(JN))[JN.index('head')][None], len(R['lashes']['v']), 0), D=b['D']['lashes'], mat='plain', o=dict(c1=(.008, .005, .005), rough=.6))
