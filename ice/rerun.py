"""Optional CUDA rerun. Compare one probe with the eight saved time histories."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "simulator"))
from wind_tunnel import Wing, simulate


def horizontal_velocity(wing, run):
    n = run.n
    # Translate the probe from chord units to cell-centred indices.
    q = (np.array([0.90, 0.18]) + [0.5, 0.75]) * n - 0.5
    i, j = np.floor(q).astype(int)
    x, y = q - [i, j]
    solid = wing.mask(n)
    row, col = j + 5*n//4, i + 3*n//2
    if solid[row:row+2, col:col+2].any():
        raise ValueError("Probe intersects the wing")
    weights = np.outer([1-y, y], [1-x, x])
    return (run.field[:, j:j+2, i:i+2, 0] * weights).sum(axis=(1, 2)) / 10000


if __name__ == "__main__":
    reference = pd.read_csv(here / "samples.csv")
    for (name, cells), group in reference.groupby(["profile", "cells"]):
        wing = Wing.from_csv(here / f"{name}.csv")
        run = simulate(wing, cells=int(cells), record_from=23, until=31, folder=here / "runs")
        u = horizontal_velocity(wing, run)
        np.testing.assert_allclose(group.time_star, 23 + np.arange(len(u))/125)
        error = abs(u - group.u_over_inlet.to_numpy())
        print(name, cells, "mean", u.mean(), "maximum absolute difference", error.max())
        print("Output", run.folder)
