"""Builds realistic people in Blender from the CC0 MakeHuman base body: shape, skin, eyes, hair, clothes, face expressions."""
import bpy, gzip, json, os, glob, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils import noise as mnoise
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); A = os.path.join(ROOT, 'assets')
TO = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * .1      # MakeHuman (dm, Y up) -> Blender (m, Z up, facing -Y)

_base = None
def base():
    global _base
    if _base: return _base
    V, UV, F, FT, G, g = [], [], [], [], [], ''
    for l in open(f'{A}/base.obj'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): UV.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '): g = l.split()[1]
        elif l.startswith('f '):
            p = [q.split('/') for q in l.split()[1:]]; F.append([int(q[0]) - 1 for q in p]); FT.append([int(q[1]) - 1 for q in p]); G.append(g)
    _base = dict(v=np.array(V), uv=np.array(UV), f=F, ft=FT, g=G); return _base

def target(path, n):
    """Sparse shape target -> dense offsets."""
    d = np.zeros((n, 3)); op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt') as f:
        for l in f:
            if l[:1].isdigit(): i, x, y, z = l.split(); d[int(i)] = float(x), float(y), float(z)
    return d

def shape(spec):
    """Mix body targets. spec: gender, age ('young'/'old' mix), race weights, height, plus named detail targets."""
    b = base(); v = b['v'].copy(); n = len(v); T = f'{A}/targets'
    g = spec['gender']; ages = spec.get('age', {'young': 1}); w = spec.get('weight', 'averageweight')
    for age, a in ages.items():
        for r, k in spec['race'].items(): v += a * k * target(f'{T}/macrodetails/{r}-{g}-{age}.target.gz', n)
        for ws, wk in (w if isinstance(w, dict) else {w: 1}).items():
            v += a * wk * target(f'{T}/macrodetails/universal-{g}-{age}-averagemuscle-{ws}.target.gz', n)
        v += a * spec.get('ideal', .4) * target(f'{T}/macrodetails/proportions/{g}-{age}-averagemuscle-averageweight-idealproportions.target.gz', n)
    for name, k in spec.get('detail', {}).items():
        for q in ([name.replace('*', 'l'), name.replace('*', 'r')] if '*' in name else [name]): v += k * target(f'{T}/{q}.target.gz', n)
    return v

def pack(name):
    b = gzip.decompress(open(f'{A}/proxies/{name}.pack', 'rb').read()); h = int.from_bytes(b[4:8], 'little'); m = json.loads(b[8:8 + h])
    ar = {a['name']: np.frombuffer(b, dict(Uint32Array='<u4', Float32Array='<f4', Uint8Array='u1')[a['type']], a['length'], 8 + h + a['offset']) for a in m['arrays']}
    return m['meta'], ar
def fit(meta, ar, v):
    """Attach a proxy mesh (eyes, brows, clothes) to a body."""
    s = np.array([abs(v[q[0], i] - v[q[1], i]) / q[2] if q else 1 for i, q in enumerate(meta['scale'])])
    return (v[ar['refs'].reshape(-1, 3)] * ar['weights'].reshape(-1, 3, 1)).sum(1) + ar['offsets'].reshape(-1, 3) * s

def mesh(name, verts, faces, uvs=None, faceuv=None, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist() if hasattr(verts, 'tolist') else verts, [], faces); 
    if uvs is not None:
        l = me.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.asarray(uvs)[np.concatenate([np.asarray(q) for q in faceuv])].astype('f4').ravel())
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob

# ---------- materials ----------
def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; return m, t, t.nodes, t.links, t.nodes['Principled BSDF']
def N(t, kind, inputs={}, **props):
    n = t.nodes.new(kind)
    for k, v in props.items(): setattr(n, k, v)
    for k, v in inputs.items():
        if isinstance(v, bpy.types.NodeSocket): t.links.new(v, n.inputs[k])
        else: n.inputs[k].default_value = v
    return n
def image(path, space='sRGB'): i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = space; return i

