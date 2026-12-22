import bpy

bpy.ops.object.mode_set(mode="OBJECT")
wing = bpy.context.object
mesh = wing.data

# Smooth the sides, keep the ends flat
for face in mesh.polygons:
    face.use_smooth = len(face.vertices) == 4

paint = bpy.data.materials.new("Enamel")
mesh.materials.append(paint)
paint.use_nodes = True
nodes = paint.node_tree.nodes
shader = nodes.get("Principled BSDF")
inputs = shader.inputs
inputs["Base Color"].default_value = (
    0.91, 0.95, 1.0, 1.0
)
inputs["Metallic"].default_value = 0.38
inputs["Roughness"].default_value = 0.28
