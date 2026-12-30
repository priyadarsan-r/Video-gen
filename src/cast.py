"""The three characters."""
from human import *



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
def garment(h, mat, front=.035, back=.035, sleeve=.5, off=.007, hem=.80, trim=None, skirt=0, roll=1.0):
    """Tailor a sweater or shirt from the body: cut clean necklines and sleeves, relax the cloth, keep it off the skin."""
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
        for i in range(len(zs) - 2, -1, -1): e[i] = max(e[i], e[i + 1] - .0004)
        for _ in range(60): e[1:-1] = (e[:-2] + 2 * e[1:-1] + e[2:]) / 4
        return e
    ef, eb = prof(-1), prof(1); wd = np.array([max([abs(v.co.x) for v in tor if abs(v.co.z - z) < .02] or [.15]) for z in zs]); 
    for i in range(len(zs) - 2, -1, -1): wd[i] = max(wd[i], wd[i + 1] - .002) if zs[i] < zt - .12 else wd[i]
    for v in tor:
        z = v.co.z; k = min(max((zt - .005 - z) / .075, 0), 1); k = k * k * (3 - 2 * k); s = -1 if v.co.y < cy else 1; e = np.interp(z, zs, ef if s < 0 else eb); w = np.interp(z, zs, wd) + .012; u = min(abs(v.co.x) / w, 1); y = cy + s * (e + .008) * (1 - u ** 3.2) ** (1 / 2.4) if u < 1 else v.co.y
        if u < 1: v.co.y += (y - v.co.y) * k     # a thick knit hangs straight: the sheet replaces the body's own shape
    for it in range(14):
        new = {v: v.co.lerp(sum([e.other_vert(v).co for e in v.link_edges], Vector()) / len(v.link_edges), .5) for v in tor if not v.is_boundary}
        for v, c in new.items(): v.co = c
    if skirt:   # let a long top fall straight from the hip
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
        e_ = ke.find(c)[2]
        if (q[3] < .035 and e_ > .028 and q[3] < e_ * .75 and (c - pb).dot(no) < -.022) or .13 < c.z < hem and abs(c.x) < .24: g.add([i], 1, 'REPLACE')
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
            for j in range(ring): a = j / ring * 6.283; V_.append(p_ + up * (math.cos(a) * .0055 * roll - .002) + sd * math.sin(a) * .0032 * roll)
        fs = [(i * ring + j, i * ring + (j + 1) % ring, ((i + 1) % n) * ring + (j + 1) % ring, ((i + 1) % n) * ring + j) for i in range(n) for j in range(ring)]; tr = mesh(h.name + '_trim', np.array(V_), fs, mat=trim); near = [[q[1] for q in kd.find_n(v, 4)] for v in V_]; h.bind(tr, np.array(near), np.full((len(near), 4), .25)); h.sub(tr, 0, 1)
    return ob
def trousers(h, mat, top=.98, off=.009):
    """Plain straight trousers from the body's own legs."""
    co = TO(h.v[:13380]); ank = h.J['foot.L'].z + .035 if 'foot.L' in h.J else .10; fs = [f for f in h.F if ank < co[f, 2].mean() < top and np.abs(co[f, 0]).max() < .26]; ids = sorted({i for f in fs for i in f}); mp = {i: k for k, i in enumerate(ids)}; V = co[ids]; nb = [set() for _ in ids]
    for f in fs:
        for a, b in zip(f, [*f[1:], f[0]]): nb[mp[a]].add(mp[b]); nb[mp[b]].add(mp[a])
    o = mesh(h.name + '_legs', V, [tuple(mp[i] for i in f) for f in fs], mat=mat); N_ = np.array([v.normal for v in o.data.vertices]); V = V + N_ * off
    for _ in range(8): V = V * .5 + .5 * np.array([V[list(q)].mean(0) for q in nb])
    o.data.vertices.foreach_set('co', (V + N_ * .004).astype('f4').ravel()); h.bind(o, np.array(ids)[:, None], np.ones((len(ids), 1))); h.sub(o, 1, 1); return o
def lathe(name, prof, mat, n=28):
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in [i / n * 2 * math.pi for i in range(n)]]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]; return mesh(name, np.array(v), f, mat=mat)
def ball(name, r, mat, seg=20): return lathe(name, [(max(r * math.sin(a), 1e-6), -r * math.cos(a)) for a in np.linspace(0, math.pi, 12)], mat, seg)
def arms_down(h, l=38, r=38, frame=None):
    h.turn('upperarm01.L', 0, l, 0, frame); h.turn('upperarm01.R', 0, -r, 0, frame)

