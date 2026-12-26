class_name MournerController
extends CharacterBody3D
## The Hollow Mourner. Navigation, perception, the state machine, animation and body language.

signal state_changed(state: State)
signal caught_player
signal disrupted_by_bell

enum State { DORMANT, HIDDEN, OBSERVING, DISTANT_APPEARANCE, STALKING, APPROACHING, HUNTING, SEARCHING,
	DISRUPTED, RETREATING, SCRIPTED_ENCOUNTER, SPECIAL_ATTACK, DISAPPEARING }

const CATCH_DISTANCE := 1.15
const ANIM_LOOPS := ["idle", "breathe_slow", "observe", "walk_slow", "walk_disturbed", "look_player", "creep", "crawl", "stand_back", "glide", "kneel_mourn"]
const THREAT := {
	State.OBSERVING: 0.3, State.DISTANT_APPEARANCE: 0.35, State.STALKING: 0.4, State.APPROACHING: 0.75, State.HUNTING: 1.0,
	State.SEARCHING: 0.6, State.DISRUPTED: 0.5, State.SPECIAL_ATTACK: 1.0,
}

var state: State = State.DORMANT
var state_time := 0.0
var animation := ""
## Scripted encounters may switch off the ability to harm.
var harmless := false
var gaze := 0.0

var _model: Node3D
var _anim: AnimationPlayer
var _skeleton: Skeleton3D
var _head_bone := -1
var _eye_bones: Array[int] = []
var _face_meshes: Array[MeshInstance3D] = []
var _blend: Dictionary = {}
var _blend_target: Dictionary = {}
var _materials: Array[ShaderMaterial] = []
var _dissolve := 1.0
var _agent: NavigationAgent3D
var _shape: CollisionShape3D
var _springs: SpringBoneSimulator3D
var face_lock := 0.0
var _reach := SphereShape3D.new()
var _last_known := Vector3.INF
var _lost_for := 0.0
var _unseen_time := 0.0
var _roam_time := 0.0
var _search_points: Array[Vector3] = []
var _telegraph := 0.0
var _step_distance := 0.0
var _breath: Node
var _presence: Node
var _blink := 3.0
var _door_wait := 0.0
var _stuck := 0.0
var _speed := 0.0
var _look_weight := 0.0
var _resistance := 0.0
var _fade_tween: Tween


func _ready() -> void:
	add_to_group(&"mourner")
	collision_layer = 1 << 2
	collision_mask = 1
	_reach.radius = 0.12  # A centre ray alone fits through the gap between double doors.
	_shape = CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.3
	capsule.height = 1.95
	_shape.shape = capsule
	_shape.position.y = 1.0
	add_child(_shape)
	floor_max_angle = deg_to_rad(50.0)
	floor_snap_length = 0.4
	_agent = NavigationAgent3D.new()
	_agent.path_desired_distance = 0.45
	_agent.target_desired_distance = 0.6
	_agent.path_max_distance = 2.0
	_agent.radius = 0.35
	add_child(_agent)
	_build_model()
	_set_present(false)


func _build_model() -> void:
	_model = Assets.prop("mourner")
	add_child(_model)
	if Assets.scene("mourner") == null:
		(_model.get_child(0) as MeshInstance3D).scale = Vector3(2.0, 11.0, 2.0)
		_model.get_child(0).position.y = 1.1
	# Characters face +Z in their files; the controller looks along -Z.
	_model.rotation.y = PI
	_anim = Assets.find_animation_player(_model)
	if _anim:
		for a: String in ANIM_LOOPS:
			if _anim.has_animation(a):
				_anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
		_anim.playback_default_blend_time = 0.35
		_anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
	for s: Node in _model.find_children("*", "Skeleton3D", true, false):
		_skeleton = s as Skeleton3D
	if _skeleton:
		_head_bone = _skeleton.find_bone("head")
		for b: String in ["eye_l", "eye_r"]:
			if _skeleton.find_bone(b) >= 0:
				_eye_bones.append(_skeleton.find_bone(b))
		_springs = MournerCloth.attach(_skeleton)
		var look := MournerLook.new()
		look.controller = self
		_skeleton.add_child(look)
	for node: Node in _model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh.get_blend_shape_count() > 0:
			_face_meshes.append(mesh)
		for i in mesh.get_surface_override_material_count():
			var mat := mesh.get_active_material(i)
			if mat is ShaderMaterial:
				if not _materials.has(mat):
					_materials.append(mat)


# --- placement ---------------------------------------------------------------------

func is_free() -> bool:
	return state == State.DORMANT or state == State.HIDDEN


