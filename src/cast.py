"""The three characters."""
from human import *

def pulled_back(h, n=34000, k=22, seed=5):
    """Centre-parted hair combed back to the nape, then a plait down the back."""
    rng = np.random.default_rng(seed); co = TO(h.v[:13380]); zc = h.J['head'].z
    F = [f for f in h.F if co[f, 2].mean() > zc - .10]; bvh = BVHTree.FromPolygons([Vector(x) for x in co], F); C = Vector((0, h.J['head'].y - .012, h.J['eye.L'].z + .012))
    nape = Vector((0, h.J['neck03'].y + .075, h.J['neck03'].z + .012)); 
    R, _ = h.roots(n, .02, .27, fill=.45); S = np.empty((n, k, 3), 'f4'); dn = np.array(nape - C); rn = np.linalg.norm(dn); dn /= rn
    layer = rng.random(n) ** .7; clump = lambda p, s: mnoise.noise(Vector(p) * s)
    d0 = R - np.array(C); d0 /= np.linalg.norm(d0, axis=1, keepdims=True); side = np.where(np.abs(R[:, 0]) < .0015, rng.choice([-1, 1], n), np.sign(R[:, 0]))
    front = np.clip((-d0[:, 1] + .35) / 1.2, 0, 1) * np.clip(d0[:, 2] + .3, 0, 1)
    mid = d0 * .55 + dn * .55 + np.c_[side * (.05 + 1.15 * front), .15 * np.ones(n), .12 - .25 * front]; mid /= np.linalg.norm(mid, axis=1, keepdims=True)
    T = np.linspace(0, 1, k) ** 1.15; D = (1 - T)[None, :, None] ** 2 * d0[:, None] + 2 * ((1 - T) * T)[None, :, None] * mid[:, None] * 1.1 + (T ** 2)[None, :, None] * dn; D /= np.linalg.norm(D, axis=2, keepdims=True)
    for i in range(n):
        wv = clump(R[i], 55); r = np.empty(k)
        for j in range(k):
            d = Vector(D[i, j]); hit = bvh.ray_cast(C + d * .4, -d, .45); r[j] = (.4 - hit[3]) if hit[0] else rn
        r[1:-1] = (r[:-2] + r[1:-1] * 2 + r[2:]) / 4
        e = np.minimum(T * 7, 1); r += e * (.0025 + .0085 * layer[i] + .0022 * wv) + .0012 * np.sin(T * 9 + wv * 6) * e
        S[i] = np.array(C) + D[i] * r[:, None]
    gather = np.array(nape) + np.array([0, .012, 0]); a = rng.random(n) * 6.283; rr_ = np.sqrt(rng.random(n)) * .019; off = np.c_[np.cos(a) * rr_, np.sin(a) * rr_ * .8, np.zeros(n)]
    q = np.clip((T - .72) / .28, 0, 1) ** 2 * (3 - 2 * np.clip((T - .72) / .28, 0, 1)); S = S * (1 - q)[None, :, None] + (gather + off)[:, None] * q[None, :, None]
    m = hair_mat(h.name + 'hair'); o = curves(h.name + '_hair', S, m, .00006, .00005); h.follow(o)
    # plait
    full = BVHTree.FromPolygons([Vector(x) for x in co], h.F); zz = np.linspace(gather[2], gather[2] - .46, 90); yy = []
    for z in zz: hit = full.ray_cast(Vector((0, .6, z)), Vector((0, -1, 0))); yy.append((hit[0].y if hit[0] else .05) + .026)
    yy = np.array(yy); yy[0] = gather[1]; 
    for _ in range(14): yy[1:-1] = (yy[:-2] + yy[1:-1] * 2 + yy[2:]) / 4
    nb = 7000; B = np.empty((nb, 90, 3), 'f4'); L = np.linspace(0, 1, 90); ph = L * 2 * math.pi * 6.2; taper = 1 - .45 * L
    for i in range(nb):
        s = i % 3; f = ph + s * 2.0944; a, r = rng.random() * 6.283, np.sqrt(rng.random()) * .0098
        tw = a + L * 5; x = .0135 * np.sin(f) * taper; y = .0085 * np.sin(2 * f) * taper; fr = .0011 * mnoise.noise(Vector((i, 0, 0)) * 1.7) 
        B[i] = np.c_[x + np.cos(tw) * r * taper + fr, yy + y + np.sin(tw) * r * taper, zz + .004 * np.sin(tw)]
    o2 = curves(h.name + '_plait', B, m, .00006, .00005); h.follow(o2)
    # loose hairs around the hairline
    nf = 700; R2, N2 = h.roots(nf, lo=.0, hi=.20, where=lambda q: (q[:, 1] < C.y + .03) & (q[:, 2] > C.z + .0)); tt = np.linspace(0, 1, 10); sd = np.sign(R2[:, 0]) + (R2[:, 0] == 0); ln = rng.uniform(.012, .05, nf)
    dr = N2 * .45 + np.c_[sd * .7, .55 * np.ones(nf), -.35 + rng.normal(0, .4, nf)]; dr /= np.linalg.norm(dr, axis=1, keepdims=True); bend = rng.normal(0, .35, (nf, 3)) - np.array([0, 0, .4])
    o3 = curves(h.name + '_loose', R2[:, None] + (dr[:, None] * tt[None, :, None] + bend[:, None] * tt[None, :, None] ** 2 * .6) * ln[:, None, None], m, .00004, .00001); h.follow(o3)
    return S

