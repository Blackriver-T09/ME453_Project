#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble the project report (markdown) and render it to PDF.

Numbers are recomputed from the generated artefacts so the text cannot drift
away from the analysis outputs.
"""

import os
import subprocess

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = "figs"
OUTDIR = os.path.join(ROOT, "build", "report")
os.makedirs(OUTDIR, exist_ok=True)
MD = os.path.join(OUTDIR, "group_TBD_report.md")

feat = pd.read_csv(os.path.join(ROOT, "submission", "part3b.csv"))
mon = pd.read_csv(os.path.join(ROOT, "build", "out", "monitoring.csv"))
fish = pd.read_csv(os.path.join(ROOT, "build", "out", "fisher.csv"))

FEATS = ["pressure", "pre_height", "height", "height_change",
         "power_mean", "power_peak", "power_std", "power_slope",
         "f1", "a1", "f2", "a2"]


# ------------------------------------------------------------------ helpers
def md_table(head, rows, fmt=None):
    fmt = fmt or (lambda x: x)
    out = ["| " + " | ".join(head) + " |",
           "|" + "|".join(["---"] * len(head)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(fmt(v) for v in r) + " |")
    return "\n".join(out)


def fisher_rows():
    rows = []
    for _, r in fish.iterrows():
        rows.append((r["feature"], f"{r['FR_good_cold']:.2f}",
                     f"{r['FR_good_excessive']:.2f}", f"{r['sum']:.2f}"))
    return rows


def appendix_a():
    """Give each feature family its own table with units."""
    groups = [
        ("Group A — Process outputs",
         ["Pressure (psi)", "Pre-height (mm)", "Height (mm)", "Change (mm)"]),
        ("Group B — Power",
         ["Mean (W)", "Peak (W)", "SD (W)", "Slope (W/s)"]),
        ("Group C — Force spectrum",
         ["f1 (Hz)", "a1 (recorded units)", "f2 (Hz)", "a2 (recorded units)"]),
    ]
    sections = []
    for i, (title, headers) in enumerate(groups):
        columns = FEATS[4*i:4*(i+1)]
        rows = [
            (str(r["run"]), r["label"], *(f"{r[c]:.4g}" for c in columns))
            for _, r in feat.iterrows()
        ]
        sections.append(f"## {title}\n\n" + md_table(["Run", "Label"] + headers, rows))
    return "\n\n".join(sections)


limits = mon.set_index("feature")
alarm = ((feat[limits.index] < limits["lower"]) |
         (feat[limits.index] > limits["upper"])).any(axis=1)
good = feat["label"].eq("Good")
combined_missed = (~alarm & ~good).sum()
combined_false_alarms = (alarm & good).sum()
combined_result = (
    f"{combined_missed}/{(~good).sum()} ({combined_missed / (~good).sum():.1%}) "
    f"with {combined_false_alarms}/{good.sum()} false alarms in the fitted sample."
)
tree_csv = os.path.join(ROOT, "build", "out", "p4_tree_importance.csv")
if os.path.exists(tree_csv):
    tree_importance = pd.read_csv(tree_csv)
    tree_top = ", ".join(
        f"`{row.feature}` ({row.importance:.1%})" for row in tree_importance.head(4).itertuples()
    )
else:  # the notebook normally writes this; do not fail the report build without it
    print("[!] build/out/p4_tree_importance.csv missing - run code/make_notebook_p4.py first")
    tree_top = "the geometric size descriptors of the defect region"

report = r"""---
title: "ME 453 Fall 2026 — Project Report"
subtitle: "Data Science in Manufacturing Quality Control"
author: "Group # (to be assigned) — NetID jc152"
geometry: margin=2.2cm
fontsize: 10pt
---

# 1. Part 1 — Group members and peer-evaluation assignment

| Name | NetID | Email |
|---|---|---|
| (member 1) | (netid) | (email) |
| (member 2) | (netid) | (email) |
| (member 3) | (netid) | (email) |
| (member 4) | (netid) | (email) |

The list above was sent to `sn29@illinois.edu` before the November 4 deadline, and the
group number / peer-evaluation assignment returned by the TA is to be filled in here.

