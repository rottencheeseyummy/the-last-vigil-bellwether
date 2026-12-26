shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, specular_schlick_ggx;
// Planar mirror. The picture comes from scripts/gameplay/mirror.gd; the frame of the glass maps a point on the pane to it.
uniform sampler2D view : hint_default_black, filter_linear_mipmap, repeat_disable; // linear HDR
uniform sampler2D tex_macro : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 centre;
uniform vec3 axis_x;
uniform vec3 axis_y;
uniform vec2 size = vec2(1.0);
uniform float live : hint_range(0.0, 1.0) = 0.0;

varying vec3 v_w;

void vertex() {
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 d = v_w - centre;
	vec2 p = vec2(dot(d, axis_x), dot(d, axis_y)) / size;
	vec2 uv = vec2(p.x + 0.5, 0.5 - p.y);
	float n = texture(tex_macro, p * 0.7 + 0.31).r;
	float fine = texture(tex_macro, p * 3.1).r;
	// The silvering has died from the edges inwards.
	float edge = max(abs(p.x), abs(p.y)) * 2.0;
	float worn = smoothstep(0.62, 1.05, edge + (n - 0.5) * 0.9 + (fine - 0.5) * 0.25);
	float spots = smoothstep(0.70, 0.80, fine * 0.7 + n * 0.3);
	uv += (vec2(n, fine) - 0.5) * 0.006; // old plate glass is not flat
	vec3 seen = textureLod(view, uv, 0.4 + worn * 3.0).rgb * vec3(0.80, 0.84, 0.78);
	float keep = (1.0 - worn * 0.85) * (1.0 - spots * 0.6);
	ALBEDO = mix(vec3(0.012, 0.011, 0.009), vec3(0.05, 0.042, 0.03), worn);
	EMISSION = seen * keep * live;
	ROUGHNESS = mix(0.08, 0.5, worn);
	SPECULAR = 0.5;
}
