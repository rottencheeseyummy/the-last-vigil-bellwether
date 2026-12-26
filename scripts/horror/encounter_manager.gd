class_name EncounterManager
extends Node
## Picks places for the Mourner to appear and stages the reusable encounter patterns.


## A patrol point the player cannot see, at a fair distance, reachable, preferably ahead of the player.
func pick_spawn(min_distance := 11.0, max_distance := 34.0) -> Vector3:
	var player := GameManager.player
	var best := Vector3.INF
	var best_score := -INF
	for p: Vector3 in GameManager.level.patrol_points:
		var d := p.distance_to(player.global_position)
		if d < min_distance or d > max_distance or absf(p.y - player.global_position.y) > 2.5:
			continue
		if player.can_see(p + Vector3.UP * 1.2) or not GameManager.level.is_walkable(p):
			continue
		var score := randf() * 8.0 - absf(d - 18.0) * 0.4
		if score > best_score:
			best_score = score
			best = p
	return best


func start_roaming() -> void:
	var where := pick_spawn()
	if where == Vector3.INF:
		return
	GameManager.ghost.begin_stalking(where)


## Type B: still at the end of a sight line, a little closer each time the player looks away.
func closer_when_unseen(points: Array[Vector3], max_time := 40.0, stop_distance := 5.0, stop_flag: StringName = &"") -> void:
	var ghost := GameManager.ghost
	var player := GameManager.player
	ghost.place(points[0], player.global_position, "stand_back" if points.size() < 3 else "observe")
	var index := 0
	var seen := false
	var time := 0.0
	var session := GameManager.session
	while time < max_time:
		await get_tree().physics_frame
		if session != GameManager.session:
			return
		if stop_flag != &"" and GameManager.flag(stop_flag):
			break
		if player.global_position.distance_to(ghost.global_position) < stop_distance:
			break
		time += get_physics_process_delta_time()
		var visible_now := player.can_see(ghost.head_position())
		if visible_now and not seen:
			seen = true
			AudioManager.play_at("ghost_presence", ghost.global_position, -12.0, 40.0)
			AudioManager.set_threat(0.35 + 0.15 * index)
		elif not visible_now and seen:
			seen = false
			index += 1
			if index >= points.size():
				break
			ghost.place(points[index], player.global_position, "observe" if index < points.size() - 1 else "reach")
	await ghost.vanish()
	AudioManager.set_threat(0.0)


## A figure that is there for a moment and is gone when the player gets near or looks for long enough.
func glimpse(where: Vector3, animation := "observe", max_time := 14.0, leave_distance := 8.0, linger := 1.6) -> void:
	var ghost := GameManager.ghost
	var player := GameManager.player
	ghost.place(where, player.global_position, animation)
	var time := 0.0
	var seen_for := 0.0
	var session := GameManager.session
	while time < max_time and seen_for < linger:
		await get_tree().physics_frame
		if session != GameManager.session:
			return
		var d := get_physics_process_delta_time()
		time += d
		if player.can_see(ghost.head_position()):
			seen_for += d
		if player.global_position.distance_to(where) < leave_distance:
			break
	ghost.vanish()