def shiny_hair(name, col, rough=.34):
    """Smooth coloured strands with one soft highlight; far quicker to draw than physical hair."""
    m, t, _, L, p = nodes(name); r = N(t, 'ShaderNodeObjectInfo'); h = N(t, 'ShaderNodeHairInfo'); v = N(t, 'ShaderNodeMapRange', {'Value': h.outputs['Random'], 'To Min': .65, 'To Max': 1.45}); c = N(t, 'ShaderNodeHueSaturation', {'Color': (*col, 1), 'Value': v.outputs[0]}); L.new(c.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = .55; return m
def long_waves(h, mat, col, n=15000, guides=260, k=30, seed=3, drop=.19):
    """Loose wavy hair: side parted, swept off the face, falling over the shoulders in soft locks."""
    rng = np.random.default_rng(seed); co = TO(h.v[:13380]); J = h.J; hs = h.hs; zc = J['head'].z; bvh = BVHTree.FromPolygons([Vector(x) for x in co], [f for f in h.F if co[f, 2].mean() > J['neck01'].z - .02]); body = BVHTree.FromPolygons([Vector(x) for x in co], h.F)
    C = np.array([0, J['head'].y - .012 * hs, J['eye.L'].z + .010 * hs]); R, Nn = h.roots(n, .02, .22, fill=.5); h.scalp(R, col); G = R[rng.choice(n, guides, replace=False)]; part = .022 * hs; T = np.linspace(0, 1, k); S = np.empty((guides, k, 3))
    for i, r in enumerate(G):
        d0 = r - C; r0 = np.linalg.norm(d0); d0 /= r0; s = 1 if r[0] > part else -1; front = np.clip((-d0[1] + .25) / 1.0, 0, 1); lay = rng.random()
        end = np.array([s * (.80 * front + .75 * (1 - front) * rng.random()), .30 + .50 * (1 - front) + .20 * rng.random(), -.42]); end /= np.linalg.norm(end); mid = d0 + end * .6 + np.array([s * .25 * front, .12, .55 * front]); mid /= np.linalg.norm(mid); P = []; nk = 13
        for j in range(nk):
            u = j / (nk - 1); d = (1 - u) ** 2 * d0 + 2 * u * (1 - u) * mid + u * u * end; d /= np.linalg.norm(d); q = bvh.ray_cast(Vector(C + d * .5), Vector(-d), .6); rad = (.5 - q[3]) if q[0] else r0; P.append((d, rad))
        rad = np.array([q[1] for q in P]); 
        for _ in range(4): rad[1:-1] = (rad[:-2] + 2 * rad[1:-1] + rad[2:]) / 4
        lift = np.minimum(np.arange(nk) / 3, 1) * (.009 + .020 * lay) * hs; pts = [C + q[0] * (a + b) for q, a, b in zip(P, rad, lift)]; p = pts[-1].copy(); L = drop * rng.uniform(.75, 1.1); sd_ = abs(p[0]) / (math.hypot(p[0], p[1] - J['neck01'].y) + 1e-6); L = min(L, max(.03, p[2] - J['upperarm01.L'].z - .078)) if sd_ > .62 else L; m = k - nk; ph = rng.random() * 6.28; amp = rng.uniform(.008, .016); out = np.array([s * .08, rng.uniform(-.30, .50), 0])
        for j in range(1, m + 1):
            u = j / m; q = p + np.array([0, 0, -L * u]) + out * .06 * u * (1 - .7 * u) * 2; w = min(1, u * 2.5); q = q + np.array([math.sin(ph + u * 8.5) * amp * w, math.cos(ph + u * 8.5) * amp * w * .8, 0]); a = Vector((q[0], q[1] - J['neck01'].y, 0)); a = a.normalized() if a.length > 1e-4 else Vector((0, 1, 0)); hit = body.ray_cast(Vector((0, J['neck01'].y, q[2])) + a * .6, -a, .6)
            if hit[0]: need = .6 - hit[3] + .030 + .012 * lay; have = math.hypot(q[0], q[1] - J['neck01'].y); q[:2] += np.array(a)[:2] * max(0, need - have)
            pts.append(q)
        pts = np.array(pts)
        for _ in range(3): pts[2:-1] = (pts[1:-2] + 2 * pts[2:-1] + pts[3:]) / 4
        S[i] = pts
    from mathutils.kdtree import KDTree
    kd = KDTree(guides); [kd.insert(Vector(g), i) for i, g in enumerate(G)]; kd.balance(); out = np.empty((n, k, 3)); fade = (1 - .72 * ease(T * 1.6))[:, None]
    for i, r in enumerate(R):
        s = 1 if r[0] > part else -1; near = [q[1] for q in kd.find_n(Vector(r), 5) if (1 if G[q[1]][0] > part else -1) == s] or [kd.find(Vector(r))[1]]; g = near[0]; j = near[min(1, len(near) - 1)]; w = .25 * rng.random(); base_ = S[g] * (1 - w) + S[j] * w; off = r - base_[0]; a = rng.random(3) - .5; tip = 1 - .6 * T; out[i] = base_ + off * fade + a * (.010 * ease(T * 3) * tip)[:, None]
    o = curves(h.name + '_hair', out, mat, .00036, .00024); h.follow(o); return out
def swept(h, mat, col, n=9000, length=.055, sides=.010, seed=3, brush=.5, volume=1.0):
    """Short hair with a full, combed-up top."""
    rng = np.random.default_rng(seed); R, Nn = h.roots(n, .02, .2, fill=.6); h.scalp(R, col); hs = h.hs; z0 = h.J['eye.L'].z; top = ease((R[:, 2] - z0 - .050 * hs) / (.045 * hs)); L = (sides + (length - sides) * top) * rng.uniform(.8, 1.08, n) * hs; t = np.linspace(0, 1, 12); sw = np.array([mnoise.noise_vector(Vector(r) * 16) for r in R])
    d = Nn * .55 + np.c_[brush * top, .35 + .15 * top, .75 * top * volume - .7 * (1 - top)] + sw * .22; d /= np.linalg.norm(d, axis=1, keepdims=True); b = np.c_[.35 * top * brush, .75 * top + .15, -.55 * np.ones(n)] + sw * .15
    P = R[:, None] + (d[:, None] * t[None, :, None] + b[:, None] * t[None, :, None] ** 2 * .7) * L[:, None, None]; o = curves(h.name + '_hair', P, mat, .00036, .00022); h.follow(o)
def moustache(h, mat, n=2600):
    J = h.J; rng = np.random.default_rng(4); co = TO(h.v[:13380]); bv = BVHTree.FromPolygons([Vector(c) for c in co], h.F); mz = (J['oris05'].z + J['oris01'].z) / 2; hs = h.hs; S = []
    for i in range(n):
        x = rng.uniform(-1, 1); z = mz + (.0125 + .008 * (1 - abs(x)) * rng.random() - .004 * abs(x)) * hs; q = bv.ray_cast(Vector((x * .025 * hs, -.6, z)), Vector((0, 1, 0)))
        if not q[0]: continue
        p = np.array(q[0]); t = np.linspace(0, 1, 6)[:, None]; S.append(p + (np.array([x * .55, -.55, -.62]) * t + np.array([x * .45, .15, -.12]) * t ** 2) * rng.uniform(.010, .0145) * hs)
    o = curves(h.name + '_beard', np.array(S), mat, .00034, .00012); h.follow(o)
def earrings(h):
    gold = metal('gold'); J = h.J; co = TO(h.v[:13380]); e = J['eye.L'].z; hs = h.hs; ez = [i for i in range(13380) if co[i, 0] > .062 * hs and e - .075 * hs < co[i, 2] < e + .02 and J['head'].y - .03 * hs < co[i, 1] < J['head'].y + .06 * hs]; lob = co[min((i for i in ez if co[i, 0] > np.percentile(co[ez, 0], 55)), key=lambda i: co[i, 2])]
    for s in (1, -1): o = ball('stud', .0042, gold); o.location = (lob[0] * s, lob[1] - .004, lob[2] + .006); bpy.context.view_layer.update(); mw = o.matrix_world.copy(); h.follow(o); o.matrix_basis = mw
def glasses(h):
    from sets import tube, simple
    m = simple('gfr', (.03, .018, .012), .3); e = h.J['eye.L']; hs = h.hs; co = TO(h.v[:13380]); side = co[(np.abs(co[:, 2] - e.z) < .010 * hs) & (co[:, 1] > e.y) & (co[:, 1] < h.J['head'].y)]; tw = np.percentile(np.abs(side[:, 0]), 60) + .003; y = co[np.abs(co[:, 0]) < .006 * hs]; y = y[np.abs(y[:, 2] - e.z + .004) < .008][:, 1].min() - .004; ex = abs(e.x); z = e.z - .003; obs = []
    for s in (1, -1): obs += [tube('rim', [(s * ex + .0275 * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), y + .010 * max(0, s * math.cos(a)) + .001, z + .0255 * math.copysign(abs(math.sin(a)) ** .8, math.sin(a))) for a in np.linspace(0, 6.283, 41)[:-1]], .0024, m, True), tube('arm', [(s * (ex + .0272), y + .011, z + .004), (s * tw * .97, y + .030, z + .006), (s * tw, h.J['head'].y - .005, z + .006)], .0019, m)]
    obs.append(tube('bridge', [(-(ex - .0272), y + .001, z + .004), (0, y - .002, z + .009), (ex - .0272, y + .001, z + .004)], .0022, m))
    for o in obs: bpy.context.view_layer.update(); mw = o.matrix_world.copy(); h.follow(o); o.matrix_basis = mw