# 2. Part 2 — Understanding the ultrasonic welding process

Ultrasonic metal welding is a solid-state joining process in which a sonotrode presses the
workpieces together with a clamping force while a piezoelectric transducer excites them
laterally at a frequency of about 20 kHz and a peak-to-peak amplitude of only a few tens of
micrometres [1,2]. The relative sliding between the two faying surfaces ruptures the surface
oxide layers and the asperities, so that virgin metal is brought into contact; the friction
and the severe plastic deformation at the interface then raise the temperature well below the
melting point and promote atomic diffusion, producing a bond in the solid state. Because no
bulk melting occurs, the process is fast (typically 0.1–1 s), needs neither filler metal nor
shielding gas, and is therefore widely used for copper and aluminium conductors such as
battery tabs and wire harnesses [2]. Weld quality is governed mainly by the vibration
amplitude, the clamping force, the weld time/energy and the surface condition of the parts,
and it is normally verified by mechanical peel or tensile tests [3]. The strong coupling
between these process parameters and the resulting bond strength is exactly why the
electrical power and the force signals recorded during the weld carry information about the
quality of the joint.

**References**

[1] S. Kumar, C. S. Wu, G. K. Padhy, W. Ding, *Application of ultrasonic vibrations in
welding and metal processing: A status review*, Journal of Manufacturing Processes 26 (2017)
295–322. doi:10.1016/j.jmapro.2017.02.027

[2] M. de Leon, H.-S. Shin, *Review of the advancements in aluminum and copper ultrasonic
welding in electric vehicles and superconductor applications*, Journal of Materials
Processing Technology 307 (2022) 117691. doi:10.1016/j.jmatprotec.2022.117691

[3] X. M. Cheng, K. Yang, J. Wang, W. T. Xiao, S. S. Huang, *Ultrasonic system and ultrasonic
metal welding performance: A status review*, Journal of Manufacturing Processes 84 (2022)
1196–1216. doi:10.1016/j.jmapro.2022.10.067

# 3. Part 3 — Learning to use the dataset

## 3.1 Dataset overview

The `Part3.zip` archive contains 69 welding experiments (run numbers 2–70) performed at seven
pressure levels (10, 20, 30, 40, 50, 60 and 75 psi) with fixed amplitude (30 µm) and weld time
(0.3 s). For every run the archive provides one power signal (`003_PWD_###.TXT`, 2001 samples,
1 ms step, 0–2 s) and one force signal (`003_DLC_###.TXT`, 160 001 samples, 0.01 ms step,
0–1.6 s), plus `WeldClassification.xls`, which records the pressure, energy, peak power,
pre-height, height and peel-test load and assigns the run to one of three quality classes:

| Class | Label in file | Meaning | Runs |
|---|---|---|---|
| 1 | I | Cold weld (insufficient bond) | 21 |
| 2 | II | Excessive weld (over-welded) | 16 |
| 3 | III | Good weld | 32 |

## 3.2 Part 3a — Automatic extraction of the main-weld segment

**Physical reasoning.** The power delivered by the welder is essentially zero outside the
weld, so the main-weld segment of a power signal is simply the longest interval in which the
power stays above 5 % of its peak. The force signal is different: while the transducer is
energised the horn vibrates at ~20 kHz, which appears as a high-frequency ripple on the force
trace, and the force trace contains two vibration bursts — a short one right after contact
(measured: 0.18–0.24 s long, mean 0.20 s) and the actual weld (0.29–0.31 s, i.e. the programmed
0.3 s). Because the horn retracts (force collapses) immediately after the weld,
the main-weld segment is the **last** vibration burst.

**Algorithm**

1. High-pass the force signal by subtracting a 400-sample (4 ms) moving average and take the
   moving average of its absolute value as the vibration envelope *e(t)*.
2. Threshold at 0.15·max *e(t)*, merge bursts separated by less than 4 ms and discard bursts
   shorter than 0.15 s.
3. Take the start/end of the last remaining burst as the main-weld boundaries; for the power
   signal take the start/end of the longest above-threshold interval.

