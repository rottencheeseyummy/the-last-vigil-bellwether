shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled;
// The Mourner's dress: opaque heavy wool crepe, soft sheen, hem drifting as if under water, uniform dissolve.
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/dissolve.gdshaderinc"

uniform sampler2D tex_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_orm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_detail_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float uv_scale = 1.0;
uniform float normal_strength : hint_range(0.0, 3.0) = 1.0;
uniform float detail_scale = 24.0;
uniform float detail_strength : hint_range(0.0, 1.0) = 0.25;
uniform vec3 sheen_color : source_color = vec3(0.30, 0.31, 0.34);
uniform float sheen_strength : hint_range(0.0, 2.0) = 0.55;
uniform float sheen_roughness : hint_range(0.05, 1.0) = 0.38;
uniform float sway_amount : hint_range(0.0, 0.2) = 0.018;
uniform float sway_speed = 0.7;
uniform float sway_free_height = 1.15; // cloth above this height (m, local) is held by the body

varying vec3 v_local;

void vertex() {
	v_local = VERTEX;
	float w = 1.0 - smoothstep(0.0, sway_free_height, VERTEX.y);
	w *= w;
	float t = TIME * sway_speed;
	vec3 q = VERTEX * 2.1;
	vec3 s = vec3(vnoise3(q + vec3(t, 0.0, 3.1)), 0.0, vnoise3(q + vec3(7.7, 0.0, t))) - vec3(0.5, 0.0, 0.5);
	VERTEX += s * 2.0 * sway_amount * w;
}

void fragment() {
	float d = dissolve_field(v_local);
	if (d < 0.0) {
		discard;
	}
	float edge = (1.0 - smoothstep(0.0, dissolve_edge_width, d)) * step(0.001, dissolve);
	vec2 uv = UV * uv_scale;
	vec3 orm = texture(tex_orm, uv).rgb;
	vec2 n = texture(tex_normal, uv).xy * 2.0 - 1.0;
	n += (texture(tex_detail_normal, uv * detail_scale).xy * 2.0 - 1.0) * detail_strength;
	ALBEDO = mix(texture(tex_albedo, uv).rgb * tint, dissolve_edge_color * 0.2, edge * 0.85);
	NORMAL_MAP = vec3(n * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = normal_strength;
	ROUGHNESS = max(orm.g, 0.5);
	SPECULAR = 0.25;
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.4;
	EMISSION = dissolve_edge_color * edge * edge * dissolve_edge_glow * 0.25;
}

void light() {
	vec3 h = normalize(VIEW + LIGHT);
	float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	float nv = clamp(abs(dot(NORMAL, VIEW)), 0.02, 1.0);
	float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float w = clamp((dot(NORMAL, LIGHT) + 0.25) / 1.5625, 0.0, 1.0);
	DIFFUSE_LIGHT += w * ATTENUATION * LIGHT_COLOR / PI;
	float inv_a = 1.0 / sheen_roughness;
	float dd = (2.0 + inv_a) * pow(max(1.0 - nh * nh, 1e-4), inv_a * 0.5) / (2.0 * PI);
	float v = 1.0 / (4.0 * (nl + nv - nl * nv) + 1e-4);
	SPECULAR_LIGHT += sheen_color * sheen_strength * min(dd * v, 4.0) * nl * ATTENUATION * LIGHT_COLOR;
}
