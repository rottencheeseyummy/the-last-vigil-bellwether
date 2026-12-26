// Two reveal channels, both driven by global shader parameters:
//   A censer smoke : reveal_position, reveal_radius, reveal_strength
//   B lantern light: reveal_light_position, reveal_light_radius, reveal_light_strength
global uniform vec3 reveal_position;
global uniform float reveal_radius;
global uniform float reveal_strength;
global uniform vec3 reveal_light_position;
global uniform float reveal_light_radius;
global uniform float reveal_light_strength;

// channel: 0 smoke only, 1 lantern only, 2 either, 3 both needed
float reveal_amount(vec3 world, int channel, float ragged) {
	float a = reveal_radius <= 0.0 ? 0.0 : (1.0 - smoothstep(0.55, 1.0, distance(world, reveal_position) / reveal_radius + ragged)) * reveal_strength;
	float b = reveal_light_radius <= 0.0 ? 0.0 : (1.0 - smoothstep(0.35, 1.0, distance(world, reveal_light_position) / reveal_light_radius + ragged * 0.4)) * reveal_light_strength;
	if (channel == 0) {
		return clamp(a, 0.0, 1.0);
	}
	if (channel == 1) {
		return clamp(b, 0.0, 1.0);
	}
	if (channel == 2) {
		return clamp(max(a, b), 0.0, 1.0);
	}
	return clamp(min(a, b), 0.0, 1.0);
}
