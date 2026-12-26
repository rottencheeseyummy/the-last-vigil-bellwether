class_name BellwetherLevel
extends Node3D
## Assembles Bellwether Memorial House from layout.json (rooms, doors) and placements.json (props, lights,
## anchors, patrol points), and answers spatial questions for the other systems.

signal power_changed(on: bool)

const LAYOUT := "res://resources/layout.json"
const PLACEMENTS := "res://resources/placements.json"
const NAVMESH := "res://resources/navmesh.res"
const SURFACES := {
	&"entrance": "marble", &"hall": "marble", &"office": "wood", &"archive": "tile", &"corridor": "carpet",
	&"mourning": "carpet", &"maintenance": "stone", &"stair_main": "stone", &"crypt": "stone", &"unnamed": "stone",
	&"stair_service": "stone", &"passage": "damp", &"stair_deep": "stone", &"sealed": "damp",
}

var layout: Dictionary
var data: Dictionary
var doors: Dictionary = {}
var props: Dictionary = {}
var lights: Array[LevelLight] = []
var patrol_points: Array[Vector3] = []
var dynamic: Node3D
var static_root: Node3D
var power := true
var world_env: WorldEnvironment
var greybox := false
var fresh_navigation := false
var indirect: IndirectLight

var _nav: NavigationRegion3D
var _bearer: BearerFigure
var _rooms: Dictionary = {}


func _ready() -> void:
	layout = _json(LAYOUT)
	data = _json(PLACEMENTS)
	static_root = Node3D.new()
	static_root.name = "Static"
	add_child(static_root)
	dynamic = Node3D.new()
	dynamic.name = "Dynamic"
	add_child(dynamic)
	_build_rooms()
	_build_props()
	_build_lights()
	_build_hiding()
	# One flipped face in a model must never become a hole that the caretaker can fall through.
	for node: Node in static_root.find_children("*", "CollisionShape3D", true, false):
		var solid := (node as CollisionShape3D).shape as ConcavePolygonShape3D
		if solid:
			solid.backface_collision = true
	_build_navigation()
	_build_doors()
	_build_occluders()
	indirect = IndirectLight.new()
	add_child(indirect)
	indirect.build(layout)
	for p: Array in data["patrol"]:
		patrol_points.append(_v(p))


func _json(path: String) -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	assert(parsed is Dictionary, "Damaged data file: " + path)
	return parsed


