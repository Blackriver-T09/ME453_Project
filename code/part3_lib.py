"""ME 453 Project - Part 3 library.

a) automatic main-weld segment extraction (power & force)
b) 12 features -> part3b.csv
c) Fisher's ratio selection + 3D plot
d) histograms, monitoring limits, misdetection rate
e) sensor comparison numbers
"""

import os

import numpy as np
import pandas as pd
from scipy.signal import find_peaks
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PART3 = os.path.join(ROOT, "data", "part3")
FIG = os.path.join(ROOT, "build", "figs")
OUT = os.path.join(ROOT, "build", "out")
os.makedirs(FIG, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

FS_FORCE = 1.0e5  # force sampling rate [Hz]


# ---------------------------------------------------------------- utilities
def find_runs(mask):
    """List of (i0, i1) index pairs of the True runs of a boolean array."""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    starts = np.r_[idx[0], idx[breaks + 1]]
    ends = np.r_[idx[breaks], idx[-1]]
    return list(zip(starts, ends))


def merge_runs(runs, max_gap):
    """Merge runs separated by less than max_gap samples."""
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
    """Main-weld segment of a power signal.

    The delivered power is ~0 outside the weld, so the main-weld segment is
    the longest stretch where the power stays above `frac` of its peak.
    """
    runs = merge_runs(find_runs(y > frac * y.max()), max_gap)
    a, b = max(runs, key=lambda r: r[1] - r[0])
    return a, b


def force_main_weld(t, y, win=400, frac=0.15, min_len=0.15, max_gap=400):
    """Main-weld segment of a force signal.

    The horn vibrates at ~20 kHz only while the transducer is energised, so the
    envelope of the high-pass filtered force marks the vibrating stages.  Two
    bursts appear: a short one right after contact (the pre-weld stage) and the
    real weld.  The main-weld segment is the *last* burst, i.e. the one that ends
    when the force collapses at horn retraction (the post-weld stage).
    """
    baseline = np.convolve(y, np.ones(win) / win, mode="same")
    env = np.convolve(np.abs(y - baseline), np.ones(win) / win, mode="same")
    runs = [r for r in merge_runs(find_runs(env > frac * env.max()), max_gap)
            if t[r[1]] - t[r[0]] > min_len]
    a, b = runs[-1]
    return a, b


def spectrum(y, fs=FS_FORCE, fmin=100.0, mask=2000.0):
    """Amplitude spectrum and its two dominant peaks.

    The linear trend (force still relaxing during the weld) is removed first,
    the segment is Hann-windowed, and frequencies below `fmin` are dropped.
    The 1st peak is the global maximum, the 2nd peak is the maximum after the
    neighbourhood of the 1st peak (+- `mask` Hz) has been blanked out.
    """
    n = np.arange(y.size)
    trend = np.polyval(np.polyfit(n, y, 1), n)
    x = y - trend
    x = x - x.mean()
    amp = np.abs(np.fft.rfft(x * np.hanning(x.size))) / x.size * 2.0
    f = np.fft.rfftfreq(x.size, 1.0 / fs)
    keep = f >= fmin
    f, amp = f[keep], amp[keep]

    i1 = int(np.argmax(amp))
    a1, f1 = float(amp[i1]), float(f[i1])
    amp2 = amp.copy()
    amp2[np.abs(f - f1) <= mask] = 0.0
    i2 = int(np.argmax(amp2))
    a2, f2 = float(amp2[i2]), float(f[i2])
    return f, amp, (f1, a1, f2, a2)


# ------------------------------------------------------------ labels table
def load_labels():
    df = pd.read_excel(os.path.join(PART3, "WeldClassification.xls"),
                       header=None, skiprows=7)
    df = df.dropna(how="all").reset_index(drop=True)
    df.columns = ["run", "amplitude", "time", "pressure", "energy", "power",
                  "pre_height", "height", "max_load", "label"]
    df["run"] = df["run"].astype(int)
    df["label"] = df["label"].map({"I": "Cold", "II": "Excessive", "III": "Good"})
    return df


def signal_path(kind, run):
    name = f"003_PWD_{run:03d}.TXT" if kind == "power" else f"003_DLC_{run:03d}.TXT"
    folder = "Power_Signals" if kind == "power" else "Force_Signals"
    return os.path.join(PART3, folder, name)


# ----------------------------------------------------------------- features
FEATS = ["pressure", "pre_height", "height", "height_change",
         "power_mean", "power_peak", "power_std", "power_slope",
         "f1", "a1", "f2", "a2"]

GROUPS = {"A": FEATS[0:4], "B": FEATS[4:8], "C": FEATS[8:12]}


def build_features(verbose=True):
    labels = load_labels()
    rows = []
    for _, r in labels.iterrows():
        run = r["run"]

        tp, yp = np.loadtxt(signal_path("power", run)).T
        a, b = power_main_weld(tp, yp)
        pw, tpw = yp[a:b + 1], tp[a:b + 1]

        tf, yf = np.loadtxt(signal_path("force", run)).T
        c, d = force_main_weld(tf, yf)
        f1, a1, f2, a2 = spectrum(yf[c:d + 1])[2]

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
            "pw_start": tp[a], "pw_end": tp[b],
            "fo_start": tf[c], "fo_end": tf[d],
        })
        if verbose:
            print(f"run {run:3d} {r['label']:9s} power[{tp[a]:.3f},{tp[b]:.3f}] "
                  f"force[{tf[c]:.3f},{tf[d]:.3f}] f1={f1:8.1f} f2={f2:8.1f}")
    return pd.DataFrame(rows)


