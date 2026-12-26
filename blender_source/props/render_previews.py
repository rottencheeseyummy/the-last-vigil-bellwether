"""Re-imports shipped GLBs, checks them against the contract and renders previews.
blender -b --factory-startup --python render_previews.py -- OUTDIR SIZE name[:view] ...
views: q (3/4), f (front), s (side), b (back), t (top 3/4), c<x>,<y>,<z>,<dist> close-up at point (Blender space)"""
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proplib as L
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out, size, jobs = a[0], int(a[1]), a[2:]
os.makedirs(out, exist_ok=True)


def nodes(name):
    m = bpy.data.materials.new('pv_' + name); m.use_nodes = True; t = m.node_tree; N = t.nodes; K = t.links; b = N['Principled BSDF']
    c, ro, me = L.PREV.get(name, ((.25, .17, .1), .6, 0)); b.inputs['Metallic'].default_value = me
    if name in ('bulb_warm', 'flame', 'screen_crt'):
        b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 1.2 if name == 'screen_crt' else 6
        if name == 'flame':
            u = N.new('ShaderNodeUVMap'); s = N.new('ShaderNodeSeparateXYZ'); K.new(u.outputs[0], s.inputs[0])
            x = N.new('ShaderNodeMath'); x.operation = 'MULTIPLY_ADD'; x.inputs[1].default_value = 2; x.inputs[2].default_value = -1; K.new(s.outputs[0], x.inputs[0])
            ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; K.new(x.outputs[0], ab.inputs[0])
            r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].color = (.3,) * 3 + (1,); e[1].color = (0, 0, 0, 1); e.new(.3).color = (.7,) * 3 + (1,)
            K.new(s.outputs[1], r.inputs[0]); lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; K.new(ab.outputs[0], lt.inputs[0]); K.new(r.outputs[0], lt.inputs[1]); K.new(lt.outputs[0], b.inputs['Alpha'])
        return m
    if name.startswith('painting') or name in ('photo_old',):
        u = N.new('ShaderNodeUVMap'); ck = N.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 8; ck.inputs[1].default_value = (*c, 1); ck.inputs[2].default_value = (c[0] * .6, c[1] * .6, c[2] * .6, 1)
        K.new(u.outputs[0], ck.inputs[0]); K.new(ck.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = ro; return m
    if name == 'glass_clear':
        b.inputs['Alpha'].default_value = .18; b.inputs['Roughness'].default_value = .05; b.inputs['Base Color'].default_value = (.8, .85, .85, 1); m.surface_render_method = 'BLENDED'; return m
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; sp = N.new('ShaderNodeSeparateColor'); K.new(vc.outputs[0], sp.inputs[0])
    uv = N.new('ShaderNodeUVMap'); mp = N.new('ShaderNodeMapping'); wood = 'wood' in name or 'timber' in name
    mp.inputs['Scale'].default_value = (60, 4, 1) if wood else (16, 16, 16); K.new(uv.outputs[0], mp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1; nz.inputs['Detail'].default_value = 6; K.new(mp.outputs[0], nz.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .25; mr.inputs[2].default_value = .75; mr.inputs[3].default_value = .72 if not wood else .55; mr.inputs[4].default_value = 1.2; K.new(nz.outputs[0], mr.inputs[0])

    def mix(op, f, A, B):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = op
        for s, v in ((0, f), (6, A), (7, B)):
            if hasattr(v, 'links'): K.new(v, x.inputs[s])
            else: x.inputs[s].default_value = v
        return x.outputs[2]
    k = mix('MULTIPLY', 1.0, (*c, 1), mr.outputs[0])
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; K.new(sp.outputs[0], inv.inputs[1])
    k = mix('MIX', inv.outputs[0], k, (.018, .014, .010, 1))
    iv2 = N.new('ShaderNodeMath'); iv2.operation = 'SUBTRACT'; iv2.inputs[0].default_value = 1; K.new(sp.outputs[2], iv2.inputs[1])
    lite = tuple(min(1, q * 1.9 + .02) for q in c); k = mix('MIX', iv2.outputs[0], k, (*lite, 1))
    K.new(k, b.inputs['Base Color']); b.inputs['Roughness'].default_value = ro
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .01; K.new(nz.outputs[0], bp.inputs['Height']); K.new(bp.outputs[0], b.inputs['Normal'])
    if name in ('velvet_black',): b.inputs['Sheen Weight'].default_value = .6
    m.use_backface_culling = True
    return m


rep = {}
for job in jobs:
    nm, _, vw = job.partition(':'); vw = vw or 'q'; nm, _, hid = nm.partition('!')
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=os.path.join(L.OUT, nm + '.glb'))
    obs = list(sc.objects); err = []
    ms = [o for o in obs if o.type == 'MESH' and 'colonly' not in o.name]
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    if nm not in [o.name for o in obs]: err.append('no main object')
    for o in ms:
        if not o.data.materials: err.append(o.name + ' no material')
        for m in o.data.materials:
            if m.name.split('.')[0] not in L.SLOTS: err.append('bad slot ' + m.name)
        if not o.data.uv_layers: err.append(o.name + ' no uv')
        if not o.data.color_attributes: err.append(o.name + ' no colour')
        o.data.materials.update()
    kind = None
    ip = os.path.join(L.HERE, '_info', nm + '.json')
    if os.path.exists(ip): kind = json.load(open(ip))['mount']
    if kind == 'floor' and abs(lo.z) > .03 and nm not in ('house_facade', 'gate_pillar'): err.append('floor z %.3f' % lo.z)
    if kind == 'wall' and abs(hi.y) > .02: err.append('wall y %.3f' % hi.y)
    if kind == 'hang' and abs(hi.z) > .02: err.append('ceiling z %.3f' % hi.z)
    tris = sum(len(p.vertices) - 2 for o in ms for p in o.data.polygons)
    rep[nm] = dict(err=err, tris=tris, size=[round(hi[i] - lo[i], 3) for i in range(3)], objs=[o.name for o in obs])
    print('CHECK', nm, 'OK' if not err else err, tris, rep[nm]['size'], flush=True)
    cache = {}
    for o in obs:
        if 'colonly' in o.name or o.name in hid.split(','): o.hide_render = True
        elif o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                k = m.name.split('.')[0]; cache.setdefault(k, None)
                if cache[k] is None: cache[k] = nodes(k)
                o.data.materials[i] = cache[k]
    ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60; cam.data.clip_start = .005; cam.data.clip_end = 500
    D = {'q': (.62, -1, .42), 'f': (0, -1, .06), 's': (1, -.05, .1), 'b': (-.6, 1, .5), 't': (.35, -.8, 1.3), 'u': (.5, -1, -.45), 'l': (-.75, -1, .25)}
    if vw[0] == 'c':
        x, y, z, r = [float(q) for q in vw[1:].split(',')[:4]]; tgt = Vector((x, y, z)); d = Vector((.45, -1, .3)).normalized(); dist = r
        ex = vw[1:].split(',')
        if len(ex) > 4: d = Vector(D[ex[4]]).normalized()
    else:
        d = Vector(D[vw]).normalized(); tgt = ctr; dist = rad / math.tan(math.atan(18 / 60)) * 1.02
    cam.location = tgt + d * dist; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    rs = dist * .3 if vw[0] == 'c' else rad

    def area(p, e, s, c):
        l = bpy.data.lights.new('a', 'AREA'); l.energy = e * rs * rs; l.size = s * rs; l.color = c; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o)
        o.location = tgt + Vector(p) * rs; o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler()
    area((-2.4, -2.4, 2.6), 260, 1.6, (1, .94, .86)); area((2.8, -1.4, .8), 70, 2.5, (.75, .85, 1)); area((1.2, 2.6, 2.4), 190, 1.2, (.85, .92, 1))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .165, .18, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
    if kind == 'floor' and vw[0] != 'u':
        me = bpy.data.meshes.new('fl'); s = 200 * rad; me.from_pydata([(-s, -s, lo.z), (s, -s, lo.z), (s, s, lo.z), (-s, s, lo.z)], [], [(0, 1, 2, 3)]); fl = bpy.data.objects.new('fl', me); sc.collection.objects.link(fl)
        fm = bpy.data.materials.new('fl'); fm.use_nodes = True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .12, .125, 1); fm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; me.materials.append(fm)
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 24
    try: sc.eevee.use_raytracing = True; sc.eevee.use_shadows = True
    except Exception as e: print(e)
    sc.render.resolution_x = sc.render.resolution_y = size; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = .4
    sc.render.film_transparent = False
    sc.render.filepath = os.path.join(out, nm + ('_x' if hid else '') + '_' + vw.replace(',', '_') + '.png'); bpy.ops.render.render(write_still=True)
p = os.path.join(out, 'check_%d.json' % os.getpid()); json.dump(rep, open(p, 'w'), indent=1)
