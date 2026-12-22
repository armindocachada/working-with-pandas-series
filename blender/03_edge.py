import bpy
import bmesh

mesh = bpy.context.object.data
bm = bmesh.from_edit_mesh(mesh)

# Join the two vertices
a, b = bm.verts
bm.edges.new((a, b))

bmesh.update_edit_mesh(mesh)

bpy.ops.mesh.select_all(action="SELECT")
