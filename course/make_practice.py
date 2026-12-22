"""Rebuild the synthetic v3 study using Python and NumPy. No CFD or measurements.
Run beside the original sales_practice.csv. See Model notes.md for assumptions.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path
from wing_model import NAMES, KEYS, SPAN, AREA, RHO, reading
from match_lift import matched

ROOT = Path(__file__).resolve().parent
SEED = 41723
LIMIT = 3**.5  # Uniform draws from -sqrt(3) to sqrt(3) have unit variance.


def read(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def write(base, file, rows):
    dest = base / file
    dest.parent.mkdir(exist_ok=True, parents=True)
    with dest.open("x", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def wing_rows(fresh=False):
    main_angles = [0, 4, 8, 2, 6]
    rng = random.Random(SEED + int(fresh))
    start_rng = random.Random(SEED + 101)
    # Twenty-five low-angle settings. The first block echoes the Episode 1 missing cell.
    angles = [i / 2 for i in range(-4, 21)]
    other_angles = [a for a in angles if a not in main_angles]
    conditions = [(k, a) for choices in (main_angles, other_angles)
                  for k in range(3) for a in choices]
    speeds = [18.5, 26.5] if fresh else [20] + [s for s in range(10, 30) if s != 20]
    rows, retry_queue = [], []
    prefix = "H" if fresh else "L"
    for rep in range(1, 11):
        batch = "C" if fresh else ("A" if rep <= 5 else "B")
        for speed in speeds:
            for k, angle in conditions:
                n = len(rows) + 1
                code, name = KEYS[k], NAMES[k]
                value, unit = speed, "m/s"
                if rep in [3, 8]:
                    value, unit = round(speed * 3600 / 1852, 5), "kt"
                if n <= 15 and not fresh:
                    lift, drag = reading(k, speed, angle, start_rng.uniform(-LIMIT, LIMIT), start_rng.uniform(-LIMIT, LIMIT))
                    status = "ok"
                    if n == 8:
                        lift, drag, status = "", "", "not_converged"
                else:
                    lift, drag = reading(k, speed, angle, rng.uniform(-LIMIT, LIMIT), rng.uniform(-LIMIT, LIMIT))
                    status = "ok"
                    # Scattered faults and an interrupted export. All are teaching devices.
                    fault = rng.random()
                    if not fresh and speed == 20 and angle in main_angles:
                        fault = 1
                    if fault < .012:
                        lift, drag, status = "", "", "not_converged"
                    elif fault < .017 or 8621 <= n <= 8636:
                        drag = ""
                    elif fault < .020:
                        lift = ""
                    elif fault < .022:
                        drag = 0
                    if not fresh and n == 7547:
                        assert name == "Tapered"
                        code = "T09"
                    if rep in [4, 9] or rng.random() < .016:
                        name = " " + name.lower() + " "
                    if rng.random() < .035:
                        status = " " + status.upper() + " "
                row = dict(run_id=f"{prefix}{n:05d}", test_id=f"{prefix}T{n:05d}",
                           attempt_no=1, batch_id=batch, repeat=rep, design_id=code,
                           wing_design=name, angle_deg=angle, airspeed=value, speed_unit=unit,
                           lift_n=lift, drag_n=drag, status=status)
                rows.append(row)
                # The teaching example at 8 degrees stays unresolved. Other issues can trigger one retry.
                if (fresh or n > 15) and (lift == "" or not drag) and rng.random() < .63:
                    retry_queue.append((row, speed))

    for first, speed in retry_queue:
        new = first.copy()
        new["run_id"] = f"{prefix}{len(rows)+1:05d}"
        new["attempt_no"] = 2
        new["lift_n"], new["drag_n"] = reading(NAMES.index(first["wing_design"].strip().title()), speed,
            first["angle_deg"], rng.uniform(-LIMIT, LIMIT),
            rng.uniform(-LIMIT, LIMIT))
        new["status"] = "ok"
        if rng.random() < .085:
            new.update(lift_n="", drag_n="", status="not_converged")
        rows.append(new)
    # Exact copies model an export overlap. Neither the test ID nor the run ID changes.
    return rows + [row.copy() for row in rows if rng.random() < .0055]




def shops(out):
    rng = random.Random(SEED + 4)
    stock = [("Notebook", "Stationery", 8.50), ("Travel cup", "Kitchen", 12),
             ("Pencil set", "Stationery", 5.20), ("Tea", "Grocery", 9),
             ("Coffee", "Grocery", 11), ("Towel", "Kitchen", 6.50),
             ("Folder", "Stationery", 7.20)]
    write(out, "products.csv", [dict(product_id=f"P{i+1}", product=p, category=cat)
                                for i, (p, cat, _) in enumerate(stock)])
    first = date(2025, 4, 1)
    orders = []

    def log(number, store, qty, price, sku, day, discount):
        total = round(float(price) * qty * (1 - discount), 2) if price != "" else ""
        orders.append(dict(order_id=number, store=store, units=qty, unit_price=price,
                           order_date=(first + timedelta(days=day)).isoformat(),
                           product_id=f"P{sku}", category=stock[sku-1][1], order_total_chf=total))

    for row, sku in zip(read("sales_practice.csv"), [1, 2, 1, 3, 4, 5, 6, 7]):
        log(int(row["order_id"]), row["store"], int(row["units"]), row["unit_price"], sku, 0, 0)
    for day in range(1, 14):
        for shop in ["Basel", "Zurich", "Bern"]:
            if (day, shop) in [(5, "Basel"), (12, "Zurich"), (3, "Bern")]:
                continue  # no export for this date
            for _ in range(rng.randint(2, 5)):
                number = 501 + len(orders)
                store = " " + shop.upper() + " " if number % 5 == 0 else shop
                sku = rng.randrange(1, 8)
                qty = 0 if number == 536 else rng.randint(1, 6)
                log(number, store, qty, stock[sku-1][2], sku, day, .10 if number % 4 == 0 else 0)
    write(out, "orders.csv", orders + [orders[15], orders[47]])


def build(out):
    out.mkdir(parents=True, exist_ok=False)
    runs = wing_rows()
    write(out, "wing_runs.csv", runs)
    for batch in ["A", "B"]:
        subset = [row.copy() for row in runs if row["batch_id"] == batch]
        if batch == "B":
            for row in subset:
                row["speed"] = row.pop("airspeed")
        write(out, f"batches/batch_{batch}.csv", subset)
    write(out, "designs.csv", [dict(design_id=c, planform=n, span_m=SPAN, area_m2=AREA, density_kg_m3=RHO)
                               for c, n in zip(KEYS, NAMES)])
    grid = matched(runs, dict(zip(KEYS, NAMES)))
    write(out, "matched_grid.csv", grid)
    write(out, "matched_lift.csv", [row for row in grid
                                    if row["airspeed_mps"] == 20 and row["target_cl"] == .60])
    shops(out)
    write(out, "final/wing_runs_C.csv", wing_rows(fresh=True))
    rng = random.Random(SEED + 5)
    trips = [dict(parcel_id=f"PK{i:03}", route=["City", "Regional", "Rural"][i % 3],
                  distance_km=rng.randint(3, 17) + (i % 3) * 13,
                  minutes="" if i in [5, 28] else rng.randint(16, 54) + (i % 3) * 13)
             for i in range(1, 61)]
    write(out, "final/parcels.csv", trips + [trips[7]])


if __name__ == "__main__":
    build(ROOT / "rebuilt_data")
