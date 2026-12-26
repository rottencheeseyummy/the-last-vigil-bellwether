"""blender -b X.blend -P mourner_npc_look.py -- out.png-prefix     quick clay views"""
import bpy, sys, math
from mathutils import Vector
out = sys.argv[sys.argv.index('--')+1]; sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.show_cavity = True; sc.display.shading.color_type = 'MATERIAL'; sc.view_settings.view_transform = 'Standard'
C = dict(coat=(.36, .30, .25), hair=(.5, .5, .5), face=(.78, .6, .5), skin=(.78, .6, .5), shoes=(.15, .12, .1), eye=(.8, .8, .8), teeth=(.8, .75, .6), mouth=(.4, .1, .1), metal=(.7, .6, .3), suit=(.22, .21, .22), wrap=(.6, .55, .45), gloves=(.45, .42, .38), cornea=(1, 1, 1))
for m in bpy.data.materials: k = m.name.split('_')[-1]; m.diffuse_color = (*C.get(k, (.5, .5, .5)), .08 if k == 'cornea' else 1)
top = max((o.matrix_world @ Vector(c)).z for o in bpy.data.objects if o.type == 'MESH' for c in o.bound_box); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
fz = top-.115
for n, (l, t, f, r) in dict(front=((0, -4.4, 1.1), (0, 0, top/2), 60, (560, 900)), q=((2.6, -3.4, 1.4), (0, 0, top/2), 60, (560, 900)), back=((-1.4, 4.2, 1.4), (0, 0, top/2), 60, (560, 900)), face=((.0, -.75, fz), (0, 0, fz-.03), 50, (700, 900)), faceq=((.5, -.55, fz+.02), (0, 0, fz-.03), 50, (700, 900)), faceb=((.55, .6, fz+.05), (0, 0, fz-.03), 50, (700, 900)), hand=((-.9, -1.0, .8), (-.42, -.03, .78), 85, (700, 900))).items():
    cam.location = l; cam.data.lens = f; cam.data.clip_start = .02; cam.rotation_euler = (Vector(t)-Vector(l)).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = r; sc.render.filepath = f'{out}{n}.png'; bpy.ops.render.render(write_still=True)
