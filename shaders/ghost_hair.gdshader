shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled;
// Hair cards: strands run along V. Two shifted anisotropic highlights (Kajiya-Kay / Marschner style), alpha hash.
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/dissolve.gdshaderinc"

uniform sampler2D tex_albedo_alpha : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float alpha_gain : hint_range(0.5, 3.0) = 1.35;
uniform float hash_scale : hint_range(0.1, 2.0) = 1.0;
uniform vec3 spec_color : source_color = vec3(0.55, 0.56, 0.60);
uniform float spec_primary : hint_range(0.0, 2.0) = 0.20;
uniform float spec_secondary : hint_range(0.0, 2.0) = 0.22;
uniform float gloss_primary = 70.0;
uniform float gloss_secondary = 14.0;
uniform float sway_amount : hint_range(0.0, 0.1) = 0.004;
uniform float root_height = 2.25; // local height of the scalp

varying vec3 v_local;
varying float v_shift;
varying vec3 v_strand;

void vertex() {
	v_local = VERTEX;
	float w = clamp((root_height - VERTEX.y) / 0.6, 0.0, 1.0);
	VERTEX += (vec3(vnoise3(VERTEX * 4.0 + vec3(TIME * 0.7, 0.0, 0.0)), 0.5, vnoise3(VERTEX * 4.0 + vec3(0.0, 9.0, TIME * 0.6))) - 0.5) * 2.0 * sway_amount * w;
}

void fragment() {
	float d = dissolve_field(v_local);
	if (d < 0.0) {
		discard;
	}
	vec4 t = texture(tex_albedo_alpha, UV);
	ALBEDO = t.rgb * tint;
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	v_shift = dot(t.rgb, vec3(0.333)) * 1.6 + hash11(floor(UV.x * 220.0)) * 0.24 - 0.22;
	v_strand = normalize(BINORMAL);
	ROUGHNESS = 0.6;
	SPECULAR = 0.3;
	ALPHA = clamp(t.a * alpha_gain, 0.0, 1.0);
	ALPHA_HASH_SCALE = hash_scale;
}

float strand_spec(vec3 t, vec3 h, float gloss) {
	float th = dot(t, h);
	return smoothstep(-1.0, 0.0, th) * pow(sqrt(max(1.0 - th * th, 0.0)), gloss);
}

void light() {
	vec3 h = normalize(VIEW + LIGHT);
	float nl = dot(NORMAL, LIGHT);
	float wrap_l = clamp(nl * 0.6 + 0.4, 0.0, 1.0);
	DIFFUSE_LIGHT += wrap_l * wrap_l * ATTENUATION * LIGHT_COLOR / PI;
	vec3 t1 = normalize(v_strand + NORMAL * (v_shift - 0.05));
	vec3 t2 = normalize(v_strand + NORMAL * (v_shift + 0.14));
	vec3 s = spec_color * spec_primary * strand_spec(t1, h, gloss_primary) + ALBEDO * 3.0 * spec_secondary * strand_spec(t2, h, gloss_secondary);
	SPECULAR_LIGHT += s * clamp(nl * 0.7 + 0.3, 0.0, 1.0) * ATTENUATION * LIGHT_COLOR;
}
