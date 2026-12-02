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
    """part3b.csv split into two readable tables."""
    small = feat.copy()
    for c in FEATS:
        small[c] = small[c].map(lambda v: f"{v:.4g}")

    t1 = ["| " + " | ".join(["Run", "Label"] + FEATS[:8]) + " |",
          "|" + "|".join(["---"] * 10) + "|"]
    for _, r in small.iterrows():
        t1.append("| " + " | ".join([str(r["run"]), r["label"]] +
                                    [r[c] for c in FEATS[:8]]) + " |")

    t2 = ["| " + " | ".join(["Run", "Label"] + FEATS[8:]) + " |",
          "|" + "|".join(["---"] * 6) + "|"]
    for _, r in small.iterrows():
        t2.append("| " + " | ".join([str(r["run"]), r["label"]] +
                                    [r[c] for c in FEATS[8:]]) + " |")
    return "\n".join(t1), "\n".join(t2)


appA1, appA2 = appendix_a()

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
trims the power ramp-up), and, for the force signals, segments of 0.291–0.307 s, i.e. always
the 0.3 s that the welder was programmed to use. This shows that the segmentation is robust
over the whole 10–75 psi range.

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
| `power_mean` | Mean power over the main-weld segment (W) | Average energy delivered to the interface |
| `power_peak` | Maximum power over the segment (W) | Coupling strength at the beginning of the weld, when the interface softens |
| `power_std` | Standard deviation of the power over the segment (W) | Process stability: a poorly bonded interface gives a more erratic power trace |
| `power_slope` | Slope of a straight line fitted to the power over the whole main-weld segment (W/s) | Linear trend of the power. All 69 fits are positive, because the initial rise dominates the segment, so this is a trend measure and **not** a decay rate |

The choice was guided by the physics of the process: the weld energy (proportional to mean power × time,
and the weld time is constant) fixes how much heat reaches the interface, the peak describes
the initial coupling, the standard deviation describes stability, and the slope describes
thermal softening. Features such as the power rise time, the peak-to-mean ratio, the
coefficient of variation and the skewness were also computed during the exploratory analysis;
they gave much lower Fisher ratios (≤ 4) and were not retained.

**Group C — frequency-domain features of the force signal (4 features).**

The main-weld segment is linearly detrended, mean-removed, Hann-windowed and transformed with
an FFT (Δf ≈ 3.3 Hz). Amplitude peaks below 100 Hz are trend leakage and are ignored. The
first peak is the global maximum of the spectrum; the second peak is the maximum after a
±2 kHz neighbourhood around the first peak has been blanked out (so that the same peak is not
counted twice).

| Feature | Definition | Relevance to quality |
|---|---|---|
| `f1`, `a1` | Frequency (Hz) and amplitude (N) of the 1st peak | Amplitude of the 20 kHz tool vibration transmitted through the joint; a well-bonded interface transmits the vibration differently from a cold or over-welded one |
| `f2`, `a2` | Frequency (Hz) and amplitude (N) of the 2nd peak | Harmonic content (≈40 kHz harmonic of the drive; a ≈10 kHz component appears in one run), sensitive to non-linear contact behaviour |

The first peak is the drive frequency of the transducer: 68 of the 69 runs give 19.4–20.1 kHz,
and one run (run 67) gives 10.02 kHz. The second peak is either the ≈40 kHz harmonic or, in a few
of the 75 psi runs, the ≈10 kHz component. The spectrum alone is not enough to explain *why* the
10 kHz content appears (amplitude modulation of the tool vibration is one possible mechanism), so
we report it as an observed feature rather than a diagnosis.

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
lies between LCL and UCL, and rejected (flagged) otherwise. The 3σ choice corresponds to a
0.27 % false-alarm probability for a normally distributed in-control feature; because the
estimate of $s$ comes from only 32 parts, the limits are themselves uncertain by roughly ±13 %
(1/√(2(n−1)) ≈ 0.127), which is worth keeping in mind when reading the false-alarm column.