def cropped(h, n=46000, length=.03, sides=.013, mat=None, seed=3, up=.42):
    """Short men's hair: longer on top, brushed to one side."""
    rng = np.random.default_rng(seed); R, Nn = h.roots(n, .02, .2); z0 = h.J['eye.L'].z; top = np.clip((R[:, 2] - z0 - .035) / .06, 0, 1); L = (sides + (length - sides) * top) * rng.uniform(.7, 1.1, n); t = np.linspace(0, 1, 9)
    sw = np.array([mnoise.noise_vector(Vector(r) * 28) for r in R]); d = Nn * up + np.c_[.42 * top, .75 - .25 * top, -.75 * (1 - top)] + sw * .32; d /= np.linalg.norm(d, axis=1, keepdims=True)
    b = np.c_[.2 * top, .35 * np.ones(n), -.75 * np.ones(n)] + sw * .3
    P = R[:, None] + (Nn[:, None] * .45 * np.sqrt(t)[None, :, None] * .35 + d[:, None] * t[None, :, None] + b[:, None] * t[None, :, None] ** 2 * .45) * L[:, None, None]; o = curves(h.name + '_hair', P, mat or hair_mat(h.name + 'hair'), .00007, .00004); h.follow(o)

def beard(h, n, length, mat, moustache_only=False, seed=9, dens=1):
    """Stubble or a moustache, bound to the face so that it moves with the mouth (used on heads that barely talk)."""
    rng = np.random.default_rng(seed); co = TO(h.v[:13380]); me = h.body.data; no = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3); J = h.J; mz = (J['oris05'].z + J['oris01'].z) / 2; fy = J['oris01'].y; nz = J['levator06.L'].z if 'levator06.L' in J else mz + .03
    tri = np.array([t for f in h.F for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]); c = co[tri].mean(1); tri = tri[(c[:, 2] < mz + .035) & (c[:, 2] > mz - .10) & (c[:, 1] < h.J['head'].y + .01)]; P = co[tri]; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); i = rng.choice(len(tri), n * 6, p=ar / ar.sum()); a = rng.random((n * 6, 2)); a = np.where(a.sum(1, keepdims=True) > 1, 1 - a, a); bc = np.c_[1 - a.sum(1), a]; q = (P[i] * bc[..., None]).sum(1); nn = (no[tri[i]] * bc[..., None]).sum(1)
    return q, nn, mz
    # keep the beard line: cheeks fade out, lips stay clear
