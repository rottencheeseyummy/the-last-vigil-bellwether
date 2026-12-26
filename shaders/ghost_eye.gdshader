shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Eyeball under a wet cornea: iris sits behind the surface (view parallax), the clear coat carries the sharp reflection.
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/dissolve.gdshaderinc"

uniform sampler2D tex_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec2 iris_center = vec2(0.5, 0.5);
uniform float iris_radius : hint_range(0.0, 0.5) = 0.16; // in UV
uniform float iris_depth : hint_range(0.0, 0.2) = 0.045;
uniform float cloudiness : hint_range(0.0, 1.0) = 0.25; // milky film of the dead
uniform vec3 cloud_color : source_color = vec3(0.55, 0.57, 0.58);
uniform float lid_shadow : hint_range(0.0, 1.0) = 0.55;
uniform float catch_light : hint_range(0.0, 1.0) = 0.03; // tiny minimum glint in full darkness
uniform float tear_wobble : hint_range(0.0, 1.0) = 0.35;

varying vec3 v_local;

void vertex() {
	v_local = VERTEX;
}

void fragment() {
	float d = dissolve_field(v_local);
	if (d < 0.0) {
		discard;
	}
	vec3 vt = vec3(dot(VIEW, TANGENT), dot(VIEW, BINORMAL), max(dot(VIEW, NORMAL), 0.15));
	vec2 q = UV - iris_center;
	float r = length(q);
	float inside = 1.0 - smoothstep(iris_radius * 0.92, iris_radius * 1.08, r);
	float dome = sqrt(max(1.0 - pow(r / max(iris_radius, 0.001), 2.0), 0.0));
	vec2 par = vec2(vt.x, -vt.y) / vt.z * iris_depth * dome * inside;
	vec3 a = texture(tex_albedo, UV - par).rgb * tint;
	a *= 1.0 - 0.45 * smoothstep(iris_radius * 0.72, iris_radius * 0.98, r) * inside;
	a = mix(a, cloud_color * 0.6, cloudiness * inside * 0.8);
	a *= 1.0 - lid_shadow * smoothstep(0.02, 0.24, -q.y); // shadow of the upper lid (V grows downwards)
	ALBEDO = a;
	ROUGHNESS = mix(0.32, 0.12, inside);
	SPECULAR = 0.55;
	CLEARCOAT = 1.0;
	CLEARCOAT_ROUGHNESS = 0.03 + 0.03 * tear_wobble * vnoise3(v_local * 260.0 + TIME * 0.2);
	vec2 bump = q / max(iris_radius, 0.001) * inside * 0.12;
	NORMAL = normalize(NORMAL + (TANGENT * bump.x - BINORMAL * bump.y));
	float glint = smoothstep(0.035, 0.012, length(q - vec2(-0.05, -0.055)));
	EMISSION = vec3(0.75, 0.80, 0.85) * glint * catch_light * (1.0 - dissolve);
}
