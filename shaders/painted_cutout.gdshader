shader_type spatial;
render_mode specular_disabled, cull_disabled;

// Props drawn as flat pictures with holes: webs, scratches on a wall. The texture's alpha cuts
// them out and its red picks the colour, one repeat per 0..1 of UV.
#define CUT_OUT
#include "res://shaders/painted_prop.gdshaderinc"
