"""Recreate the course data, then inspect two independent simulation exports."""
from pathlib import Path
import math, tempfile
import pandas as pd
from make_practice import build
from wing_model import wing, forces
course = Path(__file__).resolve().parent
lab = course.parent / "wake"
cl = wing(0)[0] * math.radians(4 - (-2))
print("Idealised force calculation at 4 degrees", forces(0,20,cl))
with tempfile.TemporaryDirectory() as temp:
    out = Path(temp)/"rebuilt_data"
    build(out)
    raw = out/"wing_runs.csv"
    runs = pd.read_csv(raw)
    assert raw.read_bytes() == (course / "data" / raw.name).read_bytes()
    print("Identical to original CSV")
print(runs.iloc[[1,7]].to_string(index=False))
counts = len(runs),runs.run_id.nunique(),runs.test_id.nunique()
assert counts==(15313,15221,15000)
assert runs.duplicated().sum()==92
assert runs.loc[7,["lift_n","drag_n"]].isna().all()
print("Rows, attempts, planned tests",counts)
print("Extra attempts",counts[1]-counts[2],"duplicate exports",counts[0]-counts[1])
wake=pd.read_csv(lab/"centre.csv")
print("3D wake sample, normalized velocity",wake.tail())
assert abs(wake.loc[wake.chord_travel_time.eq(47.9),'vertical_over_inlet'].iloc[0]+.1716)<1e-6
signals=pd.read_csv(lab/"two_points.csv")
scores=pd.Series({i:signals.far.corr(signals.near.shift(i)) for i in range(11)})
print("Best lag among shifts 0 through 10",scores.idxmax(),"samples")
assert scores.idxmax()==8