def grow(h, n, length, r=.00005, mat=None, moustache_only=False, seed=9):
    q, nn, mz = beard(h, n, length, mat, seed=seed); rng = np.random.default_rng(seed); J = h.J; ly = J['oris01'].y; w = abs(J['oris03.L'].x) if 'oris03.L' in J else .025
    x, z = np.abs(q[:, 0]), q[:, 2]; lip = (x < .030) & (np.abs(z - mz) < .0105); up = (z > mz) & ~lip & (x < .036) & (z < mz + .022); lo = (z <= mz + .004) & ~lip & (z > mz - .072); cheek = (x > .042) & (z < mz + .028 - np.clip(.075 - x, 0, 1) * .5)
    ok = up if moustache_only else (up | lo | cheek); ok &= rng.random(len(q)) < (.95 if moustache_only else .8); q, nn = q[ok][:n], nn[ok][:n]; k = len(q); t = np.linspace(0, 1, 5); d = nn * .55 + np.c_[np.sign(q[:, 0]) * .25, -.1 * np.ones(k), -.8 * np.ones(k)] + rng.normal(0, .22, (k, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    o = curves(h.name + '_beard', q[:, None] + d[:, None] * t[None, :, None] * (length * rng.uniform(.5, 1.1, k))[:, None, None], mat or hair_mat('beard'), r, r * .5); h.follow(o, 'head'); return o
def grey_hair():
    m = hair_mat('greyhair', .1, 0, .35, .3); h = next(n for n in m.node_tree.nodes if n.type == 'BSDF_HAIR_PRINCIPLED'); h.parametrization = 'COLOR'; h.inputs['Color'].default_value = (.42, .41, .40, 1); return m

# ---------- clothes and jewellery ----------
def fabric(name, col, rough=.85, weave=900, sheen=.4, col2=None, motif=0):
    m, t, _, L, p = nodes(name); ob = N(t, 'ShaderNodeTexCoord').outputs['Object']; w1 = N(t, 'ShaderNodeTexWave', {'Vector': ob, 'Scale': weave, 'Distortion': .6}, bands_direction='X'); w2 = N(t, 'ShaderNodeTexWave', {'Vector': ob, 'Scale': weave, 'Distortion': .6}, bands_direction='Z')
    a = N(t, 'ShaderNodeMath', {0: w1.outputs[1], 1: w2.outputs[1]}, operation='ADD'); big = N(t, 'ShaderNodeTexNoise', {'Vector': ob, 'Scale': 11, 'Detail': 2.5, 'Distortion': .15})
    b1 = N(t, 'ShaderNodeBump', {'Height': big.outputs[0], 'Strength': .3, 'Distance': .02}); b2 = N(t, 'ShaderNodeBump', {'Height': a.outputs[0], 'Strength': .25, 'Distance': .0006, 'Normal': b1.outputs[0]}); L.new(b2.outputs[0], p.inputs['Normal'])
    v = N(t, 'ShaderNodeMapRange', {'Value': big.outputs[0], 'From Min': .3, 'From Max': .7, 'To Min': .88, 'To Max': 1.08}); c = N(t, 'ShaderNodeHueSaturation', {'Color': (*col, 1), 'Value': v.outputs[0]}); src = c.outputs[0]
    if motif:   # small printed buti pattern
        vo = N(t, 'ShaderNodeTexVoronoi', {'Vector': ob, 'Scale': motif, 'Randomness': .0}); r = N(t, 'ShaderNodeMath', {0: vo.outputs[0], 1: .17}, operation='LESS_THAN'); mx = N(t, 'ShaderNodeMix', {0: r.outputs[0], 6: src, 7: (*col2, 1)}, data_type='RGBA'); src = mx.outputs[2]
    L.new(src, p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Sheen Weight'].default_value = sheen; return m
def metal(name, col=(.83, .56, .22), rough=.22):
    m, t, _, L, p = nodes(name); n = N(t, 'ShaderNodeTexNoise', {'Vector': N(t, 'ShaderNodeTexCoord').outputs['Object'], 'Scale': 300}); r = N(t, 'ShaderNodeMapRange', {'Value': n.outputs[0], 'To Min': rough * .6, 'To Max': rough * 1.7}); L.new(r.outputs[0], p.inputs['Roughness']); p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Metallic'].default_value = 1; return m
def garment(h, mat, front=.035, back=.035, sleeve=.5, off=.007, hem=.80, trim=None, skirt=0):
    """Tailor a kurta or shirt from the body: cut clean necklines and sleeves, relax the cloth, keep it off the skin."""
    import bmesh
    J = h.J; co = TO(h.v[:13380]); bm = bmesh.new(); idx = bm.verts.layers.int.new('i'); vs = [bm.verts.new(c) for c in co]
    for i, v in enumerate(vs): v[idx] = i
    for f in h.F: bm.faces.new([vs[i] for i in f])
    ny, nz = J['neck01'].y, J['neck01'].z; pb, pf = Vector((0, ny + .06, nz + back)), Vector((0, ny - .10, nz - front)); d = (pb - pf).normalized(); no = Vector((0, -d.z, d.y)); no = no if no.z > 0 else -no
    def cut(p, n): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=p, plane_no=n, clear_outer=True)
    cut(pb, no); cut(Vector((0, 0, hem)), Vector((0, 0, -1)))
    for s in 'LR': a = J['lowerarm01.' + s]; b = J['upperarm01.' + s]; w = J['wrist.' + s]; p = b.lerp(a, sleeve * 2) if sleeve <= .5 else a.lerp(w, sleeve * 2 - 1); n = ((a - b) if sleeve <= .5 else (w - a)).normalized(); arm = [v for v in bm.verts if (v.co - p).dot(n) > 0 and (v.co - p).length < .6 and v.co.x * p.x > 0 and abs(v.co.x) > abs(p.x) - .16]; bmesh.ops.bisect_plane(bm, geom=arm + [e for e in bm.edges if e.verts[0] in arm or e.verts[1] in arm] + [f for f in bm.faces if any(v in arm for v in f.verts)], plane_co=p, plane_no=n, clear_outer=False); bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co - p).dot(n) > 1e-5 and (v.co - p).length < .6 and v.co.x * p.x > 0 and abs(v.co.x) > abs(p.x) - .16], context='VERTS')
    # largest connected piece only
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); seen, best = set(), []
    for v in bm.verts:
        if v in seen: continue
        st, comp = [v], []; seen.add(v)
        while st:
            q = st.pop(); comp.append(q)
            for e in q.link_edges:
                o = e.other_vert(q)
                if o not in seen: seen.add(o); st.append(o)
        if len(comp) > len(best): best = comp
    bs = set(best); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in bs], context='VERTS'); bm.normal_update(); skin_ = BVHTree.FromPolygons([Vector(c) for c in co], h.F)
    for v in bm.verts: v.co += v.normal * off
    for it in range(28):
        new = {}
        for v in bm.verts:
            nb = [e.other_vert(v).co for e in v.link_edges if not v.is_boundary or e.is_boundary]; new[v] = v.co.lerp(sum(nb, Vector()) / max(len(nb), 1), .5)
        for v, c in new.items():
            p, n, _, dist = skin_.find_nearest(c); s = (c - p).dot(n); v.co = c if s > off else c + n * (off - s)
    # loose cut: the front and back hang as one smooth sheet from the chest and shoulder blades, never clinging to the body
    ax = abs(J['upperarm01.L'].x); zt = J['upperarm01.L'].z; tor = [v for v in bm.verts if abs(v.co.x) < ax * .98 and v.co.z < zt + .10]; zs = np.linspace(hem - .02, zt + .10, 60); cy = J['spine03'].y if 'spine03' in J else 0.0
    def prof(sign):
        e = np.array([max([sign * (v.co.y - cy) for v in tor if abs(v.co.z - z) < .02 and abs(v.co.x) < .13] or [.08]) for z in zs]); 
        for i in range(len(zs) - 2, -1, -1): e[i] = max(e[i], e[i + 1] - .0016)
        for _ in range(12): e[1:-1] = (e[:-2] + 2 * e[1:-1] + e[2:]) / 4
        return e
    ef, eb = prof(-1), prof(1); wd = np.array([max([abs(v.co.x) for v in tor if abs(v.co.z - z) < .02] or [.15]) for z in zs]); 
    for i in range(len(zs) - 2, -1, -1): wd[i] = max(wd[i], wd[i + 1] - .010) if zs[i] < zt - .12 else wd[i]
    for v in tor:
        z = v.co.z; k = min(max((zt - .005 - z) / .075, 0), 1); k = k * k * (3 - 2 * k); s = -1 if v.co.y < cy else 1; e = np.interp(z, zs, ef if s < 0 else eb); w = np.interp(z, zs, wd) + .012; u = min(abs(v.co.x) / w, 1); y = cy + s * (e + .008) * (1 - u ** 3.2) ** (1 / 2.4) if u < 1 else v.co.y
        if s * (y - v.co.y) > 0: v.co.y += (y - v.co.y) * k
    for it in range(6):
        new = {v: v.co.lerp(sum([e.other_vert(v).co for e in v.link_edges], Vector()) / len(v.link_edges), .5) for v in tor if not v.is_boundary}
        for v, c in new.items(): v.co = c
    if skirt:   # let the kurta fall straight from the hip
        ed = [e for e in bm.edges if e.is_boundary and all(v.co.z < hem + .02 for v in e.verts)]
        for k in range(8):
            r = bmesh.ops.extrude_edge_only(bm, edges=ed); nv = [q for q in r['geom'] if isinstance(q, bmesh.types.BMVert)]; ed = [q for q in r['geom'] if isinstance(q, bmesh.types.BMEdge)]
            for v in nv: a = math.atan2(v.co.y, v.co.x); v.co.z -= (hem - skirt) / 8; f = 1 + .012 * (1 + math.sin(a * 9 + 1) * (k + 1) * .22); v.co.x *= f; v.co.y *= f
    me = bpy.data.meshes.new(h.name + '_cloth'); bm.to_mesh(me); cov = {v[idx] for v in bm.verts}; bm.free(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); ob = bpy.data.objects.new(h.name + '_cloth', me); bpy.context.collection.objects.link(ob)
    from mathutils.kdtree import KDTree
    kd = KDTree(len(co)); [kd.insert(Vector(c), i) for i, c in enumerate(co)]; kd.balance(); near = [[q[1] for q in kd.find_n(v.co, 4)] for v in me.vertices]; h.bind(ob, np.array(near), np.full((len(near), 4), .25)); h.sub(ob, 1, 2); so = ob.modifiers.new('thick', 'SOLIDIFY'); so.thickness = .0022; so.offset = 1
    # nothing under the clothes is ever drawn: hide covered skin except a margin at the openings
    edge = [Vector(me.vertices[i].co) for e in me.edges for i in e.vertices if e.is_loose or False]; bnd = {}; 
    for p in me.polygons:
        for k in p.edge_keys: bnd[k] = bnd.get(k, 0) + 1
    B = [me.vertices[i].co for k, c in bnd.items() if c == 1 for i in k]; ke = KDTree(len(B)); [ke.insert(c, i) for i, c in enumerate(B)]; ke.balance(); cl = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); g = h.body.vertex_groups.new(name='covered')
    for i, c in enumerate(co):
        c = Vector(c); q = cl.find_nearest(c)
        if (q[3] < .035 and ke.find(c)[2] > .028 and (c - pb).dot(no) < -.022) or c.z < hem - .0 and abs(c.x) < .24: g.add([i], 1, 'REPLACE')
    mk = h.body.modifiers.new('mask', 'MASK'); mk.vertex_group = 'covered'; mk.invert_vertex_group = True; h.body.modifiers.move(len(h.body.modifiers) - 1, 0)
    if trim:   # piping along every opening
        E = [k for k, c in bnd.items() if c == 1]; adj = {}
        for a, b_ in E: adj.setdefault(a, []).append(b_); adj.setdefault(b_, []).append(a)
        st = max(adj, key=lambda i: me.vertices[i].co.z); loop = [st]; prev = None
        while True:
            nx = [q for q in adj[loop[-1]] if q != prev]
            if not nx or nx[0] == st: break
            prev = loop[-1]; loop.append(nx[0])
        P = [me.vertices[i].co.copy() for i in loop]
        for _ in range(4): P = [(P[i - 1] + P[i] * 2 + P[(i + 1) % len(P)]) / 4 for i in range(len(P))]
        n = len(P); rows = []; ring = 8
        V_ = []
        for i, p_ in enumerate(P):
            tg = (P[(i + 1) % n] - P[i - 1]).normalized(); up = no; sd = tg.cross(up).normalized()
            for j in range(ring): a = j / ring * 6.283; V_.append(p_ + up * (math.cos(a) * .0055 - .002) + sd * math.sin(a) * .0032)
        fs = [(i * ring + j, i * ring + (j + 1) % ring, ((i + 1) % n) * ring + (j + 1) % ring, ((i + 1) % n) * ring + j) for i in range(n) for j in range(ring)]; tr = mesh(h.name + '_trim', np.array(V_), fs, mat=trim); near = [[q[1] for q in kd.find_n(v, 4)] for v in V_]; h.bind(tr, np.array(near), np.full((len(near), 4), .25)); h.sub(tr, 0, 1)
    return ob
