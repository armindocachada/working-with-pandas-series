import bpy
import bmesh

mesh = bpy.context.object.data
bm = bmesh.from_edit_mesh(mesh)

# Make a triangular face
a, b = bm.verts
c = bm.verts.new((-0.5, 0, 1))
bm.faces.new((a, b, c))

bmesh.update_edit_mesh(mesh)

bpy.ops.mesh.select_all(action="SELECT")
