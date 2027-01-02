import sys; sys.path.insert(0, '/tmp/work/film/src'); from build import *; from scipy.spatial import cKDTree
lin = lambda h: tuple((np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2); BASE = {}
def base(n):
    if n not in BASE: BASE[n] = load(n)
    import copy; return copy.deepcopy(BASE[n])
class Warp:   # smooth reshaping of a head; the eyeballs stay round
    def __init__(s, eye, k=1, f=()): s.eye = [np.array(e) for e in eye]; s.k = k; s.f = f; s.er = None
    def __call__(s, p):
        p = np.array(p, float)
        for e in s.eye: d = p - e; r = np.linalg.norm(d, axis=-1, keepdims=True) / s.er; p = e + d * (1 + (s.k - 1) * (1 - ss(1.25, 2.6, r)))
        for f in s.f: p = p + f(p)
        return p
def bump(c, rad, mv, mirror=True):   # moves a soft ball of points
    c = np.array(c, float); rad = np.array(rad, float); mv = np.array(mv, float)
    def f(p):
        o = np.zeros_like(p)
        for m in ((1, -1) if mirror and abs(c[0]) > 1e-4 else (1,)): q = (p - c * [m, 1, 1]) / rad; w = np.exp(-(q ** 2).sum(-1, keepdims=True) * 1.6); o += w * mv * [m, 1, 1]
        return o
    return f
def scale(c, rad, k):   # grows or shrinks around a point
    c = np.array(c, float); rad = np.array(rad, float); k = np.array(k, float)
    def f(p):
        o = np.zeros_like(p)
        for m in ((1, -1) if abs(c[0]) > 1e-4 else (1,)): C = c * [m, 1, 1]; w = np.exp(-(((p - C) / rad) ** 2).sum(-1, keepdims=True) * 1.6); o += w * (p - C) * (k - 1)
        return o
    return f
def skin_tex(src, name, tone, lips, lipk, cheek=(1, 1, 1), soft=0, sz=2048, extra=None):
    im = Image.open(src).convert('RGB').resize((sz, sz), Image.LANCZOS); a = (np.asarray(im) / 255.) ** 2.2; al = np.asarray(im).sum(-1) > 12; return a, al
def reshape(b, w):
    w.er = b['er']; R, D = b['R'], b['D']
    for k in D:
        v = R[k]['v']; n = w(v)
        for q in D[k]: D[k][q] = w(v + D[k][q]) - n
        R[k]['v'] = n
    for k in ('hair',): R[k]['v'] = w(R[k]['v'])
    b['er'] *= w.k; return b
CFG = dict(
  mia=dict(base='mia', tone=lin('#e8b193'), lips=lin('#c96a62'), iris=lin('#3d1f0e'), iris2=lin('#8a5024'), hair=(lin('#2b170e'), lin('#5d3520')), brow=lin('#4a2b1b'), eye=1.07),
  nora=dict(base='mia', tone=lin('#e6b29c'), lips=lin('#8c1c2a'), iris=lin('#24594a'), iris2=lin('#5f9a80'), hair=(lin('#3f0d0b'), lin('#82211a')), brow=lin('#4b1812'), eye=.95),
  leo=dict(base='leo', tone=lin('#d9a07c'), lips=lin('#b86d5c'), iris=lin('#274468'), iris2=lin('#5d86b4'), hair=(lin('#14100f'), lin('#3b2a22')), brow=lin('#1d1512'), eye=1.13),
  dad=dict(base='leo', tone=lin('#dda686'), lips=lin('#b5705f'), iris=lin('#34536d'), iris2=lin('#6f95ad'), hair=(lin('#55565a'), lin('#a9a7a4')), brow=lin('#8f8b88'), eye=1.02))
# only for photographs: Mia as a baby and as a child
CFG0 = dict(lily=dict(CFG['mia'], tone=lin('#efbda2'), lips=lin('#d67f78'), hair=(lin('#4a2c1c'), lin('#8a5a3c')), brow=lin('#a9785c'), eye=1.30), kid=dict(CFG['mia'], eye=1.20, short=.045)); ALL = list(CFG); CFG |= CFG0
def flat(k, ez):   # lays the ears closer to the head
    def f(p): x = abs(p[..., :1]); w = ss(.082, .094, x) * ss(ez - .01, ez + .02, p[..., 2:3]) * (1 - ss(ez + .12, ez + .14, p[..., 2:3])); o = np.zeros_like(p); o[..., :1] = -np.sign(p[..., :1]) * w * (x - .084) * (1 - k); return o
    return f
def shape(n, b):
    e = b['eye'][0]; ex, ey, ez = abs(e[0]), e[1], e[2]; B = lambda x, y, z, r, m, mir=True: bump((-x, ey + y, ez + z), r, m, mir); K = lambda x, y, z, r, k: scale((-x, ey + y, ez + z), r, k)
    if n == 'mia': f = [flat(.45, ez), K(0, -.062, -.075, (.035, .030, .04), (.90, .92, .95)), K(0, -.10, -.04, (.075, .05, .08), (.93, 1, .97)), K(0, -.085, -.08, (.035, .022, .04), (1.14, .88, .96))]
    elif n == 'lily': f = [flat(.5, ez), K(0, .085, .05, (.15, .11, .17), (1.20, 1.22, 1.10)), K(0, -.045, -.085, (.028, .032, .036), (.62, .66, .50)), K(0, -.085, -.08, (.038, .024, .04), (.60, 1.0, .9)), B(0, -.085, -.08, (.04, .03, .05), (0, .012, 0), False), B(.060, -.068, -.045, (.040, .036, .05), (-.016, -.002, -.010)), B(0, -.125, -.05, (.06, .035, .06), (0, .026, .002), False)]
    elif n in CFG0: a = 1 if n == 'lily' else .75; q = lambda *z: tuple(1 + (x - 1) * a for x in z); f = [flat(.6, ez), K(0, .085, .05, (.13, .09, .15), q(1.10, 1.08, 1.04)), K(0, -.045, -.085, (.026, .030, .034), q(.72, .78, .66)), K(0, -.085, -.08, (.036, .022, .04), q(.74, 1.0, .9)), B(.056, -.072, -.045, (.036, .032, .045), (-.009 * a, -.002, -.005 * a)), B(0, -.125, -.05, (.06, .035, .06), (0, .016 * a, .004), False)]
    elif n == 'nora': f = [B(0, -.115, -.05, (.05, .04, .05), (0, -.010, -.004), False), B(.062, -.035, -.02, (.03, .025, .04), (-.005, .004, -.004)), K(.05, -.072, -.03, (.03, .03, .05), (.86, 1, .97)), K(0, -.045, -.075, (.022, .035, .03), (.86, 1.07, 1.06)), K(0, -.085, -.08, (.035, .022, .04), (1.22, .82, .95)), B(ex + .03, .004, -.03, (.018, .014, .03), (-.002, .005, 0))]
    elif n == 'leo': f = [K(.105, -.01, .02, (.035, .05, .05), (.82, .86, .9)), K(0, -.045, -.08, (.03, .03, .03), (.88, .95, .95)), K(0, -.10, -.03, (.07, .05, .08), (.95, 1, 1))]
    else: f = [K(.105, -.01, .02, (.035, .05, .05), (1.05, 1.08, 1)), K(0, -.045, -.08, (.032, .03, .035), (1.12, 1.05, 1.10)), B(.07, -.085, -.02, (.035, .035, .06), (-.008, -.004, 0)), K(0, -.10, -.03, (.08, .05, .08), (1.05, 1.03, 1))]
    return Warp(b['eye'], CFG[n]['eye'], f)
def ratio(src, sz=1024): a = (np.asarray(Image.open(src).convert('RGB').resize((sz, sz), Image.LANCZOS)) / 255.) ** 2.2; return a
def make(n, parts=('head',)):
    c = CFG[n]; b = base(c['base']); rain = c['base'] == 'mia'; reshape(b, shape(n, b)); R, D, P = b['R'], b['D'], b['P']; k = Pack(n); h = k.h; h['name'] = n; h['joints'] = [dict(n=j, up=parent(j), p=[round(float(x), 5) for x in P[j]]) for j in JN]
    h['eyes'] = [dict(c=[float(x) for x in e], r=float(b['er'] * .992)) for e in b['eye']]; h['iris'] = dict(iris=c['iris'], iris2=c['iris2'], irR=c.get('irR', .52))
    src = f'{HERE}/tex/TEX-rain_body_diffuse_1001_png.1003.png' if rain else f'{HERE}/ch/snow/textures/skin_diffuse.1001.png'; a = ratio(src, 2048); al = a.sum(-1) > .002; H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; u, v = xx / W, 1 - yy / H
    ref = np.median(a[al & (abs(u - .5) < .12) & (v > .45) & (v < .6)], 0) if rain else np.median(a[al & (v > .25) & (v < .5)], 0); q = a / ref; rg = (a[..., 0] + 1e-4) / (a[..., 1] + 1e-4) / (ref[0] / ref[1]); box = (abs(u - .5) < .075) & (v > (.34 if rain else .61)) & (v < (.41 if rain else .68)); lip = ss(1.22, 1.5, rg) * box; lip = np.asarray(Image.fromarray((lip * 255).astype('u1')).filter(ImageFilter.GaussianBlur(3))) / 255.
    lum = q.mean(-1, keepdims=True); t = np.array(c['tone']) * np.clip(lum, .25, 1.4) ** .55 * (np.clip(q / np.maximum(lum, 1e-3), .6, 1.7) ** .55); t = t * (1 - lip[..., None]) + np.array(c['lips']) * np.clip(lum * 1.7, .5, 1.25) ** .5 * lip[..., None]; t = np.where(al[..., None], t, np.array(c['tone'])); Image.fromarray((np.clip(t, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(f'{OUT}/{n}_skin.jpg', quality=93); h['tex'] = dict(skin=f'{n}_skin.jpg')
    r = R['head']; uv = r['uv'] % 1.0001; V = r['v']; ex, ey, ez = abs(b['eye'][0][0]), b['eye'][0][1], b['eye'][0][2]; col = np.zeros((len(V), 3)); x = abs(V[:, 0]); G = lambda c0, rad: np.exp(-(((np.stack([x, V[:, 1], V[:, 2]], 1) - c0) / rad) ** 2).sum(1)); col[:, 0] = np.clip(G((ex + .012, ey - .046, ez - .03), (.026, .018, .05)) + .8 * G((0, ey - .038, ez - .09), (.016, .014, .03)) + .6 * (x > .088) * G((.11, ey, .01), (.03, .05, .06)), 0, 1)
    fu = np.array([uv[i, :2] for i in np.r_[0, np.cumsum([len(f) for f in r['f']])[:-1]]]); r['ear'] = (abs(fu[:, 0] - .5) > (.33 if rain else .285)) & (fu[:, 1] > (.05 if rain else .58)) & (fu[:, 1] < (.68 if rain else .9))
    qz = (V[:, 2] - ez) / .2; hl = np.interp(qz, [-.3, .05, .22, .42, .52, .62, 1.2], [ey + .078, ey + .072, ey + .055, ey + .022, ey - .005, ey - .055, ey - .080]); em = np.zeros(len(V)); [em.__setitem__(f, 1) for f, q0 in zip(r['f'], r['ear']) if q0]; col[:, 2] = ss(hl - .004, hl + .010, V[:, 1]) * (1 - em)
    lv = r['loops']; px = (np.clip(uv[:, 0], 0, .9999) * W).astype(int); py = (np.clip(1 - uv[:, 1], 0, .9999) * H).astype(int); np.maximum.at(col[:, 1], lv, lip[py, px]); k.scalp = col; k.lipy = float(V[col[:, 1] > .5][:, 1].mean()); print(n, 'ear faces', r['ear'].sum(), 'mouth', k.lipy - ey); k.mesh('head', V, r['f'], r['W'], uv, D=D['head'], col=col, mat='skin', o=dict(scalp=[float(x) * .10 for x in c['hair'][0]], oil=c.get('oil', 1), lip=1.0 if n not in ('leo', 'dad') else .45))
    rig = lambda q, **kw: k.mesh(q, R[q]['v'], R[q]['f'], R[q]['W'], D=D.get(q), **kw)
    hd = np.zeros((1, len(JN))); hd[0, JN.index('head')] = 1
    for q in ('gumsU', 'gumsL', 'tongue', *(() if rain else ('teethU', 'teethL'))):
        cc = np.zeros((len(R[q]['v']), 3)); gum = lin('#b5504e'); teeth = lin('#f1ebe0')
        if q.startswith('gums') and rain:
            mt = np.repeat(R[q]['mat'], [len(f) for f in R[q]['f']]); tv = np.zeros(len(cc)); np.maximum.at(tv, R[q]['loops'], mt); cc = np.where(tv[:, None] > .5, teeth, gum)
        R[q]['W'] = np.repeat(hd, len(cc), 0); rig(q, mat='mouth', c=lin('#c0605c') if q == 'tongue' else teeth if q.startswith('teeth') else gum, col=cc)
    return n, c, b, k
if __name__ == '__main__':
    for n in sys.argv[1:] or ALL:
        n, c, b, k = make(n)
        try:
            import wear; wear.groom('mia' if n == 'kid' else n, c, b, k); wear.wear('mia' if n in CFG0 else n, c, b, k)
        finally: pass
        k.save()
