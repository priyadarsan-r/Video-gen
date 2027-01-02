"""Turns a Blender Studio rig into plain numbers: a neutral face, one shape per expression, joints and weights. Run once; the result is stored."""
import sys; sys.path.insert(0, '/tmp/work/film/src'); import bpy, numpy as np, json, pickle
import actors
n = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); h = actors.Actor(n); O = {o.name: o for o in h.objs}; rain = n == 'mia'; P = h.P; BL = bpy.data.objects
pre = 'GEO-rain-' if rain else 'GEO-snow-'
face = dict(head='head', brows='eyebrows', gumsU='gums_upper', gumsL='gums_lower', tongue='tongue', **(dict(lashes='eyelashes') if rain else dict(teethU='teeth_upper', teethL='teeth_lower')))
still = dict(eyes='eyes', body='body_nomask' if rain else 'body', hair='hair_main' if rain else 'hair_base', shirt='top' if rain else 'shirt', **(dict(cornea='eye_cornea', scarf='scarf') if rain else {}))
if not rain: O[pre + 'cornea'] = O['GEO-snow_eye_corneas']; still['cornea'] = 'cornea'
for a in h.objs:
    if a.type != 'MESH': continue
    k = a.name in [pre + v for v in [*face.values(), *still.values()]] or a.name.startswith('GEO-snow_eye') or 'helper' in a.name
    a.hide_viewport = not k; a.hide_set(False) if k and a.name in bpy.context.view_layer.objects else None
    for m in a.modifiers:
        if m.type == 'SUBSURF': m.show_viewport = True; m.levels = 1
        if m.type == 'MASK': m.show_viewport = False
for a in h.objs:
    if a.animation_data:
        for f in list(a.animation_data.drivers):
            if 'levels' in f.data_path: a.animation_data.drivers.remove(f)
    for m in a.modifiers:
        if m.type == 'SUBSURF': m.levels = 1
for b in P:      # back to the rest pose, arms straight out
    b.matrix_basis.identity()
def cap(o, full=False):
    e = o.evaluated_get(DG); me = e.to_mesh(); a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    if not full: return a
    M = np.array(o.matrix_world); a = a @ M[:3, :3].T + M[:3, 3]
    lt = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', lt); F = [list(lt[p.loop_start:p.loop_start + p.loop_total]) for p in me.polygons]; mi = np.array([p.material_index for p in me.polygons]); uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv)
    G = [g.name for g in o.vertex_groups]; W = [[(G[g.group], g.weight) for g in v.groups if g.group < len(G) and G[g.group].startswith('DEF') and g.weight > 1e-3] for v in me.vertices]
    col = {c.name: None for c in me.color_attributes}; 
    for c in me.color_attributes:
        q = np.empty(len(c.data) * 4, 'f'); c.data.foreach_get('color', q); col[c.name] = (c.domain, q.reshape(-1, 4))
    return dict(v=a, f=F, mat=mi, uv=uv.reshape(-1, 2), loops=lt, w=W, col=col)
def up():
    global DG; bpy.context.view_layer.update(); DG = bpy.context.evaluated_depsgraph_get()