def skin_tex(name, mix, tint, gamma=1.0, soft=0):
    """Blend photographed skins into the complexion we want, and return the scalp mask with it."""
    ims = [bpy.data.images.load(f'{A}/tex/skin_{s}.jpg', check_existing=True) for s in mix]; w, h = ims[0].size
    px = [np.empty(w * h * 4, 'f4') for _ in ims]; [i.pixels.foreach_get(p) for i, p in zip(ims, px)]
    c = sum(k * p.reshape(h, w, 4) for k, p in zip(mix.values(), px)); c[..., :3] = np.clip(c[..., :3], 0, 1) ** gamma * np.array(tint); c[..., 3] = 1
    if soft: import cv2; q = c[..., :3].copy(); b_ = cv2.resize(cv2.GaussianBlur(cv2.resize(q, (512, 512), interpolation=cv2.INTER_AREA), (0, 0), 14), (w, h), interpolation=cv2.INTER_LINEAR); f_ = b_.mean((0, 1)); b_ = b_ * .55 + f_ * .45; c[..., :3] = b_ * soft + q * (1 - soft)
    im = bpy.data.images.new(name, w, h); im.pixels.foreach_set(np.clip(c, 0, 1).astype('f4').ravel()); im.pack(); return im
def skin(name, img, rough=.46, sss=.12, lips=None, wet=0):
    m, t, _, L, p = nodes(name); tx = N(t, 'ShaderNodeTexImage', image=img)
    co = N(t, 'ShaderNodeTexCoord'); ob = co.outputs['Object']
    blot = N(t, 'ShaderNodeTexNoise', {'Vector': ob, 'Scale': 38, 'Detail': 4}); hue = N(t, 'ShaderNodeHueSaturation', {'Color': tx.outputs[0]})
    r = N(t, 'ShaderNodeMapRange', {'Value': blot.outputs[0], 'To Min': .86, 'To Max': 1.12}); L.new(r.outputs[0], hue.inputs['Value']); L.new(hue.outputs[0], p.inputs['Base Color'])
    pores = N(t, 'ShaderNodeTexVoronoi', {'Vector': ob, 'Scale': 1150}); fine = N(t, 'ShaderNodeTexNoise', {'Vector': ob, 'Scale': 420, 'Detail': 5})
    b1 = N(t, 'ShaderNodeBump', {'Height': pores.outputs[0], 'Strength': .16, 'Distance': .0006}); b2 = N(t, 'ShaderNodeBump', {'Height': fine.outputs[0], 'Strength': .28, 'Distance': .0007, 'Normal': b1.outputs[0]}); L.new(b2.outputs[0], p.inputs['Normal'])
    ro = N(t, 'ShaderNodeMapRange', {'Value': fine.outputs[0], 'From Min': .3, 'From Max': .7, 'To Min': rough - .09, 'To Max': rough + .1}); L.new(ro.outputs[0], p.inputs['Roughness'])
    p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (1, .32, .16); p.inputs['Subsurface Scale'].default_value = .006
    p.inputs['Specular IOR Level'].default_value = .5; p.inputs['Coat Weight'].default_value = .06; p.inputs['Coat Roughness'].default_value = .3; return m
