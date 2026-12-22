# Run the simulator

Start with the [recorded wake](../wake/Follow%20the%20wake.ipynb) to explore the data on any computer. New simulations use CUDA. The original Windows setup used an RTX 3070, CUDA 11.2, the Visual Studio 2019 x64 build tools, Blender 5.3 and Python 3.10. The repository contains source code and saved readings. Build the executables locally.

## Compile on Windows

Open an x64 Native Tools Command Prompt with the NVIDIA CUDA toolkit on PATH. Go to this simulator directory. Run the following commands for an RTX 3070. For another NVIDIA GPU, select an architecture supported by your GPU and toolkit in place of sm_86. Use a compatible MSVC toolset.

```bat
nvcc -O3 -arch=sm_86 -o wing_tunnel\tunnel.exe wing_tunnel\tunnel.cu
nvcc -O3 -arch=sm_86 -o wing_tunnel\volume19.exe wing_tunnel\volume19.cu
copy /-Y wing_tunnel\tunnel.exe .
copy /-Y wing_tunnel\volume19.exe .
```

The add-on runs the two programs in wing_tunnel. The standalone Python examples use the copies in this directory. The launcher expects Blender at the default installation location. If yours differs, edit the BLENDER line in the launcher. Allow at least 4 GB free disk space for the examples. Each run creates new output.


## Try the experiment

Double-click **Open Wind Tunnel.cmd**. This starts a separate Blender 5.3 window with a blunt wing and the Tunnel sidebar. Existing Blender sessions and saved startup settings are left alone. If the panel is hidden, put the mouse over the 3D view, press N and choose Tunnel.

1. Leave **3D wing**, **32 cells / chord** and **600** selected. The gold probe is at x = 1.25 on the centreline. Click **Run Simulation** once.
2. The solver runs locally on the NVIDIA GPU. The panel shows solver progress, followed by a short replay-building stage. One 3D experiment on the RTX 3070 took about a minute including postprocessing. Fine 3D runs can take several minutes and use roughly 2 GB of disk each.
3. Blender opens a separate replay scene. Press **Play / pause replay**. Orbit the view and toggle the arrows, smoke or probe ring. Changes to visibility in the panel affect the viewport. Use the Outliner camera switches for final rendering. The replay can be saved in a .blend file. Use integer frames and turn off motion blur.
4. Choose **Open run folder** to find probe.csv, or **View probe CSV** to read it in Blender. The latter changes that editor to the Text Editor. Press Shift + F5 over it to return to the 3D view. Choose **Back to setup** to run another experiment. You can also switch scenes at the top of the Blender window.
5. Press **Smooth** to add the alternative wing in the starter scene. This hides the previous sample mesh in that scene. Keep the same settings and run again. Previous output folders and replays are retained. Selecting a replay or editing geometry never starts another calculation automatically.

**Default output** is Documents/Wind Tunnel Runs under your user folder. You can change Runs in the panel. Each run gets its own timestamped directory. Save your work before closing Blender. Keep the session open during a run. Stop run terminates the active process and keeps its partial folder for inspection.

## Use your own wing

The launcher is the easiest way to try a sample. For an existing project, zip the complete wing_tunnel folder after building, keeping the folder at the top level of the archive. Install that ZIP from Blender Preferences → Add-ons → Install from Disk and enable Virtual Wind Tunnel. Use this on Windows with Blender 5.3, its bundled Python and NumPy, and a compatible NVIDIA CUDA driver. Build the executables first using the instructions above. The portable launcher needs no permanent installation.

In Object Mode select one closed mesh. Choose **Use selected mesh** or pick it in the Wing field. Only that object enters the solver. An object assigned in the panel takes precedence over a later viewport selection. Modifiers are evaluated at the current frame. A bump or displacement in a material alone does not change the mesh.

Blender X points downstream, Y runs along the span and Z points up. Use a welded, watertight mesh with no self-intersections. The input snapshot is triangulated automatically. Keep the object's origin at the reference height. The add-on aligns the minimum X with zero and centres the span. It subtracts the world height of the object origin. Set **Reference chord** to the original chord in Blender units. Keep this unchanged if cutting the wing short. The normalised length must stay within 1.95, the height within ±0.68, and the half-span within 1.45. A closed surface and these bounds do not guarantee a well-resolved or physically accurate run.

