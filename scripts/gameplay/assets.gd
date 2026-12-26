class_name Assets
## Loads models by asset name. A missing model gives a visible grey box and is listed in `missing`,
## which the asset test requires to be empty.

const FOLDERS := ["props", "relics", "environment", "characters"]

static var missing: Dictionary = {}
static var _cache: Dictionary = {}


static func path_of(asset: String) -> String:
	for folder: String in FOLDERS:
		var path := "res://assets/models/%s/%s.glb" % [folder, asset]
		if ResourceLoader.exists(path):
			return path
	return ""


static func scene(asset: String) -> PackedScene:
	if not _cache.has(asset):
		var path := path_of(asset)
		_cache[asset] = load(path) if path != "" else null
	return _cache[asset]


static func prop(asset: String) -> Node3D:
	var packed := scene(asset)
	if packed:
		return packed.instantiate() as Node3D
	missing[asset] = true
	var holder := Node3D.new()
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3.ONE * 0.2
	mesh.mesh = box
	mesh.position.y = 0.1
	holder.add_child(mesh)
	return holder


static func material(slot: String) -> Material:
	var path := "res://resources/materials/%s.tres" % slot
	return load(path) if ResourceLoader.exists(path) else null


static func find(root: Node, pattern: String) -> Node3D:
	return root.find_child(pattern, true, false) as Node3D


static func find_animation_player(root: Node) -> AnimationPlayer:
	for node: Node in root.find_children("*", "AnimationPlayer", true, false):
		return node as AnimationPlayer
	return null
