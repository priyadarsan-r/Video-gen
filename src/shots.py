"""Every camera set-up of Episode 1.  python shots.py <shot> <out-dir> [first last step] [--w 648] [--n 16] [--threads 2]"""
import sys, os, json, time, argparse; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sets import *
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('out'); ap.add_argument('frames', nargs='*', type=int); ap.add_argument('--w', type=int, default=648); ap.add_argument('--n', type=int, default=16); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--layer', default='act'); a = ap.parse_args()
B = f'{ROOT}/build'; VO = json.load(open(f'{B}/voices.json')) if os.path.exists(f'{B}/voices.json') else {}; FPS = 24
APPA = f'{B}/appa.png'; os.makedirs(a.out, exist_ok=True)
def wob(t, s=0): return math.sin(t * 1.1 + s) * .5 + math.sin(t * 2.3 + s * 2.1) * .3 + math.sin(t * 4.1 + s * 3.7) * .2
def sm(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def key(K, t):
    if not isinstance(K, list): return K
    if t <= K[0][0]: return K[0][1]
    for (t0, v0), (t1, v1) in zip(K, K[1:]):
        if t <= t1: k = sm((t - t0) / (t1 - t0)); return v0 + (v1 - v0) * k
    return K[-1][1]
SHAPE = {**{c: (.75, 0, .1) for c in 'a'}, **{c: (.5, .0, .45) for c in 'ei'}, **{c: (.5, .75, 0) for c in 'o'}, **{c: (.25, 1, 0) for c in 'uw'}, **{c: (0, .1, 0) for c in 'mbp'}, **{c: (.12, 0, .1) for c in 'fv'}, 'y': (.3, .1, .4), 'r': (.25, .45, 0), 'h': (.45, 0, .1)}
def talk(h, line, t0, t):
    """Mouth shapes from the words, opened by how loud the recorded voice is at that moment."""
    v = VO[line['id']]; u = t - line['t'] + t0; e = v['env']; i = int(u * FPS); 
    if u < -.08 or u > v['spoken'] + .1: return dict(jawOpen=0, mouthFunnel=0, mouthStretch=0, mouthUpperUp=0, mouthLowerDown=0)
    loud = np.mean([e[j] for j in (i, i + 1) if 0 <= j < len(e)] or [0]); tx = [c for c in line['text'].lower() if c.isalpha()]; p = min(max(u / v['spoken'], 0), .999) * len(tx); q = [np.array(SHAPE.get(tx[min(max(int(p + d), 0), len(tx) - 1)], (.28, .05, .15))) for d in (-.6, .1, .8)]; s = q[0] * .25 + q[1] * .5 + q[2] * .25; L = min(1, loud * 1.5)
    return dict(jawOpen=.05 + .42 * s[0] * (.35 + .65 * L), mouthFunnel=.55 * s[1] * L, mouthStretch=.35 * s[2] * L, mouthUpperUp=.25 * s[0] * L, mouthLowerDown=.45 * s[0] * L)
EP = json.load(open(f'{ROOT}/episodes/ep01.json')); LINE = {l['id']: l for l in EP['lines']}

def act(h, t, t0, d, who='meera'):
    """One frame of performance: expression keys, blinks, breathing, tiny eye darts, speech."""
    g = lambda k, z=0: key(d.get(k, z), t); bl = 0
    for b in d.get('blinks', []):
        x = t - b; bl = max(bl, sm(x / .07) if x < .09 else 1 - sm((x - .10) / .14)) if 0 < x < .26 else bl
    dart = .9 * math.copysign(1, math.sin(t * 5.1 + 2)) * (math.sin(t * 1.9) > .2); wide = g('wide'); m = dict(jawOpen=g('part') * .16, mouthFunnel=0, mouthStretch=g('fear') * .28, mouthUpperUp=0, mouthLowerDown=0)
    for l in d.get('lines', []):
        q = talk(h, LINE[l], t0, t); m = {k: max(m[k], q[k]) for k in m}
    gx, gz = g('gx') + dart, g('gz'); down = max(0, -gz - 3) / 13; gz += down * 6; bl = max(bl, .30 * down); hush = .55 if 'l1' in d.get('lines', []) else 1; m = {k: x * hush * (d.get('lips', 1) if k in ('mouthUpperUp', 'mouthLowerDown', 'mouthStretch') else .5 + .5 * d.get('lips', 1)) for k, x in m.items()}   # lids follow the eyes down; a whisper opens the mouth less
    h.face(eyeBlink=min(bl, 1), eyeWide=wide * (1 - bl), browInnerUp=g('worry') * .85, browDown=g('frown') * .6, browOuterUp=g('brow') * .5, mouthSmile=g('smile') * .55, eyeSquint=g('smile') * .35 + g('squint'), cheekSquint=g('smile') * .3, noseSneer=g('fear') * .12, mouthFrown=g('sad') * .4, **m)
    h.gaze(gx, gz); br = math.sin(t * 2 * math.pi / (3.4 - 1.5 * g('fear')))
    h.head(g('tilt') + .35 * wob(t * .8, 1) + br * .15, g('roll') + .4 * wob(t * .7, 4), g('yaw') + .6 * wob(t * .6, 2)); h.turn('spine01', -.45 * br, 0, 0); h.turn('clavicle.L', 0, -.7 * br - 2 * g('fear'), 0); h.turn('clavicle.R', 0, .7 * br + 2 * g('fear'), 0)
def place(h, loc, z): h.arm.location = loc; h.arm.rotation_euler = (0, 0, math.radians(z))
def phonelight(p, t): l = light('AREA', p, 1, (.50, .70, 1), .09, t); return l

CLOSE = {
 's03': dict(t0=5, dur=3.6, set='room', dist=.98, gz=[(0, -16), (2.2, -16), (2.5, 2)], gx=[(2.2, 0), (2.5, 13)], yaw=[(2.4, 0), (3.2, 9)], tilt=[(0, 5), (2.3, 5), (2.8, 0)], wide=[(1.0, 0), (1.35, .9)], worry=[(0, .15), (1.0, .15), (1.5, .9)], part=[(1.1, 0), (1.7, .9)], fear=[(1.2, 0), (2.2, .6)], blinks=[.45], glow=1),
 's05': dict(t0=12, dur=3.0, set='room', dist=.74, gx=[(0, 11), (2.0, 11), (2.4, 0)], gz=[(2.0, 1), (2.4, -13)], yaw=[(0, 9), (2.1, 8), (2.8, 2)], wide=.55, worry=.9, sad=.6, part=.35, fear=.4, blinks=[2.05], lines=['l1'], glow=.55),
 's07': dict(t0=19.8, dur=5.2, set='hall', dist=.86, wide=[(0, .6), (2.0, .55), (2.9, .05)], worry=[(0, .8), (2.1, .75), (3.0, .2)], smile=[(2.2, 0), (3.2, .75)], fear=[(0, .5), (2.4, 0)], part=[(0, .5), (2.4, .2), (3.0, .5), (3.8, .1)], gx=[(0, 2), (1, -2)], gz=-2, roll=[(2.3, 0), (3.3, 3)], tilt=[(2.4, 0), (2.9, 3), (3.6, 1)], blinks=[1.0, 2.35, 4.2], glow=.15),
 's10': dict(t0=32, dur=3.0, set='hall', dist=.47, zoff=.028, gz=[(0, -17), (.95, -17), (1.2, 0)], gx=[(.95, 0), (1.2, -2)], tilt=[(0, 4), (1.3, 0)], wide=[(0, .1), (.5, 1.1)], worry=[(0, .4), (.6, 1)], fear=[(0, .3), (1.2, 1)], part=[(.3, 0), (1, .8)], blinks=[.2], glow=.9),
 's11': dict(t0=35, dur=4.0, set='hall', dist=.76, wide=.4, worry=.7, fear=.35, yaw=-7, gx=3, gz=0, roll=-2, blinks=[1.75], lines=['l4'], glow=.3, part=[(3.6, .1), (4, .5)]),
 's15': dict(t0=52, dur=3.2, set='door', dist=1.15, gz=[(0, -16), (.75, -16), (1.05, 0), (1.7, 0)], gx=[(1.6, 0), (2.0, 20)], yaw=[(1.7, 0), (2.7, 14)], tilt=[(0, 4), (1, 0)], wide=[(0, .4), (1.0, 1.05)], worry=1, fear=[(0, .5), (1.2, 1)], part=[(0, .4), (1.2, .9)], blinks=[.5], glow=.9)}

def render(cam, upd, dur, path):
    """Draw the asked frames. The handheld sway is added in the edit so that every layer moves as one."""
    s = bpy.context.scene; fr = range(a.frames[0], min(a.frames[1], round(dur * FPS)), a.frames[2]) if a.frames else [round(dur * FPS * .5)]; l0, r0 = cam.location.copy(), cam.rotation_euler.copy()
    for f in fr:
        p = f'{path}/{f:04d}.png'
        if os.path.exists(p): continue
        t = f / FPS; T = time.time(); upd(t); s.cycles.seed = f; still(p + '.tmp.png'); os.replace(p + '.tmp.png', p); print(a.shot, f, round(time.time() - T, 1), flush=True)

def closeup(name):
    """Two layers that share one camera: the set (plate, or its moving part) and the person. --layer picks which."""
    d = CLOSE[name]; start(); bg = a.layer == 'set'; H = None
    if bg: H = Hall(APPA, feet=False, dim=1.5) if d['set'] != 'room' else Room()
    h = CAST['meera']() if not bg else None; EZ, EY = 1.545, .104   # Meera's eye height and how far her eyes sit in front of her feet
    if h: EZ, EY = h.J['eye.L'].z, -h.J['eye.L'].y + .012; json.dump([EZ, EY], open(f'{B}/eyes.json', 'w'))
    elif os.path.exists(f'{B}/eyes.json'): EZ, EY = json.load(open(f'{B}/eyes.json'))
    ez = EZ; zf = ez - .052 + d.get('zoff', 0); D_ = d['dist']; glow_ = None; Lp = Vector((.398, .014, 1.06)); put = lambda *k: place(h, *k) if h else None; w = bpy.context.scene.world.node_tree.nodes['Background'].inputs[0]
    if d['set'] == 'hall':   # she faces the door; the camera is where the door is
        put((0, -1.08, 0), 180); y = -1.08 + EY; cam = camera((.05, y + D_, zf + .01), (.0, y, zf), 46, (0, y, ez), 2.2); light('AREA', (.55, y + .5, ez + .28), 5.0, (1, .72, .45), .28, (0, y, zf)); light('AREA', (-.62, y + .35, ez - .05), 1.3, (.45, .62, 1), .4, (0, y, zf)); glow_ = phonelight((.03, y + .30, zf - .27), (0, y, ez - .02))
        if h: light('POINT', (0, -1.9, 2.24), 19, (1, .60, .30), .035); w.default_value = (.055, .034, .016, 1)
    elif d['set'] == 'door':
        put((-.13, -.95, 0), 0); y = -.95 - EY; cam = camera((.03, y - D_, zf - .02), (.045, y, zf - .085), 46, (-.13, y, ez), 2.0); light('AREA', (-.68, y - .30, ez + .22), 4.6, (1, .70, .42), .28, (-.13, y, zf)); light('AREA', (.68, y - .1, ez + .05), 1.3, (.45, .62, 1), .3, (-.13, y, zf)); light('AREA', (.45, -.55, 1.75), 2.6, (1, .66, .36), .12, Lp); glow_ = phonelight((-.10, y - .30, zf - .27), (-.13, y, ez - .02))
        if h: light('POINT', (0, -1.9, 2.24), 19, (1, .60, .30), .035); w.default_value = (.060, .032, .014, 1)
    else:
        put((-.02, -1.35, 0), 0); y = -1.35 - EY; cam = camera((.06, y - D_, zf + .0), (.02, y, zf), 56, (-.02, y, ez), 2.0); light('AREA', (-.75, y - .25, ez + .12), 6.0, (1, .62, .32), .3, (0, y, zf)); light('AREA', (.75, y + .25, ez + .3), 5.5, (.42, .60, 1), .4, (0, y, zf)); glow_ = phonelight((0, y - .30, zf - .27), (0, y, ez - .02)); light('AREA', (.05, y - D_ - .1, ez + .10), 3.2, (1, .86, .74), .45, (0, y, ez))   # soft light by the camera, so that her eyes read
        if h: w.default_value = (.026, .022, .024, 1)
    setup(a.w, a.w * 16 // 9, a.n, .35, a.threads); s = bpy.context.scene; s.cycles.max_bounces = 4
    if bg:
        for o in list(s.objects):
            if o.type == 'LIGHT' and o is glow_: o.data.energy = 1e-4
        still(f'{a.out}/plate.png')
        if name == 's15':   # only the patch around the lock changes
            from bpy_extras.object_utils import world_to_camera_view as wv
            bpy.context.view_layer.update(); q = wv(s, cam, Lp); s.render.use_border = True; s.render.use_crop_to_border = False; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = q.x - .12, q.x + .12, q.y - .10, q.y + .10; s.cycles.samples = 24
            for i, v in enumerate(np.linspace(0, .55, 12)): H.turn.rotation_euler = (0, v, 0); still(f'{a.out}/lock_{i:02d}.png')
        return
    s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'
    def upd(t): act(h, t, d['t0'], d); glow_.data.energy = .42 * key(d['glow'], t) * (1 + .03 * wob(t * 3)) + 1e-4
    render(cam, upd, d['dur'], a.out)

def table():
    start(); R = Room(); obs, sc = phone(f'{B}/lock.png', 1.7); e = group(obs, (.02, -.60, R.top + .0045), (-math.pi / 2, 0, .22)); cam = camera((-.10, -1.18, 1.17), (.02, -.44, .815), 36, (.02, -.60, .75), 1.6); setup(a.w, a.w * 16 // 9, a.n, 1.1, a.threads); L = light('AREA', (.02, -.60, R.top + .02), .35, (.5, .68, 1), .09, (.02, -.60, 2)); L.visible_camera = L.visible_glossy = L.visible_transmission = False; obs[3].hide_render = True
    for on in (0, 1): sc.hide_render = not on; L.hide_render = not on; still(f'{a.out}/table_{on}.png')
def photo():
    start(); H = Hall(APPA, dim=1.2); p = Vector((-.732, -1.25, 1.56)); camera(p + Vector((1.33, -.22, -.03)), p + Vector((0, 0, -.02)), 50, p + Vector((.03, 0, .05)), 2.4); light('AREA', (.45, -1.9, 2.1), 5, (1, .78, .52), .2, p); light('AREA', (.6, -.6, 1.5), 1.6, (.45, .6, 1), .4, p); setup(a.w, a.w * 16 // 9, a.n, .8, a.threads); still(f'{a.out}/photo.png')
def drape(h):
    """Seen from behind: the two ends of her shawl hang from the shoulders over the posed dress, and the plait lies on top of it."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); c = D.objects[h.name + '_cloth'].evaluated_get(dg); me = c.to_mesh(); M = c.matrix_world; bv = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(q.vertices) for q in me.polygons]); old = D.objects[h.name + '_dupatta']; old.hide_render = True; cx, cy = h.arm.location.x, h.arm.location.y
    neck = (h.arm.matrix_world @ h.J['neck01']).z; nu, nv = 60, 110
    for s in (1, -1):
        P = np.zeros((nv + 1, nu + 1, 3))
        for i in range(nu + 1):
            w = i / nu; x0 = cx + s * (.070 + .085 * w); q = bv.ray_cast(Vector((x0, cy, neck + .5)), Vector((0, 0, -1)))[0]; top = q.z if q else neck; ymin = 9
            for j in range(nv + 1):
                k = j / nv; z = top + .012 - .60 * k; x = x0 + s * (.012 * k + .010 * k * math.sin(w * 6)); r = bv.ray_cast(Vector((x, cy - 1.5, z - .004)), Vector((0, 1, 0)))[0]; y = r.y if r else cy; y = max(y, cy - .3)
                if j < 4: y = cy + .02 - .02 * j if not r else y
                ymin = min(ymin + .0006, y); P[j, i] = (x, ymin - .012 - .007 * math.sin(w * 27 + k * 1.2) * min(1, k * 4 + .3) - .004 * math.sin(w * 11 + 1 + k * 2), z)
        for _ in range(6): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]; ob = mesh('tail', P.reshape(-1, 3), F, mat=old.data.materials[0]); ob.data.materials.append(old.data.materials[1]); ob.data.polygons.foreach_set('material_index', [1 if j >= nv - 7 and j != nv - 5 else 0 for j in range(nv) for i in range(nu)]); [setattr(f, 'use_smooth', True) for f in ob.data.polygons]; m = ob.modifiers.new('t', 'SOLIDIFY'); m.thickness = .001
    pl = D.objects[h.name + '_plait']; W_ = pl.matrix_world.copy(); W_.translation.y -= .034; pl.matrix_world = W_
def hallway():
    start(); H = Hall(APPA, feet=True, dim=1.0, leak=3.0); h = CAST['meera'](); place(h, (.33, -2.35, 0), 180); h.head(0, 2, 4); drape(h); haze((1.48, 5.1, 2.7), (0, -2.55, 1.36), .045); camera((-.10, -4.45, 1.38), (.03, 0, 1.06), 36, (.1, -1.2, 1.2), 3.2); light('AREA', (-.2, -4.3, 2.5), 2.5, (.42, .58, 1), .5, (0, -1, .6)); setup(a.w, a.w * 16 // 9, a.n, 1.0, a.threads); D.objects['mat'].hide_render = True
    def strip(x0, x1): l = light('AREA', ((x0 + x1) / 2, -.004, .016), 5.5 * (x1 - x0), (1, .70, .38), .1, ((x0 + x1) / 2, -1, -.05)); l.data.shape = 'RECTANGLE'; l.data.size = x1 - x0; l.data.size_y = .012; q = card('gap', x1 - x0, .014, emit('gap', (1, .72, .40), 9)); q.location = ((x0 + x1) / 2, .012, .011); return [l, q]
    feet = strip(-.45, -.19) + strip(-.08, .06) + strip(.17, .45); full = strip(-.45, .45); [setattr(o, 'hide_render', True) for o in full]
    still(f'{a.out}/hall_feet.png'); [setattr(o, 'hide_render', o in feet) for o in feet + full]; [setattr(o, 'hide_render', True) for o in H.feet]; H.bulb.hide_render = False; still(f'{a.out}/hall_empty.png')
def latch(close=False):
    start(); H = Hall(APPA, feet=False, dim=1.3, leak=.6); p = H.lockpos; light('AREA', (-.35, -.8, 1.75), 5.5, (1, .70, .42), .2, p); light('AREA', (.55, -.7, 1.0), 1.4, (.42, .6, 1), .3, p)
    if close: cam = camera(p + Vector((-.045, -.40, .035)), p + Vector((0, 0, .0)), 58, p + Vector((0, -.02, 0)), 3.5); setup(a.w, a.w * 16 // 9, a.n, 1.0, a.threads); return render(cam, lambda t: setattr(H.turn, 'rotation_euler', (0, key([(0, .55), (1.4, 1.2), (1.75, 1.25), (1.88, math.pi / 2)], t), 0)), 2.1, a.out)
    h = CAST['meera'](); D.objects['meera_dupatta'].hide_render = True; reach(h); bpy.context.view_layer.update(); tip = h.arm.matrix_world @ h.arm.pose.bones['finger2-3.R'].tail; want = p + Vector((.012, -.034, -.004)); off = want - tip; cam = camera(p + Vector((-.27, -.44, .13)), p + Vector((.035, 0, -.015)), 44, p + Vector((0, -.03, 0)), 3.0); setup(a.w, a.w * 16 // 9, a.n, 1.0, a.threads)
    def upd(t): k = key([(0.3, 0), (3.0, 1), (3.45, 1), (3.75, .72)], t); h.arm.location = off + Vector((.22, -.20, -.16)) * (1 - k) + Vector((.0015 * wob(t * 4), .001 * wob(t * 5, 2), .0015 * wob(t * 4.4, 4)))
    render(cam, upd, 4.0, a.out)
def reach(h):
    """Right arm forward, wrist level, fingers about to pinch the latch. She faces the door."""
    h.arm.rotation_euler = (0, 0, math.pi); h.turn('upperarm01.R', 0, 0, 0); sh = h.J['upperarm01.R']; el = h.J['lowerarm01.R']; wr = h.J['wrist.R']; q = (el - sh).rotation_difference(Vector((.10, -.35, -.92))); 
    def setq(b, q, parent): p = h.arm.pose.bones[b]; r = p.bone.matrix_local.to_quaternion(); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = r.inverted() @ parent.inverted() @ q @ r
    I = Quaternion(); setq('upperarm01.R', q, I); q2 = (wr - el).rotation_difference(Vector((.62, -.72, .25))); setq('lowerarm01.R', q2, q); ps = {'finger2': (18, 26, 18), 'finger3': (30, 36, 24), 'finger4': (40, 44, 30), 'finger5': (46, 48, 34)}
    for f, an in ps.items():
        for i, d in enumerate(an): b = h.arm.pose.bones[f'{f}-{i+1}.R']; b.rotation_mode = 'XYZ'; ax = curl_axis(h, f); r = b.bone.matrix_local.to_quaternion(); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Quaternion(r.inverted() @ ax, math.radians(d))
    for i, d in enumerate((12, 16, 14)): b = h.arm.pose.bones[f'finger1-{i+1}.R']; r = b.bone.matrix_local.to_quaternion(); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Quaternion(r.inverted() @ thumb_axis(h), math.radians(d))
def palm(h, s='R'):
    J = h.J; a_, b, c = J['finger2-1.' + s], J['finger5-1.' + s], J['wrist.' + s]; n = (a_ - c).cross(b - c).normalized(); t = (J['finger1-3.' + s] - c); return n if n.dot(t) > 0 else -n     # points out of the palm
def curl_axis(h, f, s='R'): J = h.J; d = (J[f + '-2.' + s] - J[f + '-1.' + s]).normalized(); return d.cross(palm(h, s)).normalized()
def thumb_axis(h, s='R'): J = h.J; d = (J['finger1-3.' + s] - J['finger1-1.' + s]).normalized(); return d.cross((J['finger2-2.' + s] - J['finger1-3.' + s]).normalized()).normalized()
def call():
    start(); bg = a.layer == 'set'; h = CAST['arjun']() if not bg else None; f_ = f'{B}/eyes_a.json'
    if h: json.dump(h.J['eye.L'].z, open(f_, 'w'))
    ez = json.load(open(f_)); w = D.worlds['w'] if 'w' in D.worlds else bpy.context.scene.world; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .36, .42, 1); r = rnd(4); fl = simple('terr', (.42, .40, .37), .12); box('fl', (30, 40, .1), (0, 14, -.05), fl, 0); wh = emit('panel', (1, .97, .92), 7); ce = simple('clg', (.55, .56, .57), .8); box('ce', (30, 40, .1), (0, 14, 4.6), ce, 0); [box('pn', (2.2, .28, .04), (x, y, 4.52), wh, 0) for x in (-6, -2, 2, 6) for y in range(1, 26, 3)]
    col = simple('col', (.62, .63, .64), .35); [box('col', (.5, .5, 4.6), (x, y, 2.3), col, .05) for x in (-4.2, 4.2) for y in (5, 11, 17)]; box('gw', (30, .1, 4.6), (0, 24, 2.3), emit('sky', (.10, .16, .30), 1.2), 0); [box('mul', (.12, .2, 4.6), (x, 23.8, 2.3), col, 0) for x in range(-14, 15, 2)]; bd = simple('bd', (.012, .014, .018), .4); box('bdg', (3.0, .12, 1.1), (-1.55, 7.5, 2.85), bd, .02); yl = emit('yl', (1, .62, .05), 6); wt = emit('wt', (.8, .9, 1), 3.2); [box('tx', (.9 + r.random() * .5, .02, .07), (-2.3, 7.42, 3.12 - i * .15), yl if i == 0 else wt, 0) for i in range(6)]; [box('tx', (.45, .02, .07), (-.55, 7.42, 3.12 - i * .15), emit(f'st{i}', (.2, 1, .4) if i % 2 else (1, .3, .1), 3.5), 0) for i in range(1, 6)]
    cl = [(.16, .03, .03), (.03, .05, .10), (.20, .17, .11), (.03, .08, .06), (.10, .10, .11)]; ppl = []
    for i in range(9): m = simple(f'cl{i}', cl[i % 5], .8); sk = simple('sk', (.25, .12, .07), .6); g = group([box('b', (.42, .24, .62), (0, 0, 1.12), m, .1), box('l', (.32, .2, .84), (0, 0, .42), simple('jn', (.03, .035, .05), .8), .06), at(ball('hd', .115, sk), (0, 0, 1.60)), at(ball('hr', .12, simple('hrr', (.01, .008, .007), .5)), (0, .02, 1.63))], (r.uniform(-5, 5), r.uniform(4.5, 13), 0)); g['v'] = r.choice([-1, 1]) * r.uniform(.5, .9); g['x0'] = g.location.x; ppl.append(g)
    if not bg:
        for o in list(D.objects):
            if o.name.split('.')[0] in ('fl', 'ce', 'pn', 'col', 'gw', 'mul', 'bdg', 'tx', 'b', 'l', 'hd', 'hr'): D.objects.remove(o)
        w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .45, .49, 1)
        t_ = w.node_tree; lp = N(t_, 'ShaderNodeLightPath'); mt = N(t_, 'ShaderNodeMath', {0: lp.outputs['Is Glossy Ray'], 1: -.93, 2: 1.0}); mt.operation = 'MULTIPLY_ADD'; t_.links.new(mt.outputs[0], t_.nodes['Background'].inputs[1])   # the bright hall lights his face but does not cloud his eyes
    light('AREA', (-.9, -1.0, ez + .8), 20, (1, .96, .9), .8, (0, 0, ez)); light('AREA', (1.2, .3, ez + .5), 11, (.75, .86, 1), .5, (0, 0, ez)); cam = camera((.10, -.74, ez + .035), (.0, -.08, ez - .055), 33, (0, -.10, ez), 2.2); cam.data.angle; setup(a.w, a.w * 16 // 9, a.n, .15, a.threads); bpy.context.scene.cycles.max_bounces = 4; s = bpy.context.scene; s.render.film_transparent = not bg; s.render.image_settings.color_mode = 'RGB' if bg else 'RGBA'
    d = dict(smile=[(0, .75), (1.9, .6), (2.6, 0)], frown=[(2.2, 0), (3.0, .75)], worry=[(2.4, 0), (3.2, .35)], squint=[(2.6, 0), (3.2, .15)], brow=[(0, .3), (2, .1)], blinks=[1.1, 3.7], gz=-1, yaw=[(0, 5), (2.4, 0)], tilt=[(2.4, 0), (3.2, 3)], lines=['l6', 'l7'], lips=.45, part=[(0, .4), (4.8, .2)])
    def upd(t):
        act(h, t, 47.2, d) if h else None; bg and [setattr(g, 'location', (g['x0'] + g['v'] * t, g.location.y, .02 * abs(math.sin(t * 5 + g['x0'])))) for g in ppl]
    render(cam, upd, 4.8, a.out)
def inhand():
    """Meera's hand holding the phone. Passes: chat glow, call glow and dark glass, so the messages can be laid on the screen."""
    start(); h = CAST['meera'](); h.turn('upperarm01.L', 0, 0, 0); s = 'L'; J = h.J; W_ = J['wrist.L']; n = palm(h, s); fd = (J['finger3-1.L'] - W_).normalized(); sd = fd.cross(n).normalized()   # sd points to the viewer's right when looking into the palm
    th = (J['finger1-3.L'] - W_); sd = sd if th.dot(sd) < 0 else -sd   # away from the thumb
    up = (fd * math.cos(1.08) - sd * math.sin(1.08)).normalized(); up = (up - n * up.dot(n)).normalized(); X = (-n).cross(up).normalized(); M = Matrix((X, -n, up)).transposed(); pc = (J['finger3-1.L'] + J['finger4-1.L'] + J['finger2-1.L']) / 3 + n * .0225 - fd * .004 + sd * -.011
    def bend(b, ax, d): p = h.arm.pose.bones[b]; r = p.bone.matrix_local.to_quaternion(); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = Quaternion(r.inverted() @ ax, math.radians(d))
    for f, an in {'finger2': (-24, 6, 6), 'finger3': (4, 52, 36), 'finger4': (6, 52, 36), 'finger5': (12, 44, 30)}.items():
        ax = (curl_axis(h, f, s) * .8 - up * .0 + 0 * n); side = fd.cross(sd).normalized(); 
        for i, d in enumerate(an): bend(f'{f}-{i+1}.L', ax, d)
    bend('finger1-1.L', n, 0); bend('finger1-2.L', thumb_axis(h, s), 6); bend('finger1-3.L', thumb_axis(h, s), 14)
    scr = {k: phone(f'{B}/{k}.png', 1.5) for k in ('scr_chat',)}; obs, sc = scr['scr_chat']; e = group(obs); e.matrix_world = Matrix.Translation(pc) @ M.to_4x4(); bpy.context.view_layer.update()
    w = lambda x, y, z: pc + X * x - n * y + up * z     # phone space: right, away from the viewer, up
    cam = camera(w(.012, -.50, -.035), w(0, 0, -.004), 85, w(0, 0, 0), 9); cam.matrix_world = Matrix.Translation(w(.014, -.405, -.04)) @ (Matrix((X, up, n)).transposed().to_4x4()); d = (w(.001, 0, -.004) - cam.matrix_world.translation).normalized(); q = d.to_track_quat('-Z', 'Y'); f_ = d; r_ = f_.cross(up).normalized(); u_ = r_.cross(f_); rl = .05; r2 = r_ * math.cos(rl) + u_ * math.sin(rl); u2 = r2.cross(f_); loc = cam.matrix_world.translation.copy(); cam.matrix_world = Matrix.Translation(loc) @ Matrix((r2, u2, -f_)).transposed().to_4x4()
    light('AREA', w(-.5, -.25, .35), 1.5, (1, .62, .32), .2, w(0, 0, 0)); light('AREA', w(.5, .15, .3), 1.6, (.42, .6, 1), .25, w(0, 0, 0)); r = rnd(8); fl = simple('dkfl', (.05, .035, .03), .5); bk = card('bk', 6, 6, fl); bk.matrix_world = Matrix.Translation(w(0, 1.3, 0)) @ M.to_4x4()
    [setattr(card('bo', .05, .05, emit(f'bo{i}', [(1, .55, .22), (.45, .65, 1)][i % 2], 5)), 'matrix_world', Matrix.Translation(w(r.uniform(-.5, .5), 1.2, r.uniform(.1, .8))) @ M.to_4x4()) for i in range(9)]
    for o in (D.objects['meera_cloth'], D.objects['meera_dupatta'], D.objects['meera_trim'], *[o for o in D.objects if 'hair' in o.name or 'plait' in o.name or 'loose' in o.name]): o.hide_render = True
    setup(a.w, a.w * 16 // 9, a.n, .5, a.threads); bpy.context.view_layer.update(); from bpy_extras.object_utils import world_to_camera_view as wv
    hw, hh = (.0716 - .0050) / 2, (.1467 - .0050) / 2; json.dump([[*wv(bpy.context.scene, cam, w(x, -.00398, z))][:2] for x, z in ((-hw, hh), (hw, hh), (hw, -hh), (-hw, -hh))], open(f'{B}/screen.json', 'w'))
    im = next(q for q in sc.data.materials[0].node_tree.nodes if q.type == 'TEX_IMAGE'); em = next(q for q in sc.data.materials[0].node_tree.nodes if q.type == 'EMISSION')
    for k in ('scr_chat', 'scr_call'): im.image = image(f'{B}/{k}.png'); still(f'{a.out}/{k}.png')
    em.inputs['Strength'].default_value = 0; still(f'{a.out}/dark.png'); [t_.links.remove(l) for t_ in [sc.data.materials[0].node_tree] for l in list(em.inputs['Color'].links)]; em.inputs['Color'].default_value = (1, 1, 1, 1); em.inputs['Strength'].default_value = 60; still(f'{a.out}/white.png')
if __name__ == '__main__':
    dict(inhand=inhand, table=table, photo=photo, hallway=hallway, latch=latch, lock=lambda: latch(True), call=call, **{k: (lambda k=k: closeup(k)) for k in CLOSE})[a.shot]()
