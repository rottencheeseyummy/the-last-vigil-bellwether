class_name IndirectLight
extends Node3D
## Light that comes back from walls and floors: one reflection probe per room, and baked voxel volumes for the
## large rooms. The voxels hold geometry and colour only, so candles, lamps and lightning stay dynamic.
## scripts/tools/bake_level.tscn writes the volumes.

const VOLUMES := ["entrance", "hall", "office", "corridor", "mourning", "crypt", "sealed", "archive", "stair_main"]
const PATH := "res://resources/gi/%s.res"

var _volumes: Array[VoxelGI] = []
var _probes: Array[ReflectionProbe] = []


static func room_box(layout: Dictionary, id: String) -> AABB:
	var r: Dictionary = layout["rooms"][id]
	var low := minf(r["floor"], r.get("floor_end", r["floor"]))
	var top := float(r["floor"]) + float(r["height"])
	if r.get("shape", "") == "round":
		var c: Array = r["center"]
		var radius := float(r["radius"])
		return AABB(Vector3(c[0] - radius, low, c[1] - radius), Vector3(radius * 2.0, top - low, radius * 2.0))
	if r.has("segments"):
		var s: Dictionary = r["segments"][0]
		return AABB(Vector3(s["x"][0], low, s["z"][0]), Vector3(s["x"][1] - s["x"][0], top - low, s["z"][1] - s["z"][0]))
	return AABB(Vector3(r["x"][0], low, r["z"][0]), Vector3(r["x"][1] - r["x"][0], top - low, r["z"][1] - r["z"][0]))


func build(layout: Dictionary) -> void:
	for id: String in layout["rooms"]:
		var box := room_box(layout, id).grow(0.15)
		var probe := ReflectionProbe.new()
		probe.size = box.size
		probe.interior = true
		probe.box_projection = true
		probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		probe.update_mode = ReflectionProbe.UPDATE_ONCE
		probe.max_distance = 40.0
		probe.blend_distance = 0.4
		probe.cull_mask = 1
		add_child(probe)
		probe.position = box.get_center()
		probe.origin_offset = Vector3(0, minf(1.7 - box.size.y * 0.5, 0.0), 0)
		_probes.append(probe)
	for id: String in VOLUMES:
		if not ResourceLoader.exists(PATH % id):
			continue
		var gi := make_volume(layout, id)
		gi.data = load(PATH % id)
		add_child(gi)
		_volumes.append(gi)
	apply()
	SettingsManager.changed.connect(apply)


static func make_volume(layout: Dictionary, id: String) -> VoxelGI:
	var box := room_box(layout, id).grow(0.45)
	var gi := VoxelGI.new()
	gi.name = "GI_" + id
	gi.size = box.size
	gi.subdiv = VoxelGI.SUBDIV_128
	gi.position = box.get_center()
	return gi


func apply() -> void:
	var level: int = SettingsManager.get_value("gi")
	for gi: VoxelGI in _volumes:
		gi.visible = level >= 1
	for probe: ReflectionProbe in _probes:
		probe.visible = int(SettingsManager.get_value("reflections")) >= 1


## The probes keep one picture; it is taken again when the light of the house has changed for good.
func refresh() -> void:
	for probe: ReflectionProbe in _probes:
		probe.update_mode = ReflectionProbe.UPDATE_ALWAYS
	await get_tree().process_frame
	for probe: ReflectionProbe in _probes:
		probe.update_mode = ReflectionProbe.UPDATE_ONCE
