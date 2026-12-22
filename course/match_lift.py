"""Compare recorded practice rows at equal lift by interpolating between neighbours.
Matching uses only the CSVs and the fixed design conditions. It never uses predicted drag.
"""
from pathlib import Path
from collections import defaultdict
import csv
from wing_model import NAMES, KEYS, q_area

TARGETS = [.30, .45, .60, .75]


def matched(rows, known):
    by_run = {}
    for row in rows:
        key = row["run_id"]
        if key in by_run and by_run[key] != row:
            raise ValueError("Conflicting run ID " + key)
        by_run[key] = row
    groups = defaultdict(list)
    accepted = set()
    for row in by_run.values():
        name = row["wing_design"].strip().title()
        if known.get(row["design_id"]) != name:
            continue
        if row["status"].strip().lower() != "ok" or row["lift_n"] == "" or row["drag_n"] == "":
            continue
        lift, drag = float(row["lift_n"]), float(row["drag_n"])
        if drag <= 0:
            continue
        if row["test_id"] in accepted:
            raise ValueError("More than one usable reading per planned test")
        accepted.add(row["test_id"])
        speed = round(float(row["airspeed"])*{"m/s": 1, "kt": 1852/3600}[row["speed_unit"]], 3)
        groups[speed, int(row["repeat"]), name].append(
            (lift, drag, float(row["angle_deg"]), row["run_id"]))
    output = []
    for speed, block in sorted(set((s,b) for s,b,_ in groups)):
        for cl in TARGETS:
            target = round(q_area(speed)*cl, 6)
            triplet = []
            for name, code in zip(NAMES, KEYS):
                points = sorted(groups[speed, block, name], key=lambda x: x[2])
                # Use one bracket only. Skip a wide gap or a nonmonotonic trace.
                if not all(b[0] > a[0] for a,b in zip(points, points[1:])):
                    continue
                for lo, hi in zip(points, points[1:]):
                    if lo[0] <= target <= hi[0] and hi[2] - lo[2] <= 1.00001:
                        weight = (target - lo[0]) / (hi[0] - lo[0])
                        value = lo[1] + weight * (hi[1] - lo[1])
                        triplet.append(dict(block=block, design_id=code, wing_design=name,
                            airspeed_mps=speed, target_cl=cl, lift_n=target, drag_n=round(value,6),
                            lower_run=lo[3], upper_run=hi[3], upper_weight=round(weight,9)))
                        break
            if len(triplet) == 3:
                output.extend(triplet)
    return output


if __name__ == "__main__":
    data = Path(__file__).resolve().parent/"data"
    with (data/"designs.csv").open(encoding="utf8") as src:
        codes = {r["design_id"]: r["planform"] for r in csv.DictReader(src)}
    with (data/"wing_runs.csv").open(encoding="utf8") as src:
        rows = matched(list(csv.DictReader(src)), codes)
    with (data/"matched_grid.csv").open(encoding="utf8") as src:
        assert list(csv.DictReader(src)) == [{k: str(v) for k,v in row.items()} for row in rows]
    print("Verified", len(rows)//3, "complete comparisons against wing_runs.csv")
