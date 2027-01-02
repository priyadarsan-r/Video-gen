"""Clothes, hands, glasses, earrings. Everything follows the same joints as the body."""
from groom import *
def smooth(v, F, it, lock=None, k=.5):
    import scipy.sparse as sp; e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); n = len(v); A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1; v = v.copy()
    for _ in range(it): q = (A @ v) / d[:, None]; q = v + (q - v) * k; v = q if lock is None else np.where(lock[:, None], v, q)
    return v
def sub(v, F, W, *more):   # keeps only the points that are used
    u = np.unique(np.concatenate([np.asarray(f) for f in F])); m = np.full(len(v), -1); m[u] = np.arange(len(u)); return [v[u], [m[np.asarray(f)] for f in F], W[u], *[a[u] for a in more]]
def loops(F):   # open borders, each as an ordered ring
    E = {}
    for f in F:
        for i in range(len(f)): a, b = f[i], f[(i + 1) % len(f)]; E[(a, b)] = 1
    nx = {a: b for a, b in E if (b, a) not in E}; out = []
    while nx:
        a = next(iter(nx)); L = []
        while a in nx: L.append(a); a = nx.pop(a)
        out.append(L)
    return out
def subdiv(v, F, W):   # one Catmull-Clark style split, without moving open borders much
    E = {}; nv = list(v); nw = list(W); N = len(v); fp = np.array([v[f].mean(0) for f in F]); fw = np.array([W[f].mean(0) for f in F]); ef = {}
    for i, f in enumerate(F):
        for j in range(len(f)): ef.setdefault(tuple(sorted((int(f[j]), int(f[(j + 1) % len(f)])))), []).append(i)
    ks = list(ef); ei = {e: N + len(F) + i for i, e in enumerate(ks)}; ep = np.array([(v[a] + v[b]) / 2 if len(ef[(a, b)]) == 1 else (v[a] + v[b] + fp[ef[(a, b)][0]] + fp[ef[(a, b)][1]]) / 4 for a, b in ks]); ew = np.array([(W[a] + W[b]) / 2 for a, b in ks])
    val = np.zeros(N); Q = np.zeros((N, 3)); Rr = np.zeros((N, 3)); ec = np.zeros(N); bd = np.zeros(N, bool); bs = np.zeros((N, 3))
    for i, f in enumerate(F): val[f] += 1; Q[f] += fp[i]
    for (a, b), fs in ef.items():
        m = (v[a] + v[b]) / 2; Rr[a] += m; Rr[b] += m; ec[a] += 1; ec[b] += 1
        if len(fs) == 1: bd[a] = bd[b] = 1; bs[a] += m; bs[b] += m
    vv = (Q / val[:, None] + 2 * Rr / ec[:, None] + (val - 3)[:, None] * v) / val[:, None]; vv = np.where(bd[:, None], v * .5 + bs * .25, vv); G = []
    for i, f in enumerate(F):
        n = len(f)
        for j in range(n): G.append(np.array([f[j], ei[tuple(sorted((int(f[j]), int(f[(j + 1) % n]))))], N + i, ei[tuple(sorted((int(f[j]), int(f[j - 1]))))]]))
    return np.concatenate([vv, fp, ep]), G, np.concatenate([W, fw, ew])
def clothuv(v, F, arm, P):
    lv = np.concatenate(F); out = np.zeros((len(lv), 2)); i = 0; sy = P['leftUpperArm'][1]; sz = P['leftUpperArm'][2]
    for f in F:
        q = v[f]; n = len(f)
        if arm[f].mean() > .5: a = np.arctan2(q[:, 2] - sz, q[:, 1] - sy); a = np.where(a - a[0] > 3.14, a - 6.2832, np.where(a - a[0] < -3.14, a + 6.2832, a)); out[i:i + n] = np.stack([a * .05, abs(q[:, 0])], 1)
        else: a = np.arctan2(q[:, 0], -q[:, 2] + .01); a = np.where(a - a[0] > 3.14, a - 6.2832, np.where(a - a[0] < -3.14, a + 6.2832, a)); out[i:i + n] = np.stack([a * .125, q[:, 1]], 1)
        i += n
    return out
