shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, diffuse_lambert_wrap, specular_disabled;
// Floating dust for GPUParticles3D quads of 3-8 mm. Lit from both sides, so motes shine only inside a light beam.
#include "res://shaders/include/particle_billboard.gdshaderinc"

uniform vec4 mote_color : source_color = vec4(0.85, 0.78, 0.66, 0.55);
uniform float min_pixels : hint_range(0.0, 4.0) = 1.1; // far motes stop shrinking and fade instead: no sparkle
uniform float fade_near = 0.35;
uniform float fade_far = 7.0;

varying float v_fade;

void vertex() {
	float dist = length((VIEW_MATRIX * MODEL_MATRIX[3]).xyz);
	float size = length(MODEL_MATRIX[0].xyz);
	float px = size * PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y * 0.5 / max(dist, 0.01);
	float grow = max(1.0, min_pixels / max(px, 0.05));
	grow = clamp(grow, 1.0, 4.0);
	VERTEX *= grow;
	v_fade = 1.0 / (grow * grow) * smoothstep(fade_near * 0.4, fade_near, dist) * (1.0 - smoothstep(fade_far * 0.6, fade_far, dist));
	float tw = sin(TIME * 0.8 + float(INSTANCE_ID % 256) * 2.4);
	v_fade *= 0.65 + 0.35 * tw;
	MODELVIEW_MATRIX = particle_billboard(VIEW_MATRIX, INV_VIEW_MATRIX, MODEL_MATRIX, INSTANCE_CUSTOM.x);
	MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float a = smoothstep(1.0, 0.1, r);
	ALBEDO = mote_color.rgb * COLOR.rgb;
	BACKLIGHT = vec3(0.9);
	ALPHA = a * a * mote_color.a * COLOR.a * v_fade;
}