up(); R = {k: cap(O[pre + v], True) for k, v in {**face, **still}.items()}
L = lambda b, x=None, y=None, z=None: h.loc(b, x, y, z)
def sym(fn): return {'L': lambda: fn('L', 1), 'R': lambda: fn('R', -1)}
S = {}; C = {}      # side poses, centre poses
if rain:
    S |= dict(blink1=lambda s, k: (L('ACT-Eyelid_Upper.' + s, y=-.0085), L('ACT-Eyelid_Lower.' + s, y=.001)), blink2=lambda s, k: (L('ACT-Eyelid_Upper.' + s, y=-.0165), L('ACT-Eyelid_Lower.' + s, y=.002)), blink3=lambda s, k: (L('ACT-Eyelid_Upper.' + s, y=-.0250), L('ACT-Eyelid_Lower.' + s, y=.0040)),
        wide=lambda s, k: (L('ACT-Eyelid_Upper.' + s, y=.009), L('ACT-Eyelid_Lower.' + s, y=-.004)), squint=lambda s, k: (L('ACT-Eyelid_Lower.' + s, y=.011), L('ACT-Eyering_Lower.' + s, y=.003)), lidDown=lambda s, k: L('ACT-Eyelid_Upper.' + s, y=-.007),
        smile=lambda s, k: (L('ACT-Lips_Corner.' + s, y=.016, z=.011), L('ACT-Cheek_Outer.' + s, y=.010)), frown=lambda s, k: L('ACT-Lips_Corner.' + s, y=-.014, z=.004), stretch=lambda s, k: L('ACT-Lips_Corner.' + s, y=-.003, z=.015), narrow=lambda s, k: L('ACT-Lips_Corner.' + s, z=-.016), cheek=lambda s, k: (L('ACT-Cheek_Outer.' + s, y=.016), L('ACT-Cheek_Inner.' + s, y=.009), L('ACT-Eyering_Lower.' + s, y=.003)),
        sneer=lambda s, k: L('ACT-Sneer.' + s, y=.013), browUp=lambda s, k: L('MSTR-Eyebrow.' + s, y=.017), browDown=lambda s, k: (L('MSTR-Eyebrow.' + s, x=-k * .005, y=-.012), h.turn('MSTR-Eyebrow.' + s, 0, -k * 13, 0), L('ACT-Eyering_Upper.' + s, y=-.002)), browSad=lambda s, k: (L('MSTR-Eyebrow.' + s, x=-k * .006, y=.006), h.turn('MSTR-Eyebrow.' + s, 0, k * 19, 0)), browIn=lambda s, k: L('MSTR-Eyebrow.' + s, x=-k * .008))
    C |= dict(jaw1=lambda: h.turn('MSTR-Jaw', 9, 0, 0), jaw2=lambda: h.turn('MSTR-Jaw', 18, 0, 0), jaw3=lambda: h.turn('MSTR-Jaw', 30, 0, 0), jawL=lambda: L('MSTR-Jaw', x=.008), lipUp=lambda: L('MSTR-UpperLip', y=.007), lipDown=lambda: L('MSTR-LowerLip', y=-.008), lipPress=lambda: (L('MSTR-LowerLip', y=.0035), L('MSTR-UpperLip', y=-.0025)), pout=lambda: (L('MSTR-LowerLip', y=.004, z=.005), L('MSTR-UpperLip', z=.002)), pucker=lambda: (L('MSTR-Mouth', z=.008), L('ACT-Lips_Corner.L', z=-.013), L('ACT-Lips_Corner.R', z=-.013)), mouthL=lambda: L('MSTR-Mouth', x=.009), rollIn=lambda: (L('MSTR-UpperLip', y=-.002, z=-.004), L('MSTR-LowerLip', y=.002, z=-.004)), rollOut=lambda: (L('MSTR-UpperLip', z=.005), L('MSTR-LowerLip', z=.006)), noseUp=lambda: L('CTR-Nose_Bottom', y=.004))
