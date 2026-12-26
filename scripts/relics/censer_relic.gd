class_name CenserRelic
extends Relic
## The Ashen Censer. One measure of incense gives a cloud that shows what cannot be seen and slows what comes.

const RADIUS := 4.2
const DURATION := 26.0

var _clouds: Array[Dictionary] = []
var _wisp: Node3D


func _init() -> void:
	id = &"censer"
	title = "Ashen Censer"
	model_name = "relic_censer"
	raise_animation = "censer_raise"
	idle_animation = "censer_idle"
	cooldown_length = 4.0
	resource = &"incense"


func can_use() -> bool:
	if cooldown > 0.0:
		return false
	if InventoryManager.count(&"incense") <= 0:
		GameManager.hud.hint("Nothing left to burn.")
		return false
	return true


func _equipped() -> void:
	var at := Assets.find(model, "mk_smoke*")
	_wisp = SmokeCloud.wisp()
	(at if at else model).add_child(_wisp)


func use() -> void:
	InventoryManager.spend(&"incense")
	cooldown = cooldown_length
	player.hands.play_action("censer_swing")
	AudioManager.play("censer_swing", -3.0)
	await get_tree().create_timer(player.hands.key_time("censer_swing"), false).timeout
	if not is_instance_valid(player):
		return
	var center := player.global_position + Vector3.UP * 0.9
	var cloud := SmokeCloud.cloud(RADIUS, DURATION)
	GameManager.level.dynamic.add_child(cloud)
	cloud.global_position = center
	var field := {"pos": center, "radius": RADIUS, "strength": 0.0, "age": 0.0, "node": cloud}
	RelicField.smoke.append(field)
	_clouds.append(field)
	AudioManager.play_at("censer_reveal", center, -4.0, 20.0)
	var burn := AudioManager.loop_on("censer_burn", cloud, -12.0, 9.0)
	field["loop"] = burn


func tick(delta: float) -> void:
	super(delta)
	for i in range(_clouds.size() - 1, -1, -1):
		var f := _clouds[i]
		f["age"] += delta
		var age: float = f["age"]
		f["strength"] = smoothstep(0.0, 2.5, age) * (1.0 - smoothstep(DURATION * 0.7, DURATION, age))
		if age > DURATION:
			RelicField.smoke.erase(f)
			AudioManager.stop_loop(f.get("loop"))
			if is_instance_valid(f["node"]):
				(f["node"] as Node).queue_free()
			_clouds.remove_at(i)
