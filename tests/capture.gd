extends Node
## Renders views of the finished level to PNG for visual review (needs a window).
##   godot --path . --resolution 1280x720 res://tests/capture.tscn -- --test --slot=cap --out=<dir> --views=a,b --night=2 [--preset=3] [--torch]

const VIEWS := {
	"entrance": [Vector3(0, 1.62, 5.0), Vector3(0, 2.2, -6)], "entrance_side": [Vector3(5.6, 1.62, 3.0), Vector3(-5, 1.4, -2.5)],
	"hall": [Vector3(0, 1.62, -8.5), Vector3(0, 2.6, -36)], "hall_side": [Vector3(7.8, 1.62, -10), Vector3(-6, 3.0, -30)], "hall_back": [Vector3(0, 2.0, -34.5), Vector3(0, 3.5, -8)],
	"office": [Vector3(7.9, 1.62, 2.9), Vector3(12.2, 0.9, -1.2)], "office_desk": [Vector3(10.6, 1.45, 0.6), Vector3(12.0, 0.8, -0.5)],
	"archive": [Vector3(-11.0, 1.62, -19), Vector3(-20, 1.3, -20)], "archive_table": [Vector3(-11.6, 1.62, -17.6), Vector3(-14, 0.8, -15.6)],
	"corridor": [Vector3(12, 1.62, -9.2), Vector3(12, 1.5, -50)], "corridor_mid": [Vector3(12.6, 1.62, -30), Vector3(11.6, 1.3, -48)],
	"mourning": [Vector3(14.5, 1.62, -18), Vector3(19, 1.0, -19)], "maintenance": [Vector3(14.6, 1.62, -30.6), Vector3(19, 1.0, -32.5)],
	"stair_main": [Vector3(0, 1.62, -37.4), Vector3(0, -6.5, -52)], "crypt": [Vector3(0, -6.38, -54.6), Vector3(0, -5.6, -92)],
	"crypt_sconce_w": [Vector3(-11.0, -6.38, -63.0), Vector3(-7.9, -5.5, -65.5)], "crypt_sconce_e": [Vector3(11.0, -6.38, -75.0), Vector3(7.9, -5.5, -77.5)], "crypt_lamp": [Vector3(3.0, -6.38, -53.6), Vector3(0, -1.2, -58)],
	"crypt_gap": [Vector3(3.0, -6.38, -54.2), Vector3(-1.0, -1.0, -53.6)], "crypt_gap2": [Vector3(6.0, -6.38, -55.0), Vector3(9.0, -1.0, -53.6)], "crypt_south": [Vector3(0, -6.38, -62.0), Vector3(0, -2.6, -51.5)], "crypt_south_up": [Vector3(1.5, -6.38, -55.5), Vector3(-1.5, -1.5, -52.6)], "stair_look_up": [Vector3(0, -5.0, -50.0), Vector3(0, 0.5, -44)],
	"crypt_aisle": [Vector3(-9.0, -6.38, -57), Vector3(-15.6, -6.4, -70)], "crypt_tomb": [Vector3(-12.4, -6.38, -64.4), Vector3(-16, -6.4, -63)], "crypt_east": [Vector3(6, -6.38, -76), Vector3(16, -6.2, -86)],
	"crypt_niches": [Vector3(-13.0, -6.38, -73.5), Vector3(-16, -5.6, -70.6)], "unnamed": [Vector3(-17.2, -6.38, -73.2), Vector3(-21.5, -7.2, -74.4)],
	"stair_service": [Vector3(14.6, 1.62, -48.9), Vector3(28, -7, -48.9)], "passage": [Vector3(31.9, -6.38, -48.5), Vector3(31.9, -6.8, -74)],
	"mirror_hall": [Vector3(8.2, 1.62, -19.3), Vector3(9.9, 1.5, -20.0)], "mirror_corridor": [Vector3(12.0, 1.62, -47.6), Vector3(12.0, 1.1, -49.7)], "mirror_mourning": [Vector3(15.8, 1.62, -16.6), Vector3(14.7, 1.1, -15.5)],
	"stair_deep": [Vector3(0, -6.38, -94.2), Vector3(0, -10.6, -101.5)], "sealed": [Vector3(0, -10.38, -103.2), Vector3(0, -10.6, -112)], "sealed_up": [Vector3(5, -10.38, -107), Vector3(-2, -5.0, -114)],
}
var out := "user://"
var wanted: Array = VIEWS.keys()
var night := 2
var torch := false
var ghost_at := ""
var cloth := true
var anim := "observe"


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.trim_prefix("--out=")
		if a.begins_with("--views="): wanted = Array(a.trim_prefix("--views=").split(","))
		if a.begins_with("--night="): night = int(a.get_slice("=", 1))
		if a.begins_with("--ghost="): ghost_at = a.get_slice("=", 1)
		if a == "--torch": torch = true
		if a == "--no-cloth": cloth = false
		if a.begins_with("--anim="): anim = a.get_slice("=", 1)
	SettingsManager.values["fullscreen"] = false
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--preset="): SettingsManager.set_value("preset", int(a.get_slice("=", 1)))
	_run.call_deferred()


func _run() -> void:
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	InventoryManager.reset()
	GameManager._enter(night)
	while not NightManager.running or GameManager.is_locked_by(&"loading"): await get_tree().process_frame
	var player := GameManager.player
	HorrorEventDirector.roam_enabled = false
	HorrorEventDirector._events.clear()
	player.has_flashlight = true
	GameManager.lock(&"capture")
	GameManager.hud._fade.color.a = 0.0
	GameManager.hud._objective_box.visible = false
	GameManager.hud._relic_row.visible = false
	for l: LevelLight in GameManager.level.lights:
		if String(l.id).begins_with("hall_candle") or String(l.id).begins_with("seven"): l.set_on(true)
	if torch: player.toggle_flashlight(true)
	for v: String in wanted:
		if not VIEWS.has(v):
			push_error("Unknown view: " + v)
			continue
		var view: Array = VIEWS[v]
		player.set_physics_process(false)
		player.teleport(view[0] - Vector3.UP * Player.EYE, 0.0)
		var dir: Vector3 = view[1] - view[0]
		player.rotation.y = atan2(-dir.x, -dir.z)
		player._pitch = atan2(dir.y, Vector2(dir.x, dir.z).length())
		player.room = GameManager.level.room_at(player.global_position)
		GameManager.gameplay._on_room(player.room)
		if ghost_at != "":
			GameManager.ghost.place(view[0] + dir.normalized() * float(ghost_at) - Vector3.UP * 1.6, view[0], anim)
			if not cloth:
				for s: Node in GameManager.ghost.find_children("ClothSprings", "", true, false): (s as SkeletonModifier3D).active = false
		await get_tree().create_timer(2.6).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, v])
		print("CAPTURED %s  fps %d  draw calls %d  prims %d" % [v, Engine.get_frames_per_second(), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
	get_tree().quit()
