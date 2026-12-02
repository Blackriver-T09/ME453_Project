#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Chinese Part-3 notebook (group#.ipynb placeholder)."""

import os

import nbformat as nbf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "notebooks", "part3_work.ipynb")

nb = nbf.v4.new_notebook()
cells = []


def md(s):
    cells.append(nbf.v4.new_markdown_cell(s))


def code(s):
    cells.append(nbf.v4.new_code_cell(s))


md(r"""# ME 453 Fall 2026 — Project Part 3
NetID: jc152
Group: (as assigned)

This notebook documents Part 3 (a–e) of the report. The data live in `data/part3/`:
`Power_Signals/`, `Force_Signals/` (69 `.TXT` files each) and `WeldClassification.xls`.

> How to run: launch Jupyter from the project root (the folder that contains `data/`), or
> change `PART3` below to the folder where the data actually are.""")

code(r"""%matplotlib inline
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import skew

plt.rcParams.update({
    "figure.dpi": 100,
    "font.size": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
})

PART3 = os.path.join("data", "part3")
FS_FORCE = 1.0e5          # force sampling rate: 100 kHz
COLORS = {"Cold": "tab:blue", "Excessive": "tab:red", "Good": "tab:green"}
""")

# ------------------------------------------------------------------ 3a
md(r"""## Part 3a — Automatic main-weld segmentation (5 points)

**Physical reasoning**

- Power signal: the welder delivers power only while the weld is on, so the power is ~0 before and
  after it. The **main-weld segment is the longest interval where the power stays above 5 % of its
  peak**.
- Force signal: while the transducer is energised the horn vibrates at ~20 kHz, which appears as a
  high-frequency ripple on the force trace. High-pass the force (subtract a moving average) and take
  its envelope: a large envelope means "vibrating". Every weld shows two vibration bursts — a short
  one right after contact (pre-weld) and the actual weld. During horn retraction (post-weld) the force
  decays monotonically, so the **main-weld segment is the last vibration burst**, whose length equals
  the programmed weld time of 0.3 s.

**Algorithm**

1. Compute the high-pass envelope $e(t)$ (400-sample moving window, ~4 ms).
2. Threshold it at $0.15\max e(t)$, merge fragments separated by less than 4 ms and drop bursts
   shorter than 0.15 s.
3. Take the start/end of the last burst as the main-weld boundaries; for the power signal take the
   longest burst instead.""")

code(r"""def find_runs(mask):
    '''Index pairs [(i0, i1), ...] of the True runs of a boolean array.'''
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    starts = np.r_[idx[0], idx[breaks + 1]]
    ends = np.r_[idx[breaks], idx[-1]]
    return list(zip(starts, ends))


def merge_runs(runs, max_gap):
    '''Merge runs that are separated by less than max_gap samples.'''
    if not runs:
        return runs
    merged = [list(runs[0])]
    for a, b in runs[1:]:
        if a - merged[-1][1] <= max_gap:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    return [(a, b) for a, b in merged]


def power_main_weld(t, y, frac=0.05, max_gap=20):
    '''Main-weld segment of a power signal: longest interval above frac*peak.'''
    runs = merge_runs(find_runs(y > frac * y.max()), max_gap)
    a, b = max(runs, key=lambda r: r[1] - r[0])
    return a, b


def force_main_weld(t, y, win=400, frac=0.15, min_len=0.15, max_gap=400):
    '''Main-weld segment of a force signal: the last of the vibration bursts.'''
    baseline = np.convolve(y, np.ones(win) / win, mode="same")
    env = np.convolve(np.abs(y - baseline), np.ones(win) / win, mode="same")
    runs = [r for r in merge_runs(find_runs(env > frac * env.max()), max_gap)
            if t[r[1]] - t[r[0]] > min_len]
    a, b = runs[-1]
    return a, b


def signal_path(kind, run):
    if kind == "power":
        return os.path.join(PART3, "Power_Signals", f"003_PWD_{run:03d}.TXT")
    return os.path.join(PART3, "Force_Signals", f"003_DLC_{run:03d}.TXT")""")

