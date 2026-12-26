extends Node
## Bakes resources/navmesh.res and the voxel light volumes from the real level. Needs a window:
##   godot --path . res://scripts/tools/bake_level.tscn -- --test [--rooms=crypt,hall] [--no-nav]

func _ready() -> void:
	SettingsManager.values["fullscreen"] = false
	_run.call_deferred()


func _run() -> void:
	var rooms: Array = IndirectLight.VOLUMES
	var nav := true
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--rooms="):
			rooms = Array(a.trim_prefix("--rooms=").split(",", false))
		if a == "--no-nav":
			nav = false
	var level := BellwetherLevel.new()
	level.fresh_navigation = nav
	add_child(level)
	await get_tree().physics_frame
	if level.greybox:
		push_error("Room models are missing; nothing was baked.")
		get_tree().quit(1)
		return
	if nav:
		print("NAVMESH polygons %d, save %d" % [level.nav_mesh().get_polygon_count(), ResourceSaver.save(level.nav_mesh(), BellwetherLevel.NAVMESH, ResourceSaver.FLAG_COMPRESS)])
	_use_plain_materials(level.static_root)
	DirAccess.make_dir_recursive_absolute("res://resources/gi")
	for id: String in rooms:
		var t := Time.get_ticks_msec()
		var gi := IndirectLight.make_volume(level.layout, id)
		add_child(gi)
		gi.bake(level.static_root, false)
		var result := ResourceSaver.save(gi.data, IndirectLight.PATH % id, ResourceSaver.FLAG_COMPRESS)
		print("VOLUME %s save %d  %.1f s" % [id, result, (Time.get_ticks_msec() - t) / 1000.0])
		gi.queue_free()
		await get_tree().process_frame
	get_tree().quit()


## The voxel baker reads colours from BaseMaterial3D only and takes every shader material for white.
func _use_plain_materials(root: Node) -> void:
	var plain := {}
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		for i in part.mesh.get_surface_count():
			var shaded := part.get_active_material(i) as ShaderMaterial
			if shaded == null:
				continue
			if not plain.has(shaded):
				var mat := StandardMaterial3D.new()
				var tex := shaded.get_shader_parameter("tex_albedo") as Texture2D
				mat.albedo_color = _average(tex) if tex else Color(0.02, 0.02, 0.02)
				plain[shaded] = mat
			part.set_surface_override_material(i, plain[shaded])


func _average(tex: Texture2D) -> Color:
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	var sum := Color(0, 0, 0)
	for y in 24:
		for x in 24:
			sum += img.get_pixel(x * img.get_width() / 24, y * img.get_height() / 24).srgb_to_linear()
	return (sum / 576.0).linear_to_srgb()