def resample(p, n):
    p = np.vstack([p, p[:1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, s[-1], n, endpoint=False); return np.stack([np.interp(t, s, p[:, a]) for a in range(3)], 1), s[-1]
def ring(pts, prof, n=120, smooth_it=6, up=None):
    """Sweeps a profile (list of outward/up offsets, can depend on the angle) around a closed ring."""
    p, L = resample(pts, n)
    for _ in range(smooth_it): p = p * .5 + (np.roll(p, 1, 0) + np.roll(p, -1, 0)) * .25
    c = p.mean(0); t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); U = np.array([0, 1., 0]) if up is None else unit(np.array(up, float)); o = unit(p - c); o = unit(o - t * (o * t).sum(1, keepdims=True)); o = unit(o - U * (o @ U)[:, None]); ang = np.arctan2(p[:, 0] - c[0], -(p[:, 2] - c[2])); pr = prof(ang); m = pr.shape[1]; v = (p[:, None] + o[:, None] * pr[..., :1] + U * pr[..., 1:]).reshape(-1, 3); F = []; uv = []
    for i in range(n):
        for j in range(m): a = i * m + j; b = ((i + 1) % n) * m + j; c2 = ((i + 1) % n) * m + (j + 1) % m; d = i * m + (j + 1) % m; F.append(np.array([a, d, c2, b])); uv += [(i * L / n, j / m * .05), (i * L / n, (j + 1) / m * .05), ((i + 1) * L / n, (j + 1) / m * .05), ((i + 1) * L / n, j / m * .05)]
    return v, F, np.array(uv), p
def tube(pts, r, n=10, closed=False):
    p = np.array(pts, float); t = unit(np.gradient(p, axis=0)) if not closed else unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); a = unit(np.cross(t, [.13, .97, .21])); b = np.cross(t, a); q = np.linspace(0, 6.2832, n, endpoint=False); r = np.broadcast_to(r, len(p)); v = (p[:, None] + r[:, None, None] * (a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None])).reshape(-1, 3); F = []; N = len(p)
    for i in range(N if closed else N - 1):
        for j in range(n): i2 = (i + 1) % N; F.append(np.array([i * n + j, i2 * n + j, i2 * n + (j + 1) % n, i * n + (j + 1) % n]))
    return v, F
def ball(c, r, a=10, b=8):
    th = np.linspace(0, 6.2832, a, endpoint=False); ph = np.linspace(.15, 2.99, b); v = np.array([[c[0] + r * np.sin(q) * np.cos(t), c[1] + r * np.cos(q), c[2] + r * np.sin(q) * np.sin(t)] for q in ph for t in th]); F = [np.array([i * a + j, i * a + (j + 1) % a, (i + 1) * a + (j + 1) % a, (i + 1) * a + j]) for i in range(b - 1) for j in range(a)]; return v, F