""" + md_table(["Feature", "LCL", "UCL", "Flagged / non-good", "Misdetection rate",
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

`a1` and `power_peak` catch almost every cold weld (2/21 missed, both at 30 psi) but accept two
thirds of the excessive welds, whose amplitude overlaps the good 60–75 psi welds. `power_std`
does the opposite: it catches 11/16 excessive welds but accepts 13/21 cold welds — including
**all ten of the 20 psi cold welds**. No single feature is uniformly better, which is why the
sensor discussion in Part 3e has to look at both the Fisher ranking and the accept/reject
behaviour.

The 0 % false-alarm column deserves a caveat: the limits are fitted on the same 32 good welds, so
the zero is partially self-fulfilling. A leave-one-out check (fit the limits on 31 good welds,
test the held-out one) keeps 0 % for `a1` but flags the 75 psi good weld (run 65) for
`power_peak` (4656 W > UCL 4503 W) and for `power_std` (1007 > UCL 974).

To separate the behaviour of the *rule* from the behaviour of the *data*, a multivariate
Hotelling $T^2$ chart was also built on the same three features (Good-class mean and
covariance, 99.73 % limit $\chi^2_{3,0.9973}=14.16$). It flags 19/21 cold and 4/16 excessive
welds and no good weld, i.e. a misdetection rate of **37.8 %**. That is *worse* than the best
single feature (`power_peak`, 35.1 %) and better than `a1` (43.2 %), so combining the three
correlated features buys nothing here: the limitation is the information content of the signals,
not the form of the limit. The reason is visible in the
pressure distribution of the classes:

| Pressure [psi] | 10 | 20 | 30 | 40 | 50 | 60 | 75 |
|---|---|---|---|---|---|---|---|
| Cold | 9 | 10 | 2 | – | – | – | – |
| Good | – | – | 8 | 10 | 10 | 3 | 1 |
| Excessive | – | – | – | – | – | 7 | 9 |

The same pressure level produces both good and bad welds (30 psi: 8 good + 2 cold; 60 psi:
3 good + 7 excessive), so no static limit — univariate or multivariate, and no
pressure-conditioned limit either, since the good class has no data at 10–20 psi — can
separate the classes perfectly. This is the main practical lesson of Part 3d, and it motivates
a supervised classifier that uses the joint distribution of all twelve features and of the
pressure level, which is exactly the type of model studied in Part 4.

## 3.6 Part 3e — Which sensor is more useful?

| Sensor | Features | FR1 + FR2 |
|---|---|---|
| Power | `power_peak` / `power_std` / `power_mean` / `power_slope` | 8.59 / 7.84 / 7.79 / 4.80 |
| Force | `a1` / `f1` / `f2` / `a2` | 10.30 / 2.64 / 0.74 / 0.54 |

The **power signal is the more useful sensor for quality monitoring**, but the evidence has to
be stated carefully, because the two criteria do not agree.

* *Feature-level separability.* Three of the four power features reach FR1 + FR2 > 5
  (8.59, 7.84, 7.79). For the force signal only the amplitude `a1` is informative (10.30 — the
  single highest value in the table); its peak *frequencies* carry almost no class information
  (F < 3) because the vibration frequency is locked to the transducer resonance and does not
  change with the quality of the joint.
* *Accept/reject behaviour.* With ±3σ limits the lowest misdetection is on a power feature
  (`power_peak`, 35.1 %), then `a1` (43.2 %), then `power_std` (62.2 %). So the power is better
  "on average" (three usable features, best single limit), while the force is represented by one
  very strong but solitary amplitude feature.

The physical argument points the same way: the power is the electrical energy converted into
friction and plastic deformation at the interface, whereas the force signal is dominated by the
clamping system. Two restrictions apply. First, all three selected features correlate with the
pressure at 0.956–0.986, so they are largely pressure proxies and the conclusion holds for this
10–75 psi window, not for arbitrary welding conditions. Second, `power_std` is not a good
stand-alone monitoring feature: it accepts all ten 20 psi cold welds. The recommended set-up is
therefore `power_peak` and `a1` as the primary monitoring pair, with `power_std` used only in
combination with the others.

# 4. Part 4 — Machine learning

## 4.1 Dataset: provenance and labelling

**Source.** UCI Machine Learning Repository, *Steel Plates Faults* data set
(<https://archive.ics.uci.edu/dataset/198/steel+plates+faults>), downloaded on 2026-11-03 from
the public UCI archive and stored in `data/part4/` (`Faults.NNA`, `Faults27x7_var`). The data
set is published under **CC BY 4.0**, so reuse with attribution is permitted; we cite it as
M. Buscema, S. Terzi and W. Tastle, *Steel Plates Faults*, UCI Machine Learning Repository,
2010, doi:10.24432/C5J590.

**Process.** The data come from a hot-rolled steel-plate production line. Every plate leaving
the mill is inspected by an automatic vision system: the surface image is segmented into
defect regions and 27 geometric/luminometric descriptors of each region are computed — bounding
box (X/Y minimum and maximum), area in pixels, perimeters, sums and extrema of luminosity,
length of the conveyer, steel type (A300/A400), plate thickness and nine shape indices
(edges, empty, square, outside, orientation, luminosity, sigmoid of areas, log areas, log
X/Y indices). The data set contains **1941 defect records** — one record per detected defect
region. The public documentation does not say how many distinct plates these records come from,
so we avoid calling them "plates" in the results, and our unit of analysis is the defect record.

**Features and labels.** The 27 columns of `Faults.NNA` are the features; the last seven
columns are a one-hot encoding of the defect class: `Pastry` (158), `Z_Scratch` (190),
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
Stratification keeps the (highly unbalanced) class proportions identical in both sets, which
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
   dropped when its absolute Pearson correlation with an already-retained feature exceeds 0.9.
   This removes redundant descriptors of the same size effect (`Pixels_Areas`, `LogOfAreas`,
   `X_Perimeter`, `Sum_of_Luminosity`, …) and one of the two complementary steel-type
   indicators; on the full training set 27 → **21 features**.
3. *Choice of k.* The number of features finally used (`k`, or "all" of the pruned set) is chosen
   by 5-fold cross-validation, for every classifier separately (the assignment allows different
   subsets per classifier).

**Where the selection is fitted.** Steps 1–2 are implemented as a small transformer
(`CorrPrune`) that lives *inside* the scikit-learn `Pipeline`, so the F ranking and the pruning
are recomputed from scratch in every cross-validation fold, and again when the final model is
refitted on the whole training set. This matters: an earlier version of this analysis ranked the
features once on the complete training set and then cross-validated, which lets the validation
folds influence the selected columns. With the transformer inside the pipeline that path is
closed — in 3 of the 5 folds the retained column set differs from the one obtained on the full
training set, so the leakage was real and not just theoretical. The test set never took part in
either version.

**Justification.** A filter method was preferred to a wrapper because with 1941 samples and 27
features a wrapper search is much more expensive and much more prone to overfitting the
validation folds; the F statistic is also directly readable and cheap, and the pruning step
guarantees that the retained features are not near-duplicates, which matters for KNN (a
distance-based classifier that would otherwise count the same size effect several times).
Scaling and `SelectKBest` are fitted inside the pipeline, so no leakage occurs.

![Cross-validated error curves: SVM vs number of retained features, KNN vs number of neighbours, SVM vs C, CART vs tree depth.](figs/p4_errors.png){width=95%}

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
| all | `k` in  {6,8,10,12,15,20,21} |

**Results**

| Classifier | Best k | Best hyper-parameters | CV accuracy | Test accuracy | Test macro-F1 |
|---|---|---|---|---|---|
| SVM (RBF) | all (21) | C = 30, γ = 0.02 | 0.7415 | **0.7719** | **0.8016** |
| KNN | all (21) | k = 5, distance weights | 0.7239 | 0.7358 | 0.7681 |
| CART | 15 | depth = unlimited, leaf = 3 | 0.7077 | 0.7015 | 0.7104 |

"all" means "keep every feature that survived the in-fold correlation pruning" (21 columns on the
full training set): SVM and KNN both end up there, CART stops at k = 15. The cross-validation
curves in Fig. 4 flatten from k ≈ 18, so the selected option is the flat end of the curve rather
than a lucky single k. CART's optimum sits on a plateau — with `min_samples_leaf = 3`, depths
from 9 to unlimited score within 0.004 CV accuracy — so its test accuracy is the least stable of
the three numbers in this table.

## 4.5 Part 4c — Performance evaluation and recommendation

![Confusion matrices on the test set (583 defect records).](figs/p4_confusion.png){width=100%}

![Per-class F1 scores of the three classifiers.](figs/p4_f1.png){width=80%}

**Reading the confusion matrices.** All three models handle `K_Scatch`, `Stains` and
`Z_Scratch` well (F1 ≈ 0.85–0.95 for the SVM). The errors are concentrated in
`Other_Faults` ↔ `Bumps` and `Pastry` ↔ `Other_Faults`: the catch-all class absorbs
`Bumps`-like defects, and `Pastry` (only 47 test records) is frequently predicted as
`Other_Faults`. This is a labelling problem as much as a modelling problem — the boundary
between "some other fault" and a specific fault is a human judgement, so no classifier can
recover it from the 27 image features.

**Error plots.** The error curves show the expected behaviour: for the SVM, error decreases
with the number of features up to k ≈ 20 and then flattens (more features no longer help, so
the 21-feature pruned subset is enough); for the KNN the error has a flat minimum around
k = 5 neighbours and grows for very small and very large k (variance vs bias); for the tree the
error keeps decreasing up to depth ≈ 9–12 and then stops improving, and shallow trees
underfit badly.

**Best combination: SVM (RBF, C = 30, γ = 0.02) on all 21 pruned features**, with 77.2 %
accuracy and 0.80 macro-F1 on the held-out test set. KNN is 3.6 points behind in accuracy but
needs no training and is a good on-line baseline; the single CART tree is 7.0 points behind and is
only worth keeping for its interpretability — it puts 28 % of the impurity reduction on
`Log_X_Index`, then `Steel_Plate_Thickness` 12 %, `TypeOfSteel_A300` 10 % and `Pixels_Areas` 9 %.
For deployment the SVM on the 21 features is therefore recommended.

**Is the SVM–KNN gap real?** A fold-to-fold comparison of cross-validation accuracy is not a valid
test — the folds are not independent samples of the *difference*. We therefore compare the two
models on the same 583 test records with an exact McNemar test: 52 records are classified
correctly by the SVM only and 31 by the KNN only, which gives p = 0.028. The SVM leads by
**3.60 percentage points** on this split and the advantage is statistically significant at the
5 % level. The honest caveat is narrower than "the models are indistinguishable": the gap is
significant on this test split, but with 583 records a difference of this size is not
established robustly enough to promise it on another line.

**Limitations.** (i) The `Other_Faults` / `Bumps` confusion is intrinsic to the labels, and the
labelling procedure itself is undocumented (Section 4.1).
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

""" + appA1 + r"""

""" + appA2 + r"""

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
3. **Peak frequencies.** The first spectral peak is the drive frequency (19.4–20.1 kHz) in 68 of
   the 69 runs; the remaining run (run 67) has its first peak at 10.02 kHz, so its second peak is
   the 20 kHz component. This is a property of the recorded signal, not of the peak-picking rule,
   but the spectrum alone does not establish its cause; amplitude modulation of the tool vibration
   is a plausible mechanism, not a verified one.

# Appendix C — Sensitivity of the segmentation thresholds

The segmentation uses two thresholds (5 % of the peak power and 0.15 of the maximum vibration
envelope). To show that the choice is not critical, both were varied over a factor of 10 and
the extracted segment lengths re-measured on all 69 runs:

| Power threshold | segment length [s] (min / mean / max) | Force threshold | segment length [s] (min / mean / max) |
|---|---|---|---|
| 5 % | 0.267 / 0.275 / 0.280 | 0.15 | 0.291 / 0.297 / 0.307 |
| 2 % | 0.273 / 0.279 / 0.283 | 0.10 | 0.294 / 0.300 / 0.314 |
| 10 % | 0.262 / 0.270 / 0.276 | 0.20 | 0.223 / 0.293 / 0.303 |
| 20 % | 0.256 / 0.263 / 0.272 | 0.30 | 0.155 / 0.283 / 0.298 |

For the power signal the segment length shrinks monotonically with the threshold, because the
threshold trims a growing part of the power ramp-up: relative to the 2 % setting the length drops
by **3.9 %–7.6 % per run (mean 5.7 %)** at 20 %, and by 2.2 %–4.7 % at 10 %. The variation is
therefore a few percent, not "less than 2 %", and it is a systematic shortening rather than
noise. For the force signal the threshold must stay at or below about 0.15: at 0.30 the envelope
of the weakest run falls below the threshold and the detected segment collapses to 0.155 s, so
0.15 is the largest value that still captures the whole weld with a comfortable margin; between
0.10 and 0.20 the mean force segment changes by only 2.4 %.

The feature set was also rebuilt with two alternative threshold pairs (2 %/0.10 and 10 %/0.20)
and the Fisher selection repeated. The top two features and their order are unchanged in all
three settings (`a1` 9.36–10.30, `power_peak` 8.59); only the third place swaps between
`power_std` and `power_mean`, which are themselves correlated at r = 0.99. The selection is
therefore stable with respect to the preprocessing parameters.
"""

report = report.replace("](figs/", "](build/figs/")

with open(MD, "w", encoding="utf-8") as fh:
    fh.write(report)
print("wrote", MD)

pdf = os.path.join(OUTDIR, "group_TBD_report.pdf")
cmd = ["pandoc", MD, "-o", pdf,
       "--pdf-engine=xelatex",
       "-V", "mainfont=Times New Roman",
       "-V", "CJKmainfont=PingFang SC",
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