- **2D section** takes a single closed midspan slice. Resolutions 96, 128 or 160. Reynolds number 600. The field spans times 23–31 and yields 1,001 samples.
- **3D wing** uses the entire selected mesh. Resolutions 32 or 48. Reynolds numbers 240 and 600 use different collision models. Use 600 for the episode example. The recording spans times 32–48 and yields 161 samples.
- Set probe X and height in reference chords. The span location is zero. The neighbouring interpolation cells must all be air. Arrows show components in a middle plane. Tracer colour identifies starting side. The gold ring is a fixed point.
- **Export probe CSV** writes time_star and normalised velocities. The solver uses x downstream, y up and z span. The columns u, v and w correspond to those axes. The file has no w column in 2D. A negative v means locally downward. Each time unit is the time to travel one reference chord at inlet speed. Smoke trails start after an initial settling interval, so replay frame numbers are not CSV row numbers.
- With only CSV selected the replay shows the wing and probe. The sampled velocities are in the file. Raw binary fields and solver diagnostics are retained for every run.

## What the button does

1. engine.py reads the evaluated mesh and rasterises the 2D or 3D mask. A byte is written for each air or solid cell. Geometry checks happen before launch.
2. Python starts tunnel.exe or volume19.exe using subprocess.Popen. The matching CUDA C++ sources are supplied with the add-on. In 3D the solver reads body.bin, updates the grid on the GPU and writes velocity.bin and checks.csv. A run's settings and status are recorded in run.json.
3. Blender's bundled Python runs post.py to interpolate the probe, integrate markers and prepare arrows. display.py builds a separate scene with stored geometry and absolute shape keys for 241 replay frames. There is no active CFD calculation during playback.
4. An unsuccessful run should be investigated in run.log and the diagnostic CSV before drawing conclusions. Features smaller than several cells may disappear. These low-Reynolds-number examples have periodic transverse boundaries. The visible glass, fan and stand of the cinematic tunnel are decorative. The calculations are educational and have no full-scale aircraft validation. They produce local velocities. The course lift and drag estimates use a separate model.

## Original run checks

The blunt sample at 32 cells per chord and Reynolds number 600 produced 3,670,016 cells, of which 7,296 were solid. Its body.bin and velocity.bin matched the previous standalone calculation byte for byte. In example-run/probe.csv the second-to-last data row has time 47.9 and v_over_inlet = −0.1716. This is a reproducibility check, not evidence of numerical convergence. The add-on was also tested with smooth and blunt 2D wings, a modified input mesh, an invalid open mesh, an invalid probe and a cancelled run.


## Python examples

Run from the simulator directory after building the CUDA programs. Movie export requires Pillow and FFmpeg. The simulation itself does not use either.

```python
from wind_tunnel import Wing, simulate
wing = Wing.from_csv("blunt.csv")
run = simulate(wing)
run.animate("wake.mp4")
```

The ordered coordinates trace one simple closed outline without holes or self-intersections. Closure is implicit. The nose is at x = 0. The original profile ends at 1, the partial cut at 0.75 and the blunt cut at 0.5. The origin and scale stay fixed. Scanning each horizontal grid row gives the intersections with the profile. Cells between successive pairs are marked solid. To change the shape, replace the filename with smooth.csv or short.csv. The 2D movies colour positive vertical velocity cyan and negative orange. The 3D tracer colours instead identify the inlet side.

## Run a full 3D mesh

```python
from mesh_wing import MeshWing
from volume import simulate_3d
from probes import export
from measure import measure
from tracers import tracks

wing = MeshWing.from_obj("Blunt.obj")
folder = simulate_3d(wing, until=48)
measure(folder)
export(folder, folder / "two_points.csv")
tracks(folder)
```

The OBJ must be a closed, welded, triangulated surface in lab coordinates. X is downstream, Y up, Z along the span. For the supplied examples, one length unit equals the full reference chord. Keep the wing within x from −0.25 to 1.95, |y| below 0.68, |z| below 1.45. Avoid self-intersections and features smaller than a few grid cells. The code requires two triangles per edge and checks scanline parity. It cannot repair arbitrary meshes. Each spanwise plane intersects the triangles and rasterizes the closed boundaries. This allows taper or changing sections. To run one slice in the 2D solver use `simulate(wing.section(z=0))`. To use a constant section in 3D pass a Wing instead of a MeshWing.

