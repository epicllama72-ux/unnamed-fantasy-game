shader_type spatial;
render_mode specular_disabled, cull_disabled;

// The priest: solid where light falls on him, a scatter of specks where it does not.
#define GHOST
#include "res://shaders/painted_prop.gdshaderinc"