func _v(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


# --- building ------------------------------------------------------------------------------

func _build_rooms() -> void:
	for id: String in layout["rooms"]:
		var packed := Assets.scene("room_" + id)
		if packed:
			var room := packed.instantiate() as Node3D
			room.name = id
			static_root.add_child(room)
			_rooms[StringName(id)] = room
		else:
			greybox = true
			Assets.missing["room_" + id] = true
			var box := GreyboxRoom.build(id, layout)
			static_root.add_child(box)
			_rooms[StringName(id)] = box


func room_node(id: StringName) -> Node3D:
	return _rooms.get(id)


func _build_props() -> void:
	for entry: Dictionary in data["props"]:
		var node := Assets.prop(entry["a"])
		static_root.add_child(node)
		node.position = _v(entry["p"])
		node.rotation_degrees = Vector3(entry.get("rx", 0.0), entry.get("r", 0.0), entry.get("rz", 0.0))
		node.scale = Vector3.ONE * float(entry.get("s", 1.0))
		if entry.get("no_col", false):
			for body: Node in node.find_children("*", "StaticBody3D", true, false):
				body.queue_free()
		if String(entry["a"]).begins_with("mirror"):
			var glass := Assets.find(node, "glass*") as MeshInstance3D
			if glass:
				Mirror.attach(glass)
		if entry.has("id"):
			props[StringName(entry["id"])] = node
			node.name = entry["id"]


func prop_node(id: StringName) -> Node3D:
	return props.get(id)


func _build_lights() -> void:
	for entry: Dictionary in data["lights"]:
		var light := LevelLight.new()
		light.setup(entry)
		static_root.add_child(light)
		light.position = _v(entry["p"])
		lights.append(light)


func _build_hiding() -> void:
	for entry: Dictionary in data["hides"]:
		var spot := HidingSpot.new()
		spot.box_size = Vector3(0.9, 1.9, 0.9)
		spot.look_yaw = deg_to_rad(float(entry["yaw"]))
		static_root.add_child(spot)
		spot.position = _v(entry["p"]) + Vector3.UP * 0.95


func _build_doors() -> void:
	for id: String in layout["openings"]:
		var def: Dictionary = layout["openings"][id]
		if def["door"] == null:
			continue
		var door := Door.new()
		door.setup(StringName(id), def)
		add_child(door)
		doors[StringName(id)] = door
	_build_threshold()


## Mrs. Crane leaves by the street door. Nothing is built outside, so nobody else may follow her.
func _build_threshold() -> void:
	var def: Dictionary = layout["openings"]["D_ENTRANCE"]
	var body := StaticBody3D.new()
	body.name = "Threshold"
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(float(def["w"]) + 0.6, float(def["h"]) + 0.4, 0.2)
	shape.shape = box
	body.add_child(shape)
	add_child(body)
	body.position = _v(def["pos"]) + Vector3(0, box.size.y * 0.5, 0.35)


func nav_mesh() -> NavigationMesh:
	return _nav.navigation_mesh


func _build_navigation() -> void:
	NavigationServer3D.map_set_cell_size(get_world_3d().navigation_map, 0.1)
	NavigationServer3D.map_set_cell_height(get_world_3d().navigation_map, 0.1)
	_nav = NavigationRegion3D.new()
	add_child(_nav)
	if ResourceLoader.exists(NAVMESH) and not greybox and not fresh_navigation:
		_nav.navigation_mesh = load(NAVMESH)
	else:
		_nav.navigation_mesh = bake_navigation()


## Doorways are blocked while baking. Every door then carries a navigation link that exists only while the
## door can be passed, so that paths never lead through a door that nobody can open.
func bake_navigation() -> NavigationMesh:
	var blockers := Node3D.new()
	static_root.add_child(blockers)
	for id: String in layout["openings"]:
		var def: Dictionary = layout["openings"][id]
		if def["door"] == null:
			continue
		var body := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		var along := Vector3(0.12, def["h"], def["w"]) if def["normal"] == "x" else Vector3(def["w"], def["h"], 0.12)
		box.size = along
		shape.shape = box
		body.add_child(shape)
		blockers.add_child(body)
		body.position = _v(def["pos"]) + Vector3.UP * float(def["h"]) / 2.0
	var mesh := NavigationMesh.new()
	mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	mesh.geometry_collision_mask = 1
	mesh.cell_size = 0.1
	mesh.cell_height = 0.1
	mesh.agent_radius = 0.3
	mesh.agent_height = 1.9
	mesh.agent_max_climb = 0.3
	mesh.agent_max_slope = 46.0
	mesh.region_min_size = 20.0  # 4 m2: no islands on tomb slabs and table tops
	var source := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(mesh, source, static_root)
	NavigationServer3D.bake_from_source_geometry_data(mesh, source)
	blockers.free()
	return mesh


## Walls between rooms hide everything behind them; closed volumes are cheap and exact here.
func _build_occluders() -> void:
	for wall: Array in GreyboxRoom.wall_boxes(layout):
		var occ := OccluderInstance3D.new()
		var box := BoxOccluder3D.new()
		box.size = wall[1]
		occ.occluder = box
		occ.position = wall[0]
		static_root.add_child(occ)


# --- spatial queries -------------------------------------------------------------------------

func anchor(id: String) -> Vector3:
	if not data["anchors"].has(id):
		push_error("Unknown anchor: " + id)
		return Vector3.ZERO
	return _v(data["anchors"][id])


func anchor_yaw(id: String) -> float:
	var a: Array = data["anchors"][id]
	return float(a[3]) if a.size() > 3 else 0.0


func door(id: StringName) -> Door:
	return doors[id]


func room_at(p: Vector3) -> StringName:
	for id: String in layout["rooms"]:
		var r: Dictionary = layout["rooms"][id]
		var low := minf(r["floor"], r.get("floor_end", r["floor"]))
		if p.y < low - 1.0 or p.y > float(r["floor"]) + float(r["height"]) + 0.5:
			continue
		if r.get("shape", "") == "round":
			if Vector2(p.x - r["center"][0], p.z - r["center"][1]).length() < float(r["radius"]) + 0.2:
				return StringName(id)
			continue
		var segments: Array = r.get("segments", [r])
		for s: Dictionary in segments:
			if p.x >= s["x"][0] - 0.2 and p.x <= s["x"][1] + 0.2 and p.z >= s["z"][0] - 0.2 and p.z <= s["z"][1] + 0.2:
				return StringName(id)
	return &""


func surface_at(p: Vector3, room: StringName) -> String:
	if room == &"hall" and absf(p.x) < 1.1:
		return "carpet"
	if room == &"corridor" and absf(p.x - 12.0) > 0.85:
		return "wood"
	if room == &"crypt" and (p.x < -9.0 and p.z < -82.0):
		return "damp"
	return SURFACES.get(room, "stone")


func clear_line(from: Vector3, to: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.create(from, to, 1)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


## The server takes over a new region some physics frames after it was added; until then every path is empty.
func navigation_ready() -> void:
	for i in 180:
		if is_walkable(anchor("start")):
			return
		await get_tree().physics_frame
	push_error("Navigation did not become ready")


func snap_to_floor(p: Vector3) -> Vector3:
	var map := get_world_3d().navigation_map
	if NavigationServer3D.map_get_iteration_id(map) == 0:
		return p
	var on_mesh := NavigationServer3D.map_get_closest_point(map, p)
	return on_mesh if on_mesh.distance_to(p) < 2.5 else p


func is_walkable(p: Vector3) -> bool:
	var map := get_world_3d().navigation_map
	return NavigationServer3D.map_get_closest_point(map, p).distance_to(p) < 0.6


func path_exists(from: Vector3, to: Vector3, tolerance := 1.6) -> bool:
	var map := get_world_3d().navigation_map
	var path := NavigationServer3D.map_get_path(map, from, to, true)
	return not path.is_empty() and Vector2(path[-1].x - to.x, path[-1].z - to.z).length() <= tolerance


func nearest_crypt(p: Vector3, reach: float) -> StringName:
	var best: StringName = &""
	for id: String in layout["crypts"]:
		if id == "comment":
			continue
		var c: Dictionary = layout["crypts"][id]
		var d := p.distance_to(Vector3(c["x"], -8.0, c["z"]))
		if d < reach:
			reach = d
			best = StringName(id)
	return best


# --- light ----------------------------------------------------------------------------------------

func set_power(on: bool, silent := false) -> void:
	power = on
	if not silent:
		AudioManager.play("power_up" if on else "power_down", -2.0)
	for light: LevelLight in lights:
		if light.electric:
			light.set_on(on and not light.broken)
	power_changed.emit(on)


func light(id: StringName) -> LevelLight:
	for l: LevelLight in lights:
		if l.id == id:
			return l
	return null


func lights_in(room: StringName) -> Array[LevelLight]:
	return lights.filter(func(l: LevelLight) -> bool: return room_at(l.global_position) == room)


func snuff_nearest_candle(p: Vector3, reach: float) -> bool:
	var best: LevelLight = null
	for l: LevelLight in lights:
		var d := l.global_position.distance_to(p)
		if not l.electric and l.is_on and not l.essential and d < reach and d > 1.5:
			reach = d
			best = l
	if best == null:
		return false
	best.set_on(false)
	AudioManager.play_at("candle_out", best.global_position, 0.0, 14.0)
	return true


func flicker_near(p: Vector3, reach: float, seconds: float) -> bool:
	var any := false
	for l: LevelLight in lights:
		if l.electric and l.is_on and l.global_position.distance_to(p) < reach:
			l.disturb(seconds)
			any = true
	if any:
		AudioManager.play_at("light_flicker", p + Vector3.UP * 2.0, -4.0, 20.0)
	return any


func break_lights(fraction: float, seed_value: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for l: LevelLight in lights:
		if l.electric and not l.essential and rng.randf() < fraction:
			l.broken = true
			l.set_on(false)


func scale_lights(energy: float) -> void:
	for l: LevelLight in lights:
		l.night_scale = energy


# --- secondary manifestation ---------------------------------------------------------------------------

## The Bearer crosses a doorway or the far end of a room and is gone.
func bearer_crossing() -> bool:
	if is_instance_valid(_bearer):
		return false
	var spawn := HorrorEventDirector.encounters.pick_spawn(9.0, 26.0)
	if spawn == Vector3.INF:
		return false
	_bearer = BearerFigure.new()
	dynamic.add_child(_bearer)
	_bearer.cross(spawn)
	return true
