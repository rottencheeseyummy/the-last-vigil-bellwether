"""blender -b --python preview.py -- <room> <outdir> [camfilter] [samples] [exposure]"""
import bpy, sys, json, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
rid, out = a[0], a[1]; filt = a[2] if len(a) > 2 and a[2] != '-' else ''; spp = int(a[3]) if len(a) > 3 else 48; ex = float(a[4]) if len(a) > 4 else 0
here = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(here, ('' if rid.startswith('door') else 'room_') + rid + '.blend'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences if 'cycles' in bpy.context.preferences.addons else None
try:
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'
except Exception as e: print('cpu', e)
sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.adaptive_threshold = .05
sc.render.resolution_x, sc.render.resolution_y = 1200, 675
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = ex
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.25, .32, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .012
for i, l in enumerate(json.loads(sc['prelights'])):
    d = bpy.data.lights.new('L%d' % i, 'POINT'); d.energy = l[3]; d.color = l[4] if len(l) > 4 else (1, .62, .32); d.shadow_soft_size = l[5] if len(l) > 5 else .06
    o = bpy.data.objects.new('L%d' % i, d); o.location = l[:3]; sc.collection.objects.link(o)
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = .03
sp = bpy.data.lights.new('fl', 'SPOT'); sp.energy = 60; sp.color = (1, .93, .8); sp.spot_size = 1.1; sp.spot_blend = .7; sp.shadow_soft_size = .03
fo = bpy.data.objects.new('fl', sp); sc.collection.objects.link(fo)
for c in json.loads(sc['cams']):
    nm, pos, tgt = c[:3]
    if filt and not any(f in nm for f in filt.split(',')): continue
    cd.lens_unit = 'FOV'; cd.angle = math.radians(c[3] if len(c) > 3 else 82)
    d = Vector(tgt) - Vector(pos); cam.location = pos; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    fo.location = Vector(pos) + Vector((.0, 0, -.15)); fo.rotation_euler = cam.rotation_euler; sp.energy = c[4] if len(c) > 4 else 60
    sc.render.filepath = os.path.join(out, '%s_%s.png' % (rid, nm)); bpy.ops.render.render(write_still=True)
