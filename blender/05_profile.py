import bpy
import bmesh
import csv
from pathlib import Path

mesh = bpy.context.object.data
bm = bmesh.from_edit_mesh(mesh)

# Replace the triangle
bm.clear()
path = Path(__file__).resolve().with_name("profile.csv")
outline = []
with open(path) as file:
    for x, z in csv.reader(file):
        point = (float(x), 0, float(z))
        outline.append(bm.verts.new(point))

bm.faces.new(outline)
bmesh.update_edit_mesh(mesh)

bpy.ops.mesh.select_all(action="SELECT")
