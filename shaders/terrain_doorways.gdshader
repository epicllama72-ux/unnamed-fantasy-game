shader_type spatial;
render_mode specular_disabled;

// Only for the few chunks around the king's gate: skipping pixels makes every one cost more.
#define DOORWAYS
#include "res://shaders/terrain.gdshaderinc"
