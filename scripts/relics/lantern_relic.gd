class_name LanternRelic
extends Relic
## The Lantern of the Last Watch. Its light shows inscriptions and the Mourner herself. It burns oil,
## and she turns toward it.

const RADIUS := 5.5
const SECONDS_PER_OIL := 55.0

var lit := false
var _fuel := 0.0
var _light: OmniLight3D
var _loop: AudioStreamPlayer


func _init() -> void:
	id = &"lantern"
	title = "Lantern of the Last Watch"
	model_name = "relic_lantern"
	raise_animation = "lantern_raise"
	idle_animation = "lantern_idle"
	cooldown_length = 1.2
	resource = &"oil"


func _equipped() -> void:
	_light = OmniLight3D.new()
	_light.omni_range = RADIUS + 1.5
	_light.light_color = Color(1.0, 0.78, 0.5)
	_light.light_energy = 0.0
	_light.shadow_enabled = true
	_light.omni_attenuation = 1.3
	var at := Assets.find(model, "mk_light*")
	(at if at else model).add_child(_light)
	_show_flame(false)


func _unequipped() -> void:
	_extinguish()
	_light = null


func use() -> void:
	cooldown = cooldown_length
	if lit:
		_extinguish()
		return
	if _fuel <= 0.0 and not InventoryManager.spend(&"oil"):
		GameManager.hud.hint("The lantern is dry.")
		return
	if _fuel <= 0.0:
		_fuel = SECONDS_PER_OIL
	lit = true
	player.hands.play_action("lantern_lift")
	AudioManager.play("lantern_light", -4.0)
	_loop = AudioManager.play("lantern_loop", -14.0)
	_show_flame(true)


func _extinguish() -> void:
	if not lit:
		return
	lit = false
	RelicField.lantern_strength = 0.0
	if is_instance_valid(_loop):
		_loop.queue_free()
	AudioManager.play("candle_out", -8.0)
	_show_flame(false)


func _show_flame(on: bool) -> void:
	var flame := Assets.find(model, "flame*") if is_instance_valid(model) else null
	if flame:
		flame.visible = on


func tick(delta: float) -> void:
	super(delta)
	if is_instance_valid(_light):
		var t := Time.get_ticks_msec() * 0.001
		var flicker := 0.92 + 0.08 * sin(t * 9.0) * sin(t * 5.3)
		_light.light_energy = lerpf(_light.light_energy, 2.6 * flicker if lit else 0.0, 1.0 - exp(-delta * 7.0))
	if not lit:
		return
	_fuel -= delta
	RelicField.lantern_pos = player.eye_position() - player.global_basis.z * 0.5
	RelicField.lantern_radius = RADIUS
	RelicField.lantern_strength = clampf(_fuel / 6.0, 0.35, 1.0)
	if _fuel <= 0.0:
		if InventoryManager.spend(&"oil"):
			_fuel = SECONDS_PER_OIL
		else:
			_extinguish()
			GameManager.hud.hint("The lantern is dry.")


func status() -> String:
	return "%d" % (InventoryManager.count(&"oil") + (1 if _fuel > 0.0 else 0))