def dupatta(h, mat, border):
    """Pleated shawl across the chest, over both shoulders and down the back."""
    J = h.J; cl = bpy.data.objects[h.name + '_cloth']; co = TO(h.v[:13380]); V0 = [v.co.copy() for v in cl.data.vertices] + [Vector(c) for c in co]; F0 = [tuple(p.vertices) for p in cl.data.polygons]; n0 = len(cl.data.vertices); F0 += [tuple(i + n0 for i in f) for f in h.F]; bv = BVHTree.FromPolygons(V0, F0); sz = J['upperarm01.L'].z; ny = J['neck01'].y
    nu, nv = 150, 72; P = np.zeros((nv + 1, nu + 1, 3))
    for j in range(nv + 1):
        v = j / nv; xs = .088 + .070 * v; drop = .075 + .185 * v
        for i in range(nu + 1):
            u = i / nu * 2 - 1; a = abs(u); s = math.copysign(1, u)
            if a < .56:   # hanging across the front
                k = a / .56; x = s * min(xs, .138) * (math.sin(k * 1.5708) ** .92); z = sz + .055 - .02 * v - drop * (1 - k ** 2.3); q = bv.ray_cast(Vector((x, -.7, z)), Vector((0, 1, 0))); p = q[0] if q[0] else Vector((x, ny, z)); nn = Vector((0, -1, .25)).normalized()
            elif a < .68:   # over the shoulder
                k = (a - .56) / .12; yy = P[j, i - 1 if u > 0 else i][1]; q = bv.ray_cast(Vector((s * (xs + .004), (ny - .055) + .13 * k, sz + .4)), Vector((0, 0, -1))); p = q[0] if q[0] else Vector((s * xs, ny, sz)); nn = Vector((0, 0, 1))
            else:   # down the back
                k = (a - .68) / .32; x = s * (xs + .004 - .01 * k); z = sz + .035 - .02 * v - .50 * k; q = bv.ray_cast(Vector((x, .7, z)), Vector((0, -1, 0))); p = q[0] if q[0] else Vector((x, ny + .1, z)); nn = Vector((0, 1, .1)).normalized()
            pl = math.sin(v * 41 + 1.3 * math.sin(u * 3 + 1)) * .5 + math.sin(v * 23 + u * 2.2) * .5; P[j, i] = p + nn * (.0105 + .0062 * pl + .006 * v * min(a / .56, 1) ** 4 * (a < .6) + .0015 * mnoise.noise(Vector((u * 5, v * 6, 2))))
    for _ in range(10): P[:, 1:-1] = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4
    F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]; V = P.reshape(-1, 3); ob = mesh(h.name + '_dupatta', V, F, mat=mat); ob.data.materials.append(border); ob.data.polygons.foreach_set('material_index', [1 if (j < 4 or j >= nv - 6) and (j not in (nv - 5,)) else 0 for j in range(nv) for i in range(nu)])
    from mathutils.kdtree import KDTree
    kd = KDTree(len(co)); [kd.insert(Vector(c), i) for i, c in enumerate(co)]; kd.balance(); near = [[q[1] for q in kd.find_n(p, 8)] for p in V]; h.bind(ob, np.array(near), np.full((len(V), 8), .125)); so = ob.modifiers.new('t', 'SOLIDIFY'); so.thickness = .0008; h.sub(ob, 0, 1); return ob
