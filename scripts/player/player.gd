class_name Player
extends CharacterBody3D
## First-person caretaker: movement, camera feel, interaction, flashlight, hiding, noise.

signal prompt_changed(text: String, hold_ratio: float, quiet: bool)
signal stamina_changed(value: float)
signal room_changed(room: StringName)

const WALK := 2.35
const SLOW := 1.15
const SPRINT := 4.3
const CROUCH := 1.25
const EYE := 1.62
const EYE_CROUCH := 0.95
const REACH := 2.3

var camera: Camera3D
var hands: PlayerHands
var relics: RelicManager
var room: StringName = &""
var safe_position := Vector3.ZERO
var stamina := 1.0
var exhausted := false
var is_crouching := false
var flashlight_on := false
var has_flashlight := false
var is_caught := false
var hidden_while_seen := false
var focus: Interactable

var _pitch := 0.0
var _head: Node3D
var _shape: CollisionShape3D
var _capsule: CapsuleShape3D
var _ray: RayCast3D
var _ceiling: ShapeCast3D
var _flash: SpotLight3D
var _flash_iris := 1.0
var _flash_strength := 1.0
var _flash_bounce: OmniLight3D
var _bob_phase := 0.0
var _bob_amount := 0.0
var _step_side := 1.0
var _sway := Vector2.ZERO
var _lean := 0.0
var _breath_phase := 0.0
var _eye_height := EYE
var _head_offset := Vector3(0, EYE, 0)
var _shake := 0.0
var _hiding: HidingSpot
var _focus_target := Vector3.INF
var _focus_owner: StringName
var _focus_weight := 0.0
var _focus_strength := 0.0
var _safe_timer := 0.0
var _breath_calm: AudioStreamPlayer
var _breath_scared: AudioStreamPlayer
var _heart: AudioStreamPlayer
var _last_velocity := Vector3.ZERO
var _was_on_floor := true
var _sprint_toggle := false


func _ready() -> void:
	add_to_group(&"player")
	collision_layer = 1 << 1
	collision_mask = 1
	floor_max_angle = deg_to_rad(48.0)
	floor_snap_length = 0.35
	_shape = CollisionShape3D.new()
	_capsule = CapsuleShape3D.new()
	_capsule.radius = 0.29
	_capsule.height = 1.72
	_shape.shape = _capsule
	_shape.position.y = 0.86
	add_child(_shape)
	_head = Node3D.new()
	# The view is placed every rendered frame from the interpolated body position and the raw mouse
	# angle, so looking around never waits for a physics tick.
	_head.top_level = true
	_head.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_head)
	camera = Camera3D.new()
	camera.fov = SettingsManager.get_value("fov")
	camera.near = 0.03
	camera.far = 140.0
	camera.cull_mask = 0xFFFFF & ~Mirror.REFLECTION_ONLY
	camera.current = true
	_head.add_child(camera)
	var attributes := CameraAttributesPractical.new()
	attributes.auto_exposure_enabled = true
	attributes.auto_exposure_min_sensitivity = 60.0
	attributes.auto_exposure_max_sensitivity = 420.0
	attributes.auto_exposure_speed = 0.35
	attributes.auto_exposure_scale = 0.32
	camera.attributes = attributes
	_ray = RayCast3D.new()
	_ray.target_position = Vector3(0, 0, -REACH)
	_ray.collision_mask = 1 | (1 << 3)
	_ray.collide_with_areas = true
	_ray.add_exception(self)
	camera.add_child(_ray)
	_ceiling = ShapeCast3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 0.25
	_ceiling.shape = ball
	_ceiling.position.y = 0.9
	_ceiling.target_position = Vector3(0, 0.62, 0)
	_ceiling.collision_mask = 1
	_ceiling.add_exception(self)
	add_child(_ceiling)
	hands = PlayerHands.new()
	camera.add_child(hands)
	relics = RelicManager.new()
	relics.player = self
	add_child(relics)
	_build_flashlight()
	_breath_calm = _breath("player_breath_calm")
	_breath_scared = _breath("player_breath_scared")
	_heart = _breath("heartbeat")
	SettingsManager.changed.connect(func() -> void: camera.fov = SettingsManager.get_value("fov"))


