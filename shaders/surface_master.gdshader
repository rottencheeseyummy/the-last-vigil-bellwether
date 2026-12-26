shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Stone, wood, metal, plaster, tile: textures + vertex-colour dirt / wet / edge wear + macro variation + dust. See include/surface_core.
#include "res://shaders/include/surface_core.gdshaderinc"