md(r"""### Representative example (one per signal type)

The figure below shows the raw signals of run 2. The dashed red lines are the main-weld boundaries
found automatically by the algorithm (power 0.019–0.298 s, force 0.916–1.218 s), consistent with the
example figures of the assignment.""")

code(r"""run_demo = 2

tp, yp = np.loadtxt(signal_path("power", run_demo)).T
a, b = power_main_weld(tp, yp)

tf, yf = np.loadtxt(signal_path("force", run_demo)).T
c, d = force_main_weld(tf, yf)

print(f"power main-weld: {tp[a]:.3f} - {tp[b]:.3f} s  (duration {tp[b]-tp[a]:.3f} s)")
print(f"force main-weld: {tf[c]:.3f} - {tf[d]:.3f} s  (duration {tf[d]-tf[c]:.3f} s)")

fig, axes = plt.subplots(2, 1, figsize=(9, 5.4))

axes[0].plot(tp, yp, lw=0.8)
for x in (tp[a], tp[b]):
    axes[0].axvline(x, color="crimson", ls="--", lw=1.4)
axes[0].set_xlim(0, 0.6)
axes[0].set_xlabel("time [s]")
axes[0].set_ylabel("power [W]")
axes[0].set_title(f"Power signal (run {run_demo}): raw signal with main-weld boundaries")

axes[1].plot(tf, yf, lw=0.5)
for x in (tf[c], tf[d]):
    axes[1].axvline(x, color="crimson", ls="--", lw=1.4)
axes[1].set_xlabel("time [s]")
axes[1].set_ylabel("force [N]")
axes[1].set_title(f"Force signal (run {run_demo}): raw signal with main-weld boundaries")

fig.tight_layout()
plt.show()""")

md(r"""**Does the algorithm work?** Over all 69 experiments the power segment starts between 0.018 and
0.031 s and ends between 0.297 and 0.298 s (length 0.267–0.280 s; the 5 % threshold trims the power
ramp-up), and the force segment is 0.291–0.307 s long, i.e. always the programmed 0.3 s weld time.
The segmentation is therefore stable over the whole 10–75 psi range.""")

# ------------------------------------------------------------------ 3b
md(r"""## Part 3b — Feature generation (8 points)

**Group A: process output signals (4 features)**

| Feature | Definition |
|---|---|
| `pressure` | Welding pressure (psi), recorded by the welder |
| `pre_height` | Stack height before welding (mm) |
| `height` | Stack height after welding (mm) |
| `height_change` | Height change = `pre_height` − `height` (mm) |

**Group B: time-domain features of the power signal (4 features)**

| Feature | Definition | Relevance to weld quality |
|---|---|---|
| `power_mean` | Mean power over the main-weld segment (W) | Average energy input: cold welds get too little, excessive welds too much |
| `power_peak` | Peak power over the segment (W) | Coupling strength at the start of the weld / rate of material softening |
| `power_std` | Standard deviation of the power (W) | Process stability: an unevenly bonded interface gives a more erratic trace |
| `power_slope` | Slope of a line fitted to the power over the whole segment (W/s) | Linear trend of the power. All 69 fits are positive (the initial rise dominates), so it is a trend measure and **not** a decay rate |

**Group C: frequency-domain features of the force signal (4 features)**

The main-weld segment is linearly detrended and Hann-windowed before the FFT. The **1st peak** is the
global maximum of the amplitude spectrum; the **2nd peak** is the largest remaining amplitude after
the ±2 kHz neighbourhood of the 1st peak has been blanked out.

| Feature | Definition |
|---|---|
| `f1` / `a1` | Frequency (Hz) / amplitude (N) of the 1st peak |
| `f2` / `a2` | Frequency (Hz) / amplitude (N) of the 2nd peak |

The 1st peak is the drive frequency of the transducer in 68 of the 69 runs (19.4–20.1 kHz); run 67
peaks at 10.02 kHz instead, so its 2nd peak is the 20 kHz component.

**Amplitude calibration.** Because the spectrum is Hann-windowed and scaled by 2/N, `a1` and `a2` are
*windowed-spectrum amplitudes*: they are lower than the physical peak amplitude by the coherent gain of
the window (about 0.5 for Hann). Compensating would roughly double both numbers, while the Fisher
ranking, the selected features and the accept/reject counts are invariant to that common scale factor.
We therefore keep the uncalibrated definition and name it explicitly.""")

