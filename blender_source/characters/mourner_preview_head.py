"""blender -b --factory-startup -P mourner_preview_head.py -- in.pkl out_prefix views mode   (quick clay/skin look of the head)"""
import bpy, sys, pickle, numpy as np, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
src, out, views, mode = argv[:4]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.refresh_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
def mat(name, col, rough=.5, sss=0.0, alpha=1, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Scale'].default_value = .006; b.inputs['Subsurface Radius'].default_value = (1, .35, .2)
    b.inputs['Alpha'].default_value = alpha; b.inputs['Specular IOR Level'].default_value = spec; return m
clay = mode == 'clay'
mats = dict(cloth=mat('cl',(.10,.10,.105),.75), cloth2=mat('cl2',(.16,.13,.11),.8), veil=mat('v',(.03,.03,.035),.7,0,.55), face=mat('f', (.42, .42, .42) if clay else (.62, .56, .50), .55, 0 if clay else .35), mouth=mat('m', (.12, .03, .03), .35), eye=mat('e', (.62, .58, .52), .12), iris=mat('i', (.10, .11, .11), .1), teeth=mat('t', (.55, .48, .36), .25), cornea=mat('co',(1,1,1),.03,0,.10,.9), dark=mat('d', (.01, .01, .01), .6), hair=mat('h', (.012, .010, .009), .35))
data = pickle.load(open(src, 'rb'))    # list of dict(name, v (cm x,f,z), faces list of arrays, mats per-face lists, matnames, smooth)
for o in data:
    v = o['v'].copy()/100; v[:, 1] *= -1
    faces = [tuple(int(i) for i in f) for a in o['faces'] for f in a]
    me = bpy.data.meshes.new(o['name']); me.from_pydata(v.tolist(), [], faces); me.validate(); 
    for n in o['matnames']: me.materials.append(mats[n])
    if len(me.polygons) == len(o['matidx']): me.polygons.foreach_set('material_index', np.asarray(o['matidx'], np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(o['name'], me); sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)
    if o.get('subdiv'): ob.modifiers.new('s', 'SUBSURF').render_levels = o['subdiv']
    if mode == 'wire':
        w = ob.modifiers.new('w', 'WIREFRAME'); w.thickness = .0004; w.use_replace = False; w.material_offset = 1; me.materials.clear(); me.materials.append(mat('c', (.5, .5, .5))); me.materials.append(mat('k', (0, 0, 0)))
W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; bg = W.node_tree.nodes['Background']; bg.inputs[0].default_value = (.35, .42, .5, 1); bg.inputs[1].default_value = .06 if mode != 'wire' else .6
def light(loc, power, size, col, tgt=(0, 0, 0)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = power; l.size = size; l.color = col; ob = bpy.data.objects.new('l', l); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36
sc.render.resolution_x = 720; sc.render.resolution_y = 900; sc.view_settings.view_transform = 'AgX'
lights = []
def setup(kind):
    for l in lights: bpy.data.objects.remove(l)
    lights.clear()
    if kind == 'side': lights.append(light((1.0, -.7, .5), 14, .12, (1, .95, .88))); lights.append(light((-1.5, -1, 0), .7, 1, (.6, .75, 1)))
    elif kind == 'soft': lights.append(light((.5, -1.2, .7), 14, .8, (1, .97, .92))); lights.append(light((-1.2, -1, .1), 4, 1, (.8, .88, 1)))
    elif kind == 'candle': lights.append(light((.22, -.45, -.38), .9, .02, (1, .55, .22)))
V = {'front': ((0, -.80, -.02), (0, 0, -.02)), 'q': ((.55, -.60, .0), (0, .0, -.02)), 'side': ((.82, -.04, -.02), (0, -.02, -.02)), 'low': ((.18, -.62, -.38), (0, -.03, -.02)), 'eye': ((.06, -.36, .02), (.03, -.07, 0)), 'mouth': ((.05, -.36, -.08), (0, -.08, -.065)), 'qr': ((-.55, -.60, .0), (0, .0, -.02)), 'near': ((0, -.45, -.01), (0, 0, -.015)), 'nose':((.12,-.32,-.13),(0,-.09,-.035))}
for vw in views.split(','):
    a, l = (vw.split(':')+['side'])[:2]; loc, tgt = V[a]; cam.location = loc; cam.data.lens = 88 if a != 'near' else 28
    cam.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_start = .01; setup(l)
    sc.render.filepath = f'{out}_{a}_{l}.png'; bpy.ops.render.render(write_still=True)
