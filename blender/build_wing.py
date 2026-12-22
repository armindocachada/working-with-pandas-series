"""Run in a fresh Blender session. Refuse to replace an existing scene."""
from pathlib import Path
import sys
import bpy

if "--factory-startup" not in sys.argv or bpy.data.filepath:
    raise RuntimeError("Use the factory-startup command in the README.")
folder = Path(__file__).resolve().parent
dest = folder / "Wing.blend"
if dest.exists():
    raise FileExistsError("Choose a different output name or move the previous Wing.blend first.")
bpy.ops.wm.read_factory_settings(use_empty=True)
steps = sorted(folder.glob("[0-9][0-9]_*.py"))
assert len(steps) == 11
for step in steps:
    print(step.name)
    bpy.data.texts.load(str(step), internal=True)
    exec(compile(step.read_text(encoding="utf8"), str(step), "exec"), {"__file__": str(step)})
mesh = bpy.data.objects["Wing"].data
assert len(mesh.vertices) == 96 and len(mesh.materials) == 1
assert bpy.context.scene.camera
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
