class_name Jumpscares
## The close encounters. Timing comes from the animation; every path gives the view back.

const HIT := 0.55


static func _wait(node: Node, t: float) -> void:
	await node.get_tree().create_timer(t, false).timeout


static func _active(session: int, player: Variant, ghost: Variant) -> bool:
	return session == GameManager.session and is_instance_valid(player) and is_instance_valid(ghost) \
		and player.is_inside_tree() and ghost.is_inside_tree()


## A free place in front of the player, or the nearest one that is not inside a wall.
static func _front(player: Player, distance: float) -> Vector3:
	var level := GameManager.level
	var forward := -player.global_basis.z
	for angle: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.7, -1.7, PI]:
		var dir := forward.rotated(Vector3.UP, angle)
		var p := player.global_position + dir * distance
		if level.clear_line(player.eye_position(), p + Vector3.UP * 1.5):
			return p
	return player.global_position + forward * distance


## She has reached the caretaker. She bends down to eye level and hands it over.
static func caught(player: Player, ghost: MournerController, hud: GameHUD) -> void:
	var session := GameManager.session
	AudioManager.hush(2.6, 45.0, 0.05)
	AudioManager.music("", 0.1)
	var where := _front(player, 0.62)
	ghost.place(where, player.global_position, "jumpscare")
	ghost.global_position = Vector3(where.x, player.global_position.y, where.z)
	ghost.reset_physics_interpolation()
	ghost.expression({"brow_grief": 0.6, "mouth_distort": 0.4})
	AudioManager.play("scare_caught", 1.0)
	player.guide_view(ghost.global_position + Vector3.UP * 1.62, 4.0, &"caught")
	var light := _face_light(ghost, player)
	await _wait(ghost, HIT)
	if not _active(session, player, ghost): return
	ghost.expression({"face_scare": 1.0, "lids_wide": 1.0, "mouth_extreme": 0.0})
	player.shake(1.0)
	_lunge(player, ghost)
	await _wait(ghost, maxf(ghost.animation_length("jumpscare") - HIT - 0.45, 0.8))
	if not _active(session, player, ghost) or not is_instance_valid(hud): return
	await hud.fade_out(0.35)
	if _active(session, player, ghost) and is_instance_valid(light):
		light.queue_free()


## Closes the last half metre until the face fills the view, whatever the pose of the body.
static func _lunge(player: Player, ghost: MournerController) -> void:
	var gap := player.eye_position() - ghost.head_position()
	gap.y = 0.0
	var step := gap.normalized() * maxf(gap.length() - 0.46, 0.0)
	var t := ghost.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	t.tween_property(ghost, "global_position", ghost.global_position + step, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(ghost, "face_lock", 0.85, 0.16)
	t.tween_callback(func() -> void: player.guide_view(ghost.head_position() + Vector3.UP * 0.02, 9.0, &"caught"))


## Weak light that belongs to nobody; without it the face would be lost in the dark.
static func _face_light(ghost: MournerController, player: Player) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.omni_range = 1.9
	light.light_energy = 0.16
	light.light_color = Color(0.86, 0.9, 1.0)
	light.shadow_enabled = true
	ghost.get_parent().add_child(light)
	light.global_position = player.eye_position() + Vector3(0.28, -0.42, 0) + (ghost.global_position - player.global_position).normalized() * 0.12
	return light


## Reflection scare: the glass shows somebody standing behind the caretaker. Nobody is there.
static func reflection(mirror_position: Vector3) -> void:
	var player := GameManager.player
	var ghost := GameManager.ghost
	AudioManager.hush(4.0)
	var behind := player.global_position + (player.global_position - mirror_position).normalized() * 1.7
	behind.y = player.global_position.y
	# She is rendered only by the mirror's own camera (layer 11), so turning round shows an empty room.
	ghost.place(behind, mirror_position, "observe")
	_set_layers(ghost, 1 << 10)
	ghost.harmless = true
	AudioManager.play_at("ghost_breath_near", player.eye_position() + player.global_basis.z * 0.5, -6.0, 5.0)
	var time := 0.0
	var session := GameManager.session
	while time < 5.0 and player.can_see(mirror_position):
		await player.get_tree().physics_frame
		if not _active(session, player, ghost):
			return
		time += player.get_physics_process_delta_time()
		if time > 1.6:
			ghost.play_animation("reach")
	AudioManager.play("scare_reflection", -3.0)
	player.shake(0.3)
	ghost.vanish(0.15)
	await _wait(player, 0.4)
	if not _active(session, player, ghost): return
	_set_layers(ghost, 1)


static func _set_layers(ghost: Node, layers: int) -> void:
	for node: Node in ghost.find_children("*", "VisualInstance3D", true, false):
		(node as VisualInstance3D).layers = layers


## She comes out of the dark of the corridor and stops within arm's reach. Then the light returns.
static func corridor_rush(from: Vector3) -> void:
	var player := GameManager.player
	var ghost := GameManager.ghost
	var session := GameManager.session
	var source := HorrorEventDirector.active_id
	if source == &"": source = &"corridor_rush"
	GameManager.lock(source)
	ghost.harmless = true
	ghost.place(from, player.global_position, "walk_disturbed")
	player.guide_view(from + Vector3.UP * 1.9, 1.4, source)
	await _wait(player, 0.9)
	if not _active(session, player, ghost): return
	AudioManager.play("scare_corridor", 0.0)
	ghost.play_animation("approach_sudden", 0.1)
	ghost.expression({"jaw_open": 0.9, "lids_wide": 1.0, "mouth_distort": 0.8})
	var target := _front(player, 1.0)
	target.y = ghost.global_position.y
	ghost.hold_cloth(true)
	var t := ghost.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	t.tween_property(ghost, "global_position", target, 0.85).set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_IN)
	await t.finished
	if is_instance_valid(ghost): ghost.hold_cloth(false)
	if not _active(session, player, ghost): return
	player.guide_view(ghost.head_position(), 3.0, source)
	player.shake(0.8)
	ghost.play_animation("head_tilt", 0.15)
	await _wait(player, 1.5)
	if not _active(session, player, ghost): return
	ghost.expression({})
	ghost.vanish(0.25, "ghost_disappear")
	player.release_view(source)
	GameManager.unlock(source)
