"""blender -b mourner_mesh.blend|mourner.blend -P mourner_render.py -- out_dir shot[,shot..] [key=value,...] [action:frame]
textured look-dev with Cycles. shots: name = view_light"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); TX = os.path.normpath(os.path.join(HERE, '../../assets/textures/characters'))+os.sep
argv = sys.argv[sys.argv.index('--')+1:]; out, shots = argv[0], argv[1].split(','); keys = dict((a.split('=')[0], float(a.split('=')[1])) for a in argv[2].split(',') if a) if len(argv) > 2 else {}; act = argv[3] if len(argv) > 3 else ''; tag = argv[4] if len(argv) > 4 else ''; SAMPLES = int(argv[5]) if len(argv) > 5 else 64
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.refresh_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 32; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
PFX = os.environ.get('CHAR_PREFIX', 'mourner')
def setup(m):
    n = m.name.split('.')[0]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], o.inputs[0])
    def tex(f, srgb, uvn=None):
        p = TX+f; 
        if not os.path.exists(p): return None
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; t.image.alpha_mode = 'CHANNEL_PACKED'
        if uvn: u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = uvn; nt.links.new(u.outputs[0], t.inputs[0])
        return t
    if n.endswith('cornea'):
        b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = .03; b.inputs['Alpha'].default_value = .10; b.inputs['Specular IOR Level'].default_value = 1; return
    al = tex(n+'_albedo.png', True) or tex(n+'_albedo_alpha.png', True)
    if al: nt.links.new(al.outputs[0], b.inputs['Base Color'])
    if n.split('_')[-1] in ('veil', 'hair', 'dress', 'underskirt') and al: nt.links.new(al.outputs[1], b.inputs['Alpha'])
    nm = tex(n+'_normal.png', False)
    if nm: k = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs[0], k.inputs[1]); nt.links.new(k.outputs[0], b.inputs['Normal'])
    r = tex(n+'_orm.png', False)
    if r: s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(r.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic'])
    else: b.inputs['Roughness'].default_value = dict(eye=.25, teeth=.3, mouth=.28, veil=.85).get(n.split('_')[-1], .6)
    if n.endswith(('face', 'skin')): b.inputs['Subsurface Weight'].default_value = .30; b.inputs['Subsurface Scale'].default_value = .005; b.inputs['Subsurface Radius'].default_value = (1, .45, .3); b.inputs['Specular IOR Level'].default_value = .45
    if n.endswith(('dress', 'underskirt', 'veil')): b.inputs['Specular IOR Level'].default_value = .25
for m in bpy.data.materials: setup(m)
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.data.shape_keys:
        for k, v in keys.items():
            if k in ob.data.shape_keys.key_blocks: ob.data.shape_keys.key_blocks[k].value = v
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
if act:
    a, f = act.split(':'); an = rig.animation_data or rig.animation_data_create(); A = bpy.data.actions[a]; an.action = A; an.action_slot = A.slots[0]; sc.frame_set(int(f))
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and ob.data.shape_keys and len(A.slots) > 1: ka = ob.data.shape_keys.animation_data or ob.data.shape_keys.animation_data_create(); ka.action = A; ka.action_slot = A.slots[1]; sc.frame_set(int(f)+1); sc.frame_set(int(f))
W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; bg = W.node_tree.nodes['Background']
def hb(n): return rig.matrix_world @ rig.pose.bones[n].matrix
eye = (hb('eye_l').translation+hb('eye_r').translation)/2 if 'eye_l' in rig.pose.bones else hb('head') @ Vector((0, .095, .08)); H = hb('head') @ rig.data.bones['head'].matrix_local.inverted(); fwd = (H.to_3x3() @ Vector((0, -1, 0))).normalized(); 
lights = []
def light(loc, power, size, colr, tgt):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = power; l.size = size; l.color = colr; ob = bpy.data.objects.new('l', l); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); lights.append(ob)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .01
zc = rig.get('body_mid', 1.12); top = eye.z+.17
V = {'face': (eye+Vector((0, -.62, -.035)), eye+Vector((0, 0, -.045)), 50, (900, 1100)), 'q': (eye+Vector((.42, -.47, -.02)), eye+Vector((0, .02, -.045)), 50, (900, 1100)), 'qr': (eye+Vector((-.42, -.47, -.02)), eye+Vector((0, .02, -.045)), 50, (900, 1100)), 'prof': (eye+Vector((.68, .03, -.03)), eye+Vector((0, .05, -.045)), 50, (900, 1100)), 'eye': (eye+Vector((.07, -.24, .0)), eye+Vector((.03, 0, -.004)), 50, (1100, 800)), 'mouth': (eye+Vector((-.05, -.27, -.09)), eye+Vector((0, 0, -.075)), 50, (1000, 900)),
     'bust': (eye+Vector((.25, -1.25, -.10)), eye+Vector((0, 0, -.17)), 50, (900, 1100)), 'full': (Vector((.0, -5.2, 1.35)), Vector((0, 0, zc)), 62, (800, 1300)), 'fullq': (Vector((3.4, -3.9, 1.45)), Vector((0, 0, zc)), 62, (800, 1300)), 'back': (Vector((-1.6, 4.9, 1.6)), Vector((0, 0, zc)), 62, (800, 1300)), 'sideb': (Vector((5.2, 0, 1.3)), Vector((0, 0, zc)), 62, (800, 1300)), 'far': (Vector((0, -15, 1.62)), Vector((0, 0, 1.2)), 50, (900, 600)), 'hand': None, 'hem': (Vector((.5, -1.7, .75)), Vector((0, 0, .32)), 50, (1000, 900)), 'waist': (Vector((.55, -1.1, 1.35)), Vector((.05, 0, 1.24)), 50, (900, 1000)), 'pov': (Vector((0, -.7, 1.62)), Vector((0, .0, 1.62)), 24, (1280, 720))}
hl = hb('hand_l').translation; hd_ = hb('middle_1_l').translation; V['hand'] = (hd_+Vector((.42, -.35, .12)), hd_, 50, (1000, 900)); V['pov'] = (Vector((0, eye.y-.7 if act else -.7, 1.62)), Vector((0, 5, 1.62)), 24, (1280, 720))
def go(vw, lt):
    loc, tgt, lens, rs = V[vw]; cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (tgt-loc).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = rs
    for l in lights: bpy.data.objects.remove(l)
    lights.clear(); s = 1 if vw in ('face', 'q', 'qr', 'prof', 'eye', 'mouth', 'pov') else 1.6 if vw in ('bust', 'hand') else 3.2; e2 = s*s; T = tgt; bg.inputs[0].default_value = (.35, .45, .6, 1); bg.inputs[1].default_value = .035
    if lt == 'side': light(T+Vector((.95, -.45, .35))*s, 16*e2, .08*s, (1, .95, .88), T); bg.inputs[1].default_value = .02
    elif lt == 'soft': light(T+Vector((.6, -1.1, .7))*s, 15*e2, .8*s, (1, .97, .92), T); light(T+Vector((-1.2, -.8, .1))*s, 4*e2, 1*s, (.8, .88, 1), T); light(T+Vector((.3, 1.2, .8))*s, 8*e2, .6*s, (.8, .88, 1), T)
    elif lt == 'candle': light(T+Vector((.22, -.42, -.30))*s, 1.1*e2, .03, (1, .52, .20), T); bg.inputs[1].default_value = .006
    elif lt == 'flash': light(cam.location+Vector((.12, 0, -.12)), 14*e2 if vw != 'far' else 900, .06, (1, .96, .88), T); bg.inputs[1].default_value = .01
    elif lt == 'moon': light(T+Vector((-1.2, 1.1, 1.4))*s, 30*e2, .5*s, (.6, .75, 1), T); bg.inputs[1].default_value = .03
    elif lt == 'sil': bg.inputs[0].default_value = (.5, .55, .6, 1); bg.inputs[1].default_value = .5
    sc.render.filepath = os.path.join(out, f'{tag}{vw}_{lt}.png'); bpy.ops.render.render(write_still=True)
for s in shots: a, b = s.split('_'); go(a, b)