func is_threat() -> bool:
	return state in [State.STALKING, State.APPROACHING, State.HUNTING, State.SEARCHING, State.SPECIAL_ATTACK]


func is_present() -> bool:
	return visible


func head_position() -> Vector3:
	if _skeleton and _head_bone >= 0:
		return _skeleton.to_global(_skeleton.get_bone_global_pose(_head_bone).origin)
	return global_position + Vector3.UP * 2.0


func _set_present(value: bool) -> void:
	visible = value
	_shape.disabled = not value
	set_physics_process(true)
	if value and _presence == null:
		_presence = AudioManager.loop_on("ghost_presence", self, -14.0, 14.0)
		_breath = AudioManager.loop_on("ghost_breath_near", self, -7.0, 6.0)
		if _breath:
			(_breath as Node3D).position.y = 2.0
	elif not value:
		AudioManager.stop_loop(_presence, 0.3)
		AudioManager.stop_loop(_breath, 0.2)
		_presence = null
		_breath = null


## Puts her somewhere for a scripted moment. Never inside a wall: the point is snapped to the walkable floor.
## A dash that stops dead throws hair and veil over her face. The springs are held during it and let go afterwards.
func hold_cloth(held: bool) -> void:
	if not _springs:
		return
	if held:
		_springs.influence = 0.0
		return
	_springs.reset()
	create_tween().tween_property(_springs, "influence", 1.0, 0.7)


func place(where: Vector3, look_at_point: Vector3, anim := "observe", fade := 0.0) -> void:
	global_position = GameManager.level.snap_to_floor(where)
	velocity = Vector3.ZERO
	face(look_at_point, 1.0)
	reset_physics_interpolation()
	_set_present(true)
	_set_dissolve(0.0 if fade > 0.0 else 1.0)
	if fade > 0.0:
		fade_to(1.0, fade)
	_enter(State.SCRIPTED_ENCOUNTER if state != State.DISTANT_APPEARANCE else state)
	face_lock = 0.0
	play_animation(anim, 0.0)
	if _springs:
		_springs.reset()  # Otherwise the cloth trails behind her all the way from the last place.


func face(point: Vector3, weight := 1.0) -> void:
	var dir := point - global_position
	dir.y = 0.0
	if dir.length_squared() < 0.001:
		return
	rotation.y = lerp_angle(rotation.y, atan2(-dir.x, -dir.z), weight)


func vanish(fade := 0.7, sound := "") -> void:
	if not visible:
		_enter(State.DORMANT)
		return
	_enter(State.DISAPPEARING)
	if sound != "":
		AudioManager.play_at(sound, global_position + Vector3.UP, -3.0)
	if GameManager.player.can_see(head_position()):
		play_animation("disappear")
	fade_to(0.0, fade)
	await get_tree().create_timer(fade + 0.05, false).timeout
	if state == State.DISAPPEARING:
		_set_present(false)
		_enter(State.DORMANT)


func fade_to(value: float, time: float) -> void:
	if _fade_tween:
		_fade_tween.kill()
	_fade_tween = create_tween()
	_fade_tween.tween_method(_set_dissolve, _dissolve, value, time)


## 1 = fully there.
func _set_dissolve(value: float) -> void:
	_dissolve = value
	for mat: ShaderMaterial in _materials:
		mat.set_shader_parameter("dissolve", 1.0 - value)


# --- states ---------------------------------------------------------------------------

func _enter(next: State) -> void:
	if state == next:
		state_time = 0.0
		return
	state = next
	state_time = 0.0
	_telegraph = 0.0
	state_changed.emit(next)
	AudioManager.set_threat(float(THREAT.get(next, 0.0)))
	match next:
		State.HUNTING:
			AudioManager.play_at("ghost_hunt_start", head_position(), 2.0, 45.0)
			AudioManager.music("mus_chase", 0.8, -5.0)
		State.STALKING:
			AudioManager.music("mus_stalk", 4.0, -8.0)
		State.SEARCHING:
			AudioManager.music("mus_tension", 3.0, -8.0)
		State.DORMANT, State.HIDDEN:
			harmless = false
			if NightManager.running and NightManager.definition:
				AudioManager.music(NightManager.definition.music, 6.0, -9.0)


func begin_stalking(where: Vector3) -> void:
	place(where, GameManager.player.global_position, "breathe_slow", 1.2)
	_roam_time = 0.0
	_resistance = 0.0
	_last_known = GameManager.player.global_position
	_enter(State.STALKING)


func begin_approach() -> void:
	if not visible:
		return
	_enter(State.APPROACHING)


