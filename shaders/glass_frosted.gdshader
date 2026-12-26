shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Etched door glass: shows a blurred, slightly refracted picture of what stands behind it. Shapes read only close to the pane.
#include "res://shaders/include/common.gdshaderinc"

uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform sampler2D tex_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_orm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float uv_scale = 4.0;
uniform vec3 tint : source_color = vec3(0.80, 0.86, 0.82);
uniform float refraction : hint_range(0.0, 0.1) = 0.018;
uniform float blur_near : hint_range(0.0, 7.0) = 2.6; // blur of something that touches the glass
uniform float blur_far : hint_range(0.0, 7.0) = 5.6;
uniform float blur_distance = 1.6; // metres behind the pane at which blur_far is reached
uniform float body : hint_range(0.0, 1.0) = 0.22; // milky part that takes light itself

void fragment() {
	vec2 uv = UV * uv_scale;
	vec3 orm = texture(tex_orm, uv).rgb;
	vec3 grime = texture(tex_albedo, uv).rgb;
	vec2 n = texture(tex_normal, uv).xy * 2.0 - 1.0;
	float raw = textureLod(depth_tex, SCREEN_UV, 0.0).r;
	vec4 vp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw, 1.0);
	float behind = max(-vp.z / vp.w + VERTEX.z, 0.0);
	float lod = mix(blur_near, blur_far, smoothstep(0.0, blur_distance, behind));
	vec2 suv = SCREEN_UV + n * refraction;
	vec3 bg = vec3(0.0);
	float o = exp2(lod) * 0.6;
	vec2 px = o / VIEWPORT_SIZE;
	bg += textureLod(screen_tex, suv + vec2(px.x, px.y * 0.4), lod).rgb;
	bg += textureLod(screen_tex, suv + vec2(-px.x * 0.4, px.y), lod).rgb;
	bg += textureLod(screen_tex, suv + vec2(-px.x, -px.y * 0.4), lod).rgb;
	bg += textureLod(screen_tex, suv + vec2(px.x * 0.4, -px.y), lod).rgb;
	bg *= 0.25;
	float dirt = clamp(1.0 - COLOR.r, 0.0, 1.0);
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = grime * tint * body;
	EMISSION = bg * tint * mix(grime * 1.25, vec3(0.35, 0.32, 0.26), dirt * 0.6) * (1.0 - 0.7 * edge) * 0.92;
	NORMAL_MAP = vec3(n * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = 0.7;
	ROUGHNESS = clamp(orm.g + dirt * 0.3, 0.2, 1.0);
	SPECULAR = 0.5;
}
