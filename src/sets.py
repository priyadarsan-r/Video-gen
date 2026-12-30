"""The flat, the phone and the airport, with real sizes, bevelled edges, procedural materials and wear."""
from base import *
D = bpy.data
def rnd(s=1): return np.random.default_rng(s)
def link(o): bpy.context.collection.objects.link(o); return o
def box(name, size, loc, mat, bevel=.004, rot=(0, 0, 0), seg=3):
    x, y, z = [s / 2 for s in size]; v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, np.array(v), f, mat=mat, smooth=False); o.location = loc; o.rotation_euler = rot
    if bevel: b = o.modifiers.new('bevel', 'BEVEL'); b.width = min(bevel, min(size) * .45); b.segments = seg; b.harden_normals = True; o.data.polygons.foreach_set('use_smooth', [True] * 6)
    return o
def tube(name, pts, r, mat, cyclic=False, res=6):
    c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; s = c.splines.new('NURBS' if len(pts) > 3 else 'POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = cyclic; s.use_endpoint_u = True
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(mat); c.use_fill_caps = True; return link(D.objects.new(name, c))
def at(o, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc
    if rot is not None: o.rotation_euler = rot
    if scale is not None: o.scale = (scale,) * 3 if not hasattr(scale, '__len__') else scale
    return o
def light(kind, loc, power, col, size=.1, tgt=None, **k):
    l = D.lights.new(kind, kind); l.energy = power; l.color = col
    if kind == 'AREA': l.size = size
    elif kind == 'SPOT': l.shadow_soft_size = size
    else: l.shadow_soft_size = size
    for a, b in k.items(): setattr(l, a, b)
    o = link(D.objects.new(kind, l)); o.location = loc
    if tgt is not None: o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
def simple(name, col, rough=.5, metal_=0, **k):
    m, t, _, L, p = nodes(name); p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Metallic'].default_value = metal_; n = N(t, 'ShaderNodeTexNoise', {'Vector': N(t, 'ShaderNodeTexCoord').outputs['Object'], 'Scale': 22, 'Detail': 8, 'Roughness': .7}); r = N(t, 'ShaderNodeMapRange', {'Value': n.outputs[0], 'From Min': .3, 'From Max': .7, 'To Min': rough * .75, 'To Max': min(rough * 1.3, 1)}); L.new(r.outputs[0], p.inputs['Roughness'])
    for a, b in k.items(): p.inputs[a.replace('_', ' ')].default_value = b
    return m
def emit(name, col, s): m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = N(t, 'ShaderNodeEmission', {'Color': (*col, 1), 'Strength': s}); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0]); return m
def mix(t, f, a, b): return N(t, 'ShaderNodeMix', {0: f, 6: a, 7: b}, data_type='RGBA').outputs[2]
def ramp(t, v, a, b, lo=0, hi=1): return N(t, 'ShaderNodeMapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': lo, 'To Max': hi}, interpolation_type='SMOOTHSTEP').outputs[0]
def noise(t, vec, s, d=6, r=.6, dist=0): return N(t, 'ShaderNodeTexNoise', {'Vector': vec, 'Scale': s, 'Detail': d, 'Roughness': r, 'Distortion': dist}).outputs[0]
def world_pos(t): return N(t, 'ShaderNodeNewGeometry').outputs['Position']