func begin_hunt() -> void:
	if not visible or state == State.HUNTING:
		return
	_last_known = GameManager.player.global_position
	_lost_for = 0.0
	_enter(State.SPECIAL_ATTACK)
	_telegraph = 1.4
	play_animation("attack_prepare")


## The bell. Works less each time during one encounter.
func disrupt(strength := 1.0) -> bool:
	if not visible or state in [State.DISAPPEARING, State.DISRUPTED]:
		return false
	disrupted_by_bell.emit()
	if state == State.SCRIPTED_ENCOUNTER:
		return true
	_resistance += 1.0
	_enter(State.DISRUPTED)
	play_animation("disrupted", 0.1)
	AudioManager.play_at("ghost_disrupted", head_position(), 1.0, 40.0)
	state_time = -maxf(1.5, 4.5 * strength / _resistance)
	return true


func retreat() -> void:
	if visible:
		_enter(State.RETREATING)
		play_animation("retreat")


func _physics_process(delta: float) -> void:
	_update_face(delta)
	if not visible or not is_instance_valid(GameManager.player):
		return
	state_time += delta
	var player := GameManager.player
	var def := NightManager.definition
	var sees := can_see_player()
	var distance := global_position.distance_to(player.global_position)
	_speed = 0.0
	match state:
		State.OBSERVING, State.DISTANT_APPEARANCE:
			face(player.global_position, delta * 1.2)
			if state_time > 9.0 or distance < 6.0:
				_enter(State.STALKING if def.roaming else State.RETREATING)
		State.STALKING:
			_stalk(delta, player, def, distance, sees)
		State.APPROACHING:
			if player.is_hiding() and not player.hidden_while_seen:
				_begin_search()
				return
			play_animation("creep" if distance < 5.0 else "walk_slow")
			_walk_to(player.global_position, def.stalk_speed * 1.25, delta)
			if distance < CATCH_DISTANCE + 0.25 and _catch():
				return
			if state_time > 14.0:
				if def.can_hunt and sees:
					begin_hunt()
				else:
					retreat()
		State.SPECIAL_ATTACK:
			face(player.global_position, delta * 6.0)
			_telegraph -= delta
			if _telegraph <= 0.0:
				_enter(State.HUNTING)
		State.HUNTING:
			_hunt(delta, player, def, distance, sees)
		State.SEARCHING:
			_search(delta, def, sees)
		State.DISRUPTED:
			if state_time >= 0.0:
				if _resistance >= 3.0 or not def.can_hunt:
					retreat()
				elif sees and distance < def.sight_range:
					begin_hunt()
				else:
					_begin_search()
		State.RETREATING:
			if state_time > 1.6 or not player.can_see(head_position()) and state_time > 0.4:
				vanish(0.9, "ghost_disappear")
	if state in [State.APPROACHING, State.HUNTING, State.SEARCHING, State.STALKING]:
		_smoke_and_light(player, delta)
	velocity.y = -2.0 if is_on_floor() else velocity.y - 9.8 * delta
	if _speed <= 0.0:
		velocity.x = move_toward(velocity.x, 0.0, delta * 9.0)
		velocity.z = move_toward(velocity.z, 0.0, delta * 9.0)
	move_and_slide()
	_steps(delta)


func _stalk(delta: float, player: Player, def: NightDefinition, distance: float, sees: bool) -> void:
	_roam_time += delta
	var watched := player.can_see(head_position())
	if watched:
		_unseen_time = 0.0
		gaze += delta
		# Being looked at pins her in place; holding the look for long provokes her.
		face(player.global_position, delta * 0.8)
		play_animation("observe" if distance > 7.0 else "head_tilt")
		if gaze > 4.5 * def.patience or distance < 4.0:
			gaze = 0.0
			if def.can_hunt:
				begin_hunt()
			else:
				retreat()
	else:
		gaze = maxf(0.0, gaze - delta * 0.5)
		_unseen_time += delta
		if _unseen_time > 0.6 and distance > 5.0:
			play_animation("walk_disturbed" if NightManager.current_night >= 5 else "walk_slow")
			_walk_to(player.global_position, def.stalk_speed, delta)
		else:
			play_animation("breathe_slow")
			if _unseen_time > 5.0 and distance <= 5.5:
				_enter(State.APPROACHING)
	if sees or player.noise_radius() * def.hearing > distance:
		_last_known = player.global_position
	if _roam_time > 65.0:
		retreat()


