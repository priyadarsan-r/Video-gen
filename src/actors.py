"""Blender Studio's Rain and Snow (CC-BY) as our Mia and Leo: one simple set of expression controls for both rigs."""
import bpy, math, os
from mathutils import Matrix, Quaternion, Vector, Euler
CH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'characters'); FILES = dict(mia=f'{CH}/rain.blend', leo=f'{CH}/snow/snow_v4.3.blend')
D = bpy.data
class Joints:
    def __init__(self, h): self.h = h
    def __getitem__(self, n): return self.h.bone(n).bone.head_local.copy()
class Actor:
    def __init__(self, name):
        self.name = name; col = {'mia': 'CH-rain', 'leo': 'CH-snow'}[name]
        with D.libraries.load(FILES[name], link=False) as (a, b): b.collections = [c for c in a.collections if c == col]
        c = D.collections[col]; bpy.context.scene.collection.children.link(c); self.col = c; self.objs = list(c.all_objects); self.arm = next(o for o in self.objs if o.type == 'ARMATURE' and o.name.startswith('RIG')); self.P = self.arm.pose.bones; self.rain = name == 'mia'
        for b in self.P:
            if b.name.startswith('Properties'):
                for k in list(b.keys()):
                    if k in ('ik_arm_left', 'ik_arm_right', 'ik_left_arm', 'ik_right_arm', 'ik_spine', 'ik_fingers_left', 'ik_fingers_right'): b[k] = type(b[k])(0)
                if 'Quality' in b: b['Quality'] = 2
        self.arm.update_tag(); self.J = Joints(self); self.relax()
    def turn(self, bone, x=0, y=0, z=0):
        b = self.P[bone]; r = b.bone.matrix_local.to_quaternion(); q = Euler([math.radians(v) for v in (x, y, z)]).to_quaternion(); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = r.inverted() @ q @ r
    def loc(self, bone, x=None, y=None, z=None):
        l = self.P[bone].location
        for i, v in enumerate((x, y, z)):
            if v is not None: l[i] = v
    def relax(self):
        up = 'FK-Upperarm_Parent.' if self.rain else 'FK-UpperArm.'
        for s, k in (('L', 1), ('R', -1)): self.turn(up + s, 0, 71 * k, 0); self.turn('FK-Forearm.' + s, -14, 0, 0)
        if self.rain:
            for i, d in ((1, -62), (2, -14), (3, -8), (4, 6)): self.turn(f'FK-Hair_Ponytail{i}', d, 0, 0)     # hangs down instead of floating
    ARM = {'upperarm01': ('FK-Upperarm_Parent', 'FK-UpperArm'), 'lowerarm01': ('FK-Forearm', 'FK-Forearm'), 'wrist': ('FK-Hand', 'FK-Wrist'), 'head': ('FK-Head', 'FK-Head'), 'neck01': ('FK-Neck', 'FK-Neck'), 'eye': ('BB-Eye', 'CTR-Eye'), 'clavicle': ('MSTR-Clavicle', 'FK-Shoulder'), 'spine01': ('FK-RibCage', 'FK-RibCage')}
    def bone(self, old):
        """Pose bone by the plain name used in shots.py, e.g. 'wrist.R' or 'finger2-1.L'."""
        n, _, s = old.partition('.'); s = '.' + s if s else ''
        if n.startswith('finger'): f, i = n[6], n[-1]; q = {'1': 'Thumb', '2': 'Index', '3': 'Middle', '4': 'Ring', '5': 'Pinky'}[f]; n = f'FK-{q}{i}' if self.rain else f'FK-Finger_{q}{i}'
        else: n = self.ARM[n][0 if self.rain else 1]
        return self.P[n + s]
    def pose(self, old, x=0, y=0, z=0): self.turn(self.bone(old).name, x, y, z)
    def head(self, tilt=0, roll=0, yaw=0): self.turn('FK-Neck', tilt * .35, roll * .3, yaw * .35); self.turn('FK-Head', tilt * .65, roll * .7, yaw * .65)
    def gaze(self, gx=0, gz=0):   # degrees; + is her left and up
        a, b = math.tan(math.radians(gx)), math.tan(math.radians(gz)); T = self.P['TGT-Eyes']; h = self.P['BB-Eye.L' if self.rain else 'CTR-Eye.L']; d = (T.bone.head_local - h.bone.head_local); w = Vector((a * abs(d.y), 0, b * abs(d.y))); T.location = T.bone.matrix_local.to_quaternion().inverted() @ w
    def face(self, smile=0, wide=0, blink=0, worry=0, frown=0, brow=0, jaw=0, oo=0, stretch=0, sad=0, squint=0, fear=0, sneer=0):
        for s, k in (('L', 1), ('R', -1)):
            corner_up = smile - .8 * sad; w = smile * .7 + stretch - oo; inn = worry * .55 + frown * .8; up = worry * .35 + brow - frown * .8; tw = worry * 16 - frown * 12
            if self.rain:
                self.loc('ACT-Eyelid_Upper.' + s, y=.010 * wide * (1 - blink) - .0245 * min(1, blink + .22 * squint)); self.loc('ACT-Eyelid_Lower.' + s, y=-.004 * wide + .010 * squint + .007 * smile + .004 * blink)
                self.loc('MSTR-Eyebrow.' + s, x=-k * .009 * inn, y=.020 * up); self.turn('MSTR-Eyebrow.' + s, 0, k * tw, 0)
                self.loc('ACT-Lips_Corner.' + s, y=.016 * corner_up, z=.018 * w); self.loc('ACT-Cheek_Outer.' + s, y=.014 * smile)
            else:
                self.loc('MSTR-Eyelid_Upper.' + s, y=.008 * wide * (1 - blink) - .0225 * min(1, blink + .22 * squint)); self.loc('MSTR-Eyelid_Lower.' + s, y=-.004 * wide + .008 * squint + .005 * smile + .004 * blink)
                self.loc('MSTR-Eyebrow.' + s, x=-k * .009 * inn, y=.020 * up); self.turn('MSTR-Eyebrow.' + s, 0, k * tw, 0)
                self.loc('ACT-Lips_Corner.' + s, x=-k * .014 * w, y=.014 * corner_up); self.loc('CheekRaiser.' + s, y=.010 * smile)
        if self.rain: self.turn('MSTR-Jaw', 22 * jaw, 0, 0)
        else: self.turn('Jaw', 20 * jaw, 0, 0)

