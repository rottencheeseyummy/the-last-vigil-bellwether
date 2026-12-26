shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, diffuse_lambert_wrap, specular_disabled;
// Censer / candle smoke for GPUParticles3D quads. Particle COLOR = tint and opacity, INSTANCE_CUSTOM.y = age 0..1.
// Lit by the scene, soft against geometry and against the camera, no texture needed.
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/particle_billboard.gdshaderinc"

uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec4 smoke_color : source_color = vec4(0.62, 0.62, 0.60, 0.22);
uniform float softness : hint_range(0.01, 2.0) = 0.30;
uniform float near_fade : hint_range(0.0, 2.0) = 0.45;
uniform float detail = 2.6;
uniform float self_glow : hint_range(0.0, 1.0) = 0.02;

varying float v_seed;
varying float v_age;

void vertex() {
	v_seed = float(INSTANCE_ID % 512) * 0.731;
	v_age = INSTANCE_CUSTOM.y;
	MODELVIEW_MATRIX = particle_billboard(VIEW_MATRIX, INV_VIEW_MATRIX, MODEL_MATRIX, INSTANCE_CUSTOM.x);
	MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
}

void fragment() {
	vec2 p = UV - 0.5;
	float r = length(p) * 2.0;
	vec3 q = vec3(p * detail, v_seed + v_age * 0.9);
	q.xy += (vec2(vnoise3(q * 1.7 + 3.0), vnoise3(q * 1.7 + 11.0)) - 0.5) * 0.9;
	float n = vnoise3(q * 2.0) * 0.55 + vnoise3(q * 4.3) * 0.30 + vnoise3(q * 9.0) * 0.15;
	float a = smoothstep(1.0, 0.15, r) * smoothstep(0.18 + v_age * 0.34, 0.80, n + (1.0 - r) * 0.28);
	float raw = textureLod(depth_tex, SCREEN_UV, 0.0).r;
	vec4 vp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw, 1.0);
	float gap = -vp.z / vp.w + VERTEX.z;
	a *= clamp(gap / softness, 0.0, 1.0) * smoothstep(0.05, 0.05 + near_fade, -VERTEX.z);
	ALBEDO = smoke_color.rgb * COLOR.rgb;
	NORMAL = normalize(vec3(p * vec2(1.6, -1.6) + (n - 0.5) * 0.8, 0.8));
	BACKLIGHT = vec3(0.45);
	ROUGHNESS = 1.0;
	EMISSION = smoke_color.rgb * self_glow;
	ALPHA = clamp(a * smoke_color.a * COLOR.a, 0.0, 1.0);
}