func _hunt(delta: float, player: Player, def: NightDefinition, distance: float, sees: bool) -> void:
	if player.is_hiding():
		if player.hidden_while_seen:
			if distance < 1.9 and _catch():
				return
		elif not sees:
			_begin_search()
			return
	if sees or player.noise_radius() * def.hearing > distance:
		_last_known = player.global_position
		_lost_for = 0.0
	else:
		_lost_for += delta
	play_animation("approach_sudden" if distance < 3.0 and _anim and _anim.has_animation("approach_sudden") and def.number >= 6 else "walk_disturbed")
	_walk_to(_last_known, def.hunt_speed * (1.0 + 0.04 * NightManager.burden), delta)
	if distance < CATCH_DISTANCE and not player.is_hiding():
		_catch()
	elif _lost_for > 3.5 and global_position.distance_to(_last_known) < 1.6 or _lost_for > 9.0:
		_begin_search()
	elif state_time > 48.0:
		retreat()


func _begin_search() -> void:
	_search_points.clear()
	var points := GameManager.level.patrol_points.duplicate()
	points.sort_custom(func(a: Vector3, b: Vector3) -> bool:
		return a.distance_squared_to(global_position) < b.distance_squared_to(global_position))
	for i in mini(3, points.size()):
		_search_points.append(points[i])
	_enter(State.SEARCHING)


func _search(delta: float, def: NightDefinition, sees: bool) -> void:
	if sees and state_time > 1.2:
		begin_hunt()
		return
	if _search_points.is_empty() or state_time > 22.0:
		retreat()
		return
	play_animation("creep")
	_walk_to(_search_points[0], def.stalk_speed * 1.5, delta)
	if global_position.distance_to(_search_points[0]) < 1.3:
		play_animation("head_tilt")
		_search_points.pop_front()


## Censer smoke is a refuge for a while, but it wears off on her. The lantern draws her attention.
func _smoke_and_light(player: Player, delta: float) -> void:
	if RelicField.smoke_at(global_position) > 0.3:
		_speed *= 0.25
		velocity.x *= 0.25
		velocity.z *= 0.25
		_resistance += delta * 0.25
		if state in [State.HUNTING, State.APPROACHING] and state_time > 3.0:
			retreat()
	if RelicField.lantern_at(global_position) > 0.3 and state == State.STALKING:
		gaze += delta * 0.6
	elif state == State.HUNTING and RelicField.smoke_at(player.global_position) > 0.6:
		_lost_for += delta * 1.5


func _walk_to(target: Vector3, speed: float, delta: float) -> void:
	if _door_wait > 0.0:
		_door_wait -= delta
		return
	if Engine.get_physics_frames() % 8 == 0 or _agent.target_position.distance_to(target) > 1.5:
		_agent.target_position = target
	if _agent.is_navigation_finished():
		return
	var next := _agent.get_next_path_position()
	var dir := next - global_position
	dir.y = 0.0
	if dir.length() < 0.05:
		return
	dir = dir.normalized()
	if _handle_door(dir):
		return
	_speed = speed
	velocity.x = lerpf(velocity.x, dir.x * speed, 1.0 - exp(-delta * 5.0))
	velocity.z = lerpf(velocity.z, dir.z * speed, 1.0 - exp(-delta * 5.0))
	face(global_position + dir, 1.0 - exp(-delta * 5.0))
	_stuck = _stuck + delta if get_real_velocity().length() < speed * 0.15 else 0.0
	if _stuck > 2.5:
		_stuck = 0.0
		retreat()


func _handle_door(dir: Vector3) -> bool:
	for door: Door in get_tree().get_nodes_in_group(&"doors"):
		if door.is_open or door.global_position.distance_to(global_position) > 1.7:
			continue
		if dir.dot((door.global_position - global_position).normalized()) < 0.2:
			continue
		velocity = Vector3.ZERO
		if door.is_sealed():
			_door_wait = 2.2
			door.pound()
			play_animation("reach")
			if door.strain(9.0):
				door.open(global_position, 0.5)
		elif door.locked:
			retreat()
		else:
			_door_wait = 1.1
			door.open(global_position, 1.0)
		return true
	return false


func can_see_player() -> bool:
	var player := GameManager.player
	if player.is_hiding() or player.is_caught:
		return false
	var eye := head_position()
	var to := player.eye_position() - eye
	var reach := NightManager.definition.sight_range
	if player.is_crouching: reach *= 0.6
	if not player.flashlight_on and RelicField.lantern_strength <= 0.0: reach *= 0.75
	if to.length() > reach:
		return false
	if to.length() > 2.0 and (-global_basis.z).dot(to.normalized()) < 0.17:
		return false
	return GameManager.level.clear_line(eye, player.eye_position())


