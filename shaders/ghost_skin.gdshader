shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx, sss_mode_skin;
// The Mourner's face, neck and hands: wax-like skin. Slight breathing distortion of the surface, uniform dissolve.
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/dissolve.gdshaderinc"

uniform sampler2D tex_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_orm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_sss : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_detail_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float normal_strength : hint_range(0.0, 3.0) = 1.0;
uniform float detail_scale = 14.0;
uniform float detail_strength : hint_range(0.0, 1.0) = 0.12;
uniform float roughness_scale : hint_range(0.0, 2.0) = 1.0;
uniform float specular_level : hint_range(0.0, 1.0) = 0.42;
uniform float sss_strength : hint_range(0.0, 1.0) = 0.45;
uniform vec3 transmittance_color : source_color = vec3(0.55, 0.22, 0.14);
uniform float transmittance_depth : hint_range(0.001, 8.0) = 0.06;
uniform float wax : hint_range(0.0, 1.0) = 0.35; // lifts shadows with scattered warmth, softens relief
uniform float distort_amount : hint_range(0.0, 0.02) = 0.0012;
uniform float distort_speed = 0.55;

varying vec3 v_local;

void vertex() {
	v_local = VERTEX;
	float n = vnoise3(VERTEX * 7.0 + vec3(0.0, TIME * distort_speed, 0.0)) - 0.5;
	VERTEX += NORMAL * n * (distort_amount + dissolve * 0.012);
}

void fragment() {
	float d = dissolve_field(v_local);
	if (d < 0.0) {
		discard;
	}
	float edge = (1.0 - smoothstep(0.0, dissolve_edge_width, d)) * step(0.001, dissolve);
	vec3 orm = texture(tex_orm, UV).rgb;
	float thick = texture(tex_sss, UV).r;
	vec3 alb = texture(tex_albedo, UV).rgb * tint;
	vec2 n = texture(tex_normal, UV).xy * 2.0 - 1.0;
	n += (texture(tex_detail_normal, UV * detail_scale).xy * 2.0 - 1.0) * detail_strength;
	alb = mix(alb, dissolve_edge_color * 0.25, edge * 0.85);
	ALBEDO = alb;
	NORMAL_MAP = vec3(n * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = normal_strength * (1.0 - 0.35 * wax);
	ROUGHNESS = clamp(orm.g * roughness_scale, 0.18, 1.0);
	SPECULAR = specular_level;
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.25;
	SSS_STRENGTH = sss_strength * thick * (1.0 - edge);
	SSS_TRANSMITTANCE_COLOR = vec4(transmittance_color, 1.0);
	SSS_TRANSMITTANCE_DEPTH = transmittance_depth;
	SSS_TRANSMITTANCE_BOOST = 0.15 * wax;
	BACKLIGHT = transmittance_color * 0.10 * wax * thick;
	EMISSION = dissolve_edge_color * edge * edge * dissolve_edge_glow * 0.25;
}
