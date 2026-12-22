from pathlib import Path
import pandas as pd
samples = pd.read_csv(Path(__file__).with_name("samples.csv"))
assert len(samples)==8008 and samples.notna().all().all()
assert not samples.duplicated(["profile","cells","time_star"]).any()
means = samples.groupby(["profile","cells"]).u_over_inlet.mean().unstack()
print(means)
assert (means.loc["clean"]>means.loc["aft"]).all()
assert (means.loc["aft"]>means.loc["ridge"]).all()
assert (means.loc["ridge"]>0).all() and (means.loc["spoiler"]<0).all()
expected = pd.read_csv(Path(__file__).with_name("comparison.csv"), index_col=0)
expected.columns = expected.columns.astype(int)
pd.testing.assert_frame_equal(means, expected, check_names=False, atol=1e-6)
print("Verified the recorded table.")
