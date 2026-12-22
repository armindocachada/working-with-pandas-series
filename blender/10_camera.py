import bpy

scene = bpy.context.scene

# A soft light above the wing
bpy.ops.object.light_add(
    type="AREA", location=(0, 3, 5)
)
light = bpy.context.object.data
light.energy = 640
light.size = 5

# Frame the wing
bpy.ops.object.camera_add(
    location=(9, -2, 6)
)
camera = bpy.context.object
scene.camera = camera
camera.data.lens = 50
target = bpy.data.objects["Wing"]
from mathutils import Vector
aim = Vector((0, 3, 0)) - camera.location
rotation = aim.to_track_quat("-Z", "Y")
camera.rotation_euler = rotation.to_euler()
