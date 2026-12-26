"""Blender: implicit grid -> dense mesh -> QuadriFlow quad retopology.  args: grid.npz out.npz quads"""
import bpy, sys, numpy as np, openvdb as vdb, bmesh
a = sys.argv[sys.argv.index('--') + 1:]
d = np.load(a[0]); g = d['g']; lo = d['lo']; h = float(d['h'])
G = vdb.FloatGrid(4.0); G.copyFromArray(g.astype(np.float32)); v, q = G.convertToQuads(0.0)
v = (v * h + lo) / 1.0          # millimetres
YK = np.array([-60., 0., 60., 95., 210.]); YW = np.array([-14., 14., 64., 101., 236.])
warp = lambda y: np.interp(y, YK, YW); unwarp = lambda y: np.interp(y, YW, YK)
bpy.ops.wm.read_factory_settings(use_empty=True)
# density control: shrink the wrist (hidden by the cuff) and stretch the fingers before QuadriFlow
v[:, 1] = warp(v[:, 1])
me = bpy.data.meshes.new('hi'); me.from_pydata(v.tolist(), [], q[:, ::-1].tolist()); me.update()
bm = bmesh.new(); bm.from_mesh(me)
# keep the largest island only
seen = set(); best = []
for v0 in bm.verts:
    if v0 in seen: continue
    st = [v0]; seen.add(v0); isl = []
    while st:
        x = st.pop(); isl.append(x)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y not in seen: seen.add(y); st.append(y)
    if len(isl) > len(best): best = isl
kill = set(bm.verts) - set(best); bmesh.ops.delete(bm, geom=list(kill), context='VERTS')
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
print('nonmanifold', sum(not e.is_manifold for e in bm.edges), 'inconsistent', sum(not e.is_contiguous for e in bm.edges))
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new('hi', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
print('hi', len(me.vertices), 'islands removed', len(kill))
me.validate(); me.update()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
ob.data.remesh_voxel_size = 0.75; bpy.ops.object.voxel_remesh(); print('voxel', len(ob.data.vertices))
r = bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=int(a[2]), use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False, smooth_normals=False, seed=int(a[3]) if len(a) > 3 else 0)
me = ob.data; print(r, len(me.vertices), len(me.polygons), 'nonquad', sum(len(p.vertices) != 4 for p in me.polygons))
V = np.array([x.co[:] for x in me.vertices])
V[:, 1] = unwarp(V[:, 1])
F = [list(p.vertices) + [-1] * (4 - len(p.vertices)) for p in me.polygons]
np.savez(a[1], V=V, F=np.array(F))