def toon_skin(name, img, rough=.46):
    """Clean skin with a warm glow under it and painted colour, no pores."""
    m, t, _, L, p = nodes(name); c = N(t, 'ShaderNodeTexImage', image=img).outputs[0]; s = N(t, 'ShaderNodeSeparateColor', {0: N(t, 'ShaderNodeAttribute', attribute_name='paint').outputs[0]})
    for i, (col, mode, k) in enumerate((((1.0, .50, .42), 'MULTIPLY', 1), ((.78, .30, .27), 'MULTIPLY', 1), ((.02, .012, .01), 'MIX', 1))): x = N(t, 'ShaderNodeMix', {0: s.outputs[i], 6: c, 7: (*col, 1)}, data_type='RGBA', blend_type=mode); x.name = ('cheek', 'lip', 'scalp')[i]; c = x.outputs[2]
    L.new(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Subsurface Weight'].default_value = .22; p.inputs['Subsurface Radius'].default_value = (1, .3, .15); p.inputs['Subsurface Scale'].default_value = .010; p.inputs['Specular IOR Level'].default_value = .42; return m
def tex_mat(name, file, rough=.5, tint=(1, 1, 1), alpha=True, **k):
    m, t, _, L, p = nodes(name); tx = N(t, 'ShaderNodeTexImage', image=image(f'{A}/tex/{file}')); mx = N(t, 'ShaderNodeMix', {0: 1.0, 6: tx.outputs[0], 7: (*tint, 1)}, data_type='RGBA', blend_type='MULTIPLY'); L.new(mx.outputs[2], p.inputs['Base Color'])
    if alpha: L.new(tx.outputs[1], p.inputs['Alpha'])
    p.inputs['Roughness'].default_value = rough
    for q, v in k.items(): p.inputs[q.replace('_', ' ')].default_value = v
    return m
def hair_mat(name, melanin=.96, red=.35, rough=.28, rand=.12):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); h = t.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    for k, v in {'Melanin': melanin, 'Melanin Redness': red, 'Roughness': rough, 'Radial Roughness': .35, 'Coat': .1, 'Random Roughness': .2, 'Random Color': rand}.items():
        if k in h.inputs: h.inputs[k].default_value = v
    t.links.new(h.outputs[0], o.inputs[0]); return m

def curves(name, strands, mat, r0=.00005, r1=.00002):
    """strands: (count, points, 3) array -> renderable hair."""
    n, k, _ = strands.shape; hc = bpy.data.hair_curves.new(name); hc.add_curves([k] * n); hc.position_data.foreach_set('vector', strands.astype('f4').ravel())
    rad = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); rad.data.foreach_set('value', np.tile(np.linspace(r0, r1, k), n).astype('f4'))
    ob = bpy.data.objects.new(name, hc); bpy.context.collection.objects.link(ob); hc.materials.append(mat); return ob

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def joint(v, name):
    b = base(); i = sorted({q for f, g in zip(b['f'], b['g']) if g == name for q in f}); return v[i].mean(0)
class Toon:
    """Animated-film proportions: one smooth bend of space around a natural body, so that lids, brows and mouth shapes still fit."""
    def __init__(self, v, eyes=.5, head=1.25, nose=.75, jaw=.12, neck=.78, tall=1.0):
        self.k = eyes, head, nose, jaw, neck, tall; self.E = [joint(v, 'joint-l-eye'), joint(v, 'joint-r-eye')]; ey = self.E[0][1]; self.M = joint(v, 'joint-mouth'); self.N = joint(v, 'joint-neck')
        q = v[:13380]; c = q[(np.abs(q[:, 0]) < .06) & (q[:, 1] < ey - .12) & (q[:, 1] > self.M[1] + .12)]; self.T = c[c[:, 2].argmax()].copy()
        c = q[(np.abs(q[:, 0]) < .05) & (q[:, 1] < self.M[1]) & (q[:, 1] > self.N[1] - .3) & (q[:, 2] > self.E[0][2] - .45)]; self.chin = c[:, 1].min()
    def __call__(self, p):
        eyes, head, nose, jaw, neck, tall = self.k; p = p.copy(); o = p.copy(); ey = self.E[0][1]
        for e in self.E: d = p - e; r = np.linalg.norm(o - e, axis=1); mid = ease((np.abs(o[:, 0]) * (np.sign(o[:, 0]) == np.sign(e[0]))) / .20); f = (ease(1 - (r - .13) / .42) * np.where(r < .15, 1, mid))[:, None]; p += ((o - e) * eyes + np.array([.050 * np.sign(e[0]), 0, 0]) * eyes / .5) * f
        c = self.T - np.array([0, -.03, .22]); r = np.linalg.norm((o - c) * [1, .8, 1], axis=1); p += (o - c) * ((nose - 1) * ease(1 - (r - .14) / .26))[:, None]
        up = ease((o[:, 1] - self.N[1] - .1) / .3); p[:, 0] *= 1 - jaw * ease((ey - .25 - o[:, 1]) / 1.0) * up
        band = ease((o[:, 1] - self.N[1] + .25) / .35) * (1 - ease((o[:, 1] - self.chin + .1) / .45)) * (np.abs(o[:, 0]) < 1.1); p[:, 0] *= 1 - (1 - neck) * band; p[:, 2] = self.N[2] + (p[:, 2] - self.N[2]) * (1 - (1 - neck) * band)
        w = ease((o[:, 1] - self.N[1] + .05) / max(self.chin - self.N[1] + .25, .2)); c = self.N + np.array([0, .1, 0]); return p + (p - c) * ((head - 1) * w)[:, None]

