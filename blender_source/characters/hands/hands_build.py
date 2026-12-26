"""Builds HandsRig: two skinned hands, coat sleeves, shirt cuffs, all actions; writes hands.blend, hands.glb, hands_manifest.json"""
import bpy, sys, os, json, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hand_poses as P
from hand_poses import *
from mathutils import noise, Matrix
OUT = os.path.normpath(HERE + '/../../../assets/models/characters'); TEX = os.path.normpath(HERE + '/../../../assets/textures/characters')
OFF = {'r': np.array([.17, .42, -.20]), 'l': np.array([-.17, .42, -.20])}
def nzz(*p): return noise.noise(Vector(p))
def sleeve():
    """right sleeve in hand space (metres): coat, turned-in cuff, shirt cuff, three buttons.  returns V, F, UV, weight of the hand bone"""
    V, F, U, W = [], [], [], []; n = 40; hw = lambda y: (lambda t: 1 - t * t * (3 - 2 * t))(min(1, max(0, (14 - y * 1000) / 32)))
    kx = ([-.014, -.060, -.150, -.265, -.472], [.0385, .0415, .0490, .0570, .0600]); kz = (kx[0], [.0305, .0345, .0430, .0520, .0550])
    def sec(y, t, inset=0):
        a, b = np.interp(-y, -np.array(kx[0]), kx[1]), np.interp(-y, -np.array(kz[0]), kz[1]); c, s = math.cos(t), math.sin(t); e = 2 / 2.3; p = np.array([a * abs(c) ** e * math.copysign(1, c), 0, b * abs(s) ** e * math.copysign(1, s)]); nn = unit((c / a, 0, s / b)); Y_ = -y * 1000; d = 0
        # draped folds: diagonal compression ridges, denser towards the elbow, a few soft ones above the cuff
        for lam, sl, ph, amp, y0, y1 in ((46, 17, .4, .0040, 55, 400), (31, -13, 2.1, .0026, 95, 400), (24, 9, 4.0, .0017, 28, 150), (62, 24, 5.2, .0036, 130, 400)):
            q = math.sin(2 * math.pi * (Y_ + sl * math.sin(t + ph) + 9 * nzz(math.cos(t) * 1.3, math.sin(t) * 1.3, Y_ / 60 + ph)) / lam); env = min(1, max(0, (Y_ - y0) / 40)) * min(1, max(0, (y1 - Y_) / 40)) * (.35 + .65 * max(0, math.cos(t - ph * 1.3))); d += amp * env * (max(q, -.35) + .1)
        d += .0016 * nzz(math.cos(t) * 2, math.sin(t) * 2, Y_ / 35) + (.0012 if t < 0 or t > math.pi else 0) * 0; return p + nn * (d - inset) + np.array([0, y, 0])
    ys = [-.0140, -.0146, -.0175, -.0235, -.031, -.040] + list(np.arange(-.050, -.472, -.0146)); rows = [(-.045, .0032), (-.0225, .0026), (-.0150, .0018), (-.0138, .0008)] + [(y, 0) for y in ys]
    for y, ins in rows:
        for i in range(n): V.append(sec(y, math.tau * i / n, ins)); W.append(.8 * hw(min(y, -.014)))
    vv = lambda k: .16 + .84 * (max(0, -.014 - rows[k][0]) / .460) * .97 if k >= 4 else .165 + .02 * (3 - k)
    for k in range(len(rows) - 1):
        for i in range(n): a, b = k * n + i, k * n + (i + 1) % n; F.append((a, b, b + n, a + n)); U.append([(i / n, vv(k)), ((i + 1) / n, vv(k)), ((i + 1) / n, vv(k + 1)), (i / n, vv(k + 1))])
    # shirt cuff
    b0 = len(V); sr = [(-.034, .0040), (-.012, .0040), (-.0060, .0038), (-.0045, .0042), (-.0045, .0050), (-.0060, .0055), (-.030, .0060)]
    for y, ins in sr:
        for i in range(n): t = math.tau * i / n; q = sec(min(y, -.014), t, ins + .0004 * math.sin(3 * t + 1)); V.append(np.array([q[0], y + .0010 * math.sin(2 * t + .5), q[2]])); W.append(hw(y))
    sv = [.070, .125, .143, .146, .149, .143, .075]
    for k in range(len(sr) - 1):
        for i in range(n): a, b = b0 + k * n + i, b0 + k * n + (i + 1) % n; F.append((a, a + n, b + n, b)); U.append([(i / n, sv[k]), (i / n, sv[k + 1]), ((i + 1) / n, sv[k + 1]), ((i + 1) / n, sv[k])])
    # horn buttons on the outer (little-finger) side near the back seam
    for j in range(3):
        y = -.026 - .0165 * j; t = math.radians(-24 + 0); c = sec(y, t); e = 1e-3; nn = unit(np.cross(sec(y, t + .05) - sec(y, t - .05), sec(y + e, t) - sec(y - e, t))); nn = nn if np.dot(nn, c - [0, y, 0]) > 0 else -nn; y_ = unit(np.array([0, 1, 0]) - nn * nn[1]); x_ = np.cross(y_, nn); b1 = len(V); m = 12; pr = [(.0075, -.0004), (.0078, .0012), (.0068, .0024), (.0052, .0019), (0, .0016)]
        for r, h in pr:
            for i in range(m if r else 1): a = math.tau * i / m; V.append(c + (x_ * math.cos(a) + y_ * math.sin(a)) * r + nn * h); W.append(.15)
        uv = lambda k: (.1 + .06 * V[k][0] / .0078 * 0 + ((k - b1) % m) / m * .08 + .2 * j, .004 + ((k - b1) // m) * .008)
        for k in range(3):
            for i in range(m): q = (b1 + k * m + i, b1 + k * m + (i + 1) % m, b1 + (k + 1) * m + (i + 1) % m, b1 + (k + 1) * m + i); F.append(q); U.append([uv(z) for z in q])
        for i in range(m): q = (b1 + 3 * m + i, b1 + 3 * m + (i + 1) % m, b1 + 4 * m); F.append(q); U.append([uv(z) for z in q])
    V = np.array(V)
    return V, F, U, np.array(W)
def build_mesh(side, arm):
    m = side == 'l'; sc = np.array([-1, 1, 1]) if m else np.ones(3); sV, sF, sU, sW = SL; d = P.D; nV = d['nV'] / 1000; nF = d['nF']; V = np.r_[V0, nV, sV] * sc; kp = V0[F0][:, :, 1].min(1) > -.026; F = [tuple(f) for f in F0[kp].tolist()]; U = [list(map(tuple, u)) for u in d['uv'][kp]]; o1 = len(V0); o2 = o1 + len(nV)
    F += [tuple(o1 + i for i in f) for f in nF.tolist()]; U += [[tuple(d['nUV'][i]) for i in f] for f in nF.tolist()]; ns = len(F); F += [tuple(o2 + i for i in f) for f in sF]; U += sU
    if m: F = [f[::-1] for f in F]; U = [u[::-1] for u in U]
    me = bpy.data.meshes.new('hand_' + side); me.from_pydata((V + OFF[side]).tolist(), [], F); me.materials.append(MAT['hands']); me.materials.append(MAT['hands_sleeve']); me.polygons.foreach_set('material_index', [0] * ns + [1] * (len(F) - ns)); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.array([q for u in U for q in u], float).ravel()); me.shade_smooth(); me.update()
    ob = bpy.data.objects.new('hand_' + side, me); bpy.context.collection.objects.link(ob); ob.parent = arm; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    Wt = np.zeros((len(V), len(BN))); Wt[:o1] = W0; dg = ['thumb'] + FINGERS
    for i, k in enumerate(d['nD']): Wt[o1 + i, BN.index(dg[k] + '_3')] = 1
    Wt[o2:, BN.index('hand')] = sW; Wt[o2:, BN.index('arm')] = 1 - sW
    for j, b in enumerate(BN):
        g = ob.vertex_groups.new(name=f'{b}_{side}')
        for i in np.nonzero(Wt[:, j] > .004)[0]: g.add([int(i)], float(Wt[i, j]), 'REPLACE')
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free()
    return ob
def material(n, tex=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = n; im = lambda s, cs: (lambda q: (setattr(q.image.colorspace_settings, 'name', cs), q)[1])((lambda q: (setattr(q, 'image', bpy.data.images.load(f'{TEX}/{t}_{s}.png', check_existing=True)), q)[1])(nt.nodes.new('ShaderNodeTexImage')))
    a, nn, o = im('albedo', 'sRGB'), im('normal', 'Non-Color'), im('orm', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nm = nt.nodes.new('ShaderNodeNormalMap'); L = nt.links; L.new(a.outputs[0], b.inputs['Base Color']); L.new(o.outputs[0], sp.inputs[0]); L.new(sp.outputs[1], b.inputs['Roughness']); L.new(nn.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
    if n == 'hands': b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (1, .35, .2); b.inputs['Subsurface Scale'].default_value = .004
    else: b.inputs['Sheen Weight'].default_value = .12
    return m
def rig():
    ad = bpy.data.armatures.new('HandsRig'); ob = bpy.data.objects.new('HandsRig', ad); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT'); RB = {}
    for s in 'rl':
        for b, p in CHAIN:
            M = M4(np.eye(3), OFF[s]) @ REST_M[s][b]; e = ad.edit_bones.new(f'{b}_{s}'); e.head = M[:3, 3]; e.tail = M[:3, 3] + M[:3, 1] * LEN[b]; e.align_roll(Vector(M[:3, 2])); e.use_deform = b != 'attach'
            if p: e.parent = ad.edit_bones[f'{p}_{s}']
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in ad.bones: RB[b.name] = np.array(b.matrix_local)
    ad.display_type = 'STICK'; return ob, RB
def actions(ob, RB, TL):
    ob.animation_data_create()
    for pb in ob.pose.bones: pb.rotation_mode = 'QUATERNION'
    for name, a in TL.items():
        act = bpy.data.actions.new(name); act.use_fake_user = True; slot = act.slots.new(id_type='OBJECT', name='HandsRig'); ob.animation_data.action = act; ob.animation_data.action_slot = slot; fr = np.arange(a['n'], dtype=float); Q = {}; Lc = {}
        for s in 'rl':
            for st in a[s]:
                W = solve(s, st)
                for b, p in CHAIN:
                    k = f'{b}_{s}'
                    if b == 'attach': continue
                    if p: B = np.linalg.inv(np.linalg.inv(RB[f'{p}_{s}']) @ RB[k]) @ np.linalg.inv(W[p]) @ W[b]
                    else: B = np.linalg.inv(RB[k]) @ W[b]; Lc.setdefault(k, []).append(B[:3, 3])
                    q = r2q(B[:3, :3]); Lq = Q.setdefault(k, []); Lq.append(-q if Lq and np.dot(q, Lq[-1]) < 0 else q)
        def curve(path, i, v):
            fc = act.fcurve_ensure_for_datablock(ob, path, index=i); fc.keyframe_points.add(len(v)); fc.keyframe_points.foreach_set('co', np.c_[fr, v].ravel()); fc.keyframe_points.foreach_set('interpolation', [1] * len(v)); fc.update()
        for k, v in Q.items():
            v = np.array(v)
            for i in range(4): curve(f'pose.bones["{k}"].rotation_quaternion', i, v[:, i])
        for k, v in Lc.items():
            v = np.array(v)
            for i in range(3): curve(f'pose.bones["{k}"].location', i, v[:, i])
        tr = ob.animation_data.nla_tracks.new(); tr.name = name; stp = tr.strips.new(name, 0, act); stp.name = name; stp.action_slot = slot if hasattr(stp, 'action_slot') else None; tr.mute = True
    ob.animation_data.action = None
def m2l(M): return dict(basis_rows=np.round(M[:3, :3], 6).tolist(), origin=np.round(M[:3, 3], 6).tolist(), quaternion_xyzw=(lambda q: [round(float(x), 6) for x in (q[1], q[2], q[3], q[0])])(r2q(M[:3, :3])))
if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True); define(); TL = timelines(); SL = sleeve(); MAT = {n: material(n) for n in ('hands', 'hands_sleeve')}; arm, RB = rig(); obs = [build_mesh(s, arm) for s in 'rl']
    # winding sanity: average outwardness per material
    actions(arm, RB, TL); bpy.context.scene.render.fps = 30; bpy.context.scene.frame_start = 0; t = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons); print('TRIS', t, 'skin', sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons if p.material_index == 0)); import pickle; pickle.dump({k: {x: v[x] for x in v if x != 'ob'} for k, v in HOLDS.items()}, open(HERE + '/holds.pkl', 'wb'))
    import relic_info; man = relic_info.manifest(TL, HOLDS, m2l, C); json.dump(man, open(f'{OUT}/hands_manifest.json', 'w'), indent=1)
    for tr in arm.animation_data.nla_tracks: tr.mute = False
    bpy.ops.object.select_all(action='SELECT')
    if 'noglb' not in args: bpy.ops.export_scene.gltf(filepath=f'{OUT}/hands.glb', export_format='GLB', export_yup=True, export_texcoords=True, export_normals=True, export_tangents=True, export_materials='EXPORT', export_image_format='NONE', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_frame_step=1, export_skins=True, export_all_influences=False, export_def_bones=False, export_optimize_animation_size=True, export_optimize_animation_keep_anim_armature=True, export_extras=False, export_rest_position_armature=True)
    for tr in arm.animation_data.nla_tracks: tr.mute = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.normpath(HERE + '/hands.blend'), compress=True); print('SAVED')
