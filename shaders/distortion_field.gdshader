shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled, fog_disabled;
// Put on a sphere around the Mourner. Bends the picture behind it, dims and drains colour. Never brightens.
#include "res://shaders/include/common.gdshaderinc"

uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform float strength : hint_range(0.0, 1.0) = 0.5;
uniform float bend : hint_range(0.0, 0.2) = 0.035;
uniform float flow_speed = 0.35;
uniform float noise_scale = 3.0; // per metre
uniform float darken : hint_range(0.0, 1.0) = 0.35;
uniform float drain : hint_range(0.0, 1.0) = 0.6;

varying vec3 v_w;

void vertex() {
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float nv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float mask = smoothstep(0.0, 0.55, nv); // fades to nothing at the silhouette: the sphere itself is never visible
	vec3 q = v_w * noise_scale + vec3(0.0, -TIME * flow_speed, 0.0);
	vec2 n = vec2(vnoise3(q), vnoise3(q + 17.3)) + 0.5 * vec2(vnoise3(q * 2.7 + 5.0), vnoise3(q * 2.7 + 31.0)) - 0.75;
	vec2 pull = -NORMAL.xy * vec2(1.0, -1.0) * nv * (1.0 - nv) * 1.6;
	vec2 off = (n * 1.2 + pull) * bend * mask * strength;
	off.x *= VIEWPORT_SIZE.y / VIEWPORT_SIZE.x;
	vec2 uv = clamp(SCREEN_UV + off, 0.001, 0.999);
	// keep things in front of the sphere out of the bent picture
	float raw = textureLod(depth_tex, uv, 0.0).r;
	vec4 vp = INV_PROJECTION_MATRIX * vec4(uv * 2.0 - 1.0, raw, 1.0);
	if (-vp.z / vp.w < -VERTEX.z - 0.02) {
		uv = SCREEN_UV;
	}
	vec3 c = textureLod(screen_tex, uv, 1.2 * mask * strength).rgb;
	float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
	float k = mask * strength;
	c = mix(c, vec3(l) * vec3(0.92, 0.97, 1.04), drain * k);
	c *= 1.0 - darken * k * smoothstep(0.2, 1.0, nv);
	ALBEDO = c;
	ALPHA = smoothstep(0.0, 0.08, mask * strength);
}