LOOK = {'eyebrows/eyebrows-trans-up': .55, 'eyebrows/eyebrows-angle-up': .15, 'eyes/*-eye-height1-incr': .5, 'eyes/*-eye-height2-incr': .7, 'eyes/*-eye-height3-incr': .5}   # open, friendly eyes
def mia():
    h = Human('mia', dict(gender='female', race={'caucasian': .60, 'asian': .20, 'african': .20}, seed=4, brow='eyebrow008', browtint=(.10, .06, .05), lash='eyelashes03', eye='toon', toon=dict(eyes=.52, head=1.27, nose=.70, jaw=.13, neck=.78), soft=.86, paint=dict(cheek=.55, nose=.35, lip=.75, ear=.35),
        skin={'young_caucasian_female': .8, 'young_african_female': .2}, tint=(1.12, 1.0, .92), gamma=.82, rough=.44,
        detail=LOOK | {'head/head-oval': .3, 'head/head-round': .35, 'cheek/*-cheek-volume-incr': .45, 'nose/nose-scale-horiz-decr': .4, 'nose/nose-point-up': .5, 'nose/nose-hump-decr': .5, 'mouth/mouth-upperlip-volume-incr': .3, 'mouth/mouth-lowerlip-volume-incr': .35, 'chin/chin-width-decr': .4}))
    c = (.055, .026, .015); long_waves(h, shiny_hair('miahair', c), c); earrings(h); garment(h, fabric('knit', (.62, .27, .045), .9, 260, .5), front=.022, back=.03, sleeve=.97, off=.016, trim=fabric('rib', (.56, .23, .035), .9, 260), roll=2.4); trousers(h, fabric('denim', (.035, .060, .11), .9, 700)); arms_down(h); return h