func _build_flashlight() -> void:
	_flash = SpotLight3D.new()
	_flash.spot_range = 17.0
	_flash.spot_angle = 27.0
	_flash.spot_angle_attenuation = 1.4
	_flash.spot_attenuation = 1.1
	_flash.light_energy = 5.0
	_flash.light_color = Color(1.0, 0.93, 0.8)
	_flash.shadow_enabled = true
	_flash.light_cull_mask = 0xFFFFF & ~Mirror.HANDS_LAYER
	_flash.shadow_bias = 0.03
	_flash.light_volumetric_fog_energy = 0.6
	_flash.position = Vector3(0.22, -0.2, -0.1)
	_flash.visible = false
	camera.add_child(_flash)
	# A soft fill standing in for light that returns from the surface in front.
	_flash_bounce = OmniLight3D.new()
	_flash_bounce.omni_range = 4.0
	_flash_bounce.light_energy = 0.12
	_flash_bounce.light_color = Color(1.0, 0.9, 0.76)
	_flash_bounce.light_cull_mask = 0xFFFFF & ~Mirror.HANDS_LAYER
	_flash_bounce.visible = false
	camera.add_child(_flash_bounce)


func _breath(id: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	var res := AudioManager.looping_stream(AudioManager.stream(id))
	p.stream = res
	p.bus = "SFX"
	p.volume_db = -60.0
	add_child(p)
	if res:
		p.play()
	return p


# --- queries -------------------------------------------------------------------------

func eye_position() -> Vector3:
	return camera.global_position


func speed() -> float:
	return Vector2(velocity.x, velocity.z).length()


func is_hiding() -> bool:
	return _hiding != null


func is_sprinting() -> bool:
	return speed() > WALK + 0.6


## How far away this movement can be heard.
func noise_radius() -> float:
	if is_hiding():
		return 0.6
	var s := speed()
	if s < 0.2: return 1.0
	if is_crouching or s < SLOW + 0.15: return 2.0
	return 13.0 if is_sprinting() else 6.0


func can_see(point: Vector3) -> bool:
	if camera == null or not camera.is_position_in_frustum(point):
		return false
	return camera.global_position.distance_to(point) < 0.5 or GameManager.level.clear_line(camera.global_position, point)


func surface() -> String:
	return GameManager.level.surface_at(global_position, room)


# --- input ----------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if not GameManager.has_control() or is_caught:
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var motion := event as InputEventMouseMotion
		var sens := float(SettingsManager.get_value("sensitivity")) * 0.0045
		var y := -motion.relative.y if not SettingsManager.get_value("invert_y") else motion.relative.y
		if is_hiding():
			sens *= 0.5
		rotate_y(-motion.relative.x * sens)
		_pitch = clampf(_pitch + y * sens, -1.45, 1.45)
		_sway += motion.relative * 0.00012
	elif event.is_action_pressed("flashlight") and has_flashlight and not is_hiding():
		toggle_flashlight()
	elif event.is_action_pressed("crouch"):
		if SettingsManager.get_value("toggle_crouch"):
			_set_crouch(not is_crouching)
		else:
			_set_crouch(true)
	elif event.is_action_released("crouch") and not SettingsManager.get_value("toggle_crouch"):
		_set_crouch(false)
	elif event.is_action_pressed("sprint") and SettingsManager.get_value("toggle_sprint"):
		_sprint_toggle = not _sprint_toggle
	elif event.is_action_pressed("interact") and is_hiding():
		_hiding.leave()
	elif event.is_action_pressed("interact") and focus and focus.hold_time <= 0.0:
		focus.trigger(self)


func toggle_flashlight(force: Variant = null) -> void:
	flashlight_on = not flashlight_on if force == null else bool(force)
	_flash.visible = flashlight_on
	_flash_bounce.visible = flashlight_on
	AudioManager.play("flashlight_click", -8.0)
	hands.set_flashlight(flashlight_on and not relics.is_equipped())


func set_flash_strength(value: float) -> void:
	_flash_strength = value
	_flash.light_energy = 5.0 * value * _flash_iris
	_flash_bounce.light_energy = 0.12 * value


## Eyes adapt to a pale face an arm's length away; without this it would be a white blot.
func _adapt_flash(delta: float) -> void:
	var ghost := GameManager.ghost
	var target := 1.0
	if flashlight_on and is_instance_valid(ghost) and ghost.is_present():
		target = clampf(eye_position().distance_to(ghost.head_position()) / 5.0, 0.07, 1.0)
	if not is_equal_approx(target, _flash_iris):
		_flash_iris = move_toward(_flash_iris, target, delta * 6.0)
		set_flash_strength(_flash_strength)


func _set_crouch(value: bool) -> void:
	if value == is_crouching:
		return
	if not value:
		_ceiling.force_shapecast_update()
		if _ceiling.is_colliding():
			return
	is_crouching = value
	AudioManager.play("crouch_cloth_*", -14.0)
	_capsule.height = 1.05 if value else 1.72
	_shape.position.y = _capsule.height / 2.0


# --- movement --------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	var control := GameManager.has_control() and not is_caught and not is_hiding()
	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back") if control else Vector2.ZERO
	var wish := (global_basis * Vector3(input.x, 0, input.y))
	wish.y = 0.0
	wish = wish.limit_length(1.0)
	var target := WALK
	var wants_sprint: bool = _sprint_toggle if SettingsManager.get_value("toggle_sprint") else Input.is_action_pressed("sprint")
	var sprinting := control and wants_sprint and input.y < -0.1 and not is_crouching and not exhausted
	if is_crouching: target = CROUCH
	elif Input.is_action_pressed("slow_walk"): target = SLOW
	elif sprinting: target = SPRINT
	if relics and relics.slows_player(): target = minf(target, SLOW)
	if input == Vector2.ZERO: _sprint_toggle = false
	var flat := Vector3(velocity.x, 0, velocity.z)
	var rate := 7.5 if wish.length() > 0.05 else 9.5
	if wish.length() > 0.05 and flat.dot(wish) < 0.0: rate = 12.0
	flat = flat.lerp(wish * target, 1.0 - exp(-delta * rate))
	velocity.x = flat.x
	velocity.z = flat.z
	velocity.y = velocity.y - 12.0 * delta if not is_on_floor() else -0.5
	if is_hiding():
		velocity = Vector3.ZERO
	else:
		move_and_slide()
	if is_on_floor() and not _was_on_floor and _last_velocity.y < -3.0:
		AudioManager.play("land_soft", -6.0)
		_shake = maxf(_shake, 0.15)
	_was_on_floor = is_on_floor()
	_last_velocity = velocity
	_update_stamina(delta, sprinting and speed() > WALK)
	_update_room(delta)
	_update_focus(delta, control)
	if is_on_floor() and speed() > 0.25:
		_advance_steps(delta)


func _update_stamina(delta: float, using: bool) -> void:
	var before := stamina
	var burden := 1.0 + 0.18 * NightManager.burden
	if using:
		stamina = maxf(0.0, stamina - delta / 6.5 * burden)
		if stamina <= 0.0: exhausted = true
	else:
		stamina = minf(1.0, stamina + delta / (9.0 * burden))
		if stamina > 0.35: exhausted = false
	if not is_equal_approx(before, stamina):
		stamina_changed.emit(stamina)


func _update_room(delta: float) -> void:
	var now := GameManager.level.room_at(global_position)
	if now != room and now != &"":
		room = now
		AudioManager.enter_room(room)
		room_changed.emit(room)
	_safe_timer += delta
	if _safe_timer > 1.0 and is_on_floor() and not is_hiding():
		_safe_timer = 0.0
		if not GameManager.ghost.is_threat() and GameManager.level.is_walkable(global_position):
			safe_position = global_position


func _advance_steps(delta: float) -> void:
	var stride := 1.55 if is_sprinting() else (0.95 if is_crouching else 1.35)
	var before := _bob_phase
	_bob_phase += speed() * delta / stride * PI
	if floorf(before / PI) != floorf(_bob_phase / PI):
		_step_side = -_step_side
		var volume := -16.0 if is_crouching else (-3.0 if is_sprinting() else -9.0)
		if speed() < SLOW + 0.1: volume = -19.0
		AudioManager.play_at("step_%s_*" % surface(), global_position + global_basis.x * 0.12 * _step_side, volume, 20.0, 0.07)


func _update_focus(delta: float, control: bool) -> void:
	var found: Interactable = null
	_place_head(global_position)
	camera.rotation.x = _pitch
	_ray.force_raycast_update()
	if control and _ray.is_colliding():
		found = _ray.get_collider() as Interactable
		if found and not found.can_interact(self):
			found = null
	if found != focus:
		if is_instance_valid(focus):
			focus.release_hold()
		focus = found
	if focus and focus.hold_time > 0.0:
		if Input.is_action_pressed("interact"):
			focus.hold(self, delta)
		else:
			focus.release_hold()
	if is_hiding():
		prompt_changed.emit("Leave", 0.0, false)
	elif is_instance_valid(focus) and focus.can_interact(self):
		prompt_changed.emit(focus.get_prompt(), focus.held_ratio(), focus.quiet)
	else:
		prompt_changed.emit("", 0.0, false)


# --- camera ------------------------------------------------------------------------------

func _process(delta: float) -> void:
	_adapt_flash(delta)
	var motion: float = 0.35 if SettingsManager.get_value("reduce_motion") else 1.0
	var threat := AudioManager.threat
	var moving := clampf(speed() / WALK, 0.0, 1.8) if is_on_floor() else 0.0
	_bob_amount = lerpf(_bob_amount, moving, 1.0 - exp(-delta * 6.0))
	_eye_height = lerpf(_eye_height, EYE_CROUCH if is_crouching else EYE, 1.0 - exp(-delta * 9.0))
	_breath_phase += delta * lerpf(1.3, 3.2, maxf(1.0 - stamina, threat * 0.8))
	var bob := Vector3(cos(_bob_phase) * 0.018, -absf(sin(_bob_phase)) * 0.034, 0) * _bob_amount * motion
	var breath := Vector3(0, sin(_breath_phase) * lerpf(0.0035, 0.011, maxf(1.0 - stamina, threat)), 0) * motion
	_head_offset = Vector3(0, _eye_height, 0) + bob + breath
	_place_head(get_global_transform_interpolated().origin)
	var local := global_basis.inverse() * velocity
	_lean = lerpf(_lean, -local.x * 0.0045, 1.0 - exp(-delta * 5.0))
	_shake = maxf(0.0, _shake - delta * 1.4)
	var tremble := (threat * 0.0022 + _shake * 0.03) * motion
	var t := Time.get_ticks_msec() * 0.001
	var noise := Vector2(sin(t * 23.0) + sin(t * 37.3), sin(t * 29.0) + sin(t * 41.7)) * 0.5 * tremble
	_sway = _sway.lerp(Vector2.ZERO, 1.0 - exp(-delta * 8.0))
	camera.rotation = Vector3(_pitch + noise.y + cos(_bob_phase * 2.0) * 0.0016 * _bob_amount * motion, noise.x, (_lean + cos(_bob_phase) * 0.0026 * _bob_amount) * motion)
	hands.sway(_sway, bob, delta)
	_update_view_focus(delta)
	_fade_voice(_breath_calm, clampf((1.0 - stamina) * 1.2, 0.0, 1.0) * (1.0 - threat), delta)
	_fade_voice(_breath_scared, clampf(threat * 1.2 - 0.3, 0.0, 1.0) * 0.8, delta)
	_fade_voice(_heart, clampf(threat - 0.35, 0.0, 1.0), delta)


func _place_head(origin: Vector3) -> void:
	_head.global_transform = Transform3D(Basis(Vector3.UP, rotation.y), origin + Basis(Vector3.UP, rotation.y) * _head_offset)


func _fade_voice(p: AudioStreamPlayer, amount: float, delta: float) -> void:
	p.volume_db = lerpf(p.volume_db, linear_to_db(maxf(amount, 0.001)) - 9.0, 1.0 - exp(-delta * 2.5))


func _update_view_focus(delta: float) -> void:
	_focus_weight = move_toward(_focus_weight, _focus_strength if _focus_target != Vector3.INF else 0.0, delta * 2.0)
	if _focus_weight <= 0.001 or _focus_target == Vector3.INF:
		return
	var dir := _focus_target - camera.global_position
	var yaw := atan2(-dir.x, -dir.z)
	var pitch := atan2(dir.y, Vector2(dir.x, dir.z).length())
	var w := 1.0 - exp(-delta * 6.0 * _focus_weight)
	rotation.y = lerp_angle(rotation.y, yaw, w)
	_pitch = lerpf(_pitch, clampf(pitch, -1.4, 1.4), w)


## Guides the view toward a point; release_view() or the director's cleanup ends it.
func guide_view(target: Vector3, strength := 1.0, source: StringName = &"story") -> void:
	_focus_owner = source
	_focus_target = target
	_focus_strength = strength


func release_view(source: StringName = &"story") -> void:
	if source != _focus_owner:
		return
	_focus_owner = &""
	_focus_target = Vector3.INF
	_focus_weight = 0.0


func shake(amount: float) -> void:
	_shake = maxf(_shake, amount)


func teleport(where: Vector3, yaw: float) -> void:
	velocity = Vector3.ZERO
	global_position = where
	rotation.y = yaw
	_pitch = 0.0
	reset_physics_interpolation()
	_place_head(where)
	safe_position = where


func enter_hiding(spot: HidingSpot) -> void:
	hidden_while_seen = GameManager.ghost.state in [MournerController.State.APPROACHING, MournerController.State.HUNTING] and GameManager.ghost.can_see_player()
	_hiding = spot
	_shape.disabled = true
	relics.stow()
	if flashlight_on:
		toggle_flashlight(false)


func force_exit_hiding() -> void:
	if _hiding:
		_hiding.vacate()
		exit_hiding()


func exit_hiding() -> void:
	_hiding = null
	_shape.disabled = false
	hidden_while_seen = false