func _catch() -> bool:
	var player := GameManager.player
	if harmless or player.is_caught or not GameManager.has_control():
		return false
	if player.is_hiding() and not player.hidden_while_seen:
		return false
	# Sweep between bodies, independent of gaze, camera interpolation and door prompts.
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _reach
	query.collision_mask = 1
	query.transform = Transform3D(Basis.IDENTITY, global_position + Vector3.UP)
	var space := get_world_3d().direct_space_state
	if not space.intersect_shape(query, 1).is_empty():
		return false
	query.motion = player.global_position + Vector3.UP * (0.6 if player.is_crouching else 1.0) - query.transform.origin
	if not query.motion.is_zero_approx() and space.cast_motion(query)[0] < 1.0:
		return false
	_enter(State.SCRIPTED_ENCOUNTER)
	velocity = Vector3.ZERO
	caught_player.emit()
	return true


func _steps(delta: float) -> void:
	var flat := Vector2(velocity.x, velocity.z).length()
	if flat < 0.15:
		return
	_step_distance += flat * delta
	if _step_distance > 0.95:
		_step_distance = 0.0
		AudioManager.play_at("ghost_step_*", global_position, -4.0, 22.0)
		if randf() < 0.3:
			AudioManager.play_at("ghost_cloth_*", global_position + Vector3.UP, -8.0, 14.0)
		if randf() < 0.08:
			AudioManager.play_at("ghost_throat_*", head_position(), -4.0, 18.0)


# --- animation and face ---------------------------------------------------------------------

func play_animation(anim: String, blend := 0.35) -> void:
	if animation == anim and (_anim == null or _anim.is_playing()):
		return
	animation = anim
	if _anim and _anim.has_animation(anim):
		_anim.play(anim, blend)


func animation_length(anim: String) -> float:
	return _anim.get_animation(anim).length if _anim and _anim.has_animation(anim) else 1.5


## Expression targets by blend shape name; they ease in, so the face never snaps unless speed is high.
func expression(targets: Dictionary) -> void:
	_blend_target = targets


func _update_face(delta: float) -> void:
	if _face_meshes.is_empty() or not visible:
		return
	_blink -= delta
	var lid := 0.0
	if _blink < 0.0:
		lid = sin(clampf(-_blink / 0.55, 0.0, 1.0) * PI)  # a slow, deliberate blink
		if _blink < -0.55:
			_blink = randf_range(5.0, 14.0)
	var targets := {"mouth_distort": 0.0, "jaw_open": 0.0, "brow_grief": 0.35}
	match state:
		State.OBSERVING, State.STALKING, State.DISTANT_APPEARANCE:
			targets = {"brow_grief": 0.5, "mouth_smile_wrong": clampf(gaze * 0.25, 0.0, 0.7)}
		State.APPROACHING, State.SEARCHING:
			targets = {"mouth_distort": 0.5, "jaw_open": 0.25, "lids_wide": 0.3}
		State.HUNTING, State.SPECIAL_ATTACK:
			targets = {"mouth_distort": 0.7, "jaw_open": 0.65, "lids_wide": 0.8}
		State.DISRUPTED:
			targets = {"mouth_distort": 1.0, "brow_grief": 1.0, "jaw_offset": 0.6}
	targets.merge(_blend_target, true)
	for mesh: MeshInstance3D in _face_meshes:
		for i in mesh.get_blend_shape_count():
			var shape := String((mesh.mesh as ArrayMesh).get_blend_shape_name(i))
			var goal := float(targets.get(shape, 0.0))
			if shape.begins_with("blink"):
				goal = maxf(goal, lid)
				mesh.set_blend_shape_value(i, goal)
				continue
			if shape == "face_twitch":
				goal = 1.0 if randf() < delta * 0.4 else 0.0
			var key := "%s/%d" % [mesh.name, i]
			_blend[key] = lerpf(float(_blend.get(key, 0.0)), goal, 1.0 - exp(-delta * 7.0))
			mesh.set_blend_shape_value(i, _blend[key])


## Used by the look-at modifier: how much head and eyes follow the player right now.
func look_strength() -> Vector2:
	match state:
		State.DORMANT, State.HIDDEN, State.DISAPPEARING, State.DISRUPTED:
			return Vector2.ZERO
		State.STALKING, State.OBSERVING, State.DISTANT_APPEARANCE:
			return Vector2(0.55 if state_time > 1.5 else 0.0, 1.0)  # the eyes find the player before the head does
		State.SCRIPTED_ENCOUNTER:
			if animation in ["stand_back", "kneel_mourn", "jumpscare", "release", "crawl"]:
				return Vector2(0.0, 1.0 if animation == "jumpscare" else 0.0)
			return Vector2(clampf((state_time - 1.4) * 0.5, 0.0, 0.8), 1.0)
	return Vector2(0.8, 1.0)
