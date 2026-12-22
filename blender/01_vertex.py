import bpy
import bmesh

bpy.ops.object.mode_set(mode="EDIT")

mesh = bpy.context.object.data
bm = bmesh.from_edit_mesh(mesh)

# Our first vertex
bm.verts.new((-1.6, 0, 0))

bmesh.update_edit_mesh(mesh)

bpy.ops.mesh.select_all(action="SELECT")
