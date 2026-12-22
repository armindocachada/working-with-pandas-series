import bpy
import bmesh

mesh = bpy.context.object.data
bm = bmesh.from_edit_mesh(mesh)

# Same height, further right
bm.verts.new((1.6, 0, 0))

bmesh.update_edit_mesh(mesh)

bpy.ops.mesh.select_all(action="SELECT")
