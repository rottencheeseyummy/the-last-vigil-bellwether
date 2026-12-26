shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Damp masonry: water film running down walls, puddles with drip rings on floors.
#define WET_LAYER
#include "res://shaders/include/surface_core.gdshaderinc"
