shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
// Mourning veil. Alpha hash keeps depth writing on, so layers, hair and fog sort correctly; TAA or FSR2 smooths the grain.
// Hexagonal net threads are resolved up close and replaced by their average coverage with distance (no moire).
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/dissolve.gdshaderinc"

uniform sampler2D tex_albedo_alpha : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float opacity : hint_range(0.0, 1.0) = 0.62;
uniform float fold_opacity : hint_range(0.0, 1.0) = 0.35; // extra density where the cloth turns away from the viewer
uniform float net_density = 260.0; // cells per UV unit
uniform float net_strength : hint_range(0.0, 1.0) = 0.7;
uniform float normal_strength : hint_range(0.0, 3.0) = 0.8;
uniform vec3 back_scatter : source_color = vec3(0.10, 0.10, 0.11);
uniform float sway_amount : hint_range(0.0, 0.1) = 0.007;
uniform float sway_speed = 0.8;
uniform float sway_top = 2.3; // local height at which the veil is pinned
uniform float hash_scale : hint_range(0.1, 2.0) = 1.0;

varying vec3 v_local;

void vertex() {
	v_local = VERTEX;
	float w = clamp((sway_top - VERTEX.y) / 0.9, 0.0, 1.0);
	float t = TIME * sway_speed;
	vec3 q = VERTEX * 3.3;
	VERTEX += (vec3(vnoise3(q + vec3(t, 1.0, 0.0)), 0.5, vnoise3(q + vec3(0.0, 5.0, t))) - 0.5) * 2.0 * sway_amount * w * w;
}

float hex_net(vec2 p) {
	const vec2 s = vec2(1.0, 1.7320508);
	vec2 a = mod(p, s) - s * 0.5;
	vec2 b = mod(p + s * 0.5, s) - s * 0.5;
	vec2 g = dot(a, a) < dot(b, b) ? a : b;
	g = abs(g);
	return 0.5 - max(dot(g, normalize(s)), g.x); // 0 on a thread, 0.5 in the middle of a hole
}

void fragment() {
	float d = dissolve_field(v_local);
	if (d < 0.0) {
		discard;
	}
	vec4 t = texture(tex_albedo_alpha, UV);
	vec2 p = UV * net_density;
	float px = max(length(dFdx(p)), length(dFdy(p)));
	float thread = 1.0 - smoothstep(0.07, 0.07 + max(px, 0.04), hex_net(p));
	float net = mix(thread, 0.42, smoothstep(0.25, 0.9, px));
	float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float a = t.a * mix(1.0, net * 1.55, net_strength) * opacity;
	a += fold_opacity * pow(1.0 - facing, 2.5) * t.a;
	ALBEDO = t.rgb * tint;
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	NORMAL_MAP_DEPTH = normal_strength;
	ROUGHNESS = 0.82;
	SPECULAR = 0.25;
	BACKLIGHT = back_scatter;
	ALPHA = clamp(a, 0.0, 0.97);
	ALPHA_HASH_SCALE = hash_scale;
}