code(r"""def spectrum(y, fs=FS_FORCE, fmin=100.0, mask=2000.0):
    '''Two dominant peaks of the main-weld amplitude spectrum: (f1, a1, f2, a2).'''
    n = np.arange(y.size)
    trend = np.polyval(np.polyfit(n, y, 1), n)
    x = y - trend
    x = x - x.mean()

    amp = np.abs(np.fft.rfft(x * np.hanning(x.size))) / x.size * 2.0
    f = np.fft.rfftfreq(x.size, 1.0 / fs)

    keep = f >= fmin                 # drop the low-frequency trend leakage
    f, amp = f[keep], amp[keep]

    i1 = int(np.argmax(amp))
    f1, a1 = float(f[i1]), float(amp[i1])

    amp2 = amp.copy()
    amp2[np.abs(f - f1) <= mask] = 0.0
    i2 = int(np.argmax(amp2))
    f2, a2 = float(f[i2]), float(amp2[i2])

    return f1, a1, f2, a2""")

code(r"""labels = pd.read_excel(os.path.join(PART3, "WeldClassification.xls"),
                        header=None, skiprows=7)
labels = labels.dropna(how="all").reset_index(drop=True)
labels.columns = ["run", "amplitude", "time", "pressure", "energy", "power",
                  "pre_height", "height", "max_load", "label"]
labels["run"] = labels["run"].astype(int)
labels["label"] = labels["label"].map({"I": "Cold", "II": "Excessive", "III": "Good"})
labels.head()""")

code(r"""rows = []
for _, r in labels.iterrows():
    run = r["run"]

    tp, yp = np.loadtxt(signal_path("power", run)).T
    a, b = power_main_weld(tp, yp)
    pw = yp[a:b + 1]
    tpw = tp[a:b + 1]

    tf, yf = np.loadtxt(signal_path("force", run)).T
    c, d = force_main_weld(tf, yf)
    f1, a1, f2, a2 = spectrum(yf[c:d + 1])

    rows.append({
        "run": run,
        "label": r["label"],
        "pressure": float(r["pressure"]),
        "pre_height": float(r["pre_height"]),
        "height": float(r["height"]),
        "height_change": float(r["pre_height"] - r["height"]),
        "power_mean": pw.mean(),
        "power_peak": pw.max(),
        "power_std": pw.std(),
        "power_slope": np.polyfit(tpw - tpw[0], pw, 1)[0],
        "f1": f1, "a1": a1, "f2": f2, "a2": a2,
    })

feat = pd.DataFrame(rows)
feat.to_csv(os.path.join("submission", "part3b.csv"), index=False)
print(feat.shape)
feat.head()""")

code(r"""FEATS = ["pressure", "pre_height", "height", "height_change",
         "power_mean", "power_peak", "power_std", "power_slope",
         "f1", "a1", "f2", "a2"]

feat[["run", "label"] + FEATS].round(3)""")

code(r"""feat.groupby("label")[FEATS].mean().round(3)""")

# ------------------------------------------------------------------ 3c
md(r"""## Part 3c — Feature selection with Fisher's ratio (5 points)

Fisher's ratio is a two-class separability measure:

$$F=\frac{(\mu_1-\mu_2)^2}{\sigma_1^2+\sigma_2^2}$$

It is computed for Good–Cold (FR1) and Good–Excessive (FR2), and the three features maximising
$\max(F_1+F_2)$ are selected.""")

