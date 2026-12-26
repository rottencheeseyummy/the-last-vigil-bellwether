shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Marble, ceramic, wax: light subsurface scattering, patchy loss of polish.
#define MARBLE_LAYER
#include "res://shaders/include/surface_core.gdshaderinc"
