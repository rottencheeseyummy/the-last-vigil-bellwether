extends Node
## Walks a body of the player's size through everything it can reach and reports places outside the rooms,
## and holes in the floor. All doors are removed, the street door too.
##   godot --headless --path . res://tests/leak_test.tscn -- --test --slot=leak
const STEP := 0.3
const CLIMB := 0.4


func _ready() -> void:
	_run.call_deferred()


func _run() -> void:
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	InventoryManager.reset()
	GameManager._enter(1)
	while not NightManager.running or GameManager.is_locked_by(&"loading"): await get_tree().process_frame
	var level := GameManager.level
	for id: String in level.doors:
		(level.doors[id] as Node).queue_free()
	GameManager.player.collision_layer = 0
	for i in 5: await get_tree().physics_frame
	var space := level.get_world_3d().direct_space_state
	var ball := SphereShape3D.new()
	ball.radius = 0.27
	var sweep := PhysicsShapeQueryParameters3D.new()
	sweep.shape = ball
	sweep.collision_mask = 1
	var start := level.anchor("start")
	var open: Array[Vector3] = [start]
	var seen := {}
	var leaks: Array[Vector3] = []
	var holes := 0
	var gaps := {}
	var rooms := {}
	seen[Vector3i((start / STEP).round())] = true
	while not open.is_empty() and seen.size() < 60000:
		var p: Vector3 = open.pop_back()
		var room := StringName(level.room_at(p + Vector3.UP * 0.5))
		rooms[room] = int(rooms.get(room, 0)) + 1
		if not _inside(level, p):
			leaks.append(p)
			continue
		for d: Vector3 in [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
			var blocked := false
			for h: float in [0.75, 1.3]:
				sweep.transform = Transform3D(Basis.IDENTITY, p + Vector3.UP * h)
				sweep.motion = d * STEP
				if space.cast_motion(sweep)[0] < 1.0: blocked = true
			if blocked: continue
			var q := p + d * STEP
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(q + Vector3.UP * CLIMB, q + Vector3.DOWN * 0.9, 1))
			if hit.is_empty():
				holes += 1
				var side := "%s z%.1f" % [room, q.z] if room != &"crypt" else String(room)
				gaps[side] = (gaps.get(side, AABB(q, Vector3.ZERO)) as AABB).expand(q)
				continue
			q.y = (hit["position"] as Vector3).y
			var key := Vector3i((q / STEP).round())
			if seen.has(key): continue
			seen[key] = true
			open.append(q)
	print("LEAKTEST %d places, rooms %s, %d outside, %d without floor" % [seen.size(), rooms, leaks.size(), holes])
	for side: String in gaps: print("LEAK no floor %s from %s to %s" % [side, gaps[side].position.snappedf(0.1), gaps[side].end.snappedf(0.1)])
	for p: Vector3 in leaks.slice(0, 20): print("LEAK outside at %s" % p.snappedf(0.1))
	print("RESULT ", "PASS" if leaks.is_empty() and holes == 0 else "FAIL")
	get_tree().quit(0 if leaks.is_empty() and holes == 0 else 1)


## In a room or in the thickness of the wall around one of the openings.
func _inside(level: BellwetherLevel, p: Vector3) -> bool:
	for id: String in level.layout["rooms"]:
		var r: Dictionary = level.layout["rooms"][id]
		if r.has("x") and p.x > r["x"][0] - 0.5 and p.x < r["x"][1] + 0.5 and p.z > r["z"][0] - 0.5 and p.z < r["z"][1] + 0.5: return true
	for id: String in level.layout["openings"]:
		var o: Dictionary = level.layout["openings"][id]
		if id == "D_ENTRANCE": continue
		if Vector2(p.x - o["pos"][0], p.z - o["pos"][2]).length() < float(o["w"]) * 0.5 + 0.6: return true
	var sealed: Dictionary = level.layout["rooms"]["sealed"]
	if Vector2(p.x - sealed["center"][0], p.z - sealed["center"][1]).length() < float(sealed["radius"]) + 0.9: return true
	return level.room_at(p + Vector3.UP * 0.5) != &""