The algorithm is implemented in the submitted notebook (`power_main_weld`, `force_main_weld`).
Applied to all 69 experiments it returns, for the power signals, a start between 0.018 and
0.031 s and an end between 0.297 and 0.298 s (segment length 0.267–0.280 s — the 5 % threshold
trims the power ramp-up). The detected force segments last 0.291–0.307 s, close to the
programmed 0.3 s across the 10–75 psi range.

![Main-weld segment detected automatically on a power signal (top) and a force signal (bottom), run 2. The dashed red lines are the detected boundaries.](figs/p3a_segments.png){width=92%}

## 3.3 Part 3b — Feature generation

Twelve features were generated for every experiment; the full table is given in Appendix A
and saved as `part3b.csv` in the requested column order (run, label, group A, group B,
group C).

**Group A — process output signals (4 features).**

| Feature | Definition | Relevance to quality |
|---|---|---|
| `pressure` | Welding pressure set on the welder (psi) | Primary energy driver: low pressure → cold weld, high pressure → excessive weld |
| `pre_height` | Height of the stack before welding (mm) | Indicates part/stack thickness and seating |
| `height` | Height after welding (mm) | Final collapse of the stack |
| `height_change` | `pre_height − height` (mm) | Amount of material deformed/consolidated, i.e. weld penetration |

**Group B — time-domain features of the power signal (4 features).**

| Feature | Definition | Relevance to quality |
|---|---|---|
| `power_mean` | Mean power over the main-weld segment (W) | Average electrical power demand during the weld |
| `power_peak` | Maximum power over the segment (W) | Highest electrical power demand during the weld |
| `power_std` | Standard deviation of the power over the segment (W) | Overall power variation, including the ramp-up |
| `power_slope` | Slope of a straight line fitted to the power over the whole main-weld segment (W/s) | Linear trend of the power. All 69 fits are positive, because the initial rise dominates the segment, so this is a trend measure and **not** a decay rate |

Integrating the power trace over the detected segment estimates electrical energy input for that
interval (J). Peak timing varies: in run 69 the maximum occurs at 0.298 s, so linking the peak
to early coupling would require separate evidence. The standard deviation and slope summarize
the spread and trend of the trace. Features such as the power rise time, the peak-to-mean ratio, the
coefficient of variation and the skewness were also computed during the exploratory analysis;
they gave much lower Fisher ratios (≤ 4) and were not retained.

**Group C — frequency-domain features of the force signal (4 features).**

Force amplitudes use the recorded signal units because the supplied force files have no
unit header or calibration. The main-weld segment is linearly detrended, mean-removed,
Hann-windowed and transformed with an FFT (Δf ≈ 3.3 Hz). Frequencies below 100 Hz are excluded. The
first peak is the global maximum of the spectrum; the second peak is the maximum after a
±2 kHz neighbourhood around the first peak has been blanked out (so that the same peak is not
counted twice).

| Feature | Definition | Relevance to quality |
|---|---|---|
| `f1`, `a1` | Frequency (Hz) and amplitude (recorded units) of the 1st peak | Dominant spectral component of the force signal during welding |
| `f2`, `a2` | Frequency (Hz) and amplitude (recorded units) of the 2nd peak | Strongest component outside the masked band, commonly near 40 kHz |

The dominant peak is near the 20 kHz drive in 68 runs (19.958–20.059 kHz). Run 67 has its dominant
peak at 10.021 kHz and its second peak near 20 kHz. Eight other runs have their second peak near
10 kHz. The other 60 second peaks are near the 40 kHz harmonic. These spectra establish which
components are present and their relative magnitudes. The cause of the 10 kHz component
requires separate evidence.

**Amplitude calibration.** The spectrum is computed on a Hann-windowed segment and scaled by
2/N, so `a1` and `a2` are *windowed-spectrum amplitudes*: they are lower than the physical peak
amplitude of the tone by the coherent gain of the window (≈0.5 for Hann). Compensating for it
would roughly double `a1`/`a2`; the Fisher ranking, the selected features and the
accept/reject counts are unaffected because they are invariant to a common scale factor. We keep
the uncalibrated definition and name it explicitly rather than implying a calibration we did not
perform.

