"""Reference pipeline for the course's invented practice runs.
Run from the extracted folder with python pipeline.py data/final/wing_runs_C.csv
"""
from pathlib import Path
import argparse
import pandas as pd


def prepare(raw):
    """Return one row per attempted run. Keep the raw file for audit."""
    required = {"run_id", "test_id", "attempt_no", "batch_id", "repeat", "design_id", "wing_design", "angle_deg",
                "airspeed", "speed_unit", "lift_n", "drag_n", "status"}
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Missing columns {sorted(missing)}")
    runs = raw.drop_duplicates().copy()
    ids = runs["run_id"].astype("string").str.strip()
    if ids.isna().any() or ids.eq("").any() or ids.duplicated().any():
        raise ValueError("Empty or conflicting run IDs. Resolve them before analysis.")
    runs["run_id"] = ids
    runs["wing_design"] = runs["wing_design"].str.strip().str.title()
    runs["status"] = runs["status"].str.strip().str.lower()
    units = runs["speed_unit"].str.strip().str.lower()
    factor = units.map({"m/s": 1.0, "kt": 1852 / 3600})
    if factor.isna().any():
        raise ValueError("Unknown speed unit. Check the source file.")
    for col in ["airspeed", "angle_deg", "lift_n", "drag_n", "repeat"]:
        runs[col] = pd.to_numeric(runs[col], errors="raise")
        if runs[col].isin([float("inf"), -float("inf")]).any():
            raise ValueError(f"Non-finite number in {col}")
    runs["airspeed_mps"] = (runs["airspeed"] * factor).round(3)
    inputs = ["wing_design", "design_id", "batch_id", "repeat", "angle_deg", "airspeed_mps"]
    if runs.test_id.isna().any() or not runs.attempt_no.isin([1, 2]).all():
        raise ValueError("Check test IDs and attempt numbers.")
    if runs.duplicated(["test_id", "attempt_no"]).any():
        raise ValueError("Two different runs claim the same attempt number.")
    if runs.test_id.nunique() != runs.attempt_no.eq(1).sum():
        raise ValueError("A retry is missing its first attempt.")
    if runs.groupby("test_id")[inputs].nunique().gt(1).any().any():
        raise ValueError("A retry changed a test setting.")
    if runs[inputs].isna().any().any() or runs["airspeed_mps"].le(0).any():
        raise ValueError("Check missing settings or invalid speed.")
    if not runs.wing_design.isin(["Rectangular", "Tapered", "Elliptical"]).all():
        raise ValueError("Unrecognized design name.")
    runs["review_reason"] = "ready"
    runs.loc[runs.drag_n.le(0), "review_reason"] = "nonpositive_drag"
    runs.loc[runs[["lift_n", "drag_n"]].isna().any(axis=1), "review_reason"] = "incomplete"
    runs.loc[~runs.status.isin(["ok"]), "review_reason"] = "check_status"
    ready = runs.review_reason.eq("ready")
    if runs.loc[ready, "test_id"].duplicated().any():
        raise ValueError("Choose a policy for multiple usable attempts on one test.")
    runs["lift_to_drag"] = runs.lift_n.div(runs.drag_n.where(ready))
    return runs


def run(source, dest):
    import matplotlib.pyplot as plt
    raw = pd.read_csv(source)
    runs = prepare(raw)
    lookup = pd.read_csv(Path(__file__).with_name("data") / "designs.csv")
    runs = runs.merge(lookup, on="design_id", how="left", indicator=True, validate="many_to_one")
    known = runs["_merge"].eq("both") & runs.planform.eq(runs.wing_design)
    runs["metadata_ok"] = known
    good = runs.review_reason.eq("ready")
    if not good.any():
        raise ValueError("No complete readings with positive drag.")
    # Descriptive only. A missing catalogue entry bars a geometry claim, not a row count.
    summary = runs.groupby(["airspeed_mps", "wing_design"]).agg(
        planned=("test_id", "nunique"), attempts=("run_id", "size"), usable=("lift_to_drag", "count"),
        median_ratio=("lift_to_drag", "median")).reset_index()
    summary["review"] = summary.attempts - summary.usable
    summary["unresolved"] = summary.planned - summary.usable
    unresolved = runs.loc[~runs.test_id.isin(runs.loc[good, "test_id"])]
    out = Path(dest) / Path(source).stem
    out.mkdir(exist_ok=True, parents=True)
    runs.to_csv(out / "audit.csv", index=False)
    runs.loc[~good].to_csv(out / "review.csv", index=False)
    unresolved.to_csv(out / "unresolved.csv", index=False)
    runs.loc[~known].to_csv(out / "unmatched.csv", index=False)
    summary.to_csv(out / "summary.csv", index=False, float_format="%.4f")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    if runs.airspeed_mps.nunique() <= 4:
        for speed, group in runs.loc[good].groupby("airspeed_mps"):
            ax.scatter(group.lift_n, group.drag_n, s=14, alpha=.5, label=f"{speed:g} m/s")
        ax.legend()
    else:
        points = ax.scatter(runs.loc[good, "lift_n"], runs.loc[good, "drag_n"],
                            c=runs.loc[good, "airspeed_mps"], s=4, alpha=.6, cmap="viridis")
        fig.colorbar(points, ax=ax, label="Speed (m/s)")
    ax.set(xlabel="Lift (N)", ylabel="Drag (N)", title="Complete practice readings by speed")
    ax.grid(alpha=.17)
    fig.tight_layout()
    fig.savefig(out / "readings.png", dpi=150)
    plt.close(fig)
    note = (f"# {Path(source).name}\n\n"
            f"{len(raw)} export rows include {len(raw)-len(runs)} exact repeats. "
            f"{good.sum()} of {len(runs)} attempts have usable force pairs. "
            f"{(~good).sum()} need review. The catalogue check flagged {(~known).sum()}. "
            f"{runs.test_id.nunique()} tests were planned. "
            f"{runs.attempt_no.eq(2).sum()} retries recovered "
            f"{(runs.attempt_no.eq(2) & good).sum()} readings. "
            f"{unresolved.test_id.nunique()} tests still have no usable result.\n\n"
            "The chart shows individual readings. The table groups by speed and reported "
            "design, pooling angles. Compare usable counts with planned tests before interpreting "
            "a median. Investigate missing conditions and rerun those tests. "
            "These are synthetic, model-based readings and lift varies. No real performance ranking follows.\n")
    (out / "findings.md").write_text(note, encoding="utf-8")
    print(note)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default="data/final/wing_runs_C.csv")
    parser.add_argument("--out", default="results")
    args = parser.parse_args()
    run(args.source, args.out)