def lathe(name, prof, mat, n=28):
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in [i / n * 2 * math.pi for i in range(n)]]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]; return mesh(name, np.array(v), f, mat=mat)
def ball(name, r, mat, seg=20): return lathe(name, [(max(r * math.sin(a), 1e-6), -r * math.cos(a)) for a in np.linspace(0, math.pi, 12)], mat, seg)
def jewellery(h):
    J = h.J; co = TO(h.v[:13380]); gold = metal('gold'); pearl = nodes('pearl')[0]; pearl.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.85, .8, .72, 1); pearl.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .18
    bvh = BVHTree.FromPolygons([Vector(c) for c in co], h.F); ear = np.abs(target(f'{A}/targets/ears/l-ear-lobe-incr.target.gz', len(h.v))[:13380]).sum(1) if os.path.exists(f'{A}/targets/ears/l-ear-lobe-incr.target.gz') else None; e = J['eye.L'].z
    ez = [i for i in range(13380) if co[i, 0] > .062 and e - .075 < co[i, 2] < e + .02 and J['head'].y - .03 < co[i, 1] < J['head'].y + .06]; lob = co[min((i for i in ez if co[i, 0] > np.percentile(co[ez, 0], 55)), key=lambda i: co[i, 2])]
    for s in (1, -1):
        b = Vector((lob[0] * s, lob[1] - .002, lob[2] + .004)); parts = [(ball('stud', .0032, gold), (.0005 * s, -.004, .001)), (lathe('jhumka', [(.0008, 0), (.0022, -.001), (.003, -.004), (.0062, -.0075), (.0088, -.0125), (.0095, -.0155), (.0088, -.0155), (.0055, -.009), (.001, -.005)], gold), (.001 * s, -.002, -.007)), (lathe('hook', [(.0005, 0), (.0005, -.008)], gold, 8), (.001 * s, -.002, .0005))]
        parts += [(ball('pearl', .0014, pearl, 10), (.001 * s + .0088 * math.cos(a), -.002 + .0088 * math.sin(a), -.0245)) for a in np.linspace(0, 6.283, 13)[:-1]]
        for o, d in parts: o.location = b + Vector(d); bpy.context.view_layer.update(); mw = o.matrix_world.copy(); h.follow(o); o.matrix_basis = mw
    red = nodes('bindi')[0]; red.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.28, .008, .02, 1); red.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5
    for (x, z, o) in ((0, e + .0205, lathe('bindi', [(.00001, .0007), (.0028, .0006), (.0035, 0)], red)), (.0132, J['levator06.L'].z if 'levator06.L' in J else e - .035, ball('nosepin', .0011, gold))):
        q = bvh.ray_cast(Vector((x, -.5, z)), Vector((0, 1, 0))); o.rotation_euler = q[1].to_track_quat('Z', 'Y').to_euler(); o.location = q[0] + q[1] * .0002; bpy.context.view_layer.update(); mw = o.matrix_world.copy(); h.follow(o); o.matrix_basis = mw
    # fine chain on the skin, hanging in a soft V
    P = []; n = 90; cz = J['neck01'].z
    for i in range(n + 1): u = i / n * 2 - 1; a = u * math.pi * .62; x, y = math.sin(a), -math.cos(a); z = cz + .012 - .085 * (1 - abs(u)) ** .8; q = bvh.ray_cast(Vector((x * .5, J['neck01'].y + y * .5, z)), Vector((-x, -y, 0))); P.append(q[0] + q[1] * .0012 if q[0] else Vector((0, 0, z)))
    for _ in range(3): P[1:-1] = [(P[i - 1] + P[i] * 2 + P[i + 1]) / 4 for i in range(1, n)]
    cu = bpy.data.curves.new('chain', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0007; sp = cu.splines.new('POLY'); sp.points.add(n); [setattr(sp.points[i], 'co', (*p, 1)) for i, p in enumerate(P)]; o = bpy.data.objects.new('chain', cu); bpy.context.collection.objects.link(o); cu.materials.append(gold); h.follow(o, 'spine01')
def arms_down(h, l=38, r=38, frame=None):
    h.turn('upperarm01.L', 0, l, 0, frame); h.turn('upperarm01.R', 0, -r, 0, frame)
def gajra(h):
    """String of jasmine where the plait begins."""
    rng = np.random.default_rng(2); m, t, _, L, p = nodes('jasmine'); p.inputs['Base Color'].default_value = (.82, .78, .66, 1); p.inputs['Roughness'].default_value = .6; p.inputs['Subsurface Weight'].default_value = .3; p.inputs['Subsurface Scale'].default_value = .004
    c = Vector((0, h.J['neck03'].y + .087, h.J['neck03'].z + .010)); base_ = lathe('bud', [(.0004, -.006), (.0016, -.004), (.0021, 0), (.0032, .0035), (.0022, .0058), (.0002, .007)], m, 9); base_.hide_render = True
    for i in range(120): a = i / 120 * 6.283 * 3; o = bpy.data.objects.new('bud', base_.data); bpy.context.collection.objects.link(o); d = Vector((math.cos(a), math.sin(a) * .8, .25 * math.sin(a * 5) + rng.normal(0, .3))); o.location = c + Vector((math.cos(a) * .023, math.sin(a) * .019, (i / 120 - .5) * .016)); o.rotation_euler = (d + Vector(rng.normal(0, .3, 3))).to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update(); mw = o.matrix_world.copy(); h.follow(o); o.matrix_basis = mw

def meera():
    h = Human('meera', dict(gender='female', race={'caucasian': .62, 'asian': .16, 'african': .22}, seed=4, brow='eyebrow008', lash='eyelashes02', eye='brown',
        skin={'young_caucasian_female': .72, 'young_african_female': .28}, tint=(.94, .84, .73), gamma=1.05, rough=.52,
        detail={'eyes/*-eye-scale-incr': .35, 'head/head-oval': .5, 'nose/nose-scale-horiz-decr': .25, 'mouth/mouth-upperlip-volume-incr': .25, 'mouth/mouth-lowerlip-volume-incr': .25, 'nose/nose-hump-incr': .1, 'chin/chin-width-decr': .2}))
    pulled_back(h); gajra(h); jewellery(h); garment(h, fabric('kurta', (.19, .018, .045), weave=700), front=.062, back=.03, sleeve=.62, trim=metal('zari', (.75, .47, .15), .42), skirt=.42); dupatta(h, fabric('dup', (.50, .30, .075), .7, 900, .5), fabric('dupb', (.20, .03, .05), .6, 900, .4)); arms_down(h); return h
def arjun():
    h = Human('arjun', dict(gender='male', race={'caucasian': .66, 'asian': .1, 'african': .24}, seed=6, brow='eyebrow012', lash='eyelashes01', eye='darkbrown',
        skin={'young_caucasian_male2': .68, 'young_african_male': .32}, tint=(.96, .9, .84), gamma=1.0, rough=.55, detail={'head/head-square': .25, 'chin/chin-width-incr': .2}))
    cropped(h); grow(h, 5200, .0035); garment(h, fabric('shirt', (.045, .07, .10), motif=0), front=.022, back=.028, sleeve=.46, trim=fabric('rib', (.03, .05, .075))); arms_down(h); return h
def appa():
    h = Human('appa', dict(gender='male', age={'young': .35, 'old': .65}, race={'caucasian': .7, 'asian': .08, 'african': .22}, seed=8, brow='eyebrow009', lash='eyelashes01', eye='darkbrown', browtint=(.8, .78, .76),
        skin={'old_caucasian_male': .68, 'old_african_male': .32}, tint=(.97, .9, .84), gamma=1.0, rough=.56, weight={'averageweight': .7, 'maxweight': .3}))
    cropped(h, 34000, .032, .014, grey_hair()); grow(h, 3600, .011, .00006, grey_hair(), True); garment(h, fabric('white', (.72, .70, .64)), front=.012, back=.034, sleeve=.5, trim=fabric('rib2', (.66, .64, .58))); arms_down(h); return h
CAST = dict(meera=meera, arjun=arjun, appa=appa)
