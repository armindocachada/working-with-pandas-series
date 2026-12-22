import bpy

# A mesh stores the shape
mesh = bpy.data.meshes.new("Wing")

# Put the object in the scene
wing = bpy.data.objects.new("Wing", mesh)
scene = bpy.context.scene
scene.collection.objects.link(wing)

layer = bpy.context.view_layer
layer.objects.active = wing
wing.select_set(True)
