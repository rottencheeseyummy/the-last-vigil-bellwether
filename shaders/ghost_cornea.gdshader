shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled, specular_schlick_ggx;
// The wet shell over the eye: nothing but its highlight.
uniform float dissolve : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = vec3(0.02);
	ROUGHNESS = 0.06;
	SPECULAR = 0.75;
	ALPHA = (0.05 + 0.25 * rim) * (1.0 - smoothstep(0.0, 0.5, dissolve));
}
