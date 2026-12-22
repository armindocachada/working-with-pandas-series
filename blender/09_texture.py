import bpy

mesh = bpy.context.object.data

# Map the top view onto the image
uv = mesh.uv_layers.new(name="Top")
for loop in mesh.loops:
    v = mesh.vertices[loop.vertex_index]
    x, y, z = v.co
    uv.data[loop.index].uv = (
        y / 6, 0.5 - x / 3.2
    )

tree = mesh.materials[0].node_tree
tex = tree.nodes.new("ShaderNodeTexImage")
# Generate the cross directly in Blender so no external texture is needed.
import numpy as np
image = bpy.data.images.new("Cross", width=512, height=512)
y, x = np.mgrid[:512, :512]
pixels = np.full((512,512,4), (0.92,0.95,1,1), dtype=np.float32)
pixels[x>388] = (0.88,0.02,0.04,1)
a,b = abs(x-450), abs(y-256)
pixels[((a<34)&(b<12)) | ((b<64)&(a<6))] = (1,1,1,1)
image.pixels.foreach_set(pixels.ravel())
image.pack()
tex.image = image
shader = tree.nodes.get("Principled BSDF")
tree.links.new(tex.outputs["Color"],
               shader.inputs["Base Color"])