else:
    S |= dict(blink1=lambda s, k: L('MSTR-Eyelid_Upper.' + s, y=-.0080), blink2=lambda s, k: (L('MSTR-Eyelid_Upper.' + s, y=-.0155), L('MSTR-Eyelid_Lower.' + s, y=.001)), blink3=lambda s, k: (L('MSTR-Eyelid_Upper.' + s, y=-.0228), L('MSTR-Eyelid_Lower.' + s, y=.003)),
        wide=lambda s, k: (L('MSTR-Eyelid_Upper.' + s, y=.0075), L('MSTR-Eyelid_Lower.' + s, y=-.004)), squint=lambda s, k: L('MSTR-Eyelid_Lower.' + s, y=.0075), lidDown=lambda s, k: L('MSTR-Eyelid_Upper.' + s, y=-.0065),
        smile=lambda s, k: (L('ACT-Lips_Corner.' + s, x=-k * .009, y=.013), L('CheekRaiser.' + s, y=.007)), frown=lambda s, k: L('ACT-Lips_Corner.' + s, x=-k * .003, y=-.015), stretch=lambda s, k: L('ACT-Lips_Corner.' + s, x=-k * .014, y=-.003), narrow=lambda s, k: L('ACT-Lips_Corner.' + s, x=k * .016), cheek=lambda s, k: L('CheekRaiser.' + s, y=.016),
        sneer=lambda s, k: (L('MSTR-Lip_Top', y=.002), L('CheekRaiser.' + s, y=.006)), browUp=lambda s, k: L('MSTR-Eyebrow.' + s, y=.017), browDown=lambda s, k: (L('MSTR-Eyebrow.' + s, x=-k * .005, y=-.011), h.turn('MSTR-Eyebrow.' + s, 0, -k * 11, 0)), browSad=lambda s, k: (L('MSTR-Eyebrow.' + s, x=-k * .006, y=.008), h.turn('MSTR-Eyebrow.' + s, 0, k * 18, 0)), browIn=lambda s, k: L('MSTR-Eyebrow.' + s, x=-k * .008))
    C |= dict(jaw1=lambda: h.turn('Jaw', 8, 0, 0), jaw2=lambda: h.turn('Jaw', 16, 0, 0), jaw3=lambda: h.turn('Jaw', 27, 0, 0), jawL=lambda: L('Jaw', x=.008), lipUp=lambda: L('MSTR-Lip_Top', y=.006), lipDown=lambda: L('MSTR-Lip_Bottom', y=.008), lipPress=lambda: (L('MSTR-Lip_Bottom', y=-.0035), L('MSTR-Lip_Top', y=-.0025)), pout=lambda: (L('MSTR-Lip_Bottom', y=-.004, z=.005), L('MSTR-Lip_Top', z=.002)), pucker=lambda: (L('MSTR-Mouth', y=.008), L('ACT-Lips_Corner.L', x=.014), L('ACT-Lips_Corner.R', x=-.014)), mouthL=lambda: L('MSTR-Mouth', x=.009), rollIn=lambda: (L('MSTR-Lip_Top', y=-.002, z=-.004), L('MSTR-Lip_Bottom', y=-.002, z=-.004)), rollOut=lambda: (L('MSTR-Lip_Top', z=.005), L('MSTR-Lip_Bottom', z=.006)), noseUp=lambda: L('CTR-Nose', y=.004))
jobs = {**{f'{a}{s}': (lambda f=f, s=s: f(s, 1 if s == 'L' else -1)) for a, f in S.items() for s in 'LR'}, **C}; B = {k: cap(O[pre + v]) for k, v in face.items()}; D = {k: {} for k in face}
for name, f in jobs.items():
    f(); up(); q = {k: cap(O[pre + v]) - B[k] for k, v in face.items()}
    for k in face:
        D[k][name] = q[k].astype('f4')
    print(name, *(f'{k}:{np.abs(q[k]).max() * 1e3:.1f}' for k in face))
    for b in P: b.matrix_basis.identity()
up(); print('back to rest', np.abs(cap(O[pre + 'head']) - B['head']).max())
J = {b.name: (tuple(b.head_local), tuple(b.tail_local)) for b in h.arm.data.bones if b.use_deform or b.name.startswith('CTR-Eye')}
pickle.dump(dict(R=R, D=D, J=J), open(f'/tmp/work/film/{n}.pkl', 'wb'))
e = R['eyes']['v']; c = np.array(J['DEF-Eye.L'][0]); q = e[e[:, 0] > 0]; r = np.linalg.norm(q - c, axis=1); print('eye centre', c, 'r', r.min(), r.max(), 'box', q.min(0) - c, q.max(0) - c)
import os; os.makedirs('/tmp/work/film/tex', exist_ok=True)
if rain:
    for i in bpy.data.images:
        if i.name.startswith('TEX-rain') and i.packed_files: open(f'/tmp/work/film/tex/{i.name.split(".")[0]}{i.name.split(".")[-1] if i.name[-1].isdigit() else ""}.png', 'wb').write(i.packed_files[0].data)
