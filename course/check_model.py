"""Instructor checks. Run in this directory with python check_model.py."""
from math import pi, sqrt, radians
from pathlib import Path
import pandas as pd
import numpy as np
from wing_model import NAMES, SPAN, AREA, AR, A0, ZERO_LIFT_DEG, chord, wing, forces, q_area
from pipeline import prepare

root = Path(__file__).resolve().parent / "data"
for k, name in enumerate(NAMES):
    z = (np.arange(100000)+.5)/100000
    area = SPAN * chord(k, z).mean()
    assert abs(area-AREA) < 1.e-7
    slope, eff = wing(k)
    assert 0 < eff <= 1.00000001 and 0 < slope < A0
    assert max(abs(a/b-1) for a,b in zip(wing(k), wing(k,128))) < .000025
    if k == 2:
        assert abs(eff-1) < 1.e-10 and abs(slope-A0/(1+A0/(pi*AR))) < 1.e-10
    print(name, "area", round(area,6), "lift slope",round(slope,6),
          "span efficiency", round(eff,6))
    for cl in [0,.3,.45,.6,.75]:
        d=forces(k,20,cl)
        assert abs(d["induced_n"] - d["lift_n"]**2/(pi*eff*SPAN**2*q_area(20)/AREA)) < 1.e-10
        assert abs(forces(k,10,cl)["drag_n"]*4 - d["drag_n"]) < 1.e-10

for file in ["wing_runs.csv", "final/wing_runs_C.csv"]:
    table=prepare(pd.read_csv(root/file))
    valid=table.loc[table.review_reason.eq("ready")].set_index("run_id")
    for k,name in enumerate(NAMES):
        s=valid.loc[valid.wing_design.eq(name)]
        slope,e=wing(k)
        cl=(s.angle_deg-ZERO_LIFT_DEG)*radians(1)*slope
        qs=q_area(s.airspeed_mps)
        baseline_lift=qs*cl
        baseline_drag=qs*(.016+.006*cl**2+cl**2/(pi*AR*e))
        assert ((s.lift_n-baseline_lift).abs() <= sqrt(3)*(.003*baseline_lift.abs()+.012)+.000501).all()
        assert ((s.drag_n-baseline_drag).abs() <= sqrt(3)*(.006*baseline_drag+.003)+.000501).all()
    print(file, len(valid), "usable rows within the declared noise and rounding bounds")
    if file=="wing_runs.csv":
        train=valid

grid=pd.read_csv(root/"matched_grid.csv")
lookup=pd.read_csv(root/"designs.csv").set_index("design_id")
assert len(grid)==2400
for r in grid.itertuples():
    lo,hi=train.loc[r.lower_run],train.loc[r.upper_run]
    assert lo.wing_design==hi.wing_design==r.wing_design==lookup.loc[r.design_id,"planform"]
    assert lo.design_id==hi.design_id==r.design_id
    assert lo.airspeed_mps==hi.airspeed_mps==r.airspeed_mps
    assert lo["repeat"]==hi["repeat"]==r.block and 0 < hi.angle_deg-lo.angle_deg <= 1
    assert lo.lift_n <= r.lift_n <= hi.lift_n
    assert abs(r.lift_n-r.target_cl*q_area(r.airspeed_mps)) < .000001
    d=np.interp(r.lift_n,[lo.lift_n,hi.lift_n],[lo.drag_n,hi.drag_n])
    assert abs(r.drag_n-d) < .00000051
    assert abs(lo.lift_n+r.upper_weight*(hi.lift_n-lo.lift_n)-r.lift_n)<.000001

wide=grid.pivot(index=["airspeed_mps","target_cl","block"],columns="wing_design",values="drag_n")
assert wide.shape==(800,3) and wide.notna().all().all()
subset=grid.loc[grid.airspeed_mps.eq(20)&grid.target_cl.eq(.60)]
pd.testing.assert_frame_equal(subset.reset_index(drop=True),pd.read_csv(root/"matched_lift.csv"))
print("Mean drag at 20 m/s and 47.04 N of lift")
print(wide.loc[(20,.60)].mean())
mean=wide.groupby(level=[0,1]).mean()
print("Lowest average drag across the 80 settings, counting each setting once")
print(mean.idxmin(axis=1).value_counts())
print("All model and matching checks passed.")
