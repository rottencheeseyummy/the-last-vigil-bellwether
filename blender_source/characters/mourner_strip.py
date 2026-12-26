"""blender -b mourner.blend -P mourner_strip.py -- out_dir n_frames view action[,action]      quick contact strips (Workbench)"""
import bpy, sys, os, math
from mathutils import Vector
out, nf, view, acts = sys.argv[sys.argv.index('--')+1:][:4]; nf = int(nf); sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.show_cavity = True; sc.display.shading.show_shadows = True; sc.render.resolution_x, sc.render.resolution_y = (260, 330) if view != 'pov' else (420, 260); sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
C = dict(face=(.8, .74, .66), skin=(.8, .74, .66), eye=(.75, .78, .8), teeth=(.7, .6, .4), mouth=(.2, .05, .05), dress=(.13, .13, .16), underskirt=(.25, .19, .15), veil=(.30, .32, .40), hair=(.09, .06, .05), boots=(.35, .25, .15), metal=(.7, .6, .3), suit=(.2, .2, .22), wrap=(.6, .56, .48), gloves=(.4, .38, .34), coat=(.35, .28, .22), skirt=(.2, .2, .24), shoes=(.1, .08, .07))
for m in bpy.data.materials:
    k = m.name.split('_')[-1]; m.diffuse_color = (*C.get(k, (.5, .5, .5)), .35 if k in ('veil', 'cornea') else 1); 
    if k == 'cornea': m.diffuse_color = (1, 1, 1, .05)
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); an = rig.animation_data or rig.animation_data_create(); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
v = {'q': ((2.7, -3.9, 1.5), (0, -.05, 1.05), 45), 'side': ((4.8, -.05, 1.15), (0, -.05, 1.05), 45), 'front': ((0, -4.8, 1.3), (0, 0, 1.05), 45), 'back': ((-1.5, 4.4, 1.5), (0, 0, 1.05), 45), 'low': ((2.5, -3.2, .8), (0, 0, .5), 45), 'pov': ((0, -.78, 1.62), (0, 5, 1.62), 22)}[view]; cam.location = v[0]; cam.data.lens = v[2]; cam.data.clip_start = .02; cam.rotation_euler = (Vector(v[1])-Vector(v[0])).to_track_quat('-Z', 'Y').to_euler()
me = bpy.data.meshes.new('fl'); me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]); fl = bpy.data.objects.new('fl', me); sc.collection.objects.link(fl); mt = bpy.data.materials.new('flm'); mt.diffuse_color = (.45, .45, .47, 1); me.materials.append(mt)
for a in acts.split(','):
    A = bpy.data.actions[a]; an.action = A; an.action_slot = A.slots[0]; e = A.frame_end
    for i in range(nf): sc.frame_set(round(e*i/(nf-1))); sc.render.filepath = os.path.join(out, f's_{a}_{view}_{i:02d}.png'); bpy.ops.render.render(write_still=True)
