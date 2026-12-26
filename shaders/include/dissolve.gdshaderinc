// Uniform dissolve for the Mourner and everything she wears. dissolve 0 = whole, 1 = gone.
// Needs common.gdshaderinc. The edge is a thin band of ash with a faint cold rest-glow, on purpose restrained.
group_uniforms dissolve;
uniform float dissolve : hint_range(0.0, 1.0) = 0.0;
uniform float dissolve_scale = 16.0;
uniform float dissolve_height_bias : hint_range(-1.0, 1.0) = 0.35; // > 0: starts at the feet
uniform float dissolve_height = 2.3;
uniform float dissolve_edge_width : hint_range(0.0, 0.2) = 0.035;
uniform vec3 dissolve_edge_color : source_color = vec3(0.32, 0.37, 0.42);
uniform float dissolve_edge_glow : hint_range(0.0, 4.0) = 0.25;
group_uniforms;

// returns signed distance to the dissolve front: < 0 means gone
float dissolve_field(vec3 p) {
	float n = vnoise3(p * dissolve_scale) * 0.55 + vnoise3(p * dissolve_scale * 2.7) * 0.30 + vnoise3(p * dissolve_scale * 7.1) * 0.15;
	n = clamp((n - 0.5) * 1.5 + 0.5, 0.0, 1.0);
	float hb = clamp(p.y / dissolve_height, 0.0, 1.0);
	float f = mix(n, dissolve_height_bias > 0.0 ? hb : 1.0 - hb, abs(dissolve_height_bias));
	return f - (dissolve * (1.02 + dissolve_edge_width) - dissolve_edge_width - 0.01);
}