def plaster(name, upper, lower=None, split=1.05, peel=.575):
    """Old painted wall: brush marks, stains, a two-colour band, and patches where paint has come off."""
    m, t, _, L, p = nodes(name); P = world_pos(t); z = N(t, 'ShaderNodeSeparateXYZ', {0: P}).outputs[2]
    st = noise(t, P, 1.7, 7, .65); mo = noise(t, P, 7, 8, .7); c = (*upper, 1)
    if lower: wob = N(t, 'ShaderNodeMath', {0: z, 1: N(t, 'ShaderNodeMath', {0: mo, 1: .012}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0]; c = mix(t, ramp(t, wob, split, split + .004), (*lower, 1), (*upper, 1)); c = mix(t, N(t, 'ShaderNodeMath', {0: ramp(t, wob, split - .004, split), 1: ramp(t, wob, split + .02, split + .024, 1, 0)}, operation='MULTIPLY').outputs[0], c, (.05, .018, .012, 1))
    hs = N(t, 'ShaderNodeHueSaturation', {'Color': c, 'Value': ramp(t, st, .3, .7, .62, 1.1)}).outputs[0]; dirt = ramp(t, z, 0, .5, .55, 0); hs = mix(t, N(t, 'ShaderNodeMath', {0: dirt, 1: mo}, operation='MULTIPLY').outputs[0], hs, (.05, .036, .025, 1))
    pe = ramp(t, noise(t, P, 1.25, 10, .62, .25), peel, peel + .012); base_ = mix(t, mo, (.30, .24, .18, 1), (.52, .45, .36, 1)); L.new(mix(t, pe, hs, base_), p.inputs['Base Color'])
    crack = N(t, 'ShaderNodeTexVoronoi', {'Vector': N(t, 'ShaderNodeVectorMath', {0: P, 1: N(t, 'ShaderNodeTexNoise', {'Vector': P, 'Scale': 3, 'Detail': 6}).outputs[1]}, operation='ADD').outputs[0], 'Scale': 1.1}, feature='DISTANCE_TO_EDGE').outputs[0]; cr = N(t, 'ShaderNodeMath', {0: ramp(t, crack, 0, .006, 1, 0), 1: ramp(t, st, .5, .6)}, operation='MULTIPLY').outputs[0]
    h = N(t, 'ShaderNodeMath', {0: N(t, 'ShaderNodeMath', {0: mo, 1: .35}, operation='MULTIPLY').outputs[0], 1: pe}, operation='SUBTRACT').outputs[0]; h = N(t, 'ShaderNodeMath', {0: h, 1: cr}, operation='SUBTRACT').outputs[0]; b = N(t, 'ShaderNodeBump', {'Height': h, 'Strength': .55, 'Distance': .004}); b2 = N(t, 'ShaderNodeBump', {'Height': noise(t, P, 160, 3), 'Strength': .18, 'Distance': .001, 'Normal': b.outputs[0]}); L.new(b2.outputs[0], p.inputs['Normal']); L.new(ramp(t, mo, .3, .7, .42, .75), p.inputs['Roughness']); return m
def wood(name, light_=(.30, .13, .05), dark=(.075, .026, .010), axis='Z', rough=.38, scale=1, wear=.62):
    m, t, _, L, p = nodes(name); ob = N(t, 'ShaderNodeTexCoord').outputs['Object']; sc = {'X': (1.2, 14, 14), 'Y': (14, 1.2, 14), 'Z': (14, 14, 1.2)}[axis]; mp = N(t, 'ShaderNodeMapping', {'Vector': ob, 'Scale': [s * scale for s in sc]}).outputs[0]
    wv = N(t, 'ShaderNodeTexWave', {'Vector': mp, 'Scale': .55, 'Distortion': 5.5, 'Detail': 4, 'Detail Scale': 1.1}, wave_type='RINGS', rings_direction=axis).outputs[1]; fi = noise(t, N(t, 'ShaderNodeMapping', {'Vector': mp, 'Scale': (9, 9, 9) if axis else 1}).outputs[0], 1.6, 6, .7); g = N(t, 'ShaderNodeMath', {0: N(t, 'ShaderNodeMath', {0: wv, 1: .26}, operation='MULTIPLY').outputs[0], 1: N(t, 'ShaderNodeMath', {0: fi, 1: .95}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0]
    c = mix(t, ramp(t, g, .28, .82), (*dark, 1), (*light_, 1)); P = world_pos(t); sm = noise(t, P, 5, 8, .7); c = N(t, 'ShaderNodeHueSaturation', {'Color': c, 'Value': ramp(t, sm, .3, .7, .7, 1.15)}).outputs[0]
    scr = ramp(t, noise(t, N(t, 'ShaderNodeMapping', {'Vector': P, 'Rotation': (.5, .8, .3), 'Scale': (90, 3, 90)}).outputs[0], 1, 3, .5), wear + .06, wear + .10); c = mix(t, N(t, 'ShaderNodeMath', {0: scr, 1: .55}, operation='MULTIPLY').outputs[0], c, (.45, .27, .14, 1)); L.new(c, p.inputs['Base Color'])
    b = N(t, 'ShaderNodeBump', {'Height': g, 'Strength': .22, 'Distance': .0012}); b2 = N(t, 'ShaderNodeBump', {'Height': scr, 'Strength': -.3, 'Distance': .0006, 'Normal': b.outputs[0]}); L.new(b2.outputs[0], p.inputs['Normal']); L.new(ramp(t, sm, .3, .7, rough * .7, rough * 1.5), p.inputs['Roughness']); p.inputs['Coat Weight'].default_value = .25; p.inputs['Coat Roughness'].default_value = .25; return m
def planks(name='planks', col=(.36, .17, .07), wide=.13):
    """Warm oak floorboards."""
    m, t, _, L, p = nodes(name); P = world_pos(t); br = N(t, 'ShaderNodeTexBrick', {'Vector': N(t, 'ShaderNodeMapping', {'Vector': P, 'Rotation': (0, 0, math.pi / 2)}).outputs[0], 'Scale': 1, 'Mortar Size': .0022, 'Brick Width': 1.3, 'Row Height': wide, 'Color1': (.55, .55, .55, 1), 'Color2': (1.15, 1.15, 1.15, 1), 'Mortar': (.12, .12, .12, 1)}); g = noise(t, N(t, 'ShaderNodeMapping', {'Vector': P, 'Scale': (34, 2.2, 1)}).outputs[0], 1, 4, .6)
    c = N(t, 'ShaderNodeMix', {0: 1.0, 6: mix(t, g, (*[q * .55 for q in col], 1), (*[q * 1.35 for q in col], 1)), 7: br.outputs[0]}, data_type='RGBA', blend_type='MULTIPLY').outputs[2]; L.new(c, p.inputs['Base Color']); L.new(ramp(t, g, .3, .7, .22, .42), p.inputs['Roughness']); L.new(N(t, 'ShaderNodeBump', {'Height': br.outputs[1], 'Strength': -.4, 'Distance': .002}).outputs[0], p.inputs['Normal']); return m
def paint_(name, col, rough=.36): m = simple(name, col, rough); p = m.node_tree.nodes['Principled BSDF']; p.inputs['Coat Weight'].default_value = .2; p.inputs['Coat Roughness'].default_value = .2; return m
def brass(name='brass', rough=.24, tarnish=.58):
    m, t, _, L, p = nodes(name); P = N(t, 'ShaderNodeTexCoord').outputs['Object']; n = noise(t, P, 60, 9, .72); s = ramp(t, noise(t, N(t, 'ShaderNodeMapping', {'Vector': P, 'Rotation': (.3, .2, .9), 'Scale': (900, 25, 900)}).outputs[0], 1, 2), .62, .68)
    L.new(mix(t, ramp(t, n, tarnish - .02, tarnish + .22), (.78, .50, .19, 1), (.20, .105, .035, 1)), p.inputs['Base Color']); p.inputs['Metallic'].default_value = 1; L.new(ramp(t, n, .3, .75, rough * .7, rough * 2.2), p.inputs['Roughness']); b = N(t, 'ShaderNodeBump', {'Height': N(t, 'ShaderNodeMath', {0: n, 1: s}, operation='ADD').outputs[0], 'Strength': .12, 'Distance': .0008}); L.new(b.outputs[0], p.inputs['Normal']); return m
def tiles(name='tiles', size=.20):
    """Athangudi-style patterned cement tiles, worn and slightly uneven."""
    m, t, _, L, p = nodes(name); P = world_pos(t); u = N(t, 'ShaderNodeVectorMath', {0: P, 1: (1 / size, 1 / size, 0)}, operation='MULTIPLY').outputs[0]; fr = N(t, 'ShaderNodeVectorMath', {0: u}, operation='FRACTION').outputs[0]; ce = N(t, 'ShaderNodeVectorMath', {0: fr, 1: (.5, .5, 0)}, operation='SUBTRACT').outputs[0]; s = N(t, 'ShaderNodeSeparateXYZ', {0: ce})
    M = lambda op, a, b=0: N(t, 'ShaderNodeMath', {0: a, 1: b}, operation=op).outputs[0]
    r = N(t, 'ShaderNodeVectorMath', {0: ce}, operation='LENGTH').outputs['Value']; an = M('ARCTAN2', s.outputs[1], s.outputs[0]); pet = M('MULTIPLY', M('ABSOLUTE', M('SINE', M('MULTIPLY', an, 4))), .20); star = M('LESS_THAN', r, M('ADD', pet, .16)); ax, ay = M('ABSOLUTE', s.outputs[0]), M('ABSOLUTE', s.outputs[1]); cor = N(t, 'ShaderNodeVectorMath', {0: N(t, 'ShaderNodeCombineXYZ', {0: M('SUBTRACT', ax, .5), 1: M('SUBTRACT', ay, .5)}).outputs[0]}, operation='LENGTH').outputs['Value']
    c = mix(t, star, (.42, .33, .22, 1), (.040, .035, .035, 1)); c = mix(t, M('LESS_THAN', r, .13), c, (.30, .055, .030, 1)); c = mix(t, M('LESS_THAN', cor, .26), c, (.26, .05, .03, 1)); c = mix(t, M('LESS_THAN', cor, .17), c, (.42, .33, .22, 1)); g = M('GREATER_THAN', M('MAXIMUM', ax, ay), .488); c = mix(t, g, c, (.05, .04, .032, 1)); w = noise(t, P, 2.6, 9, .7); c = N(t, 'ShaderNodeHueSaturation', {'Color': c, 'Saturation': .85, 'Value': ramp(t, w, .3, .7, .55, 1.1)}).outputs[0]; L.new(c, p.inputs['Base Color'])
    L.new(ramp(t, noise(t, P, 9, 9, .75), .3, .7, .16, .5), p.inputs['Roughness']); b = N(t, 'ShaderNodeBump', {'Height': M('SUBTRACT', M('MULTIPLY', w, .3), g), 'Strength': .3, 'Distance': .0015}); L.new(b.outputs[0], p.inputs['Normal']); return m
def picture(name, file, rough=.3, gain=0):
    m, t, _, L, p = nodes(name); tx = N(t, 'ShaderNodeTexImage', image=image(file)); L.new(tx.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
    if gain: L.new(tx.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = gain
    return m
def card(name, w, h, mat): return mesh(name, np.array([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]), [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2, 3)], mat)
def glass(name='glass', rough=.0): m, t, _, L, p = nodes(name); p.inputs['Transmission Weight'].default_value = 1; p.inputs['Roughness'].default_value = rough; p.inputs['IOR'].default_value = 1.45; return m
def shine(name='shine'):  # thin picture-frame glass: only reflections, with smudges
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); P = world_pos(t); fr = N(t, 'ShaderNodeFresnel', {'IOR': 1.45}); gl = N(t, 'ShaderNodeBsdfGlossy', {'Roughness': ramp(t, noise(t, P, 14, 8, .7), .4, .7, .02, .3)}); tr = N(t, 'ShaderNodeBsdfTransparent'); mx = N(t, 'ShaderNodeMixShader', {0: fr.outputs[0], 1: tr.outputs[0], 2: gl.outputs[0]}); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(mx.outputs[0], o.inputs[0]); return m

def group(objs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    e = link(D.objects.new('grp', None)); 
    for o in objs:
        if o.parent is None: o.parent = e
    e.location, e.rotation_euler, e.scale = loc, rot, (scale,) * 3; return e
def flower(seed=0):
    """One marigold head: layers of ruffled petals."""
    r = rnd(seed); V, F = [], []
    for ring, (n, rad, tilt, ln) in enumerate([(16, .0045, .15, .0165), (15, .0040, .5, .0145), (13, .0032, .85, .0125), (10, .0022, 1.15, .010), (6, .001, 1.4, .008)]):
        for i in range(n):
            a = (i + r.random() * .6) / n * 6.283; d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-math.sin(a), math.cos(a), 0)); tl = tilt + r.normal(0, .12); u = d * math.cos(tl) + Vector((0, 0, 1)) * math.sin(tl); k = len(V); w = ln * .36
            for q, wd in ((0, .35), (.45, 1), (.85, 1.15), (1, .7)):
                for e in (-1, 0, 1): V.append(d * rad + u * ln * q + s * e * w * wd + Vector((0, 0, 1)) * (.0011 * math.cos(e * 3 + i) - .003 * q * q + r.normal(0, .0004)))
            for q in range(3):
                for e in range(2): F.append((k + q * 3 + e, k + q * 3 + e + 1, k + q * 3 + e + 4, k + q * 3 + e + 3))
    return np.array([tuple(v) for v in V]), F
def garland(w, drop, seed=1, top=0.0):
    """Marigold string hung over a picture frame, centred on x=0, hanging from z=0."""
    r = rnd(seed); mats = []
    for nme, c in (('mari1', (.85, .20, .008)), ('mari2', (.88, .40, .012)), ('jas', (.80, .74, .56))):
        m, t, _, L, p = nodes(nme); L.new(N(t, 'ShaderNodeHueSaturation', {'Color': (*c, 1), 'Value': N(t, 'ShaderNodeMapRange', {'Value': N(t, 'ShaderNodeObjectInfo').outputs['Random'], 'To Min': .55, 'To Max': 1.1}).outputs[0]}).outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .65; p.inputs['Subsurface Weight'].default_value = .25; p.inputs['Subsurface Scale'].default_value = .004; mats.append(m)
    me = []
    for m in mats:
        for s in range(2): v, f = flower(s); o = mesh('fl', v, f, mat=m); me.append(o.data); D.objects.remove(o)
    out = []; n = int((w + 2 * drop) / .0118)
    for i in range(n + 1):
        u = i / n * 2 - 1; x = u * w * .5 * (1 - .05 * math.cos(u * 1.57)); z = -(1 - abs(u) ** 2.4) * drop; k = 2 if i % 8 == 0 else (i // 1) % 2; o = link(D.objects.new('fl', me[k * 2 + int(r.integers(2))])); o.location = (x + r.normal(0, .0015), -.016 - r.random() * .008, z + r.normal(0, .0015)); o.rotation_euler = (1.57 + r.normal(0, .5), r.normal(0, .5), r.random() * 6.28); o.scale = (r.uniform(1.0, 1.3),) * 3; out.append(o)
    return out
def framed(file, w=.30, h=.40, fl=True):
    wd = wood('frame', (.20, .07, .025), (.04, .012, .005), 'Z', .3, 2); gd = brass('gilt', .35); b = .028; o = [box('back', (w, .012, h), (0, .004, 0), wd)]
    for s in (-1, 1): o += [box('fr', (b, .024, h + b * 2), (s * (w / 2 + b / 2), -.004, 0), wd, .005), box('fr', (w + .001, .024, b), (0, -.004, s * (h / 2 + b / 2)), wd, .005), box('in', (.005, .010, h), (s * (w / 2 - .003), -.006, 0), gd, .002), box('in', (w, .010, .005), (0, -.006, s * (h / 2 - .003)), gd, .002)]
    c = card('photo', w, h, picture('photo', file, .5, .10)); c.location = (0, -.004, 0); g = card('glass', w, h, shine()); g.location = (0, -.0075, 0); o += [c, g]
    if fl: gs = garland(w + .05, h * 1.02); [setattr(q, 'location', q.location + Vector((0, -.012, h / 2 + b * .6))) for q in gs]; o += gs
    return o
def lock_(turn=0):
    """Brass night latch: bevelled plate, screws, keyway ring and thumb-turn. Faces -Y."""
    br = brass('brasslock', .22); dk = brass('brassdark', .4, .3); o = [box('plate', (.066, .007, .112), (0, 0, 0), br, .003, seg=4), box('plate2', (.056, .004, .100), (0, -.0045, 0), br, .0018, seg=4)]
    ring = at(lathe('ring', [(.0225, 0), (.0225, .004), (.0205, .0062), (.0185, .0062), (.0175, .004), (.0175, 0)], br, 64), (0, -.006, 0), (math.pi / 2, 0, 0)); cup = at(lathe('cup', [(.0176, .001), (.00001, .0012)], dk, 48), (0, -.006, 0), (math.pi / 2, 0, 0)); o += [ring, cup]
    kn = box('knob', (.0085, .016, .031), (0, -.0145, 0), br, .0036, seg=5); neck = at(lathe('neck', [(.0075, 0), (.0068, .006)], br, 32), (0, -.006, 0), (math.pi / 2, 0, 0)); piv = link(D.objects.new('turn', None)); kn.parent = piv; neck.parent = piv; o.append(piv)
    for s in (-1, 1): sc = at(lathe('screw', [(.0042, 0), (.0042, .0008), (.003, .0021), (.00001, .0025)], dk, 28), (0, -.0062, s * .042), (math.pi / 2, 0, 0)); sl = box('slot', (.0072, .0008, .0011), (0, -.0088, s * .042), simple('slot', (.02, .012, .005), .9), 0, (0, .6 * s + .2, 0)); o += [sc, sl]
    return o, piv
def door(w=.92, h=2.08, x0=0, peep=True):
    """Red painted panel door, front face at y=0 looking towards -Y, standing on z=0."""
    wd = wh = paint_('doorpaint', (.34, .035, .030)); st = .12; o = []
    for s in (-1, 1): o.append(box('stile', (st, .042, h), (s * (w / 2 - st / 2), .021, h / 2), wd, .004))
    for z, t in ((.12, .24), (.98, .16), (h - .07, .14)): o.append(box('rail', (w - 2 * st, .042, t), (0, .021, z), wh, .004))
    for lo, hi in ((.24, .90), (1.06, h - .14)): pw = w - 2 * st; o += [box('panel', (pw, .016, hi - lo), (0, .028, (lo + hi) / 2), wd, .002), box('raise', (pw - .11, .022, hi - lo - .11), (0, .022, (lo + hi) / 2), wd, .011, seg=2)] + [box('mould', (.012, .016, hi - lo), (s * (pw / 2 - .006), .016, (lo + hi) / 2), wd, .005) for s in (-1, 1)] + [box('mould', (pw, .016, .012), (0, .016, z), wh, .005) for z in (lo + .006, hi - .006)]
    br = brass('brassdoor'); 
    if peep: o.append(at(lathe('peep', [(.011, 0), (.011, .003), (.007, .0045), (.0055, .002), (.00001, .002)], br, 32), (0, 0, 1.46), (math.pi / 2, 0, 0)))
    o += [box('boltp', (.03, .004, .16), (w / 2 - .055, -.002, 1.62), br, .001), tube('bolt', [(w / 2 - .055, -.009, 1.56), (w / 2 - .055, -.009, 1.72)], .0055, br), tube('boltk', [(w / 2 - .055, -.009, 1.60), (w / 2 - .055, -.026, 1.60)], .0045, br)]
    return o
def bulb(loc, power=14, col=(1, .60, .30)):
    o = at(lathe('bulb', [(.013, 0), (.013, -.02), (.018, -.032), (.028, -.05), (.031, -.066), (.026, -.083), (.014, -.093), (.0001, -.096)], emit('bulbm', col, 38), 32), loc); tube('wire', [loc, (loc[0] + .004, loc[1], loc[2] + .2), (loc[0], loc[1], loc[2] + .5)], .003, simple('wire', (.02, .02, .02), .5)); at(lathe('cap', [(.0155, .04), (.0155, -.012), (.0145, -.014)], simple('bake', (.02, .012, .01), .35), 28), loc); light('POINT', (loc[0], loc[1], loc[2] - .06), power, col, .035); o.visible_shadow = False; return o

class Hall:
    """Entrance passage. Door in the wall at y=0, passage runs towards -Y, 1.5 m wide, 2.75 m high."""
    def __init__(s, photo, feet=True, dim=1.0, leak=1.0):
        W, H, L = 1.5, 2.75, 5.2; wall = plaster('wall', (.62, .43, .24), (.050, .175, .185), peel=.80); tl = planks(); ce = plaster('ceil', (.50, .44, .36), None, peel=.8)
        box('floor', (W, L, .1), (0, -L / 2, -.05), tl, 0); box('ceil', (W, L, .1), (0, -L / 2, H + .05), ce, 0); box('wl', (.1, L, H), (-W / 2 - .05, -L / 2, H / 2), wall, 0); box('wr', (.1, L, H), (W / 2 + .05, -L / 2, H / 2), wall, 0); box('far', (W, .1, H), (0, -L - .05, H / 2), wall, 0); s.W = W
        dw, dh = .92, 2.08; g = (W - dw - .16) / 2
        for q in (-1, 1): box('we', (g, .16, H), (q * (W / 2 - g / 2), .08, H / 2), wall, 0); box('jamb', (.08, .13, dh + .09), (q * (dw / 2 + .04), .03, (dh + .09) / 2), paint_('trimw', (.60, .52, .40), .4), .006)
        box('wt', (dw + .16, .16, H - dh - .09), (0, .08, (H + dh + .09) / 2), wall, 0); box('head', (dw, .13, .09), (0, .03, dh + .045), paint_('trimw', (.60, .52, .40), .4), .006); box('sk', (.018, L, .10), (-W / 2 + .009, -L / 2, .05), paint_('trimw', (.60, .52, .40), .4), .004); box('sk', (.018, L, .10), (W / 2 - .009, -L / 2, .05), paint_('trimw', (.60, .52, .40), .4), .004)
        [box('stop', (.05, .02, dh), (q * (dw / 2 - .012), .078, dh / 2), paint_('trimw', (.60, .52, .40), .4), .002) for q in (-1, 1)]; box('stopt', (dw, .02, .05), (0, .078, dh - .012), paint_('trimw', (.60, .52, .40), .4), .002); s.door = group(door(dw - .008, dh - .026), (0, .02, .022)); lk, s.turn = lock_(); s.lock = group(lk, (dw / 2 - .062, .014, 1.06)); s.lockpos = Vector((dw / 2 - .062, .014, 1.06))
        # corridor light outside, seen only through the gap below the door
        box('outf', (2, 2, .1), (0, 1.1, -.05), simple('outf', (.3, .27, .22), .5), 0); s.out = light('AREA', (0, .85, .9), 60 * leak, (1, .72, .42), .7, (0, .06, 0)); s.feet = []
        if feet:
            fm = simple('sole', (.02, .015, .012), .6); s.feet = [box('shoe', (.095, .27, .075), (x, .22, .038), fm, .03) for x in (-.13, .12)] + [box('leg', (.12, .13, .9), (x, .27, .5), fm, .04) for x in (-.13, .12)]
        # things that make it lived in
        r = rnd(3); pw = framed(photo, .30, .40, False); s.photo = group(pw, (-W / 2 + .018, -1.25, 1.62), (0, 0, math.pi / 2)); s.candle((-W / 2, -1.25, 1.24), dim)
        sw = simple('switch', (.62, .57, .46), .35); box('board', (.012, .17, .11), (W / 2 - .006, -.62, 1.28), sw, .003); [box('sw', (.012, .018, .036), (W / 2 - .014, -.67 + i * .034, 1.285), sw, .003, (0, .12 * (1 if i % 2 else -1), 0)) for i in range(4)]
        cane = wood('rack', (.24, .13, .06), (.07, .03, .012), 'Y', .55); [box('sh', (.24, .70, .018), (W / 2 - .13, -1.35, z), cane, .003) for z in (.10, .30, .50)]; [box('lg', (.22, .022, .52), (W / 2 - .13, -1.35 + q * .34, .26), cane, .003) for q in (-1, 1)]
        for i in range(7): c = [(.09, .035, .015), (.02, .02, .025), (.22, .20, .17), (.10, .015, .02)][i % 4]; m = simple(f'chap{i}', c, .5); y = -1.62 + (i % 3) * .24 + r.normal(0, .015); z = [.115, .315, .515][i // 3]; [group([box('so', (.085, .235, .014), (0, 0, 0), m, .006), box('st', (.082, .05, .035), (0, -.05, .02), m, .012)], (W / 2 - .13 + r.normal(0, .02), y + q * .052, z), (0, 0, math.pi / 2 + r.normal(0, .14))) for q in (-1, 1)]
        um = simple('umb', (.012, .014, .02), .6); tube('umb', [(W / 2 - .04, -.36, .05), (W / 2 - .07, -.33, .72)], .021, um); tube('uh', [(W / 2 - .07, -.33, .72), (W / 2 - .073, -.33, .84), (W / 2 - .09, -.33, .89), (W / 2 - .115, -.33, .86)], .007, wood('uh', axis='Z')); box('mat', (.70, .42, .014), (0.02, -.66, .007), fabric('coir', (.16, .085, .035), 1, 300, .1), .005, (0, 0, .05)); np_ = simple('paper', (.55, .52, .45), .8); [box('news', (.27, .20, .004), (W / 2 - .16 + r.normal(0, .01), -1.33 + r.normal(0, .02), .52 + i * .0045), np_, .001, (0, 0, r.normal(0, .15))) for i in range(5)]
        s.bulb = bulb((0, -1.9, 2.30), 13 * dim)

    def candle(s, p, dim):
        """Small shelf with a lit candle and a few white flowers, below Dad's picture."""
        x, y, z = p; box('shelf', (.13, .36, .022), (x + .065, y, z), wood('shelf', (.24, .10, .04), (.07, .03, .012), 'Y', .4), .004); wx = simple('wax', (.80, .72, .55), .5); wx.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .5; wx.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = .01
        at(lathe('candle', [(.0001, 0), (.024, 0), (.024, .060), (.020, .064), (.0001, .061)], wx, 32), (x + .07, y + .02, z + .011)); f = at(lathe('flame', [(.0001, 0), (.0042, .006), (.0052, .012), (.003, .022), (.0001, .032)], emit('flame', (1, .52, .14), 26), 16), (x + .07, y + .02, z + .078)); f.visible_shadow = False; light('POINT', (x + .085, y + .02, z + .10), 1.1 * dim, (1, .48, .16), .014)
        at(lathe('vase', [(.0001, 0), (.018, 0), (.026, .02), (.022, .045), (.012, .062), (.015, .070), (.0125, .070), (.010, .060)], simple('vase', (.06, .20, .22), .2), 36), (x + .065, y - .11, z + .011)); wh, r = simple('petal', (.85, .82, .76), .6), rnd(2)
        for i in range(7): v, fc = flower(i); d = Vector((r.normal(0, .022), r.normal(0, .035), .125 + r.normal(0, .018))); q = Vector((x + .068, y - .11, z)); o = mesh('fl', v, fc, mat=wh); o.location = q + d; o.rotation_euler = (r.normal(0, .5), .7 + r.normal(0, .4), 0); o.scale = (1.25,) * 3; tube('stem', [q + Vector((0, 0, .07)), q + d], .0014, simple('stem', (.05, .14, .04), .6))

class Room:
    """Bedroom corner: rainy window, curtains, lamp, table."""
    def __init__(s, lamp=1.0):
        wall = plaster('wallr', (.52, .36, .22), None, peel=.82); W = 3.4; box('floor', (W, 3.6, .1), (0, -1.8, -.05), planks('pr'), 0); box('ceil', (W, 3.6, .1), (0, -1.8, 2.8), wall, 0); wx, wz, ww, wh = .35, 1.52, 1.15, 1.35
        box('b1', (W / 2 + wx - ww / 2, .15, 2.8), ((-W / 2 + wx - ww / 2) / 2, .075, 1.4), wall, 0); box('b2', (W / 2 - wx - ww / 2, .15, 2.8), ((W / 2 + wx + ww / 2) / 2, .075, 1.4), wall, 0); box('b3', (ww, .15, wz - wh / 2), (wx, .075, (wz - wh / 2) / 2), wall, 0); box('b4', (ww, .15, 2.8 - wz - wh / 2), (wx, .075, (2.8 + wz + wh / 2) / 2), wall, 0); box('sl', (.1, 3.6, 2.8), (-W / 2 - .05, -1.8, 1.4), wall, 0); box('sr', (.1, 3.6, 2.8), (W / 2 + .05, -1.8, 1.4), wall, 0); box('bk', (W, .1, 2.8), (0, -3.65, 1.4), wall, 0)
        fr = paint_('winp', (.62, .54, .42)); [box('wf', (.045, .06, wh), (wx + q * (ww / 2 - .02), .02, wz), fr, .005) for q in (-1, 0, 1)]; [box('wf', (ww, .06, .045), (wx, .02, wz + q * (wh / 2 - .02)), fr, .005) for q in (-1, 1)]
        # wet glass
        gm, t, _, L, p = nodes('wet'); p.inputs['Transmission Weight'].default_value = 1; p.inputs['Roughness'].default_value = .02; P = world_pos(t); v = N(t, 'ShaderNodeTexVoronoi', {'Vector': N(t, 'ShaderNodeMapping', {'Vector': P, 'Scale': (1, 1, .6)}).outputs[0], 'Scale': 95}).outputs[0]; b = N(t, 'ShaderNodeBump', {'Height': ramp(t, v, .05, .22, 1, 0), 'Strength': .4, 'Distance': .003}); L.new(b.outputs[0], p.inputs['Normal']); gl = card('glass', ww, wh, gm); gl.location = (wx, .03, wz); gl.visible_shadow = False
        # city lights far below, out of focus
        r = rnd(12); cols = [(1, .55, .2), (1, .75, .45), (.55, .75, 1), (1, .25, .12)]; em = [emit(f'city{i}', c, 9) for i, c in enumerate(cols)]; bl = simple('bldg', (.02, .028, .045), .9); [box('bd', (r.uniform(2, 5), 2, r.uniform(6, 16)), (r.uniform(-14, 16), r.uniform(18, 30), -4), bl, 0) for _ in range(16)]; [at(card('wn', .16, .2, em[int(r.choice(4, p=[.45, .3, .15, .1]))]), (r.uniform(-12, 14), 16.5, r.uniform(-6, 5.5))) for _ in range(150)]
        w = D.worlds.new('night'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.035, .06, .115, 1); s.moon = light('AREA', (wx + .5, 1.3, 2.3), 26, (.42, .60, 1), .8, (wx - .3, -1.2, .9)); s.moon.visible_camera = s.moon.visible_transmission = s.moon.visible_glossy = False
        # curtains with real folds
        cm = fabric('curt', (.045, .17, .20), .9, 500, .5)
        for x0, x1 in ((wx - ww / 2 - .16, wx - ww / 2 + .13), (wx + ww / 2 - .13, wx + ww / 2 + .20)):
            nx, nz = 90, 40; V = [(lerp_(x0, x1, i / nx) + .012 * math.sin(j * .15 + i), -.07 + .032 * math.sin(i / nx * 44 + .5 * math.sin(j * .12)) * (.6 + .4 * j / nz) + .008 * math.sin(i * 1.7), 2.42 - 2.1 * j / nz) for j in range(nz + 1) for i in range(nx + 1)]; F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]; mesh('curt', np.array(V), F, mat=cm)
        tube('rod', [(wx - ww / 2 - .25, -.07, 2.43), (wx + ww / 2 + .28, -.07, 2.43)], .011, brass('rod'))
        s.top = .74; tw = wood('table', (.28, .13, .055), (.07, .026, .011), 'X', .34, .7, .68); box('top', (1.5, .72, .035), (-.15, -.55, s.top - .0175), tw, .006); [box('leg', (.05, .05, .70), (-.15 + a * .68, -.55 + b * .30, .35), tw, .005) for a in (-1, 1) for b in (-1, 1)]
        # lamp
        lx, ly = -.60, -.40; at(lathe('lampb', [(.075, 0), (.075, .010), (.03, .022), (.014, .05), (.022, .10), (.030, .14), (.016, .19), (.007, .21), (.007, .30)], brass('lampbr', .28), 48), (lx, ly, s.top)); sh, t, _, L, p = nodes('shade'); p.inputs['Base Color'].default_value = (.75, .55, .32, 1); p.inputs['Transmission Weight'].default_value = 0; tl_ = N(t, 'ShaderNodeBsdfTranslucent', {'Color': (.85, .55, .28, 1)}); mx = N(t, 'ShaderNodeMixShader', {0: .55, 1: p.outputs[0], 2: tl_.outputs[0]}); L.new(mx.outputs[0], t.nodes['Material Output'].inputs[0]); at(lathe('shade', [(.135, .24), (.085, .43)], sh, 64), (lx, ly, s.top)); light('POINT', (lx, ly, s.top + .33), 9 * lamp, (1, .55, .24), .03)
        # clutter
        cp = simple('mug', (.48, .06, .045), .22); at(lathe('mug', [(.0001, 0), (.033, 0), (.037, .006), (.038, .088), (.036, .091), (.034, .088), (.033, .010), (.0001, .008)], cp, 56), (.20, -.42, s.top)); tube('ear', [(.236, -.42, s.top + .075), (.268, -.42, s.top + .070), (.268, -.42, s.top + .030), (.236, -.42, s.top + .022)], .0055, cp); at(lathe('tea', [(.034, .078), (.0001, .078)], simple('tea', (.10, .04, .015), .08), 40), (.20, -.42, s.top)); r = rnd(5); [box('bk', (.15, .21, .022), (.40 + r.normal(0, .006), -.36, s.top + .011 + i * .0225), simple(f'book{i}', c, .6), .002, (0, 0, .2 + r.normal(0, .12))) for i, c in enumerate([(.10, .02, .02), (.03, .07, .09), (.32, .25, .12)])]
        P = [(-.02 + .16 * math.sin(i * .42) * (1 - i / 20), -.52 + .028 * i, s.top + .002) for i in range(18)]; tube('cable', P, .0018, simple('cab', (.7, .7, .68), .4)); stm, t, _, L, p = nodes('stain'); 
def lerp_(a, b, k): return a + (b - a) * k

def rounded(nme, w, h, r, y, m):
    P = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): P += [(cx + r * math.cos(math.radians(a0 + i * 9)), y, cz + r * math.sin(math.radians(a0 + i * 9))) for i in range(11)]
    f = [tuple(range(len(P)))][:1]; return mesh(nme, np.array(P)[::-1], f, [(p[0] / w + .5, p[2] / h + .5) for p in P[::-1]], f, m, False)
def phone(screen, gain=1.5):
    """A used phone: metal edge, glass front with smudges. Screen faces -Y, 71 x 147 mm, centred on the origin."""
    w, h, r = .0716, .1467, .0105; prof = [(-.0036, .9988), (-.0030, 1), (.0030, 1), (.0036, .9988)]; n = 44; V, F = [], []
    ring = [tuple(v.co) for v in rounded('tmp', w, h, r, 0, None).data.vertices]; D.objects.remove(D.objects['tmp']); n = len(ring)
    for y, k in ((-.0039, -.0010), (-.0031, 0), (.0031, 0), (.0039, -.0010)): V += [(x + math.copysign(min(abs(x), 1), x) * 0 + (k * (1 if x > 0 else -1) if abs(x) > .02 else 0), y, z + (k * (1 if z > 0 else -1) if abs(z) > .05 else 0)) for x, _, z in ring]
    for i in range(3): F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F.append(tuple(range(3 * n, 4 * n))); bd = mesh('body', np.array(V), F, mat=simple('alu', (.09, .10, .12), .28, 1)); fr = rounded('front', w - .0018, h - .0018, r - .0008, -.00392, simple('front', (.004, .004, .005), .06))
    m = D.materials.new('scr'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); tx = N(t, 'ShaderNodeTexImage', image=image(screen)); e = N(t, 'ShaderNodeEmission', {'Color': tx.outputs[0], 'Strength': gain}); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0]); sc = rounded('screen', w - .0050, h - .0050, r - .0024, -.00398, m); gl = rounded('gloss', w - .0018, h - .0018, r - .0008, -.00408, shine('phoneglass')); return [bd, fr, sc, gl], sc

# ---------- camera and render ----------
def camera(loc, tgt, lens=50, focus=None, fstop=2.0, shift=(0, 0)):
    s = bpy.context.scene; c = D.cameras.new('cam'); o = link(D.objects.new('cam', c)); s.camera = o; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = lens; o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.shift_x, c.shift_y = shift
    if focus is not None: c.dof.use_dof = True; c.dof.focus_distance = (Vector(focus) - Vector(loc)).dot((Vector(tgt) - Vector(loc)).normalized()); c.dof.aperture_fstop = fstop; c.dof.aperture_blades = 7
    c.clip_start = .005; return o
def haze(size, loc, density=.03, col=(1, 1, 1)):
    m = D.materials.new('haze'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); v = N(t, 'ShaderNodeVolumeScatter', {'Color': (*col, 1), 'Density': density, 'Anisotropy': .35}); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(v.outputs[0], o.inputs[1]); b = box('haze', size, loc, m, 0); return b
def setup(w=720, h=1280, samples=32, exposure=0, threads=0):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .03; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.denoising_prefilter = 'FAST'; s.cycles.denoising_quality = 'BALANCED'; s.cycles.max_bounces = 6; s.cycles.diffuse_bounces = 3; s.cycles.glossy_bounces = 3; s.cycles.transmission_bounces = 5; s.cycles.transparent_max_bounces = 12; s.cycles.volume_bounces = 0; s.cycles.sample_clamp_indirect = 3; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False; s.cycles.blur_glossy = .6; s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.render.fps = 24; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = exposure; s.render.image_settings.file_format = 'PNG'
    if threads: s.render.threads_mode = 'FIXED'; s.render.threads = threads
def start(): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); w = D.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.004, .006, .011, 1)
def still(path): bpy.context.scene.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)
