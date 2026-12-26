shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Leaded window lit from behind by the moon and by lightning. Opaque on purpose: nothing is modelled outside.
#include "res://shaders/include/common.gdshaderinc"

global uniform float moon_strength;
global uniform vec4 moon_color : source_color;
global uniform float lightning_strength;
global uniform float reduce_flashing;

uniform sampler2D tex_albedo_alpha : source_color, filter_linear_mipmap_anisotropic, repeat_disable; // a: 1 glass, 0 lead
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex_orm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float transmission : hint_range(0.0, 8.0) = 1.0;
uniform float local_moon : hint_range(0.0, 4.0) = 1.0; // per window trim
uniform vec3 lightning_color : source_color = vec3(0.72, 0.82, 1.0);
uniform vec2 moon_uv = vec2(0.32, 0.22); // where the moon stands behind the window
uniform float cloud_drift : hint_range(0.0, 1.0) = 0.35;

void fragment() {
	vec4 t = texture(tex_albedo_alpha, UV);
	vec2 n = texture(tex_normal, UV).xy * 2.0 - 1.0;
	vec3 orm = texture(tex_orm, UV).rgb;
	float glass = t.a;
	// uneven antique glass bends the light of the sky: every quarry brightens at a different angle
	float moon_spot = exp(-dot(UV - moon_uv + n * 0.25, UV - moon_uv + n * 0.25) * 5.0);
	float cloud = mix(1.0, vnoise3(vec3(UV * vec2(1.6, 3.0) + vec2(TIME * 0.013, 0.0), TIME * 0.02)) * 1.5, cloud_drift);
	float sky = (0.35 + 0.95 * moon_spot) * cloud;
	float flash = lightning_strength * mix(1.0, 0.35, reduce_flashing);
	vec3 back = moon_color.rgb * moon_strength * local_moon * sky + lightning_color * flash * (0.8 + 0.4 * n.x);
	vec3 deep = pow(t.rgb, vec3(1.35)); // light passes the glass once at full depth
	ALBEDO = mix(vec3(0.045, 0.045, 0.042), t.rgb * 0.10, glass);
	EMISSION = deep * back * glass * transmission;
	NORMAL_MAP = vec3(n * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.5;
	AO = orm.r;
}
