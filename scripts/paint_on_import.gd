@tool
extends EditorScenePostImport
## Runs on every imported 3D model: a Blender material called "stone" becomes
## res://assets/materials/stone.tres, so new models pick up the painted look by name alone.

const FOLDER := "res://assets/materials/"


func _post_import(scene: Node) -> Object:
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for i in node.mesh.get_surface_count():
			var original := node.mesh.surface_get_material(i)
			if original == null:
				continue
			var path := FOLDER + original.resource_name.get_slice(".", 0) + ".tres"
			if ResourceLoader.exists(path):
				node.mesh.surface_set_material(i, load(path))
			else:
				push_warning("%s: no painted material at %s" % [get_source_file(), path])
	return scene
