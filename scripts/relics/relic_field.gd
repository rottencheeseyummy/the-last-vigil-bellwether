class_name RelicField
## Where censer smoke and lantern light currently reach. Marks, the Mourner and shaders read this.

static var smoke: Array[Dictionary] = []  # {pos, radius, strength}
static var lantern_pos := Vector3.ZERO
static var lantern_radius := 0.0
static var lantern_strength := 0.0


static func smoke_at(p: Vector3) -> float:
	var best := 0.0
	for s: Dictionary in smoke:
		var d := p.distance_to(s["pos"])
		best = maxf(best, (1.0 - smoothstep(s["radius"] * 0.7, s["radius"], d)) * float(s["strength"]))
	return best


static func lantern_at(p: Vector3) -> float:
	if lantern_strength <= 0.0:
		return 0.0
	return (1.0 - smoothstep(lantern_radius * 0.65, lantern_radius, p.distance_to(lantern_pos))) * lantern_strength


static func reset() -> void:
	smoke.clear()
	lantern_radius = 0.0
	lantern_strength = 0.0
	push_to_shaders(Vector3.ZERO)


## Materials know one cloud only, so they get the one that matters most where the caretaker stands.
static func push_to_shaders(viewer: Vector3) -> void:
	var best := {}
	var best_score := 0.0
	for s: Dictionary in smoke:
		var score := float(s["strength"]) / (1.0 + viewer.distance_to(s["pos"]))
		if score > best_score:
			best_score = score
			best = s
	RenderingServer.global_shader_parameter_set(&"reveal_strength", float(best.get("strength", 0.0)))
	RenderingServer.global_shader_parameter_set(&"reveal_radius", float(best.get("radius", 0.0)))
	RenderingServer.global_shader_parameter_set(&"reveal_position", best.get("pos", Vector3(0, -1000, 0)))
	RenderingServer.global_shader_parameter_set(&"reveal_light_strength", lantern_strength)
	RenderingServer.global_shader_parameter_set(&"reveal_light_radius", lantern_radius)
	RenderingServer.global_shader_parameter_set(&"reveal_light_position", lantern_pos)
