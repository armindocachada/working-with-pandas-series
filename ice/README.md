# The ice experiment

## Start with one question

Can the same ridge, moved along the upper surface, change the airflow at one spot? Use the four outline CSV files to inspect the shapes. The scenes show the sections extended across a short span for the camera. The air calculations use the 2D outlines in the matching CSV files.

## Recreate the on-screen table

From this folder run `python inspect_data.py` in an environment with pandas. The script reads samples.csv, groups by profile and resolution and checks comparison.csv. Multiply the values by 100 to display percentages. All data here is computer-generated. This experiment is separate from the course force spreadsheet.

Each row in samples.csv represents one time sample. The columns give the shape, grid resolution in cells per original chord, nondimensional time and local horizontal velocity divided by inlet speed. A positive number points downstream, a negative one points back towards the inlet. The mean is a time average. The 1,001 samples per case are successive observations of a single evolving flow.

| Shape | 96 cells per chord | 128 cells per chord |
|---|---:|---:|
| Clean | 66.9% | 65.0% |
| Forward ridge | 5.5% | 4.0% |
| Ridge farther back | 9.3% | 9.5% |
| Spoiler raised | −12.0% | −11.9% |

## What changed?

The clean outline is the reference. The forward ridge starts at x = 0.120 and ends at 0.235. The aft case moves this feature to 0.300 through 0.415. Both add the same vertical height distribution with a maximum of 0.057 original chords. The raised spoiler is a separate case with the ice removed. All lengths use the original chord. Both ridges are prescribed, idealized geometric changes. There is no model of the weather or the growth, roughness or melting of actual ice.

Each simulation used the same dimensionless inlet speed of 0.064 in lattice units, nominal Reynolds number of 600, initial perturbation and boundary rules. The 2D solver recorded 125 samples per unit of nondimensional time from 23 to 31 inclusive. The probe at x = 0.90, y = 0.18 uses bilinear interpolation. We checked that the four surrounding cells were air for every case. The finer grid is used for the replay. The plotted trace draws the history of the probe. The coloured streaks follow a subset of that run using midpoint integration, with amber indicating a local upstream displacement.

The ordering persisted on both grids. The forward ridge result changed appreciably as a fraction of its own value. Two resolutions are a sensitivity check. They do not establish convergence or validate the model for real aircraft. A negative local horizontal reading cannot establish lost lift, a stalled wing or a cause of descent. The fictional downdraft example adds a vertical climb rate of +500 ft/min relative to the air to an air mass descending at −2,000 ft/min relative to the ground. The resulting vertical speed is −1,500 ft/min relative to the ground. That example is arithmetic, separate from the airflow calculations.

## Files

- samples.csv contains all 8,008 observations. means.csv includes minimum, maximum and average values.
- clean.csv, ridge.csv, aft.csv and spoiler.csv contain ordered x,y outline points.
- The reference folder contains the eight run configurations. See [the simulator](../simulator/README.md) for the Python and CUDA source. After building it, run python rerun.py here to compare fresh samples with the recorded ones. Allow several GB of free space.
