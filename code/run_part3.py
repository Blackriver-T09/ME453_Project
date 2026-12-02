"""Run the whole Part 3 pipeline and write the deliverables."""

import os

import numpy as np
import pandas as pd

import part3_lib as L

df = L.build_features(verbose=False)
df.to_csv(os.path.join(L.OUT, "features_raw.csv"), index=False)

# ---- part 3b: the required csv (experiment no, label, 12 features) ---------
table = df[["run", "label"] + L.FEATS].copy()
table.to_csv(os.path.join(L.ROOT, "submission", "part3b.csv"), index=False)
print("submission/part3b.csv ->", table.shape)

# ---- part 3c: Fisher's ratio ---------------------------------------------
fish = L.fisher_table(df)
fish.to_csv(os.path.join(L.OUT, "fisher.csv"), index=False)
print(fish.round(3).to_string(index=False))

sel = fish.head(3)["feature"].tolist()
print("\nselected features:", sel)
L.plot_3d(df, sel)
L.plot_segment_examples(df, run=df.run.iloc[0])

# ---- part 3d: limits and misdetection ------------------------------------
limits = {f: L.good_limits(df.loc[df.label == "Good", f]) for f in sel}
stats = pd.DataFrame([L.detection_stats(df, f, *limits[f]) for f in sel])
print("\n", stats.round(3).to_string(index=False))
stats.to_csv(os.path.join(L.OUT, "monitoring.csv"), index=False)
L.plot_histograms(df, sel, limits)
print("\nlimits:", {k: tuple(np.round(v, 3)) for k, v in limits.items()})