def join(L): v = []; F = []; o = 0; [(v.append(a), F.extend([f + o for f in b]), o := o + len(a)) for a, b in L]; return np.concatenate(v), F
J1 = lambda n, j: np.repeat(np.eye(len(JN))[JN.index(j)][None], n, 0)
def orient(v, F): n = normals(v, F); c = v.mean(0); return F if ((v - c) * n).sum() > 0 else [f[::-1] for f in F]
def wear(n, c, b, k):
    R, P = b['R'], b['P']; B = R['body']; V, F, W = B['v'], [np.asarray(f) for f in B['f']], B['W']; rain = c['base'] == 'mia'; A = JN.index; W = W.copy(); xb = (abs(V[:, 0]) > .25) & (W[:, A('head')] > .02); W[xb] = W[~xb][cKDTree(V[~xb]).query(V[xb])[1]]; armc = [A(s + q) for s in ('left', 'right') for q in ('UpperArm', 'LowerArm', 'Hand')] + [i for i, q in enumerate(JN) if any(t in q for t in ('Index', 'Middle', 'Ring', 'Little', 'Thumb'))]; arm = W[:, armc].sum(1); hx = abs(P['leftHand'][0]); ny = P['neck'][1]; hy = P['hips'][1]
    sk = lambda nm, FF: (lambda q: k.mesh(nm, q[0], q[1], q[2], np.full((sum(len(f) for f in q[1]), 2), .004), mat='skin', o=dict(oil=.8), col=np.zeros((len(q[0]), 3)), tex='skin'))(sub(V, FF, W_ if nm == 'bust' else W))
    sk('hands', [f for f in F if abs(V[f, 0]).min() > hx - .035 and V[f, 1].min() > hy + .1])
    st = dict(mia=(.013, .012, 14), nora=(.0045, .004, 5), leo=(.014, .013, 12), dad=(.011, .011, 12))[n]; fy, by = dict(mia=(-.045, -.010), nora=(-.075, -.030), leo=(-.040, -.004), dad=(-.030, .004))[n]; z0, z1 = V[abs(V[:, 1] - ny) < .03][:, 2].min(), V[abs(V[:, 1] - ny) < .03][:, 2].max()
    zc = (z0 + z1) / 2; rx, rf, rb, dep = dict(mia=(.072, .095, .060, .052), nora=(.094, .135, .070, .078), leo=(.088, .110, .066, .062), dad=(.080, .100, .062, .050))[n]
    nl = lambda p: np.where(p[..., 1] > ny + .035, -1, (np.sqrt((p[..., 0] / rx) ** 2 + ((p[..., 2] - zc) / np.where(p[..., 2] < zc, rf, rb)) ** 2 + (np.minimum(0, p[..., 1] - ny) / dep) ** 2) - 1)) * .06
    N0 = normals(V, F); keep = [f for f in F if abs(V[f, 0]).max() < hx - .012 and V[f, 1].min() > hy - .03 and nl(V[f].mean(0)) > 0 and W[f][:, A('hips')].max() < .98]
    hv = R['head']['v']; he = hv[[i for l in loops([np.asarray(f) for f in R['head']['f']]) for i in l]]; he = he[he[:, 1] < ny + .06]; dd, ii = cKDTree(he).query(V); m = (dd < .012) & (V[:, 1] > ny - .05); V = np.where((m & rain)[:, None], he[ii], V)
    dn = ss(.000, .020, nl(V))[:, None] * (.010 if rain else .016); V0 = V; V = V - N0 * dn      # skin sinks under the cloth
    Fb = [f for f in F if nl(V[f].mean(0)) < .022 and V[f, 1].min() > ny - .19 and V[f, 1].max() < ny + .03]
    if rain:      # the neck skin continues a little way up under the edge of the head
        lp = max(loops(Fb), key=lambda l: V[l][:, 1].mean() * (len(l) > 20)); ce = V[lp].mean(0); pr_ = V[lp]; o_ = pr_ - ce; o_[:, 1] = 0; o_ /= np.linalg.norm(o_, axis=1, keepdims=True); m_ = len(lp); R1 = pr_ - o_ * .0012 + [0, .003, 0]; R2 = pr_ - o_ * .0080 + [0, .012, 0]; nb = len(V); V = np.concatenate([V, R1, R2]); W_ = np.concatenate([W, W[lp], W[lp]])
        for a0, b0 in ((np.array(lp), nb + np.arange(m_)), (nb + np.arange(m_), nb + m_ + np.arange(m_))): Fb += [np.array([a0[(q + 1) % m_], a0[q], b0[q], b0[(q + 1) % m_]]) for q in range(m_)]
    else: W_ = W
    W0 = W; W = W_; sk('bust', Fb); W = W0
    V = V0; v, G, w, nn, a = sub(V, keep, W, N0, arm); v = v + nn * (st[0] * (1 - a) + st[1] * a)[:, None]; v = smooth(v, G, st[2]); 
    if rain: v, G, w2 = subdiv(v, G, np.column_stack([w, a])); w, a = w2[:, :-1], w2[:, -1]
    for l in [l for l in loops(G) if len(l) > 12 and v[l][:, 1].mean() > hy + .1]:      # clean edges
        p, _ = resample(v[l], 240)
        for _ in range(60 if n != 'nora' else 40): p = p * .5 + (np.roll(p, 1, 0) + np.roll(p, -1, 0)) * .25
        lock = np.zeros(len(v), bool); lock[l] = 1; v[l] = p[cKDTree(p).query(v[l])[1]]; near_ = cKDTree(v[l]).query(v)[0] < .03; u = smooth(v, G, 6, lock); v = np.where((near_ & ~lock)[:, None], u, v); print('  edge', len(l), np.round(p.mean(0), 3))
    nn = normals(v, G); q = ss(hx - .10, hx - .03, abs(v[:, 0])) * (n != 'nora'); v = v + nn * (.006 * q + .004 * q * np.sin(abs(v[:, 0]) * 210))[:, None]
    el = np.exp(-((abs(v[:, 0]) - abs(P['leftLowerArm'][0])) / .05) ** 2) * a; v = v + nn * (el * .003 * np.sin(abs(v[:, 0]) * 260 + v[:, 1] * 90) * (1 if n != 'nora' else .3))[:, None]
    ck = dict(mia=dict(c1=lin('#e9dcc3'), c2=lin('#cdb894'), kind=0, scale=125), nora=dict(c1=lin('#2c0f2c'), c2=lin('#441a40'), kind=1, scale=900, fuzz=2.6), leo=dict(c1=lin('#3d6ea0'), c2=lin('#2f5781'), kind=1, scale=420, fuzz=1.1), dad=dict(c1=lin('#2f5a43'), c2=lin('#234635'), kind=0, scale=150))[n]
    col = np.zeros((len(v), 3)); k.mesh('top', v, G, w / w.sum(1, keepdims=True), clothuv(v, G, a, P), mat='cloth', o=ck, col=col); T = cKDTree(v); near = lambda p: (lambda i: w[i].mean(1))(T.query(p, k=4)[1]); circ = lambda e, a1, a2, tilt=0: np.stack([e[0] + a1 * np.cos(np.linspace(0, 6.2832, 14, endpoint=False)), e[1] + a2 * np.sin(np.linspace(0, 6.2832, 14, endpoint=False))], 1)
    Ls = [l for l in loops(G) if len(l) > 12]
    for l in Ls:
        p = v[l]; cc = p.mean(0)
        if cc[1] < hy + .1 or (abs(cc[0]) < .2 and cc[1] < ny - .2): continue
        if abs(cc[0]) > .2:
            if n == 'nora': continue
            pr = lambda an: np.repeat(circ((-.001, 0), .005, .016)[None], len(an), 0); q = ring(p, pr, 60, 4, up=(np.sign(cc[0]), 0, 0)); k.mesh('cuff' + str(int(cc[0] > 0)), q[0], orient(q[0], q[1]), near(q[0]), q[2], mat='cloth', o={**ck, 'scale': 150, 'kind': 0 if n != 'leo' else 1}); continue
        if n == 'mia': pr = lambda an: np.repeat(circ((-.004, .006), .0095, .015)[None], len(an), 0)
        elif n == 'dad': pr = lambda an: np.stack([circ((-.010, .016 + .003 * np.cos(x)), .0095, .024) for x in an])
        elif n == 'leo': pr = lambda an: np.stack([circ((.006 + .012 * (1 - np.cos(x)) / 2, .006 + .014 * (1 - np.cos(x)) / 2), .012 + .014 * (1 - np.cos(x)) / 2, .016 + .016 * (1 - np.cos(x)) / 2) for x in an])
        else: pr = lambda an: np.repeat(circ((-.001, 0), .003, .004)[None], len(an), 0)
        q = ring(p, pr, 140, 10 if n != 'nora' else 4); k.mesh('collar', q[0], orient(q[0], q[1]), near(q[0]), q[2], mat='cloth', o=ck)
        if n == 'leo':
            f0 = q[3][np.argmin(q[3][:, 2])]; L = []
            for s in (1, -1):
                t = np.linspace(0, 1, 22)[:, None]; pp = f0 + [s * .030, .004, -.006] + np.array([s * .012, -.145, -.012]) * t; d, i = T.query(pp); nr = normals(v, G); pp = v[i] + nr[i] * .006; pp[:, 0] = f0[0] + s * (.030 + .008 * t[:, 0]); pp = np.array([np.convolve(np.pad(pp[:, a], 3, 'edge'), np.ones(7) / 7, 'valid') for a in range(3)]).T; L.append(tube(pp, .0034)); L.append(tube(np.stack([pp[-1] + [0, -.016 * x, 0] for x in np.linspace(0, 1, 5)]), .0046))
            z = join(L); k.mesh('cord', z[0], z[1], near(z[0]), mat='plain', o=dict(c1=lin('#e9e6df'), rough=.7))
    hd = R['head']; so = Solid(hd['v'], hd['f']); e = b['eye'][0]; ex, ey, ez = abs(e[0]), e[1], e[2]; er = b['er']
    hd0 = R['head']['v']
    if n == 'nora':
        L = []; cen = np.array([0, ny - .012, (z0 + z1) / 2]); Sb = Solid(np.concatenate([V[(V[:, 1] > ny - .2) & (abs(V[:, 0]) < .2)], hd0[hd0[:, 1] < ny + .04]]), None, np.concatenate([N0[(V[:, 1] > ny - .2) & (abs(V[:, 0]) < .2)], normals(R['head']['v'], R['head']['f'])[hd0[:, 1] < ny + .04]]))
        for x in np.linspace(0, 6.2832, 46, endpoint=False):
            f = (1 + np.cos(x)) / 2; p = np.array([.066 * np.sin(x), 0, zc - np.cos(x) * (.050 + .018 * f)]); 
            for y in np.arange(ny + .04, ny - .12, -.0015):      # lowered until it rests on the skin
                p[1] = y; h, nr = Sb.d(p[None])
                if h[0] < .0052: break
            L.append(ball(p, .0050 + .0012 * (1 + np.cos(x)) / 2))
        z = join(L); k.mesh('pearls', z[0], z[1], J1(len(z[0]), 'upperChest') * .6 + J1(len(z[0]), 'neck') * .4, mat='plain', o=dict(c1=lin('#f4ece2'), rough=.18))
    if n in ('nora', 'mia'):
        er_ = hd['v'][(abs(hd['v'][:, 0]) > .085) & (hd['v'][:, 1] < ey)]; L = []
        for s in (1, -1): q = er_[np.sign(er_[:, 0]) == s]; lo = q[np.argmin(q[:, 1] + 0 * q[:, 0])]; L.append(ball(lo + [s * .002, -.004, -.002], .0062 if n == 'nora' else .003))
        if n == 'nora': z = join(L); k.mesh('studs', z[0], z[1], J1(len(z[0]), 'head'), mat='plain', o=dict(c1=lin('#f4ece2'), rough=.18))
    if n == 'dad':
        L = []; zf = ez - er - .020; q = np.linspace(0, 6.2832, 64, endpoint=False); g = er * 1.16
        for s in (1, -1): sx = np.sign(np.cos(q)) * abs(np.cos(q)) ** .86; L.append((tube(np.stack([s * ex + g * 1.06 * sx, ey - .003 + g * .92 * np.sign(np.sin(q)) * abs(np.sin(q)) ** .86, zf + .010 * np.maximum(0, s * np.cos(q)) ** 2], 1), .0027, 10, True))); L.append(tube([(s * (ex + g * 1.06), ey + .004, zf + .010), (s * (ex + g * 1.06 + .012), ey + .005, zf + .022), (s * .108, ey + .006, ez + .03), (s * .112, ey + .004, ez + .075)], .0022))
        L.append(tube([(-(ex - g * 1.05), ey + .004, zf), (-.006, ey + .009, zf - .003), (.006, ey + .009, zf - .003), (ex - g * 1.05, ey + .004, zf)], .0025)); z = join(L); k.mesh('glasses', z[0], z[1], J1(len(z[0]), 'head'), mat='plain', o=dict(c1=lin('#3a2417'), rough=.22))
        r = np.random.default_rng(5); N = 5200; S = 9; hf = hd['f']; ly = k.lipy; root, Tt, bc = sample(hd['v'], hf, lambda p: np.exp(-((abs(p[:, 0]) - .012) / .020) ** 4 - ((p[:, 1] - ly - .0125 + .10 * np.maximum(0, abs(p[:, 0]) - .006)) / .0062) ** 4) * (p[:, 2] < ez - .03), N, r); s2 = np.where(root[:, 0] > 0, 1., -1.); u = abs(root[:, 0]) / .03; nr = so.d(root)[1]; d = unit(np.stack([s2 * (.5 + .9 * u), -.75 + .25 * u, 0 * u], 1) + nr * .65); L = .017 * (.75 + .4 * r.random(N)); t = np.linspace(0, 1, S)[None, :, None]; Q = root[:, None] + d[:, None] * L[:, None, None] * t + np.stack([s2 * .25, -.35 + .5 * u, .30 + 0 * u], 1)[:, None] * L[:, None, None] * t ** 2; Q, _ = clump(Q, 130, r, .55); add(k, 'stache', Q, vol(Q, np.array([0, ly, ez])), np.full(N, .00048), r, dict(c1=c['hair'][0], c2=c['hair'][1], gloss=.5), face=1, ride='head', rt=k.arr(Tt, 'u4'), rb=k.arr(bc, 'f4'))
