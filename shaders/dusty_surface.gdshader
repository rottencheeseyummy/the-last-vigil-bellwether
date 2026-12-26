shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Undisturbed rooms: thick settled dust with lint, also in hollows.
#define DUST_LAYER
#include "res://shaders/include/surface_core.gdshaderinc"