code(r"""def fisher_ratio(xa, xb):
    xa, xb = np.asarray(xa, float), np.asarray(xb, float)
    return (xa.mean() - xb.mean()) ** 2 / (xa.var(ddof=1) + xb.var(ddof=1))


g = feat[feat.label == "Good"]
c_ = feat[feat.label == "Cold"]
e_ = feat[feat.label == "Excessive"]

fisher = pd.DataFrame({
    "feature": FEATS,
    "FR_good_cold": [fisher_ratio(g[f], c_[f]) for f in FEATS],
    "FR_good_excessive": [fisher_ratio(g[f], e_[f]) for f in FEATS],
})
fisher["sum"] = fisher.FR_good_cold + fisher.FR_good_excessive
fisher = fisher.sort_values("sum", ascending=False).reset_index(drop=True)
fisher.round(3)""")

code(r"""selected = fisher.feature[:3].tolist()
print("selected features:", selected)

fig = plt.figure(figsize=(7, 5.6))
ax = fig.add_subplot(111, projection="3d")
for lab in ["Cold", "Excessive", "Good"]:
    part = feat[feat.label == lab]
    ax.scatter(part[selected[0]], part[selected[1]], part[selected[2]],
               s=36, alpha=0.85, c=COLORS[lab], label=lab)
ax.set_xlabel(selected[0])
ax.set_ylabel(selected[1])
ax.set_zlabel(selected[2])
ax.set_title("3D scatter of the three selected features")
ax.legend(loc="upper left")
plt.show()""")

# ------------------------------------------------------------------ 3d
md(r"""## Part 3d — Control-chart-type monitoring limits (10 points)

**How the limits are determined.** The **Good class is treated as the in-control process**: for every
feature the limits are $\bar{x}\pm 3s$ ($s$ = sample standard deviation), i.e. the classical 3σ
control-chart rule, which gives a 0.27 % false-alarm probability for a normally distributed
in-control feature.

**Decision rule.** A weld is accepted when its feature value lies inside [LCL, UCL] and is flagged
otherwise.

- Misdetection: a Cold/Excessive weld that falls inside the limits (not flagged).
- False alarm: a Good weld that is flagged.""")

code(r"""limits = {}
for f in selected:
    x = g[f]
    limits[f] = (x.mean() - 3 * x.std(ddof=1), x.mean() + 3 * x.std(ddof=1))

fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
for ax, f in zip(axes, selected):
    bins = np.linspace(feat[f].min(), feat[f].max(), 18)
    for lab in ["Cold", "Excessive", "Good"]:
        ax.hist(feat.loc[feat.label == lab, f], bins=bins, alpha=0.55,
                color=COLORS[lab], label=lab)
    lo, hi = limits[f]
    ax.axvline(lo, color="k", ls="--", lw=1.2)
    ax.axvline(hi, color="k", ls="--", lw=1.2)
    ax.set_xlabel(f)
    ax.set_ylabel("count")
    ax.set_title(f"{f}: Good-class 3-sigma limits")
    ax.legend(fontsize=8)
fig.tight_layout()
plt.show()""")

code(r"""result = []
for f in selected:
    lo, hi = limits[f]
    inside = (feat[f] >= lo) & (feat[f] <= hi)

    is_good = feat.label == "Good"
    n_bad = int((~is_good).sum())
    n_good = int(is_good.sum())

    # a bad weld is MISSED when the rule accepts it (inside the limits);
    # a good weld is a FALSE ALARM when the rule rejects it (outside the limits)
    missed = int((inside & (~is_good)).sum())
    false_alarm = int(((~inside) & is_good).sum())

    cold = feat.label == "Cold"
    exc = feat.label == "Excessive"

    result.append({
        "feature": f,
        "LCL": lo,
        "UCL": hi,
        "missed / non-good": f"{missed} / {n_bad}",
        "misdetection rate": missed / n_bad,
        "cold missed": f"{int((inside & cold).sum())} / {int(cold.sum())}",
        "excessive missed": f"{int((inside & exc).sum())} / {int(exc.sum())}",
        "false alarm / good": f"{false_alarm} / {n_good}",
        "false alarm rate": false_alarm / n_good,
    })

pd.DataFrame(result).round(4)""")

