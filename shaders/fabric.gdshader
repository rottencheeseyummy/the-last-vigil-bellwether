shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled;
// Velvet, wool, buckram, rope: sheen instead of gloss.
#define FABRIC_LAYER
#include "res://shaders/include/surface_core.gdshaderinc"

// Fabric light model: wrapped diffuse + Charlie sheen (Estevez/Kulla) with Neubelt visibility + a weak broad highlight.
void light() {
	vec3 h = normalize(VIEW + LIGHT);
	float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	float nv = clamp(abs(dot(NORMAL, VIEW)), 0.02, 1.0);
	float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float w = clamp((dot(NORMAL, LIGHT) + wrap) / ((1.0 + wrap) * (1.0 + wrap)), 0.0, 1.0);
	DIFFUSE_LIGHT += w * ATTENUATION * LIGHT_COLOR / PI;
	float inv_a = 1.0 / sheen_roughness;
	float d = (2.0 + inv_a) * pow(max(1.0 - nh * nh, 1e-4), inv_a * 0.5) / (2.0 * PI);
	float v = 1.0 / (4.0 * (nl + nv - nl * nv) + 1e-4);
	float a2 = max(ROUGHNESS * ROUGHNESS, 0.02);
	a2 *= a2;
	float g = nh * nh * (a2 - 1.0) + 1.0;
	float ggx = a2 / (PI * g * g) * 0.25 * 0.04 * SPECULAR_AMOUNT;
	SPECULAR_LIGHT += (sheen_color * v_sheen * min(d * v, 4.0) + vec3(ggx)) * nl * ATTENUATION * LIGHT_COLOR;
}
