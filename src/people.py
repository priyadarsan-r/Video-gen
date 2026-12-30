"""Realistic people from Microsoft's Rocketbox library (MIT licence), with one simple set of expression controls."""
import bpy, math, os
from mathutils import Matrix, Quaternion, Vector, Euler
D = bpy.data; CH = os.environ.get('CHARS', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'characters'))
WHO = dict(mia='Female_Adult_08', leo='Male_Adult_06', dad='Business_Male_07')
class Joints:
    def __init__(self, h): self.h = h
    def __getitem__(self, n): return self.h.bone(n).bone.head_local.copy()
def tex(t, path, data=False):
    n = t.nodes.new('ShaderNodeTexImage'); n.image = D.images.load(path, check_existing=True); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n
class Actor:
    BONE = dict(upperarm01='UpperArm', lowerarm01='Forearm', wrist='Hand', head='Head', neck01='Neck', eye='Eye', clavicle='Clavicle', spine01='Spine2')
    def __init__(self, name):
        f = WHO.get(name, name); self.name = name; old = set(D.objects); bpy.ops.import_scene.fbx(filepath=f'{CH}/{f}/{f}_facial.fbx', use_anim=False); new = [o for o in D.objects if o not in old]
        self.arm = next(o for o in new if o.type == 'ARMATURE'); self.objs = new; self.body = next(o for o in new if o.type == 'MESH'); self.eyes = {}
        for o in bpy.context.selected_objects: o.select_set(False)
        for o in new: o.select_set(True)
        bpy.context.view_layer.objects.active = self.arm; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        self.P = self.arm.pose.bones; self.J = Joints(self); self.K = self.body.data.shape_keys.key_blocks
        for m in self.body.data.materials: self.material(m, f'{CH}/{f}')
        self.wet_eyes(); s = self.body.modifiers.new('smooth', 'SUBSURF'); s.levels = 0; s.render_levels = 2; self.relax()
    def material(self, m, d):
        kind = m.name.split('.')[0].split('_', 1)[1]; pre = m.name.split('_')[0]; t = m.node_tree; t.nodes.clear(); out = t.nodes.new('ShaderNodeOutputMaterial'); p = t.nodes.new('ShaderNodeBsdfPrincipled'); L = t.links.new; L(p.outputs[0], out.inputs[0]); q = lambda k: next((x for e in ('jpg', 'png', 'tga') if os.path.exists(x := f'{d}/{pre}_{kind}_{k}.{e}')), None)
        c = tex(t, q('color')); L(c.outputs['Color'], p.inputs['Base Color'])
        if kind == 'opacity':      # hair cards, lashes
            L(c.outputs['Alpha'], p.inputs['Alpha']); p.inputs['Roughness'].default_value = .42; p.inputs['Specular IOR Level'].default_value = .3; return
        n = t.nodes.new('ShaderNodeNormalMap'); L(tex(t, q('normal'), True).outputs[0], n.inputs['Color']); n.inputs['Strength'].default_value = 1; L(n.outputs[0], p.inputs['Normal'])
        r = t.nodes.new('ShaderNodeMapRange'); L(tex(t, q('specular'), True).outputs[0], r.inputs[0]); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = (0, .7, .62, .28) if kind == 'head' else (0, .6, .9, .45); L(r.outputs[0], p.inputs['Roughness'])
        if kind == 'head': p.inputs['Subsurface Weight'].default_value = .16; p.inputs['Subsurface Radius'].default_value = (1, .30, .16); p.inputs['Subsurface Scale'].default_value = .008; p.inputs['Specular IOR Level'].default_value = .42
    def wet_eyes(self):
        """The eyeballs get their own shiny material, so that lamps sparkle in them."""
        me = self.body.data; ids = {g.index for g in self.body.vertex_groups if g.name in ('Bip01 REye', 'Bip01 LEye')}; ev = {v.index for v in me.vertices if any(g.group in ids and g.weight > .5 for g in v.groups)}; hi = next(i for i, m in enumerate(me.materials) if '_head' in m.name); m = me.materials[hi].copy(); m.name = 'wet_eye'; me.materials.append(m); p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for k in ('Roughness', 'Normal'): [m.node_tree.links.remove(l) for l in list(p.inputs[k].links)]
        p.inputs['Roughness'].default_value = .25; p.inputs['Subsurface Weight'].default_value = 0; p.inputs['Coat Weight'].default_value = 1; p.inputs['Coat Roughness'].default_value = .03; n = 0
        for f in me.polygons:
            if all(v in ev for v in f.vertices): f.material_index = len(me.materials) - 1; n += 1
        print('eye faces', n)
    def turn(self, bone, x=0, y=0, z=0):
        b = self.P[bone]; r = b.bone.matrix_local.to_quaternion(); q = Euler([math.radians(v) for v in (x, y, z)]).to_quaternion(); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = r.inverted() @ q @ r
    def relax(self):
        for s, k in (('L', 1), ('R', -1)):
            d = self.J['lowerarm01.' + s] - self.J['upperarm01.' + s]; a = math.degrees(math.atan2(-d.z, abs(d.x))); self.turn(f'Bip01 {s} UpperArm', 0, (80 - a) * k, 0); self.turn(f'Bip01 {s} Forearm', -12, 0, 0)
    def bone(self, old):
        n, _, s = old.partition('.')
        if n.startswith('finger'): i = int(n[-1]); return self.P[f'Bip01 {s} Finger{int(n[6]) - 1}{i - 1 if i > 1 else ""}']
        q = self.BONE[n]; return self.P[f'Bip01 {s}Eye' if n == 'eye' else f'Bip01 {s} {q}' if s else f'Bip01 {q}']
    def pose(self, old, x=0, y=0, z=0): self.turn(self.bone(old).name, x, y, z)
    def head(self, tilt=0, roll=0, yaw=0): self.turn('Bip01 Neck', tilt * .35, roll * .3, yaw * .35); self.turn('Bip01 Head', tilt * .65, roll * .7, yaw * .65)
    def gaze(self, gx=0, gz=0):   # degrees; + is her left and up
        for s in 'LR': self.turn(f'Bip01 {s}Eye', -gz, 0, gx)
        self.look = gz; self.k('EyeLookDown', max(0, -gz) / 25); self.k('EyeLookUp', max(0, gz) / 25)
    def k(self, n, v, add=False):
        for b in self.K:
            q = b.name[6:] if b.name.startswith('AK_') else None
            if q and (q == n or q in (n + 'Left', n + 'Right')): b.value = v
    def face(self, smile=0, wide=0, blink=0, worry=0, frown=0, brow=0, jaw=0, oo=0, stretch=0, sad=0, squint=0):
        k = self.k; k('MouthSmile', smile); k('CheekSquint', .45 * smile); k('EyeSquint', .25 * smile + .5 * squint); k('EyeWide', .75 * wide * (1 - blink)); k('EyeBlink', blink); k('BrowInnerUp', min(1, .75 * worry + .35 * brow + .3 * sad)); k('BrowOuterUp', .55 * brow); k('BrowDown', .8 * frown + .12 * worry); k('JawOpen', .62 * jaw); k('MouthFunnel', .6 * oo); k('MouthPucker', .35 * oo); k('MouthStretch', .5 * stretch); k('MouthFrown', .55 * sad + .22 * worry + .3 * frown); k('MouthLowerDown', .30 * jaw + .2 * stretch); k('MouthUpperUp', .16 * jaw); k('NoseSneer', .12 * frown)
