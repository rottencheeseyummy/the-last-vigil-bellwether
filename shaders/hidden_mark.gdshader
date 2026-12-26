shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled, diffuse_burley, specular_schlick_ggx;
// Decal-like quad, 2-5 mm in front of a wall. Nothing at all is drawn until censer smoke or lantern light reaches it.
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/reveal.gdshaderinc"

uniform sampler2D tex_mark : source_color, filter_linear_mipmap_anisotropic, repeat_disable; // white mark, alpha = shape
uniform int channel : hint_range(0, 3) = 0;
uniform vec3 mark_color : source_color = vec3(0.62, 0.66, 0.62);
uniform vec3 smoke_glow : source_color = vec3(0.45, 0.62, 0.58);
uniform vec3 light_glow : source_color = vec3(0.95, 0.62, 0.28);
uniform float glow : hint_range(0.0, 4.0) = 0.55;
uniform float held : hint_range(0.0, 1.0) = 0.0; // script: keep a found mark faintly visible
uniform float grain_scale = 34.0;

varying vec3 v_w;

void vertex() {
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float n = vnoise3(v_w * grain_scale) * 0.6 + vnoise3(v_w * grain_scale * 3.1) * 0.4;
	float drift = vnoise3(v_w * 5.0 + vec3(0.0, -TIME * 0.35, 0.0)) - 0.5;
	float r = max(reveal_amount(v_w, channel, drift * 0.35), held);
	if (r <= 0.002) {
		discard;
	}
	float shape = texture(tex_mark, UV).a;
	float show = smoothstep(1.0 - r * 1.25, 1.25 - r * 1.25, n + 0.12) * shape;
	float front = show * (1.0 - smoothstep(0.35, 0.95, r)); // brighter while it is still appearing
	vec3 g = channel == 1 ? light_glow : smoke_glow;
	ALBEDO = mark_color * (0.8 + 0.3 * n);
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	EMISSION = g * glow * (show * 0.35 * r + front * 0.65) * (0.85 + 0.3 * drift);
	ALPHA = clamp(show * (0.55 + 0.35 * r), 0.0, 0.92);
}
