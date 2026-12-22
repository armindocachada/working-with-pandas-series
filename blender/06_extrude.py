import bpy
import bmesh

mesh = bpy.context.object.data
bm = bmesh.from_edit_mesh(mesh)

# Pull the face along Y
span = 4
face, = bm.faces
result = bmesh.ops.extrude_face_region(
    bm, geom=[face]
)

for item in result["geom"]:
    if isinstance(item, bmesh.types.BMVert):
        item.co.y = span

bmesh.ops.recalc_face_normals(
    bm, faces=list(bm.faces)
)
bmesh.update_edit_mesh(mesh)

bpy.ops.mesh.select_all(action="SELECT")