def leo():
    h = Human('leo', dict(gender='male', race={'caucasian': .62, 'asian': .1, 'african': .28}, seed=6, brow='eyebrow012', browtint=(.09, .055, .045), lash='eyelashes01', eye='toon', toon=dict(eyes=.52, head=1.25, nose=.86, jaw=.03, neck=.92), soft=.86, paint=dict(cheek=.35, nose=.45, lip=.45, ear=.45),
        skin={'young_caucasian_male2': .72, 'young_african_male': .28}, tint=(1.08, .96, .87), gamma=.86, rough=.46, detail=LOOK | {'head/head-square': .3, 'chin/chin-width-incr': .35, 'nose/nose-point-up': .2, 'nose/nose-hump-decr': .4, 'cheek/*-cheek-volume-incr': .2}))
    c = (.030, .016, .010); swept(h, shiny_hair('leohair', c), c, brush=.28); garment(h, fabric('tee', (.055, .20, .24), .85, 700), front=.022, back=.028, sleeve=.46, trim=fabric('rib', (.035, .14, .17)), roll=1.4); arms_down(h); return h
def dad():
    h = Human('dad', dict(gender='male', age={'young': .30, 'old': .70}, race={'caucasian': .75, 'asian': .08, 'african': .17}, seed=8, brow='eyebrow012', lash='eyelashes01', eye='toon', browtint=(.95, .93, .90), browset=dict(lift=.013, thick=1.3), toon=dict(eyes=.42, head=1.27, nose=.98, jaw=.05, neck=.85), soft=.74, paint=dict(cheek=.55, nose=.6, lip=.35, ear=.5),
        skin={'old_caucasian_male': .8, 'old_african_male': .2}, tint=(1.1, .99, .92), gamma=.84, rough=.48, weight={'averageweight': .7, 'maxweight': .3}, detail=LOOK | {'cheek/*-cheek-volume-incr': .4, 'head/head-round': .4}))
    c = (.50, .48, .46); m = shiny_hair('greyhair', c, .45); swept(h, m, (.42, .36, .32), 7000, .040, .012, brush=.3, volume=.6); moustache(h, m); glasses(h); garment(h, fabric('cardigan', (.10, .17, .10), .9, 300, .5), front=.012, back=.034, sleeve=.9, trim=fabric('rib2', (.07, .12, .07), .9, 300), roll=1.8); arms_down(h); return h
CAST = dict(mia=mia, leo=leo, dad=dad)