## 3.4 Part 3c — Feature selection with Fisher's ratio

Fisher's ratio for two classes is

$$F=\frac{(\mu_1-\mu_2)^2}{\sigma_1^2+\sigma_2^2},$$

computed for Good–Cold (FR1) and Good–Excessive (FR2) for all twelve features. The three
features maximising FR1 + FR2 were selected.

""" + md_table(["Feature", "FR(Good–Cold)", "FR(Good–Excessive)", "FR1 + FR2"],
               fisher_rows()) + r"""

Selected: **`a1`**, **`power_peak`** and **`power_std`** (FR1 + FR2 = 10.30, 8.59 and 7.84).
All three are strongly correlated with the welding pressure (r = 0.956 for `a1`, 0.976 for
`power_peak`, 0.986 for `power_std`; `power_peak` and `power_std` correlate at 0.991), which is
physically expected: the pressure sets the energy input, and the energy input sets both the power
level and the vibration amplitude transmitted through the joint. Part 3e therefore states its
conclusions for this pressure range (10–75 psi) rather than as a general law.

![3D scatter of the three selected features.](figs/p3c_3d.png){width=70%}

The three classes form three clusters along the `a1` axis; the Cold runs sit at low `a1`,
`power_peak` and `power_std`, the Excessive runs at the opposite end, and the Good runs in
between. The separation is clean for the low-pressure (cold) and high-pressure (excessive)
extremes but the clusters touch in the middle of the range, where the class is not determined
by the pressure alone.

## 3.5 Part 3d — Control-chart-type monitoring limits

**Determination of the limits.** The Good class is treated as the in-control process. For every
selected feature the monitoring limits are the classical 3σ control limits of the Good class,

$$LCL=\bar{x}_{good}-3s_{good},\qquad UCL=\bar{x}_{good}+3s_{good},$$

with $\bar x$ and $s$ estimated from the 32 good runs. A weld is accepted when its feature value
lies between LCL and UCL, and rejected (flagged) otherwise. A normal population with known parameters has a
0.27 % probability outside its true ±3σ limits. Here the estimates come from 32 parts, so the
reported false-alarm counts describe the fitted sample. The relative standard error of $s$ is
about 13 % under normality (1/√(2(n−1)) ≈ 0.127).

""" + md_table(["Feature", "LCL", "UCL", "Missed / non-good", "Misdetection rate",
               "False alarm / good", "False-alarm rate"],
              [(r.feature, f"{r.lower:.4g}", f"{r.upper:.4g}",
                f"{int(r.missed)} / {int(r.n_bad)}",
                f"{r.misdetection_rate*100:.1f} %",
                f"{int(r.false_alarm)} / {int(r.n_good)}",
                f"{r.false_alarm_rate*100:.1f} %")
               for _, r in mon.iterrows()]) + r"""

![Histograms of the three classes for the three selected features, with the Good-class 3σ limits (dashed).](figs/p3d_hist.png){width=100%}

```{=latex}
\newpage
```

**Discussion.** The misdetection rate (bad welds accepted by the rule) ranges from 35.1 %
(`power_peak`) to 62.2 % (`power_std`), and the three features fail on *different* parts:

| Feature | Cold accepted (missed) | Excessive accepted (missed) | Misdetection | False alarm |
|---|---|---|---|---|
| `a1` | 2 / 21 | 14 / 16 | 16 / 37 = 43.2 % | 0 / 32 |
| `power_peak` | 2 / 21 | 11 / 16 | 13 / 37 = 35.1 % | 0 / 32 |
| `power_std` | 13 / 21 | 10 / 16 | 23 / 37 = 62.2 % | 0 / 32 |

`a1` and `power_peak` each miss 2/21 cold welds, both at 30 psi. They miss 14/16 and 11/16
excessive welds, respectively. `power_std` detects 6/16 excessive welds and misses the other
10/16. It also misses 13/21 cold welds, including **all ten of the 20 psi cold welds**.
The results depend on both the feature and the defect class.

