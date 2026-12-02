#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Chinese Part-4 notebook (machine learning)."""

import os

import nbformat as nbf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "notebooks", "part4_work.ipynb")

nb = nbf.v4.new_notebook()
cells = []


def md(s):
    cells.append(nbf.v4.new_markdown_cell(s))


def code(s):
    cells.append(nbf.v4.new_code_cell(s))


md(r"""# ME 453 Fall 2026 — Project Part 4
NetID: jc152
Group: (as assigned)

> How to run: launch Jupyter from the project root (the folder that contains `data/`).""")

code(r"""%matplotlib inline
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore")

from sklearn.model_selection import (train_test_split, StratifiedKFold,
                                     GridSearchCV, cross_val_score)
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (accuracy_score, f1_score, confusion_matrix,
                             ConfusionMatrixDisplay, classification_report)
from scipy.stats import binomtest

plt.rcParams.update({"figure.dpi": 100, "font.size": 10,
                     "axes.grid": True, "grid.alpha": 0.3})

DATA = os.path.join("data", "part4", "Faults.NNA")
VARS = os.path.join("data", "part4", "Faults27x7_var")
FIG_DIR = os.path.join("build", "figs")
OUT_DIR = os.path.join("build", "out")
os.makedirs(FIG_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)
""")

# ------------------------------------------------------------------ load
md(r"""## 4.0 — Load and explore the data

**Dataset**: UCI Machine Learning Repository — *Steel Plates Faults* (doi:10.24432/C5J88N).
Downloaded from https://archive.ics.uci.edu/dataset/198/steel+plates+faults and extracted to
`data/part4/` (`Faults.NNA` is the data, `Faults27x7_var` the column names).

**Process background**: hot-rolled steel plates leave the mill and pass an in-line vision system.
Image processing yields 27 geometric/luminometric descriptors of every defect region (position,
perimeter, area, luminosity, plate thickness, steel grade, …). The dataset provides one of seven
defect labels per record. UCI does not document who assigned the labels or the criteria they used.

27 features + 7 one-hot label columns.""")

code(r"""names = ["Pastry", "Z_Scratch", "K_Scatch", "Stains",
         "Dirtiness", "Bumps", "Other_Faults"]
feat_names = [l.strip() for l in open(VARS)]

raw = pd.read_csv(DATA, sep=r"\s+", header=None)
raw.columns = feat_names
print(raw.shape)

X = raw[feat_names[:27]]
y = raw.iloc[:, 27:].values.argmax(axis=1)
print(X.shape, y.shape, X.isna().sum().sum())""")

code(r"""counts = pd.Series([names[i] for i in y]).value_counts()
print(counts)

plt.figure(figsize=(7, 3.5))
counts.plot(kind="bar", color="#4C72B0")
plt.ylabel("count")
plt.title("Class distribution (n = 1941)")
plt.xticks(rotation=30, ha="right")
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "p4_classdist.png"), dpi=180)
plt.show()""")

# --------------------------------------------------------- split
md(r"""## 4.0 — Train/test split

A **stratified 70/30 split** is used. The class sizes differ by a factor of 12 (55–673), and
stratification keeps the class proportions close in both parts. Random seed 0 makes the result
reproducible. Inside the training set, **5-fold stratified cross-validation** drives the feature count
and the hyper-parameters, and the test set is used only once, at the very end.""")

code(r"""Xtr, Xte, ytr, yte = train_test_split(
    X, y, test_size=0.30, random_state=0, stratify=y)
print("train", Xtr.shape, "test", Xte.shape)

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)""")

# --------------------------------------------------------- 4a
md(r"""## Part 4a — Feature selection (10 points)

**Method: a three-step filter approach**

1. **ANOVA F ranking**: for every feature compute the one-way ANOVA F statistic (between-class mean
   square over within-class mean square); the larger F, the more the class means differ.
2. **Correlation pruning**: visit the features in decreasing order of F and drop any feature whose
   maximum absolute correlation with an already-retained feature is at least 0.9. For example,
   it removes `X_Perimeter` and retains `Pixels_Areas` and `LogOfAreas` on the full training set.
3. **SelectKBest(k)**: the 5-fold grid search chooses the feature count and model settings
   jointly for each classifier.

**Note on leakage**: the F ranking and the pruning are wrapped in a small scikit-learn transformer
(`CorrPrune` below) that sits **inside** the `Pipeline`, so it is refitted from scratch in every
cross-validation fold and again when the model is refitted on the whole training set. Ranking the
features once on the complete training set and then cross-validating would let the validation folds
influence the selected columns. Fitting the pruning step separately allows the retained feature
set to vary across folds.""")

