"""Small helpers shared by the sets and the actors: meshes, materials, hair strands."""
import bpy, math, os, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils import noise as mnoise
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); D = bpy.data
def mesh(name, verts, faces, uvs=None, faceuv=None, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist() if hasattr(verts, 'tolist') else verts, [], faces); 
    if uvs is not None:
        l = me.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.asarray(uvs)[np.concatenate([np.asarray(q) for q in faceuv])].astype('f4').ravel())
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob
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
def curves(name, strands, mat, r0=.00005, r1=.00002):
    """strands: (count, points, 3) array -> renderable hair."""
    n, k, _ = strands.shape; hc = bpy.data.hair_curves.new(name); hc.add_curves([k] * n); hc.position_data.foreach_set('vector', strands.astype('f4').ravel())
    rad = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); rad.data.foreach_set('value', np.tile(np.linspace(r0, r1, k), n).astype('f4'))
    ob = bpy.data.objects.new(name, hc); bpy.context.collection.objects.link(ob); hc.materials.append(mat); return ob
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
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
def lathe(name, prof, mat, n=28):
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in [i / n * 2 * math.pi for i in range(n)]]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]; return mesh(name, np.array(v), f, mat=mat)
def ball(name, r, mat, seg=20): return lathe(name, [(max(r * math.sin(a), 1e-6), -r * math.cos(a)) for a in np.linspace(0, math.pi, 12)], mat, seg)
def shiny_hair(name, col, rough=.34):
    """Smooth coloured strands with one soft highlight; far quicker to draw than physical hair."""
    m, t, _, L, p = nodes(name); r = N(t, 'ShaderNodeObjectInfo'); h = N(t, 'ShaderNodeHairInfo'); v = N(t, 'ShaderNodeMapRange', {'Value': h.outputs['Random'], 'To Min': .65, 'To Max': 1.45}); c = N(t, 'ShaderNodeHueSaturation', {'Color': (*col, 1), 'Value': v.outputs[0]}); L.new(c.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = .55; return m
