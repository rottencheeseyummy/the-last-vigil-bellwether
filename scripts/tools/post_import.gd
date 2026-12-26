@tool
extends EditorScenePostImport
## Runs on every imported GLB: replaces material slots by the project's materials and tidies meshes.
## Set for the whole project in project.godot (importer_defaults/scene).

const MATERIALS := "res://resources/materials/%s.tres"


func _post_import(scene: Node) -> Object:
	_walk(scene)
	return scene


func _walk(node: Node) -> void:
	if node is MeshInstance3D and (node as MeshInstance3D).mesh:
		var mi := node as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var mat := mi.mesh.surface_get_material(i)
			if mat == null:
				continue
			# Blender adds .001 to duplicate names.
			var slot := mat.resource_name.get_slice(".", 0)
			var path := MATERIALS % slot
			if ResourceLoader.exists(path):
				mi.mesh.surface_set_material(i, load(path))
			else:
				push_warning("%s: no material for slot '%s'" % [get_source_file(), slot])
	for child: Node in node.get_children():
		_walk(child)
