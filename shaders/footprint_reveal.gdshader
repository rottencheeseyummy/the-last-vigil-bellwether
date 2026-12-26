shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled, diffuse_burley, specular_schlick_ggx;
// Ash footprint on a floor quad. V = 0 at the toes. Seen only where smoke or lantern light passes; presses itself in from heel to toe.
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/reveal.gdshaderinc"

uniform sampler2D tex_print : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap, repeat_disable;
uniform int channel : hint_range(0, 3) = 2;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 glow_color : source_color = vec3(0.42, 0.55, 0.54);
uniform float glow : hint_range(0.0, 2.0) = 0.18;
instance uniform float press : hint_range(0.0, 1.0) = 1.0; // 0 not yet stepped, 1 complete
instance uniform float fade : hint_range(0.0, 1.0) = 0.0; // 1 gone
instance uniform float mirror : hint_range(0.0, 1.0) = 0.0; // 1 = other foot

varying vec3 v_w;

void vertex() {
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = UV;
	if (mirror > 0.5) {
		uv.x = 1.0 - uv.x;
	}
	float n = vnoise3(v_w * 60.0) * 0.6 + vnoise3(v_w * 190.0) * 0.4;
	float r = reveal_amount(v_w, channel, (n - 0.5) * 0.25);
	vec4 t = texture(tex_print, uv);
	float stepped = smoothstep(1.0 - press * 1.2, 1.2 - press * 1.2, uv.y + (n - 0.5) * 0.12);
	float a = t.a * r * stepped * smoothstep(fade * 1.2 - 0.2, fade * 1.2, n + 0.001);
	if (a < 0.004) {
		discard;
	}
	float fresh = stepped * (1.0 - smoothstep(0.0, 0.25, abs(uv.y - (1.0 - press)))) * (1.0 - press);
	vec2 nn = texture(tex_normal, uv).xy * 2.0 - 1.0;
	nn.x *= mirror > 0.5 ? -1.0 : 1.0;
	ALBEDO = t.rgb * tint;
	NORMAL_MAP = vec3(nn * 0.5 + 0.5, 1.0);
	ROUGHNESS = 1.0;
	SPECULAR = 0.05;
	EMISSION = glow_color * glow * (0.3 * r + fresh);
	ALPHA = clamp(a, 0.0, 0.95);
}