class Human:
    def __init__(self, name, spec):
        self.name, self.spec = name, spec; self.toon = 'toon' in spec; self.hs = spec.get('toon', {}).get('head', 1.25 if 'toon' in spec else 1); b = base(); v = shape(spec); toon = Toon(v, **spec['toon']) if 'toon' in spec else None; raw = v; self.v = v = toon(v) if toon else v; toon and self.relax(v, toon); nb = 13380; self.parts = []
        self.floor = v[:nb, 1].min(); v[:, 1] -= self.floor
        self.rng = np.random.default_rng(spec.get('seed', 1))
        keep = [i for i, g in enumerate(b['g']) if g == 'body']; F = [b['f'][i] for i in keep]; FT = [b['ft'][i] for i in keep]
        self.img = skin_tex(name + '_skin', spec['skin'], spec['tint'], spec.get('gamma', 1), spec.get('soft', 0)); self.F, self.FT = F, FT
        self.body = mesh(name, TO(v[:nb]), F, b['uv'], FT, (toon_skin if toon else skin)(name + '_skin', self.img, spec.get('rough', .46)))
        spec.get('paint') and self.paint(spec['paint']); self.rig(); self.units = {}
        for f in glob.glob(f'{A}/face/*.target'): self.units[os.path.basename(f)[:-7]] = (lambda d: toon(raw + d) - toon(raw) if toon else d)(target(f, len(v)))
        self.keys(self.body, lambda q: q[:nb], nb); self.bind(self.body, np.arange(nb)[:, None], np.ones((nb, 1)))
        for q, m in (('eyes_high-poly', self.eye_mat()), (spec['teeth'] if 'teeth' in spec else 'teeth_teeth_base', tex_mat(name + 'teeth', 'teeth_teeth_base.png', .25, (1.7, 1.66, 1.58) if self.toon else (.9, .87, .8))), ('tongue_tongue01', tex_mat(name + 'tongue', 'tongue_tongue01.jpg', .3, alpha=False)),
                     ('eyebrows_' + spec['brow'], tex_mat(name + 'brow', f"eyebrows_{spec['brow']}.png", .6, spec.get('browtint', (.18, .13, .11)))), ('eyelashes_' + spec['lash'], tex_mat(name + 'lash', f"eyelashes_{spec['lash']}.png", .5, (.03, .02, .02)))): self.proxy(q, m)
        if self.toon: self.lids()
        for o in [self.body]: self.sub(o, 1, 2)
    def relax(self, v, toon, n=45):
        """Iron out the folds that big eyes leave in the skin around them. Lids, lips, nostrils and ears stay as they are."""
        b = base(); E = np.array([e for f, g in zip(b['f'], b['g']) if g == 'body' for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[3]), (f[3], f[0]))]); E = np.unique(np.sort(E, 1), axis=0); nb = 13380; deg = np.bincount(E.ravel(), minlength=nb)[:, None].clip(1); q = v[:nb].copy()
        j = {k: joint(v, 'joint-' + k) for k in ('l-eye', 'r-eye', 'mouth', 'neck')}; hs = self.hs; w = ease((q[:, 1] - j['mouth'][1] + .1) / .25) * ease((q[:, 2] - j['l-eye'][2] + .9 * hs) / .35) * ease((.80 * hs - np.abs(q[:, 0])) / .15) * (1 - ease((q[:, 1] - j['l-eye'][1] - .55 * hs) / .3))
        for k in ('l-eye', 'r-eye'): r = np.linalg.norm((q - j[k]) * [1, 1.12, 1], axis=1); w *= ease((r - .255) / .10)
        nose = np.linalg.norm((q - np.array([0, (j['mouth'][1] * .62 + j['l-eye'][1] * .38), q[:, 2].max()])) * [1.2, 1.1, .5], axis=1); w *= ease((nose - .10) / .16); w = w[:, None] * .5
        for _ in range(n): a = np.zeros_like(q); np.add.at(a, E[:, 0], q[E[:, 1]]); np.add.at(a, E[:, 1], q[E[:, 0]]); q += (a / deg - q) * w
        v[:nb] = q
    def brow(self, P):
        """Bold, level, friendly brows laid on the forehead."""
        co = TO(self.v[:13380]); bv = BVHTree.FromPolygons([Vector(c) for c in co], self.F); x = np.abs(P[:, 0]); lo, hi = x.min(), x.max(); u = (x - lo) / (hi - lo); k = np.polyfit(u, P[:, 2], 2); zc = np.polyval(k, u); lv = np.polyval(k, .55); q = P.copy(); b = self.spec.get('browset', {}); q[:, 2] = lv + b.get('lift', .004) + (.0045 * np.sin(u * 2.6 + .3) - .006 * u) * self.hs + (P[:, 2] - zc) * b.get('thick', 1.5); q[:, 0] = np.sign(P[:, 0]) * (lo + .002 + u * (hi - lo) * .92)
        for i, c in enumerate(q): h = bv.ray_cast(Vector((c[0], -.6, c[2])), Vector((0, 1, 0))); c[1] = h[0].y - .0016 if h[0] else c[1]
        return q
    def ball(self, P):   # eyeballs a touch smaller and deeper than the lids, so that a blink covers them
        q = P.copy()
        for s in (1, -1): m = np.sign(P[:, 0]) == s; c = P[m].mean(0); q[m] = c + (P[m] - c) * .955 + [0, .0004, 0]
        return q
    def tooth(self, P, F):
        """Widen every tooth until the row closes."""
        par = list(range(len(P)))
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for f in F:
            for i in f[1:]: par[find(i)] = find(f[0])
        g = np.array([find(i) for i in range(len(P))]); q = P.copy()
        for r in np.unique(g):
            m = g == r; c = P[m].mean(0)
            if np.ptp(P[m][:, 0]) < .016: q[m] = c + (P[m] - c) * [1.32, 1.2, 1.04]
        return q
    def paint(self, k):
        """Soft colour on the face, like make-up on a doll: blush on cheeks, nose and ears, and the lips."""
        n = 13380; co = TO(self.v[:n]); e = TO(joint(self.v, 'joint-l-eye')[None])[0]; m = TO(joint(self.v, 'joint-mouth')[None])[0]; g = lambda c, r: np.exp(-(np.linalg.norm(co - np.array(c), axis=1) / r) ** 2); fy = co[np.abs(co[:, 0]) < .01][:, 1].min()
        ck = np.maximum(g((.052, e[1] - .004, (e[2] + m[2]) / 2 - .002), .026), g((-.052, e[1] - .004, (e[2] + m[2]) / 2 - .002), .026)); no = g((0, fy + .004, (e[2] * .42 + m[2] * .58)), .014); ear = ease((np.abs(co[:, 0]) - .083) / .012) * (co[:, 2] > m[2] - .02)
        lip = sum(np.linalg.norm(target(f'{A}/targets/mouth/{q}.target.gz', len(self.v))[:n], axis=1) for q in ('mouth-lowerlip-volume-incr', 'mouth-upperlip-volume-incr')); lip = ease(lip / lip.max() * 2.2 - .25)
        c = np.zeros((n, 4), 'f4'); c[:, 0] = np.clip(ck * k.get('cheek', .5) + no * k.get('nose', .4) + ear * k.get('ear', .35), 0, 1); c[:, 1] = lip * k.get('lip', .6); c[:, 3] = 1
        a = self.body.data.color_attributes.new('paint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', c.ravel())
    def scalp(self, roots, col, r=.011):
        """Colour the skin under the hair, so that no bare scalp shows."""
        from mathutils.kdtree import KDTree
        kd = KDTree(len(roots)); [kd.insert(Vector(q), i) for i, q in enumerate(roots)]; kd.balance(); d = np.array([kd.find(Vector(c))[2] for c in TO(self.v[:13380])]); a = self.body.data.color_attributes['paint']; c = np.empty(13380 * 4, 'f4'); a.data.foreach_get('color', c); c = c.reshape(-1, 4); c[:, 2] = ease(1.6 - d / r); a.data.foreach_set('color', c.ravel())
        next(n for n in self.body.data.materials[0].node_tree.nodes if n.name == 'scalp').inputs[7].default_value = (*col, 1)
    def sub(self, o, a, b): s = o.modifiers.new('sub', 'SUBSURF'); s.levels, s.render_levels = a, b
    def eye_mat(self):
        m = tex_mat(self.name + 'eye', f"eyes_{self.spec['eye']}.png", .18, (.86, .84, .82), alpha=False); p = m.node_tree.nodes['Principled BSDF']; p.inputs['Coat Weight'].default_value = 0 if self.toon else 1; p.inputs['Coat Roughness'].default_value = .02; p.inputs['Subsurface Weight'].default_value = .1; p.inputs['Subsurface Scale'].default_value = .002
        # the clear outer shell of the eye only reflects
        t = m.node_tree; o = t.nodes['Material Output']; tx = next(n for n in t.nodes if n.type == 'TEX_IMAGE'); gl = N(t, 'ShaderNodeBsdfGlossy', {'Roughness': .015}); tr = N(t, 'ShaderNodeBsdfTransparent'); fr = N(t, 'ShaderNodeFresnel', {'IOR': 1.24 if self.toon else 1.38})
        sh = N(t, 'ShaderNodeMixShader', {0: fr.outputs[0], 1: tr.outputs[0], 2: gl.outputs[0]}); mx = N(t, 'ShaderNodeMixShader', {0: tx.outputs[1], 1: sh.outputs[0], 2: p.outputs[0]}); t.links.new(mx.outputs[0], o.inputs[0]); return m
    def lids(self):
        """Lids slide over the eyeball instead of cutting through it while they close."""
        eye = next(o for o in self.parts if '_eyes_' in o.name); P = np.array([v.co for v in eye.data.vertices]); lash = [o for o in self.parts if 'eyelashes' in o.name]
        for s in (1, -1):
            q = P[np.sign(P[:, 0]) == s]; c = (q.max(0) + q.min(0)) / 2; r = np.ptp(q[:, 0]) / 2; c[1] = q[:, 1].min() + r; u, w = np.meshgrid(np.linspace(0, 6.2832, 41)[:-1], np.linspace(.02, 3.12, 24)); V = np.stack([np.sin(w) * np.cos(u), np.sin(w) * np.sin(u), np.cos(w)], 2).reshape(-1, 3) * (r + .0006) + c; F = [(i * 40 + j, (i + 1) * 40 + j, (i + 1) * 40 + (j + 1) % 40, i * 40 + (j + 1) % 40) for i in range(23) for j in range(40)]
            b = mesh('lidball', V, F); b.hide_render = True; b.visible_camera = False; self.follow(b)
            for o in [self.body] + lash:
                X = np.array([v.co for v in o.data.vertices]); d = np.linalg.norm(X - c, axis=1); ok = np.nonzero((d < r * 1.9) & (X[:, 1] < c[1] - r * .15) & (d > r * .93))[0]; g = o.vertex_groups.new(name=f'lid{s}'); g.add([int(i) for i in ok], 1, 'REPLACE'); m = o.modifiers.new(f'lid{s}', 'SHRINKWRAP'); m.target = b; m.wrap_method = 'NEAREST_SURFACEPOINT'; m.wrap_mode = 'OUTSIDE'; m.offset = .0012; m.vertex_group = g.name
                if any(k.type == 'SUBSURF' for k in o.modifiers): o.modifiers.move(len(o.modifiers) - 1, next(i for i, k in enumerate(o.modifiers) if k.type == 'SUBSURF'))
    def keys(self, ob, pick, nb):
        ob.shape_key_add(name='Basis'); co = TO(pick(self.v))
        for u, d in self.units.items():
            q = TO(pick(self.v + d)); 
            if np.abs(q - co).max() < 1e-5: continue
            k = ob.shape_key_add(name=u); k.data.foreach_set('co', q.astype('f4').ravel()); k.slider_max = 1.5; k.value = 0
    def rig(self):
        R = json.load(open(f'{A}/rig.default.json')); R = R.get('bones', R); b = base(); J = {}
        for f, g in zip(b['f'], b['g']):
            if g.startswith('joint'): J.setdefault(g, set()).update(f)
        pos = lambda e: Vector(TO(self.v[sorted(J[e['cube_name']])].mean(0)[None])[0]) if e.get('strategy') == 'CUBE' else Vector(TO(self.v[e['vertex_index']][None])[0]) if e.get('strategy') == 'VERTEX' else Vector(TO(self.v[e['vertex_indices']].mean(0)[None])[0])
        ar = bpy.data.armatures.new(self.name + 'rig'); self.arm = o = bpy.data.objects.new(self.name + 'rig', ar); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); E = {}
        for n, q in R.items(): e = ar.edit_bones.new(n); e.head, e.tail = pos(q['head']), pos(q['tail']); e.roll = q['roll']; E[n] = e
        for n, q in R.items():
            if q['parent']: E[n].parent = E[q['parent']]
        bpy.ops.object.mode_set(mode='OBJECT'); self.W = json.load(open(f'{A}/weights.default.json'))['weights']; self.J = {n: o.matrix_world @ o.data.bones[n].head_local for n in R}
        n = len(self.v); self.names = list(self.W); self.dense = np.zeros((n, len(self.names)), 'f4')
        for i, q in enumerate(self.names):
            for a, w in self.W[q]:
                if a < n: self.dense[a, i] = w
        o.hide_render = True
    def bind(self, ob, refs, wts):
        d = (self.dense[refs] * wts[..., None]).sum(1); s = d.sum(1, keepdims=True); head = np.zeros_like(d[0]); head[self.names.index('head')] = 1; d = np.where(s > 1e-4, d / np.maximum(s, 1e-6), head)
        for i, q in enumerate(self.names):
            idx = np.nonzero(d[:, i] > .004)[0]
            if len(idx):
                g = ob.vertex_groups.new(name=q)
                for a in idx: g.add([int(a)], float(d[a, i]), 'REPLACE')
        m = ob.modifiers.new('rig', 'ARMATURE'); m.object = self.arm; ob.parent = self.arm
    def proxy(self, name, mat, keys=True, sub=1):
        meta, ar = pack(name); s = np.r_[0, np.cumsum(ar['faceSizes'])]; F = [ar['faceVerts'][s[i]:s[i + 1]].tolist() for i in range(len(s) - 1)]; FT = [ar['faceUVs'][s[i]:s[i + 1]].tolist() for i in range(len(s) - 1)]
        co = TO(fit(meta, ar, self.v)); kind = name.split('_')[0]; to = self.brow(co) if self.toon and kind == 'eyebrows' else self.tooth(co, F) if self.toon and kind == 'teeth' else self.ball(co) if self.toon and kind == 'eyes' else co; back = np.stack([to[:, 0] - co[:, 0], to[:, 2] - co[:, 2], co[:, 1] - to[:, 1]], 1) * 10; sub = 0 if self.toon and kind == 'teeth' else sub
        ob = mesh(self.name + '_' + name, to, F, ar['uvs'].reshape(-1, 2), FT, mat); self.parts.append(ob)
        if keys: self.keys(ob, lambda v: fit(meta, ar, v) + back, 0)
        self.bind(ob, ar['refs'].reshape(-1, 3).astype(int), ar['weights'].reshape(-1, 3)); 
        if sub: self.sub(ob, 0, sub)
        return ob
    # ---------- acting ----------
    def face(self, frame=None, **k):
        """Set expression strengths; a name without Left/Right drives both sides."""
        for o in [self.body] + self.parts:
            if not o.data.shape_keys: continue
            K = o.data.shape_keys.key_blocks
            for n, v in k.items():
                for q in (n, n + 'Left', n + 'Right'):
                    if q in K:
                        K[q].value = v
                        if frame is not None: K[q].keyframe_insert('value', frame=frame)
    def turn(self, bone, x=0, y=0, z=0, frame=None):
        """Rotate a bone around the world axes, in degrees."""
        p = self.arm.pose.bones[bone]; r = p.bone.matrix_local.to_quaternion(); w = Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y') @ Matrix.Rotation(math.radians(x), 3, 'X')
        p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = r.inverted() @ w.to_quaternion() @ r
        if frame is not None: p.keyframe_insert('rotation_quaternion', frame=frame)
    def head(self, x=0, y=0, z=0, frame=None): self.turn('neck02', x * .35, y * .35, z * .35, frame); self.turn('head', x * .65, y * .65, z * .65, frame)
    def gaze(self, x=0, z=0, frame=None):
        """x: degrees to the viewer's right, z: degrees up."""
        for s in 'LR': self.turn('eye.' + s, -z, 0, x, frame)
        self.face(frame, eyeLookDown=max(-z, 0) / 28, eyeLookUp=max(z, 0) / 28)
    def follow(self, ob, bone='head'):
        ob.parent = self.arm; ob.parent_type = 'BONE'; ob.parent_bone = bone; b = self.arm.data.bones[bone]; ob.matrix_parent_inverse = (self.arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    # ---------- hair ----------
    def roots(self, n, lo=.02, hi=.16, where=None, fill=1.0):
        """Random points on the scalp; density follows the hairline painted in the skin photographs."""
        im = bpy.data.images.load(f'{A}/tex/skin_young_african_female.jpg' if self.spec['gender'] == 'female' else f'{A}/tex/skin_young_african_male.jpg', check_existing=True); w, h = im.size; p = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(p); lum = p.reshape(h, w, 4)[..., :3].mean(2)
        co = TO(self.v[:13380]); uv = base()['uv']; zc = self.J['head'].z; tri, tuv = [], []
        for f, t in zip(self.F, self.FT):
            if co[f, 2].mean() < zc - .06 * self.hs: continue
            tri += [[f[0], f[1], f[2]], [f[0], f[2], f[3]]]; tuv += [[t[0], t[1], t[2]], [t[0], t[2], t[3]]]
        tri, tuv = np.array(tri), np.array(tuv); P = co[tri]; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); out, nor = [], []
        while sum(map(len, out)) < n:
            i = self.rng.choice(len(tri), n * 3, p=ar / ar.sum()); a = self.rng.random((n * 3, 2)); a = np.where(a.sum(1, keepdims=True) > 1, 1 - a, a); bc = np.c_[1 - a.sum(1), a]; q = (P[i] * bc[..., None]).sum(1); u = (uv[tuv[i]] * bc[..., None]).sum(1) % 1
            d = np.clip((hi - lum[(u[:, 1] * (h - 1)).astype(int), (u[:, 0] * (w - 1)).astype(int)]) / (hi - lo), 0, 1); ok = self.rng.random(len(d)) < d ** fill
            e = self.J['eye.L'].z; y0 = self.J['head'].y; hs = self.hs; ok &= (q[:, 2] > e + .050 * hs) | ((q[:, 1] > y0 - .030 * hs) & (q[:, 2] > e - .012 * hs)) | (q[:, 1] > y0 + .022 * hs); ok &= q[:, 2] > e - .062 * hs   # scalp only, never brows or lips
            if where is not None: ok &= where(q)
            no = np.cross(P[i, 1] - P[i, 0], P[i, 2] - P[i, 0]); out.append(q[ok]); nor.append((no / np.linalg.norm(no, axis=1, keepdims=True))[ok])
        return np.concatenate(out)[:n], np.concatenate(nor)[:n]