Inside Blender, add the extracted kit folder to Python’s import path and use `MeshWing.from_blender(bpy.context.active_object)`. The method reads the evaluated world-space mesh and maps Blender X downstream, Z up and Y along the span. Centre the object first. On the supplied comparison scene work on a copy and clear the wing’s display translation. The solver uses the original scale. The physical model has no fan or support hardware.

## Rebuild the Blender preview

Run the 3D example for both Smooth.obj and Blunt.obj, calling tracks for each. From this folder use Blender 5.3 in background mode with the two result folders and a new scene filename. Replace LEFT and RIGHT with the actual folder paths.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P blender_demo.py -- LEFT RIGHT new-comparison.blend
```

Each simulated field covers 16 chord travel times sampled every 0.1. The renderer starts after four units of tracer warmup, then plays 12 units over 241 frames. Marker positions use midpoint integration, interpolation in space and time and matched releases. Markers that leave the stored region are retired. Three-dimensional absolute shape keys store positions, Geometry Nodes instance coloured markers, and Shader Nodes set their appearance. Render at integer frames without motion blur because retired markers are parked outside the camera. The MP4 adds labels and plots in postproduction. Changing a mesh in Blender requires a new solve and new positions.

## Read the evidence

- The 2D wake calculation uses a nine-direction lattice Boltzmann scheme with two relaxation times, an imposed inlet velocity, a fixed-density exit, periodic top and bottom and bounce-back at the wing. A one-time small transverse disturbance is shared by both runs. The domain spans 7 by 4 reference lengths. At 96 and 160 cells per reference length the blunt case oscillated at about 0.706 and 0.702 cycles per chord travel time.
- The 3D pilot uses 19 directions, regularized second-order collision at reference Reynolds number 600, a fixed equilibrium inlet, a zero-gradient exit and periodic transverse boundaries. These are finite wings in a periodic computational domain. They are not a physical tunnel validation. The 7 × 4 × 4 domain contains 3,670,016 cells on the coarser mesh and 12,386,304 on the finer mesh. Span is 2. Both wings are level. The thickness and length of the removed piece are deliberately exaggerated for visibility.
- The probe is at x = 1.25, y = z = 0. The second probe is at x = 1.65. Time is measured in original chord travel times. The observed velocity is vertical air speed divided by inlet speed. The display rounds percentages to the nearest integer. The stored velocity resolution is 0.0001 of inlet speed before spatial interpolation. The graph samples the middle of eight surrounding cells. Positive zero crossings give the cycle frequency.
- The smooth 3D centre signal stayed close to zero. The blunt profile produced alternating flow at both 32 and 48 cells per original chord. The measured frequency rose from 0.465 to 0.506, about 8.7%. The peak amplitude also changed. The 3D calculation is not grid independent. The mean inlet/outlet flux mismatch over the last 16 travel times was under 0.23% and peak Mach was under 0.15 in that interval. Earlier high-Re trials with a two-relaxation-time collision failed the stability guard and were discarded. The included high-Re builds use the revised collision method.
- The initial 3D screening runs at Reynolds number 240 were a different test. The motion shown is from the subsequent Reynolds number 600 comparison. These checks cannot establish lift, drag, efficiency rankings, full-scale turbulence or aircraft performance. Cutting the section also changes its chord and area.
- The 2D probe histories for both example CSVs matched all 1,000 saved rows from the original 96-cell runs. The Blender-exported meshes produced the same 3D masks at 32 cells as their corresponding extrusions. The independently rerun blunt OBJ produced the same velocity file byte for byte. The source inputs, solver checks, probe histories and run settings are under evidence. Files of several hundred megabytes per run are regenerated locally. Allow at least 4 GB of free space for the examples.

## A useful AI check

Ask a coding assistant to explain which coordinates the program calls horizontal, vertical and spanwise. Check its answer against the mesh and the stored axes. Try a point inside the wing and confirm the probe refuses it. Treat each generated helper as a hypothesis until a test confirms its behaviour.