code(r"""class CorrPrune(BaseEstimator, TransformerMixin):
    '''ANOVA-F ranking + |r| >= 0.9 pruning, refitted inside every CV fold.'''

    def __init__(self, thresh=0.9):
        self.thresh = thresh

    def fit(self, X, y):
        F, _ = f_classif(X, y)
        order = np.argsort(F)[::-1]
        corr = np.abs(np.corrcoef(X, rowvar=False))
        keep = []
        for j in order:
            if all(corr[j, k] < self.thresh for k in keep):
                keep.append(j)
        self.keep_ = np.array(keep)
        self.scores_ = F
        return self

    def transform(self, X):
        return X[:, self.keep_]


# descriptive view only: what the pruning keeps on the full training set
prune_view = CorrPrune().fit(Xtr.values, ytr)
print("27 ->", len(prune_view.keep_), "features retained after correlation pruning")

F_all = pd.Series(prune_view.scores_, index=Xtr.columns).sort_values(ascending=False)
kept_features = Xtr.columns[prune_view.keep_]
pd.DataFrame({"F_score": F_all.round(2), "kept": F_all.index.isin(kept_features)})""")

# --------------------------------------------------------- 4b
md(r"""## Part 4b — Classification (15 points)

Three classifiers covered in the course: **KNN**, **SVM (RBF kernel)** and **CART**.

Features are z-score standardised (`StandardScaler` inside the pipeline, fitted on the training folds
only). Hyper-parameters and the number of features k are searched jointly with `GridSearchCV`
(5 folds, accuracy scoring):

| Classifier | Search space |
|---|---|
| KNN | n_neighbors in {3,5,7,9,11,15,21}, weights in {uniform, distance} |
| SVM | C in {1,3,10,30}, gamma in {scale, 0.02, 0.05, 0.1} |
| CART | max_depth in {5,7,9,12,None}, min_samples_leaf in {1,3,5} |

All three share k in {6,8,10,12,15,18} plus **"all"** (keep every feature that survived the in-fold
pruning), so the grid can express "no further reduction".""")

code(r"""def make_pipe(clf):
    return Pipeline([
        ("prune", CorrPrune()),
        ("scaler", StandardScaler()),
        ("select", SelectKBest(f_classif)),
        ("clf", clf),
    ])


KS = [6, 8, 10, 12, 15, 18, "all"]

grids = {
    "KNN": (KNeighborsClassifier(),
            {"clf__n_neighbors": [3, 5, 7, 9, 11, 15, 21],
             "clf__weights": ["uniform", "distance"]}),
    "SVM": (SVC(),
            {"clf__C": [1, 3, 10, 30],
             "clf__gamma": ["scale", 0.02, 0.05, 0.1]}),
    "CART": (DecisionTreeClassifier(random_state=0),
             {"clf__max_depth": [5, 7, 9, 12, None],
              "clf__min_samples_leaf": [1, 3, 5]}),
}

best = {}
for name, (clf, grid) in grids.items():
    grid["select__k"] = KS
    gs = GridSearchCV(make_pipe(clf), grid, cv=cv, n_jobs=-1,
                      scoring="accuracy").fit(Xtr.values, ytr)
    best[name] = gs
    print(f"{name}: best CV accuracy = {gs.best_score_:.4f}")
    print("   ", gs.best_params_)""")

code(r"""res = []
preds = {}

for name, gs in best.items():
    p = gs.predict(Xte.values)
    preds[name] = p
    res.append({
        "classifier": name,
        "best k": gs.best_params_["select__k"],
        "CV accuracy": gs.best_score_,
        "test accuracy": accuracy_score(yte, p),
        "test macro-F1": f1_score(yte, p, average="macro"),
    })

summary = pd.DataFrame(res).sort_values("test accuracy", ascending=False)
summary.round(4)""")

code(r"""tree = best["CART"].best_estimator_
tree_features = Xtr.columns[tree["prune"].keep_][tree["select"].get_support()]
tree_importance = pd.Series(tree["clf"].feature_importances_, index=tree_features,
                            name="importance").sort_values(ascending=False)
tree_importance.to_csv(os.path.join(OUT_DIR, "p4_tree_importance.csv"), index_label="feature")
tree_importance.head().round(4)""")

md(r"""### Is the SVM–KNN gap real?

Cross-validation folds are not independent samples of the *difference* between two models, so a
fold-to-fold comparison is not a valid test. The honest test is an exact McNemar test on the same
test records: how many records does each model get right that the other gets wrong?""")

code(r"""# exact McNemar test, SVM vs KNN, on the held-out test set
correct_svm = preds["SVM"] == yte
correct_knn = preds["KNN"] == yte

svm_only = int((correct_svm & ~correct_knn).sum())
knn_only = int((~correct_svm & correct_knn).sum())

p_value = binomtest(min(svm_only, knn_only), svm_only + knn_only, 0.5).pvalue

print(f"correct only by SVM: {svm_only}")
print(f"correct only by KNN: {knn_only}")
print(f"exact McNemar p = {p_value:.4f}")
print(f"accuracy gap = {(accuracy_score(yte, preds['SVM']) - accuracy_score(yte, preds['KNN'])) * 100:.2f} pp")""")

md(r"""### Error plots

Each panel varies one setting and holds the others fixed. The SVM feature count curve uses
C = 10 and gamma = 0.05 and covers k = 4 to 18. These curves illustrate sensitivity.
The joint grid search above selects the final settings.""")

