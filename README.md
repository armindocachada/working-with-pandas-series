# Inside the wind tunnel

Explore data science with Python and pandas by following an experiment from a wing model to a CSV. The pilot uses Blender to visualize the flow, Python to prepare the geometry and analyze the readings, and CUDA C++ to compute the flow.

[Open the interactive companion](https://armindocachada.github.io/working-with-pandas-series/) to switch test profiles, inspect the solver grid, filter the starter CSV, and align the two wake signals. It works in your browser.

[Watch the series opener on YouTube](https://youtu.be/RxP5jjQ9Gtw).

## Start with a notebook

| Episode | Notebook |
| --- | --- |
| Pilot | [Follow the wake](wake/Follow%20the%20wake.ipynb) |
| 1 | [Can We Trust Our Data?](course/01%20-%20Start%20Here.ipynb) · [Solutions](course/01%20-%20Solutions.ipynb) |
| 2 | [Cleaning Messy Data with Pandas](course/02%20-%20Cleaning%20Messy%20Data%20with%20Pandas.ipynb) |
| 3 | [Finding What Matters](course/03%20-%20Finding%20What%20Matters.ipynb) |
| 4 | [Creating New Insights from Existing Data](course/04%20-%20Creating%20New%20Insights%20from%20Existing%20Data.ipynb) |
| 5 | [When Averages Lie](course/05%20-%20When%20Averages%20Lie.ipynb) |
| 6 | [Combining Multiple Datasets](course/06%20-%20Combining%20Multiple%20Datasets.ipynb) |

[Download the files](https://github.com/armindocachada/working-with-pandas-series/archive/refs/heads/main.zip), extract the ZIP and open a terminal at the repository root. With Python 3.10 or newer, run these commands. In JupyterLab, open the notebook from its own folder so it can find the CSV files.

```sh
python -m pip install -r requirements.txt
python -m jupyter lab
```

## Reproduce the pilot

- [Blender wing build](blender/) goes from a vertex to a lit, textured mesh.
- [Wind tunnel simulator](simulator/) includes CUDA source, Python drivers, the Blender add-on, example profiles and solver diagnostics. New calculations require a compatible NVIDIA GPU and the Windows build instructions.
- [Ice and spoilers](ice/) contains four geometric profiles and the eight recorded 2D probe histories. Run `python ice/inspect_data.py` to reproduce the comparison.
- [Trace a value back to its calculation](course/follow_numbers.py). Run `python course/follow_numbers.py` to rebuild the 15,313-row practice CSV and check the wake example against the saved data.

The starter spreadsheet has 15 invented readings. The larger force dataset comes from a simplified, seeded classroom model. The wake CSVs store local velocities from the solver in units of inlet speed. These educational examples provide no real-aircraft performance estimates. See the [model notes](course/Model%20notes.md) and [solver checks](simulator/#read-the-evidence) for assumptions and limits.

Looking for the original pandas series? [Browse the 2021 archive](https://github.com/armindocachada/working-with-pandas-series/tree/archive-2021).