code(r"""# the 0 % false alarm is fitted on the same 32 good welds, so check it leave-one-out
g = feat[feat.label == "Good"]

for f in selected:
    flagged = []
    for i in range(len(g)):
        rest = g.drop(g.index[i])[f]
        lo = rest.mean() - 3 * rest.std(ddof=1)
        hi = rest.mean() + 3 * rest.std(ddof=1)
        v = g[f].iloc[i]
        if v < lo or v > hi:
            flagged.append((int(g.run.iloc[i]), round(float(v), 1),
                            round(float(lo), 1), round(float(hi), 1)))
    print(f"{f:11s} good welds flagged when held out: {flagged if flagged else 'none'}")""")

md(r"""**Reading the results**

- Misdetection (bad welds the rule accepts): **35.1 %** for `power_peak`, **43.2 %** for `a1` and
  **62.2 %** for `power_std` — so the ranking of the three features is the opposite of a naive reading
  of the Fisher table.
- The three features fail on different parts. `a1` and `power_peak` catch 19/21 cold welds but accept
  14/16 and 11/16 excessive welds, whose amplitude overlaps the good 60–75 psi welds. `power_std`
  accepts 13/21 cold welds, **including all ten of the 20 psi cold welds**.
- The 0 % false-alarm rate is measured on the same 32 good welds that were used to fit the limits, so
  it is partly self-fulfilling; the leave-one-out check above shows that `power_peak` and `power_std`
  would flag the 75 psi good weld (run 65) when it is held out.
- Because no single feature separates the classes, the next step is a rule that uses several features
  jointly (Part 4).""")

# ------------------------------------------------------------------ 3e
md(r"""## Part 3e — Sensor analysis (2 points)

Fisher's ratio (FR1 + FR2) of the two sensor families:

| Sensor | Features | FR1 + FR2 |
|---|---|---|
| Power | `power_peak` / `power_std` / `power_mean` / `power_slope` | 8.59 / 7.84 / 7.79 / 4.80 |
| Force | `a1` / `f1` / `f2` / `a2` | 10.30 / 2.64 / 0.74 / 0.54 |

Conclusion: **the power signal is the more useful one for quality monitoring.**

1. Three of the four power features reach $F>5$, so their discrimination is consistent; for the force
   signal only `a1` (the amplitude of the 20 kHz peak) is useful, while the frequency features carry
   almost no information ($F<3$) because the vibration frequency is locked to the resonance of the
   transducer and does not depend on the quality of the joint. On the accept/reject side the best
   single limit is also a power feature (`power_peak`, 35.1 % misdetection versus 43.2 % for `a1` and
   62.2 % for `power_std`), so the two criteria agree on "power first" but disagree on *which* power
   feature. Note also that `power_std` alone accepts all ten 20 psi cold welds, so it should not be
   used on its own.
2. The power directly reflects the energy delivered to the interface, and that energy sets the weld
   penetration and the bond strength; the force signal is dominated by the fixture and clamping
   system and has more noise sources.
3. The monitoring limits agree: `power_std` misdetects 37.8 %, better than the 56.8 % of `a1`.

That said, the force `a1` is the single most discriminative feature (FR1 + FR2 = 10.30), so the
recommended set-up is the power features as the primary monitoring signal with `a1` as a complement.""")

code(r"""summary = fisher.copy()
summary["group"] = ["B" if f.startswith("power") else
                    ("A" if f in FEATS[:4] else "C") for f in summary.feature]
summary[["group", "feature", "FR_good_cold", "FR_good_excessive", "sum"]].round(3)""")

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.9"},
}
with open(OUT, "w", encoding="utf-8") as fh:
    nbf.write(nb, fh)
print("wrote", OUT)