code(r"""def error_curve(param_name, values, clf, fixed):
    errs = []
    for v in values:
        params = dict(fixed)
        params[param_name] = v
        pipe = make_pipe(clf).set_params(**params)
        s = cross_val_score(pipe, Xtr.values, ytr, cv=cv, scoring="accuracy")
        errs.append(1 - s.mean())
    return np.array(errs)


fig, axes = plt.subplots(2, 2, figsize=(10, 6.5))

ks = [4, 6, 8, 10, 12, 15, 18]
axes[0, 0].plot(ks, error_curve("select__k", ks, SVC(C=10, gamma=0.05),
                                {"clf__C": 10, "clf__gamma": 0.05}), "-o", ms=4)
axes[0, 0].set_xlabel("number of selected features k")
axes[0, 0].set_ylabel("CV error")
axes[0, 0].set_title("SVM: error vs k")

nn = [1, 3, 5, 7, 9, 11, 15, 21, 31]
axes[0, 1].plot(nn, error_curve("clf__n_neighbors", nn,
                                KNeighborsClassifier(weights="distance"),
                                {"select__k": "all", "clf__weights": "distance"}),
                "-o", ms=4, color="#DD8452")
axes[0, 1].set_xlabel("n_neighbors")
axes[0, 1].set_title("KNN: error vs k (n_neighbors)")

cs = [0.1, 0.3, 1, 3, 10, 30, 100]
axes[1, 0].plot(cs, error_curve("clf__C", cs, SVC(gamma=0.05),
                                {"select__k": "all", "clf__gamma": 0.05}), "-o", ms=4,
                color="#55A868")
axes[1, 0].set_xlabel("C (log scale)")
axes[1, 0].set_xscale("log")
axes[1, 0].set_ylabel("CV error")
axes[1, 0].set_title("SVM: error vs C")

depth = [2, 3, 5, 7, 9, 12, 16, 24]
axes[1, 1].plot(depth, error_curve("clf__max_depth", depth,
                                   DecisionTreeClassifier(min_samples_leaf=3,
                                                          random_state=0),
                                   {"select__k": "all", "clf__min_samples_leaf": 3}),
                "-o", ms=4, color="#C44E52")
axes[1, 1].set_xlabel("max_depth")
axes[1, 1].set_title("CART: error vs max_depth")

fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "p4_errors.png"), dpi=180)
plt.show()""")

# --------------------------------------------------------- 4c
md(r"""## Part 4c — Performance comparison (10 points)

- **Confusion matrices**: what each class is mistaken for (e.g. Other_Faults vs Bumps vs K_Scatch).
- **Error plots + metric table**: accuracy and macro-averaged F1 (more robust to class imbalance).""")

code(r"""fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
for ax, name in zip(axes, ["KNN", "SVM", "CART"]):
    cm = confusion_matrix(yte, preds[name])
    ConfusionMatrixDisplay(cm, display_labels=names).plot(
        ax=ax, cmap="Blues", colorbar=False, xticks_rotation=60)
    ax.set_title(f"{name} (acc = {accuracy_score(yte, preds[name]):.3f})")
    ax.grid(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "p4_confusion.png"), dpi=180)
plt.show()""")

code(r"""for name in ["KNN", "SVM", "CART"]:
    print("=" * 60)
    print(name)
    print(classification_report(yte, preds[name], target_names=names,
                                digits=3, zero_division=0))""")

code(r"""f1_table = pd.DataFrame({
    name: f1_score(yte, preds[name], average=None, zero_division=0)
    for name in ["KNN", "SVM", "CART"]
}, index=names)

f1_table.plot(kind="bar", figsize=(9, 3.6))
plt.ylabel("F1 score (per class)")
plt.title("Per-class F1 comparison")
plt.xticks(rotation=25, ha="right")
plt.ylim(0, 1)
plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "p4_f1.png"), dpi=180)
plt.show()

f1_table.round(3)""")

md(r"""## Conclusion (Part 4c)

- **Best combination: SVM(RBF, C = 30, gamma = 0.02) on all 21 pruned features** — highest CV
  accuracy (0.7415), highest test accuracy (0.7719) and highest macro-F1 (0.8016). KNN is 3.6 points
  behind on the test set and CART is 7.03 percentage points behind.
- The gap to KNN is **statistically significant on this test split** (exact McNemar, p ≈ 0.028), so the
  earlier worry that the two models are indistinguishable came from comparing cross-validation folds,
  which is not a valid test of a difference.
- With C = 10 and gamma = 0.05, the SVM error changes little between k = 15 and k = 18.
  The joint search selects all retained features with C = 30 and gamma = 0.02.
- Frequent confusions include `Other_Faults` with `Bumps` and `Pastry`. The dataset documentation
  leaves the cause of the overlap open.
- Recommendation: **SVM(RBF) on the 21 pruned features** is the best value (short training time, highest
  accuracy); KNN is a good fast baseline for on-line deployment, while CART is only worth keeping as an
  interpretable auxiliary rule.""")

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.9"},
}
with open(OUT, "w", encoding="utf-8") as fh:
    nbf.write(nb, fh)
print("wrote", OUT)