# ------------------------------------------------------------ Fisher ratio
def fisher_ratio(xa, xb):
    """Fisher's ratio (mu_1 - mu_2)^2 / (sigma_1^2 + sigma_2^2)."""
    xa, xb = np.asarray(xa, float), np.asarray(xb, float)
    return (xa.mean() - xb.mean()) ** 2 / (xa.var(ddof=1) + xb.var(ddof=1))


def fisher_table(df):
    out = []
    for f in FEATS:
        g = df.loc[df.label == "Good", f].values
        c = df.loc[df.label == "Cold", f].values
        e = df.loc[df.label == "Excessive", f].values
        r1, r2 = fisher_ratio(g, c), fisher_ratio(g, e)
        out.append({"feature": f, "FR_good_cold": r1,
                    "FR_good_excessive": r2, "sum": r1 + r2})
    return pd.DataFrame(out).sort_values("sum", ascending=False)


# --------------------------------------------------------------- figures
def plot_segment_examples(df, run=None):
    ex = df.iloc[0] if run is None else df[df.run == run].iloc[0]
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.6))

    p = np.loadtxt(signal_path("power", ex["run"]))
    axes[0].plot(p[:, 0], p[:, 1], lw=0.8)
    for x in (ex["pw_start"], ex["pw_end"]):
        axes[0].axvline(x, color="crimson", ls="--", lw=1.4)
    axes[0].set_xlim(0, 0.6)
    axes[0].set_xlabel("time [s]")
    axes[0].set_ylabel("power [W]")
    axes[0].set_title(f"Power signal, run {ex['run']}: auto-detected main-weld segment")

    f = np.loadtxt(signal_path("force", ex["run"]))
    axes[1].plot(f[:, 0], f[:, 1], lw=0.5)
    for x in (ex["fo_start"], ex["fo_end"]):
        axes[1].axvline(x, color="crimson", ls="--", lw=1.4)
    axes[1].set_xlabel("time [s]")
    axes[1].set_ylabel("force signal [recorded units]")
    axes[1].set_title(f"Force signal, run {ex['run']}: auto-detected main-weld segment")

    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "p3a_segments.png"), dpi=150)
    plt.close(fig)


def plot_3d(df, sel):
    colors = {"Cold": "tab:blue", "Excessive": "tab:red", "Good": "tab:green"}
    fig = plt.figure(figsize=(7.5, 5.8))
    ax = fig.add_subplot(111, projection="3d")
    for lab in ["Cold", "Excessive", "Good"]:
        g = df[df.label == lab]
        ax.scatter(g[sel[0]], g[sel[1]], g[sel[2]], s=34, alpha=0.85,
                   c=colors[lab], label=lab)
    ax.set_xlabel(sel[0])
    ax.set_ylabel(sel[1])
    ax.set_zlabel(sel[2])
    ax.set_title("3D scatter of the three selected features")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "p3c_3d.png"), dpi=150)
    plt.close(fig)


def good_limits(x, k=3.0):
    """Control-chart style limits of the Good class: mean +- k * s."""
    return x.mean() - k * x.std(ddof=1), x.mean() + k * x.std(ddof=1)


def plot_histograms(df, sel, limits):
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
    colors = {"Cold": "tab:blue", "Excessive": "tab:red", "Good": "tab:green"}
    for ax, f in zip(axes, sel):
        bins = np.linspace(df[f].min(), df[f].max(), 18)
        for lab in ["Cold", "Excessive", "Good"]:
            ax.hist(df.loc[df.label == lab, f], bins=bins, alpha=0.55,
                    color=colors[lab], label=lab)
        lo, hi = limits[f]
        ax.axvline(lo, color="k", ls="--", lw=1.2)
        ax.axvline(hi, color="k", ls="--", lw=1.2)
        ax.set_xlabel(f)
        ax.set_ylabel("count")
        ax.set_title(f"{f}: Good-class 3-sigma limits")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "p3d_hist.png"), dpi=150)
    plt.close(fig)


def detection_stats(df, f, lo, hi):
    """Confusion of the accept/reject rule.

    A bad weld is *misdetected* (missed) when it falls INSIDE the limits, i.e. when it is
    accepted; a good weld is a false alarm when it falls OUTSIDE the limits.
    """
    inside = (df[f] >= lo) & (df[f] <= hi)
    good = df.label == "Good"
    n_good = int(good.sum())
    n_bad = int((~good).sum())
    miss = int((inside & ~good).sum())       # bad welds accepted  -> missed
    fa = int((~inside & good).sum())         # good welds rejected -> false alarm
    per_class = {}
    for lab in ("Cold", "Excessive"):
        m = df.label == lab
        per_class[lab] = f"{int((inside & m).sum())}/{int(m.sum())}"
    return {"feature": f, "lower": lo, "upper": hi,
            "missed": miss, "n_bad": n_bad,
            "misdetection_rate": miss / n_bad,
            "false_alarm": fa, "n_good": n_good,
            "false_alarm_rate": fa / n_good,
            "missed_cold": per_class["Cold"],
            "missed_excessive": per_class["Excessive"]}
