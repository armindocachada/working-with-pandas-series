import bpy
import bmesh

mesh = bpy.context.object.data
bm = bmesh.from_edit_mesh(mesh)

# Move only the far end
span = 6
for point in bm.verts:
    if point.co.y > 0:
        point.co.y = span

bmesh.update_edit_mesh(mesh)

bpy.ops.mesh.select_all(action="SELECT")
