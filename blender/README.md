# From a vertex to a wing

The eleven short Blender Python scripts build the wing shown in the pilot. The first four add a mesh, a point, an edge and a triangular face. Steps 04–07 complete the face, read the profile and extend it along Y. Steps 08–10 add enamel, a generated cross texture, a light and the camera. The cross is generated locally in Blender.

From this folder in PowerShell, run the following command with Blender 5.3. It starts a fresh background session, writes Wing.blend here, and exits. It refuses to replace an existing file.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P build_wing.py
```

Open Wing.blend to inspect the mesh, choose Material Preview for the paint, or press F12 to render. The Scripting workspace contains the scripts for reading. Each step assumes the previous one has run exactly once. To step through manually, open an empty new scene and load the original scripts from disk in order. Keep profile.csv beside 05_profile.py.

This visual example has its own scale. The simulator includes separate normalized sample wings.
