class_name Cinematic
extends Node3D
## Base for camera sequences. Always restores the player's camera, also when skipped or interrupted.

var cam: Camera3D
var skipped := false
var _bars: Array[ColorRect] = []


func _begin(host: Node) -> void:
	host.add_child(self)
	GameManager.lock(&"cinematic")
	cam = Camera3D.new()
	cam.fov = 48.0
	cam.near = 0.05
	cam.far = 260.0
	cam.cull_mask = 0xFFFFF & ~(1 << 10) & ~Mirror.HANDS_LAYER  # neither mirror-only figures nor the player's own hands
	add_child(cam)
	cam.make_current()
	for top in [true, false]:
		var bar := ColorRect.new()
		bar.color = Color.BLACK
		bar.set_anchors_preset(Control.PRESET_TOP_WIDE if top else Control.PRESET_BOTTOM_WIDE)
		bar.offset_bottom = 110.0 if top else 0.0
		bar.offset_top = 0.0 if top else -110.0
		GameManager.hud._root.add_child(bar)
		GameManager.hud._root.move_child(bar, 1)
		_bars.append(bar)


func _finish() -> void:
	for bar: ColorRect in _bars:
		bar.queue_free()
	if is_instance_valid(GameManager.player):
		GameManager.player.camera.make_current()
	GameManager.unlock(&"cinematic")
	queue_free()


func pause(t: float) -> void:
	var left := t
	while left > 0.0 and not skipped:
		await get_tree().process_frame
		left -= get_process_delta_time()


func shot(from: Vector3, look_from: Vector3, to: Vector3, look_to: Vector3, time: float, fov_from := 48.0, fov_to := 48.0) -> void:
	var elapsed := 0.0
	while elapsed < time and not skipped:
		var k := elapsed / time
		k = k * k * (3.0 - 2.0 * k)
		var drift := Vector3(sin(elapsed * 0.7), sin(elapsed * 0.53 + 1.0), 0) * 0.012
		cam.global_position = from.lerp(to, k) + drift
		cam.look_at(look_from.lerp(look_to, k))
		cam.fov = lerpf(fov_from, fov_to, k)
		await get_tree().process_frame
		elapsed += get_process_delta_time()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact") or event.is_action_pressed("ui_accept"):
		skipped = true
