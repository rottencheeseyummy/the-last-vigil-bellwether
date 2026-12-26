"""GLB export (no textures, material names only) and manifest"""
import bpy, os, json, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '../../assets/models/characters'))
def export(name, rig, A, names, extra=None):
    bpy.context.scene.render.fps = 30; bpy.context.scene.render.fps_base = 1.0      # glTF times are frame/fps
    os.makedirs(OUT, exist_ok=True); path = os.path.join(OUT, name+'.glb'); tmp = os.path.join(HERE, 'mourner_build', name+'_tmp.glb')
    for m in bpy.data.materials: m.use_nodes = False
    bpy.ops.object.select_all(action='DESELECT'); obs = [rig]+[o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = rig; rig.animation_data.action = None
    for b in rig.pose.bones: b.matrix_basis.identity()
    bpy.ops.export_scene.gltf(filepath=tmp, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_materials='EXPORT', export_image_format='NONE', export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=False, export_optimize_animation_size=False, export_skins=True, export_all_influences=False, export_morph=True, export_morph_normal=True, export_morph_animation=False, export_tangents=False, export_def_bones=False, export_rest_position_armature=True)
    os.replace(tmp, path); d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; g = json.loads(d[20:20+n]); an = {a['name']: a for a in g.get('animations', [])}; tris = {}
    for m in g['meshes']: tris[m['name']] = sum(g['accessors'][p['indices']]['count']//3 for p in m['primitives'])
    man = dict(file=name+'.glb', facing='+Z (Godot)', fps=30, triangles=dict(total=sum(tris.values()), **tris), materials=[m['name'] for m in g['materials']], animations={})
    for k in names:
        a = A[k]; man['animations'][k] = dict(length=round((a['n']-1)/30, 4), loop=a['loop'], intended_speed=round(a['speed'], 3), **({'step_phases': a['meta']['steps']} if 'steps' in a['meta'] else {}), **{q: v for q, v in a['meta'].items() if q != 'steps'}, in_glb=k in an)
    man['shape_keys'] = sorted(set(sum([m.get('extras', {}).get('targetNames', []) for m in g['meshes']], []))); bn = [b.name for b in rig.data.bones]; man['bones'] = [b for b in bn if b.split('_')[0] not in ('skirt', 'veil', 'hair')]; ch = {}
    for b in bn:
        p = b.split('_')
        if p[0] in ('skirt', 'veil', 'hair'): ch.setdefault('_'.join(p[:2]), []).append(b)
    man['chains'] = ch
    if extra: man.update(extra)
    json.dump(man, open(os.path.join(OUT, name+'_manifest.json'), 'w'), indent=1); print('EXPORT', path, round(len(d)/1e6, 1), 'MB', 'tris', sum(tris.values()), 'anims', len(an), 'morphs', man['shape_keys'], 'mats', man['materials'], 'missing', [k for k in names if k not in an])