def recolor(o, col=None, sat=1, val=1, mixin=1.0):
    """Shift the colour of an object's materials without touching the original textures."""
    for sl in o.material_slots:
        if not sl.material: continue
        m = sl.material = sl.material.copy(); t = m.node_tree
        for p in [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED']:
            i = p.inputs['Base Color']; hs = t.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
            if i.links: t.links.new(i.links[0].from_socket, hs.inputs['Color'])
            else: hs.inputs['Color'].default_value = i.default_value
            out = hs.outputs[0]
            if col: mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = mixin; mx.inputs[7].default_value = (*col, 1); t.links.new(out, mx.inputs[6]); out = mx.outputs[2]
            t.links.new(out, i)
def make_dad():
    """Dad: Snow, thirty years older. Grey swept hair, moustache, round glasses, a green sweater."""
    import numpy as np
    from sets import tube, simple
    h = Actor('leo'); O = {o.name: o for o in h.objs}; hair = O['GEO-snow-hair_base']; ks = hair.data.shape_keys
    for vs in ([k.data for k in ks.key_blocks] if ks else [hair.data.vertices]):
        for v in vs:
            c = v.co
            if c.z > 1.70: c.z = 1.70 + (c.z - 1.70) * .52
            if c.z > 1.66 and c.y < 0: c.y += .012
    recolor(hair, (.46, .45, .44), 0, 1, .82); recolor(O['GEO-snow-eyebrows'], (.38, .37, .36), 0, 1, .9); recolor(O['GEO-snow-shirt'], (.055, .13, .075), 1, 1, .9)
    fr = simple('gfr', (.03, .018, .012), .3); e = h.J['eye.L']; y = e.y - .066; z = e.z - .004; ex = abs(e.x) + .002
    for s in (1, -1):
        tube('rim', [(s * ex + .0315 * math.cos(q), y + .010 * max(0, s * math.cos(q)), z + .029 * math.sin(q)) for q in np.linspace(0, 6.283, 41)[:-1]], .0023, fr, True); tube('arm', [(s * (ex + .0312), y + .011, z + .004), (s * .112, y + .040, z + .006), (s * .118, e.y + .085, z + .008)], .0019, fr)
    tube('bridge', [(-(ex - .031), y, z + .004), (0, y - .004, z + .010), (ex - .031, y, z + .004)], .0021, fr); h.mz = z; return h
def moustache(h):
    """Combed grey strands on the upper lip, placed on the face as it is posed now."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from base import curves, shiny_hair
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); o = next(q for q in h.objs if q.name == 'GEO-snow-head').evaluated_get(dg); me = o.to_mesh(); M = o.matrix_world; bv = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); r = np.random.default_rng(4); S = []; T = np.linspace(0, 1, 7)[:, None]; z0 = h.P['MSTR-Lip_Top'].head.z
    for _ in range(4200):
        x = r.uniform(-1, 1); q = bv.ray_cast(Vector((x * .034, -.6, z0 + .012 + .011 * r.random() * (1 - .5 * abs(x)) - .006 * x * x)), Vector((0, 1, 0)))
        if q[0]: S.append(np.array(q[0]) + (np.array([x * .75, -.50, -.55]) * T + np.array([x * .5, .12, -.10]) * T ** 2) * r.uniform(.011, .016) + (r.random(3) - .5) * .002 * T)
    curves('stache', np.array(S), shiny_hair('stache', (.42, .41, .40), .5), .00045, .00015)