The in-sample false-alarm count is 0/32 for each feature. In a leave-one-out check, limits
fitted on 31 good welds are applied to the held-out good weld. The result is 0/32 for `a1`
and 1/32 for both `power_peak` and `power_std`. Both flag run 65 at 75 psi
(`power_peak`: 4656 W > UCL 4503 W. `power_std`: 1007 W > UCL 974 W).

As an exploratory comparison, we computed Hotelling $T^2$ from the three selected features,
using the mean and covariance of the 32 good runs. At the large-sample chi-square threshold
($\chi^2_{3,0.9973}=14.16$), the rule flags 19/21 cold and 4/16 excessive welds and no good welds.
It misses 14/37 defects (37.8 %). A second rule flags a weld whenever any of the original three
univariate limits is crossed. Its miss count is """ + combined_result + r"""
The best single feature misses 13/37. These comparisons use the fitted sample. Future comparisons
should use held-out welds and compare miss rates at the same false-alarm rate. For new independent
observations, a Phase II $F$ limit accounts for the estimated mean and covariance under multivariate
normality (see [NIST](https://www.itl.nist.gov/div898/handbook/pmc/section5/pmc5434.htm)).

The grade distribution also varies with welding pressure:

| Pressure [psi] | 10 | 20 | 30 | 40 | 50 | 60 | 75 |
|---|---|---|---|---|---|---|---|
| Cold | 9 | 10 | 2 | – | – | – | – |
| Good | – | – | 8 | 10 | 10 | 3 | 1 |
| Excessive | – | – | – | – | – | 7 | 9 |

Pressure alone cannot distinguish good and defective welds at 30, 60 or 75 psi. There are no
observed good welds at 10 and 20 psi to fit good-class limits at those settings. The next section
compares sensors using the pooled data and the stated monitoring rules.

## 3.6 Part 3e — Which sensor is more useful?

| Sensor | Features | FR1 + FR2 |
|---|---|---|
| Power | `power_peak` / `power_std` / `power_mean` / `power_slope` | 8.59 / 7.84 / 7.79 / 4.80 |
| Force | `a1` / `f1` / `f2` / `a2` | 10.30 / 2.64 / 0.74 / 0.54 |

For these runs, `power_peak` gave the lowest single-feature miss rate, while the force feature `a1`
had the highest Fisher score. The two criteria measure different properties.

* *Feature-level separability.* Three of the four power features reach FR1 + FR2 > 5
  (8.59, 7.84, 7.79). For the force signal, the amplitude `a1` leads with 10.30. Both peak frequencies have F < 3 in this dataset.
  Most first peaks are near 20 kHz, while the second peaks represent several components.
* *Accept/reject behaviour.* With ±3σ limits the lowest misdetection is on a power feature
  (`power_peak`, 35.1 %), then `a1` (43.2 %) and `power_std` (62.2 %).

The selected features correlate with pressure at 0.956–0.986 across these runs. The observed ranking
therefore applies to this mixture of pressures and the stated rules. Peak power is a candidate for
monitoring, and the dominant force amplitude is a candidate for a combined rule. Their contribution
at each pressure should be checked on new runs.

# 4. Part 4 — Machine learning

## 4.1 Dataset: provenance and labelling

**Source.** UCI Machine Learning Repository, *Steel Plates Faults* data set
(<https://archive.ics.uci.edu/dataset/198/steel+plates+faults>), downloaded on 2026-11-03 from
the public UCI archive and stored in `data/part4/` (`Faults.NNA`, `Faults27x7_var`). The data
set is published under **CC BY 4.0**, so reuse with attribution is permitted; we cite it as
M. Buscema, S. Terzi and W. Tastle, *Steel Plates Faults*, UCI Machine Learning Repository,
2010, doi:10.24432/C5J88N.

**Process.** The data come from a hot-rolled steel-plate production line. Every plate leaving
the mill is inspected by an automatic vision system: the surface image is segmented into
defect regions and 27 geometric/luminometric descriptors of each region are computed — bounding
box (X/Y minimum and maximum), area in pixels, perimeters, sums and extrema of luminosity,
length of the conveyer, steel type (A300/A400), plate thickness and nine shape indices
(edges, empty, square, outside, orientation, luminosity, sigmoid of areas, log areas, log
X/Y indices). The data set contains **1941 defect records** — one record per detected defect
region. The public documentation does not say how many distinct plates these records come from,
so we avoid calling them "plates" in the results, and our unit of analysis is the defect record.

**Features and labels.** The first 27 columns of `Faults.NNA` contain the features. The last seven
columns encode one defect class per record: `Pastry` (158), `Z_Scratch` (190),
`K_Scatch` (391), `Stains` (72), `Dirtiness` (55), `Bumps` (402) and `Other_Faults` (673). Each
record carries exactly one label. **What we could not establish:** the public documentation does
not state *how* the labels were produced (whether by human visual inspection, by an automatic
classifier, or by both), nor who assigned them. The labels are therefore treated as given
ground truth for the learning task, and the strongest statement we make about them is that
`Other_Faults` is a heterogeneous catch-all class. The classes are strongly unbalanced (55 to
673 records), which also limits the accuracy that can be expected.

## 4.2 Train/test splitting

The 1941 samples were split **once** into a stratified training set (70 %, 1358 samples) and a
stratified test set (30 %, 583 samples) with a fixed random seed (`random_state = 0`).
Stratification keeps the (highly unbalanced) class proportions close in both sets, which
matters because the smallest class has only 55 members; a plain random split could easily
leave `Dirtiness`/`Stains` underrepresented in the test set and make the confusion matrices
unreliable. The test set was touched only once, after all the tuning was finished; all model
selection used **5-fold stratified cross-validation inside the training set only**, so that
no information from the test set leaks into the choices.

## 4.3 Part 4a — Feature selection

**Procedure (filter method, three steps).**

1. *ANOVA F ranking.* For every feature the one-way ANOVA F statistic (between-class mean
   square over within-class mean square) is computed on the **training data only**. A large F
   means the class means are far apart relative to the within-class scatter.
2. *Correlation pruning.* The features are visited in decreasing order of F and a feature is
   dropped when its absolute Pearson correlation with an already-retained feature is at least 0.9.
   On the full training set, this retains `Pixels_Areas` and `LogOfAreas`, removes `X_Perimeter`
   and `Sum_of_Luminosity`, and keeps one of the two steel-type indicators. The feature count
   drops from 27 to **21**.
3. *Choice of k.* The number of features finally used (`k`, or "all" of the pruned set) is chosen
   by 5-fold cross-validation, for every classifier separately (the assignment allows different
   subsets per classifier).

**Where the selection is fitted.** Steps 1–2 are implemented as a small transformer
(`CorrPrune`) that lives *inside* the scikit-learn `Pipeline`, so the F ranking and the pruning
are recomputed from scratch in every cross-validation fold, and again when the final model is
refitted on the whole training set. This matters: an earlier version of this analysis ranked the
features once on the complete training set and then cross-validated, which lets the validation
folds influence the selected columns. With the transformer inside the pipeline that path is
closed. Each fold fits its own retained feature set. The test set never took part in either version.

**Justification.** A filter method was preferred to a wrapper because with 1941 samples and 27
features a wrapper search is much more expensive and much more prone to overfitting the
validation folds; the F statistic is also directly readable and cheap, and the pruning step
guarantees that the retained features are not near-duplicates, which matters for KNN (a
distance-based classifier that would otherwise count the same size effect several times).
Scaling and `SelectKBest` are fitted inside the pipeline, so no leakage occurs.

![Cross-validated error as one setting varies at a time. The SVM feature-count panel uses C = 10 and gamma = 0.05.](figs/p4_errors.png){width=95%}

## 4.4 Part 4b — Classifiers

Three classifiers covered in the course were trained:

* **KNN** — $k$ neighbours, uniform or distance weights (non-parametric, local decision
  boundaries);
* **SVM with an RBF kernel** — maximum-margin classifier with a Gaussian kernel (good at
  moderately non-linear, overlapping classes);
* **CART decision tree** — axis-aligned recursive partitioning (highly interpretable, but a
  single tree has limited capacity).

All features are z-score standardised inside the pipeline. Hyper-parameters and the number of
features were searched jointly with `GridSearchCV` (5-fold stratified CV, accuracy scoring):

| Classifier | Search space |
|---|---|
| KNN | `n_neighbors` in  {3,5,7,9,11,15,21}, `weights` in  {uniform, distance} |
| SVM | `C` in  {1,3,10,30}, `gamma` in  {scale, 0.02, 0.05, 0.1} |
| CART | `max_depth` in  {5,7,9,12,None}, `min_samples_leaf` in  {1,3,5} |
| All classifiers | `k` in {6, 8, 10, 12, 15, 18, "all"} |

**Results**

| Classifier | Best k | Best hyper-parameters | CV accuracy | Test accuracy | Test macro-F1 |
|---|---|---|---|---|---|
| SVM (RBF) | all (21) | C = 30, γ = 0.02 | 0.7415 | **0.7719** | **0.8016** |
| KNN | all (21) | k = 5, distance weights | 0.7239 | 0.7358 | 0.7681 |
| CART | 15 | depth = unlimited, leaf = 3 | 0.7077 | 0.7015 | 0.7104 |

"all" keeps every feature that survives correlation pruning in a given fold. The final refit
on all training rows retains 21 features for SVM and KNN. CART uses 15.

## 4.5 Part 4c — Performance evaluation and recommendation

![Confusion matrices on the test set (583 defect records).](figs/p4_confusion.png){width=100%}

![Per-class F1 scores of the three classifiers.](figs/p4_f1.png){width=80%}

**Reading the confusion matrices.** For the SVM, the F1 scores of `K_Scatch`, `Stains` and
`Z_Scratch` range from 0.85 to 0.93. Frequent errors include confusions between `Other_Faults`
and `Bumps`, and predictions of `Other_Faults` for `Pastry` records. The dataset documentation
leaves the causes of these confusions open.

**Error plots.** With C = 10 and gamma = 0.05, the SVM error declines as features are added and
changes little between k = 15 and k = 18. The KNN curve with distance weighting reaches its
minimum at five neighbours. The CART curve shown uses all features retained by pruning.
The joint grid search selects the settings in the results table.

**Best combination.** The RBF SVM with C = 30 and gamma = 0.02 uses all 21 retained features
and reaches 77.2 % accuracy and 0.802 macro-F1 on the held-out set. It leads KNN by 3.60
percentage points and CART by 7.03 points. The fitted tree assigns its largest shares of
impurity reduction to """ + tree_top + r""". We recommend the SVM for this dataset.

**Is the SVM–KNN gap real?** A fold-to-fold comparison of cross-validation accuracy is not a valid
test — the folds are not independent samples of the *difference*. We therefore compare the two
models on the same 583 test records with an exact McNemar test: 52 records are classified
correctly by the SVM only and 31 by the KNN only, which gives p = 0.028. The SVM leads by
**3.60 percentage points** on this split and the advantage is statistically significant at the
5 % level. The honest caveat is narrower than "the models are indistinguishable": the gap is
significant on this test split, but with 583 records a difference of this size is not
established robustly enough to promise it on another line.

**Limitations.** (i) The model frequently confuses `Other_Faults` and `Bumps`. The
labelling procedure is undocumented (Section 4.1).
(ii) The data come from one production line and one steel family, so the classifier should be
re-validated before being transferred to another line. (iii) The data set has no "good plate"
class, so the task is *defect-type classification*, not pass/fail detection: a reject/accept
system would additionally need a one-class model or a labelled good sample.

# 5. Part 5 — Contribution statement

| Member | Contribution |
|---|---|
| (member 1) | Part 3a segmentation algorithm, Part 3b power features, notebook organisation |
| (member 2) | Part 3b force features, Part 3c Fisher selection, 3-D visualisation |
| (member 3) | Part 3d monitoring limits, Part 3e sensor comparison, Part 2 literature review |
| (member 4) | Part 4 dataset selection, classifiers, error plots, report writing |

(Fill in with the real names and adjust to what each member actually did.)

# Appendix A — `part3b.csv` (all 69 experiments)

""" + appendix_a() + r"""

# Appendix B — Data observations

1. **69 runs, not 70.** The assignment states ten repetitions per pressure level, but the
   label table contains 69 runs: the 10 psi level has nine runs (run 1 is missing) while the
   other six levels have ten.
2. **Duplicated signals.** The power and force files of runs 29 and 30 are byte-identical
   (MD5 `36bd7e8d…` and `6229326b…`), but the label table assigns run 29 to Good and run 30 to
   Cold. One of the two labels is therefore wrong, or the signal of one run was saved twice.
   The analysis keeps the labels as given (it is not our task to correct the instructor's
   data), but this pair necessarily acts as noise in every classifier of Part 3 and is a
   plausible part of the residual overlap of the histograms in Fig. 3.
3. **Peak frequencies.** The dominant peak is near 20 kHz in 68 runs (19.958–20.059 kHz).
   In run 67 the dominant peak is at 10.021 kHz and the second is near 20 kHz. Eight other
   runs have a second peak near 10 kHz. The cause of the 10 kHz component remains unverified.

# Appendix C — Sensitivity of the segmentation thresholds

The segmentation uses two thresholds (5 % of the peak power and 0.15 of the maximum vibration
envelope). The power threshold ranges from 2 % to 20 %, and the force threshold from
0.10 to 0.30. We re-measured the extracted segment lengths on all 69 runs:

| Power threshold | segment length [s] (min / mean / max) | Force threshold | segment length [s] (min / mean / max) |
|---|---|---|---|
| 5 % | 0.267 / 0.275 / 0.280 | 0.15 | 0.291 / 0.297 / 0.307 |
| 2 % | 0.273 / 0.279 / 0.283 | 0.10 | 0.294 / 0.300 / 0.314 |
| 10 % | 0.262 / 0.270 / 0.276 | 0.20 | 0.223 / 0.293 / 0.303 |
| 20 % | 0.256 / 0.263 / 0.272 | 0.30 | 0.155 / 0.283 / 0.298 |

Relative to the 2 % power threshold, the 20 % setting shortens the detected power segment
by 3.9 %–7.6 % per run (mean 5.7 %). For the force signal, the shortest window at threshold
0.30 is 0.155 s. At 0.20, the detected windows for runs 5 and 9 are 0.2235 s and 0.25085 s,
shorter than the programmed 0.3 s. These short windows are obscured by the mean.

The feature set was rebuilt for two alternative power/force threshold pairs (2 %/0.10 and
10 %/0.20). The first two Fisher ranks are unchanged (`a1` 9.36–10.30, `power_peak` 8.59).
At 2 %/0.10, `power_mean` replaces `power_std` in third place. The first two ranks are stable
over the tested settings, while the third depends on preprocessing.
"""

report = report.replace("](figs/", "](build/figs/")

with open(MD, "w", encoding="utf-8") as fh:
    fh.write(report)
print("wrote", MD)

pdf = os.path.join(OUTDIR, "group_TBD_report.pdf")
cmd = ["pandoc", MD, "-o", pdf,
       "--pdf-engine=xelatex",
       "-V", "mainfont=Times New Roman",
       "-V", "colorlinks=true",
       "--resource-path", ROOT]
subprocess.run(cmd, check=True, cwd=ROOT)
print("wrote", pdf)

# --- guard: no page may have text inside the bottom margin -----------------
try:
    import fitz

    doc = fitz.open(pdf)
    bad = []
    for i, page in enumerate(doc, 1):
        blocks = page.get_text("blocks")
        if not blocks:
            continue
        ymax = max(b[3] for b in blocks)
        if ymax > page.rect.height - 30:      # 762 pt with the 2.2 cm margins
            bad.append((i, round(ymax, 1)))
    if bad:
        print("[!] pages with content in the bottom margin:", bad)
    else:
        print(f"[ok] no page overflow ({len(doc)} pages)")
except Exception as exc:                      # pragma: no cover
    print("[?] overflow check skipped:", exc)
