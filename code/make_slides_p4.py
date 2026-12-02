#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 6-minute project deck (16:9) with a small design system.

Design decisions (adapted from the ui-ux-pro-max design-system search):
  * one accent family (deep blue) + one semantic colour (teal = good, red = bad)
  * every content slide: kicker -> title -> hairline rule -> content -> footer
  * content lives in cards on a light surface, never bare text on white
  * figures get a card frame + caption; key numbers get their own stat blocks
  * no emoji, one font family, fixed 0.75 in margins
"""

import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "build", "figs")
OUT = os.path.join(ROOT, "build", "video", "ME453_project_slides.pptx")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# ---------------------------------------------------------------- design tokens
INK = RGBColor(0x0F, 0x17, 0x2A)
BODY = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
PRIMARY = RGBColor(0x1E, 0x40, 0xAF)
ACCENT = RGBColor(0x25, 0x63, 0xEB)
TEAL = RGBColor(0x0E, 0x9F, 0x6E)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xDC, 0x26, 0x26)
SURFACE = RGBColor(0xF8, 0xFA, 0xFC)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PALE = RGBColor(0xBF, 0xD4, 0xE8)

FONT = "Arial"
W, H = 13.333, 7.5
MARGIN = 0.75
CONTENT_W = W - 2 * MARGIN

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


# ---------------------------------------------------------------- primitives
def rect(slide, x, y, w, h, fill=None, line=None, lw=1.0,
         shape=MSO_SHAPE.RECTANGLE, radius=None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(lw)
    shp.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    shp.text_frame.word_wrap = True
    return shp


def text(slide, x, y, w, h, runs, size=16, color=BODY, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    """runs: str (may contain newlines) or list of (str, {overrides})."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor

    paras = runs if isinstance(runs, list) else [(runs, {})]
    first = True
    for txt, opts in paras:
        for line in txt.split("\n"):
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.alignment = opts.get("align", align)
            p.line_spacing = opts.get("spacing", spacing)
            run = p.add_run()
            run.text = line
            f = run.font
            f.name = FONT
            f.size = Pt(opts.get("size", size))
            f.bold = opts.get("bold", bold)
            f.color.rgb = opts.get("color", color)
    return box


def bullet_block(slide, x, y, w, items, size=15, gap=0.72, color=BODY, marker=ACCENT):
    for i, item in enumerate(items):
        top = y + i * gap
        rect(slide, x, top + 0.11, 0.09, 0.09, fill=marker)
        text(slide, x + 0.27, top, w - 0.27, gap, item, size=size, color=color,
             spacing=1.2)


def header(slide, kicker, title, subtitle=None, rule=True):
    text(slide, MARGIN, 0.50, CONTENT_W, 0.26, kicker.upper(), size=10, bold=True,
         color=ACCENT)
    text(slide, MARGIN, 0.78, CONTENT_W, 0.60, title, size=26, bold=True, color=INK,
         spacing=0.95)
    if subtitle:
        text(slide, MARGIN, 1.40, CONTENT_W, 0.30, subtitle, size=13, color=MUTED)
    if rule:
        rect(slide, MARGIN, 1.76, CONTENT_W, 0.012, fill=LINE)


def footer(slide, n, total=12):
    rect(slide, MARGIN, 6.95, CONTENT_W, 0.01, fill=LINE)
    text(slide, MARGIN, 7.04, 7.0, 0.24, "ME 453  ·  Group 1  ·  Fall 2026",
         size=9, color=MUTED)
    text(slide, W - MARGIN - 1.2, 7.04, 1.2, 0.24, f"{n} / {total}", size=9,
         color=MUTED, align=PP_ALIGN.RIGHT)


def card(slide, x, y, w, h, fill=SURFACE, line=LINE):
    return rect(slide, x, y, w, h, fill=fill, line=line, lw=0.75,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)


def picture(slide, name, x, y, max_w, max_h):
    path = os.path.join(FIG, name)
    if not os.path.exists(path):
        return None
    from PIL import Image
    iw, ih = Image.open(path).size
    aspect = iw / ih
    w = min(max_w, max_h * aspect)
    h = w / aspect
    slide.shapes.add_picture(path, Inches(x), Inches(y), width=Inches(w),
                            height=Inches(h))
    return w, h


def figure_card(slide, name, x, y, w, h, caption):
    card(slide, x, y, w, h)
    pad = 0.20
    picture(slide, name, x + pad, y + pad, w - 2 * pad, h - 2 * pad - 0.30)
    text(slide, x + pad, y + h - 0.30, w - 2 * pad, 0.22, caption, size=9,
         color=MUTED)


def stat(slide, x, y, w, value, label, color=INK):
    text(slide, x, y, w, 0.52, value, size=30, bold=True, color=color, spacing=0.9)
    text(slide, x, y + 0.50, w, 0.44, label, size=10, color=MUTED, spacing=1.1)


def new_slide(kicker, title, subtitle=None):
    s = prs.slides.add_slide(BLANK)
    header(s, kicker, title, subtitle)
    return s

# ================================================================== 1 title
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, W, H, fill=INK)
rect(s, 0, 0, 0.16, H, fill=ACCENT)
text(s, 1.15, 1.95, 10.5, 0.3, "ME 453  ·  DATA SCIENCE IN MANUFACTURING QUALITY CONTROL",
     size=11, bold=True, color=PALE)
text(s, 1.15, 2.40, 11.0, 1.9, "Steel-plate defect\nclassification", size=42, bold=True,
     color=WHITE, spacing=0.95)
rect(s, 1.15, 4.45, 1.5, 0.05, fill=ACCENT)
text(s, 1.15, 4.72, 10.8, 0.9,
     "Part 4: a leak-free machine-learning pipeline on 1941 defect records",
     size=17, color=PALE, spacing=1.1)
text(s, 1.15, 5.90, 11.0, 0.9,
     [("Group 1  ·  Jiayang Chen  ·  Zhongrui Gong  ·  Gongzan Wei",
       {"size": 12, "color": WHITE}),
      ("6-minute executive summary of Part 4  ·  December 2026", {"size": 10, "color": MUTED})],
     spacing=1.5)

# ================================================================== 2 context
s = new_slide("Context in 30 seconds", "Why we escalated from control limits to a classifier",
              "Our Part 3 study: 69 ultrasonic welds, power and force signals, 3 quality classes")
text(s, MARGIN, 2.02, 5.9, 0.26, "THE PART 3 RESULT, IN ONE LINE", size=10, bold=True,
     color=ACCENT)
card(s, MARGIN, 2.40, 5.90, 2.05)
text(s, MARGIN + 0.30, 2.58, 5.3, 1.75,
     "Power features separate the classes best (Fisher ratio 8.6–10.3), and the power sensor "
     "is the one to trust. But static 3-sigma limits on a single feature still accept "
     "35–62 % of the bad welds.",
     size=13, color=BODY, spacing=1.35)
text(s, MARGIN, 4.72, 5.9, 0.9,
     "Same pressure can give a good and a bad weld, so the decision has to use several "
     "features jointly — that is what Part 4 does, on a different, larger data set.",
     size=11, color=MUTED, spacing=1.3)

figure_card(s, "p2_0.png", 6.95, 2.02, 5.65, 2.15,
            "Cold / excessive / good: the labels of the Part 3 study")
for i, (lab, val, col) in enumerate([("Cold", "21", ACCENT), ("Excessive", "16", RED),
                                    ("Good", "32", TEAL)]):
    x = 6.95 + i * 1.90
    text(s, x, 4.45, 1.7, 0.26, val, size=15, bold=True, color=col)
    text(s, x + 0.60, 4.49, 1.2, 0.24, lab, size=10, color=MUTED)
card(s, 6.95, 4.95, 5.65, 0.95, fill=RGBColor(0xEF, 0xF6, 0xFF))
text(s, 7.15, 5.08, 5.2, 0.7,
     "Part 4 takes the lesson to 1941 records and 7 classes, with a supervised model "
     "instead of a single threshold.",
     size=10.5, color=PRIMARY, spacing=1.25)
footer(s, 2)

# ================================================================== 3 dataset
s = new_slide("Part 4  ·  the data set", "1941 defect records, 27 features, 7 classes",
              "UCI Steel Plates Faults — in-line vision inspection of hot-rolled plate")
figure_card(s, "p4_classdist.png", MARGIN, 2.02, 6.55, 4.05,
            "Class distribution: 55 (Dirtiness) … 673 (Other_Faults)")
for i, (v, lb) in enumerate([("1 941", "defect records"), ("27", "image features"),
                             ("7", "defect classes")]):
    x = 7.50 + i * 1.72
    card(s, x, 2.02, 1.56, 1.05)
    text(s, x + 0.16, 2.16, 1.25, 0.40, v, size=16, bold=True, color=INK)
    text(s, x + 0.16, 2.62, 1.25, 0.40, lb, size=9, color=MUTED)
text(s, 7.50, 3.26, 5.10, 0.80,
     "Features are geometric and luminometric descriptors of each defect region; one "
     "record = one defect region.",
     size=10.5, color=MUTED, spacing=1.25)
card(s, 7.50, 4.18, 5.10, 1.10, fill=RGBColor(0xFF, 0xF7, 0xED))
text(s, 7.70, 4.32, 4.70, 0.85,
     "Two honest limitations: classes are imbalanced 12:1, and the documentation does not "
     "say how labels were produced.",
     size=10.5, color=AMBER, spacing=1.25)
text(s, 7.50, 5.50, 5.10, 0.55,
     [("Licence: CC BY 4.0  ·  archive.ics.uci.edu/dataset/198", {"size": 9, "color": MUTED}),
      ("Labels treated as given ground truth, not as verified physics", {"size": 9, "color": MUTED})],
     spacing=1.5)
footer(s, 3)

# ================================================================== 4 feature selection
s = new_slide("Part 4a  ·  feature selection", "From 27 features to 21 — refitted inside every fold",
              "ANOVA F ranking, then pruning of the collinear duplicates")
text(s, MARGIN, 2.00, 6.1, 0.26, "TOP OF THE ANOVA F RANKING", size=10, bold=True, color=ACCENT)
bars = [("Log_X_Index", 318.2), ("LogOfAreas", 286.1), ("Pixels_Areas", 210.1),
        ("Sum_of_Luminosity", 190.3), ("Edges_Y_Index", 178.9)]
for i, (nm, v) in enumerate(bars):
    y = 2.38 + i * 0.52
    text(s, MARGIN, y, 2.3, 0.26, nm, size=11, color=BODY)
    rect(s, MARGIN + 2.35, y + 0.04, 2.6 * v / 318.2, 0.20, fill=ACCENT)
    text(s, MARGIN + 2.35 + 2.6 * v / 318.2 + 0.10, y - 0.01, 0.8, 0.26, f"{v:.0f}",
         size=10, bold=True, color=INK)
text(s, MARGIN, 5.05, 5.9, 1.2,
     "Spotted the problem: `Pixels_Areas`, `LogOfAreas`, `X_Perimeter` and `Sum_of_Luminosity` "
     "measure the same size effect, so the ranking repeats itself.",
     size=10.5, color=MUTED, spacing=1.3)

card(s, 6.55, 2.00, 6.05, 1.45)
text(s, 6.78, 2.14, 5.6, 0.26, "PRUNING RULE", size=9, bold=True, color=TEAL)
text(s, 6.78, 2.42, 5.6, 0.95,
     "Walk down the F ranking; drop a feature if |r| > 0.9 with one already kept. "
     "27 → 21 columns, no near-duplicates left.",
     size=10.5, color=BODY, spacing=1.3)
card(s, 6.55, 3.55, 6.05, 1.45)
text(s, 6.78, 3.69, 5.6, 0.26, "WHERE IT IS FITTED", size=9, bold=True, color=TEAL)
text(s, 6.78, 3.97, 5.6, 0.95,
     "Inside the pipeline: refitted in every CV fold. Ranking once on the whole training set "
     "would let validation folds pick the columns — 3 of 5 folds then keep a different set.",
     size=10.5, color=BODY, spacing=1.3)
card(s, 6.55, 5.10, 6.05, 1.10, fill=RGBColor(0xF0, 0xFD, 0xF4))
text(s, 6.78, 5.22, 5.6, 0.90,
     "How many to keep is decided by the CV curve, not by taste: the error flattens from k ≈ 18, "
     "and SVM and KNN end up keeping all 21.",
     size=10, color=BODY, spacing=1.25)
footer(s, 4)

# ================================================================== 5 split + leakage
s = new_slide("Part 4b  ·  protocol", "One split, one test, no information leaks",
              "Stratified 70 / 30 on 1941 records: 1358 train, 583 test")
steps = [("1", "Split", "stratified 70 / 30\n1358 / 583 records"),
         ("2", "Select", "F ranking + |r| > 0.9\nrefitted per fold"),
         ("3", "Train", "KNN · SVM (RBF) · CART\n5-fold grid search"),
         ("4", "Test", "583 records\ntouched once")]
bw, bgap = 2.86, 0.28
for i, (num, name, sub) in enumerate(steps):
    x = MARGIN + i * (bw + bgap)
    card(s, x, 2.05, bw, 1.85)
    rect(s, x + 0.26, 2.27, 0.32, 0.32, fill=ACCENT,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
    text(s, x + 0.26, 2.32, 0.32, 0.24, num, size=11, bold=True, color=WHITE,
         align=PP_ALIGN.CENTER)
    text(s, x + 0.26, 2.73, bw - 0.48, 0.30, name, size=14, bold=True, color=INK)
    text(s, x + 0.26, 3.09, bw - 0.48, 0.68, sub, size=10, color=MUTED, spacing=1.25)
    if i < 3:
        text(s, x + bw + 0.03, 2.80, 0.22, 0.28, "›", size=18, bold=True, color=LINE)

card(s, MARGIN, 4.15, 5.85, 1.35, fill=RGBColor(0xF0, 0xFD, 0xF4))
text(s, MARGIN + 0.26, 4.28, 5.3, 0.26, "WHY STRATIFIED", size=9, bold=True, color=TEAL)
text(s, MARGIN + 0.26, 4.55, 5.3, 0.85,
     "Smallest class = 55 records. A plain random split could leave it almost absent from the "
     "test set and make the confusion matrices meaningless.",
     size=10, color=BODY, spacing=1.25)
card(s, 6.75, 4.15, 5.85, 1.35, fill=RGBColor(0xEF, 0xF6, 0xFF))
text(s, 7.01, 4.28, 5.3, 0.26, "WHY NO LEAKAGE", size=9, bold=True, color=ACCENT)
text(s, 7.01, 4.55, 5.3, 0.85,
     "Scaler, pruning and k-selection all live in the pipeline; the test set is never used for "
     "a decision until the final table.",
     size=10, color=BODY, spacing=1.25)
text(s, MARGIN, 5.75, CONTENT_W, 0.80,
     [("Search space", {"size": 10, "bold": True, "color": ACCENT}),
      ("k in {6 … 18, all}  ·  KNN neighbours in {3 … 21}, weights {uniform, distance}  ·  "
       "SVM C in {1, 3, 10, 30}, gamma in {scale, 0.02, 0.05, 0.1}  ·  tree depth in {5 … 12, None}",
       {"size": 10, "color": MUTED})],
     spacing=1.5)
footer(s, 5)

# ================================================================== 6 classifiers
s = new_slide("Part 4b  ·  the three classifiers", "Three different biases on the same features",
              "All standardised inside the pipeline; hyper-parameters tuned by 5-fold CV")
models = [
    ("KNN", "local voting", ACCENT,
     ["k = 3 … 21 neighbours", "uniform / distance weights", "no training cost",
      "sensitive to irrelevant features"]),
    ("SVM (RBF)", "wide margin in a lifted space", PRIMARY,
     ["C = 1 … 30 (margin strength)", "gamma = scale, 0.02, 0.05, 0.1", "handles overlapping classes",
      "decision boundary is smooth"]),
    ("CART", "axis-aligned rules", TEAL,
     ["max_depth = 5 … 12, None", "min_samples_leaf = 1, 3, 5", "rules are directly readable",
      "one tree has limited capacity"]),
]
cw, gap = 3.86, 0.32
for i, (name, tag, col, items) in enumerate(models):
    x = MARGIN + i * (cw + gap)
    card(s, x, 2.05, cw, 3.40)
    rect(s, x, 2.05, cw, 0.06, fill=col)
    text(s, x + 0.28, 2.26, cw - 0.56, 0.32, name, size=15, bold=True, color=INK)
    text(s, x + 0.28, 2.60, cw - 0.56, 0.30, tag, size=10, color=MUTED)
    for j, it in enumerate(items):
        rect(s, x + 0.28, 3.10 + j * 0.52 + 0.10, 0.08, 0.08, fill=col)
        text(s, x + 0.50, 3.10 + j * 0.52, cw - 0.78, 0.46, it, size=10.5, color=BODY,
             spacing=1.2)
card(s, MARGIN, 5.62, CONTENT_W, 0.85, fill=RGBColor(0xF8, 0xFA, 0xFC))
text(s, MARGIN + 0.28, 5.76, CONTENT_W - 0.56, 0.60,
     "The point is not which algorithm is fashionable: it is that the three have different "
     "failure modes, so their comparison says something about the data.",
     size=10.5, color=MUTED, spacing=1.25)
footer(s, 6)

# ================================================================== 7 results
s = new_slide("Part 4c  ·  results", "The SVM wins, and the gap to KNN is significant",
              "Held-out test set: 583 defect records, used exactly once")
figure_card(s, "p4_confusion.png", MARGIN, 1.95, CONTENT_W, 2.90,
            "Confusion matrices — errors concentrate on Other_Faults ↔ Bumps ↔ Pastry")
rows = [("Model", "k", "CV acc.", "Test acc.", "Macro-F1"),
        ("SVM (RBF)", "all", "0.741", "0.772", "0.802"),
        ("KNN", "all", "0.724", "0.736", "0.768"),
        ("CART", "15", "0.708", "0.702", "0.710")]
tx, ty = MARGIN, 5.10
colx = [tx + 0.15, tx + 1.95, tx + 2.95, tx + 4.55, tx + 6.20]
for i, row in enumerate(rows):
    y = ty + i * 0.34
    if i == 0:
        rect(s, tx, y - 0.05, 7.55, 0.34, fill=RGBColor(0xEF, 0xF6, 0xFF))
    elif i == 1:
        rect(s, tx, y - 0.05, 7.55, 0.34, fill=RGBColor(0xF0, 0xFD, 0xF4))
    for j, cell in enumerate(row):
        bold = (i <= 1)
        col = INK if i == 0 else (TEAL if i == 1 else BODY)
        text(s, colx[j], y, 1.5, 0.28, cell, size=11, bold=bold, color=col)
card(s, 8.85, 4.98, 3.73, 1.35, fill=WHITE)
text(s, 9.08, 5.10, 3.3, 1.15,
     "SVM beats KNN by 3.6 pp on the same 583 records\n(exact McNemar: 52 vs 31, p = 0.028).",
     size=10, color=MUTED, spacing=1.3)
footer(s, 7)

# ================================================================== 8 per-class
s = new_slide("Part 4c  ·  where the errors sit", "Two classes are easy, three are hard",
              "Per-class F1 on the test set — the aggregate accuracy hides this")
figure_card(s, "p4_f1.png", MARGIN, 2.02, 7.40, 3.60,
            "Per-class F1 of the three classifiers")
card(s, 8.30, 2.02, 4.28, 3.60)
text(s, 8.55, 2.18, 3.8, 0.26, "READING IT", size=9, bold=True, color=ACCENT)
lines = [("Easy", TEAL), ("K_Scatch 0.93, Stains 0.93, Z_Scratch 0.85 — distinct geometry.", None),
         ("Hard", AMBER), ("Pastry 0.66, Bumps 0.70, Other_Faults 0.71 — overlapping shapes.", None),
         ("Why", RED), ("Other_Faults is a catch-all; labels are human and undocumented.", None)]
y = 2.50
for txt, col in lines:
    if col is not None:
        text(s, 8.55, y, 3.8, 0.24, txt.upper(), size=9, bold=True, color=col)
        y += 0.28
    else:
        text(s, 8.55, y, 3.8, 0.62, txt, size=10, color=BODY, spacing=1.25)
        y += 0.72
text(s, MARGIN, 5.78, CONTENT_W, 0.60,
     "This is a labelling ceiling as much as a modelling one: the 27 image features do not "
     "contain what distinguishes \"some other fault\" from a specific fault.",
     size=10.5, color=MUTED, spacing=1.3)
footer(s, 8)

# ================================================================== 9 curves
s = new_slide("Part 4c  ·  error curves", "How the hyper-parameters were chosen",
              "5-fold cross-validated error, not test-set tuning")
figure_card(s, "p4_errors.png", MARGIN, 2.02, 8.00, 3.90,
            "Error vs number of features, KNN neighbours, SVM C, tree depth")
card(s, 8.80, 2.02, 3.78, 3.90)
text(s, 9.02, 2.18, 3.4, 0.26, "WHAT IT TELLS US", size=9, bold=True, color=ACCENT)
notes = [("k (features)", "error falls until k ≈ 18, then flat → keep all 21 pruned columns."),
         ("KNN neighbours", "minimum at 5; too few = variance, too many = bias."),
         ("SVM C", "flat between 3 and 30, rises above 100 → not sensitive."),
         ("Tree depth", "improves to depth ≈ 9 then plateaus → capacity limit.")]
y = 2.50
for head, body in notes:
    text(s, 9.02, y, 3.4, 0.24, head, size=10, bold=True, color=INK)
    text(s, 9.02, y + 0.24, 3.4, 0.55, body, size=9.5, color=MUTED, spacing=1.2)
    y += 0.84
text(s, MARGIN, 6.08, CONTENT_W, 0.50,
     "CART's optimum is a plateau (depths 9 to unlimited within 0.004 CV accuracy): its test "
     "number is the least stable of the three.",
     size=10, color=MUTED, spacing=1.25)
footer(s, 9)

# ================================================================== 10 take-aways
s = new_slide("Conclusion", "What we would hand to the line engineer")
items = [
    ("Use SVM(RBF) on the 21 pruned features",
     "77.2 % accuracy and 0.80 macro-F1; 3.6 points above KNN (significant on this split, "
     "p = 0.028) and 7.0 above a single tree."),
    ("Feature selection has to live inside the pipeline",
     "Refitting the F ranking and the pruning per fold changed the retained columns in 3 of 5 "
     "folds; doing it once on the whole training set would have quietly biased the CV."),
    ("The remaining error is a labelling problem",
     "Other_Faults / Bumps / Pastry overlap, and the label provenance is undocumented, so more "
     "model capacity will not fix it — better labels or more sensing would."),
    ("Why a classifier at all",
     "Part 3 showed that static 3-sigma limits accept 35–62 % of bad welds when the same "
     "pressure yields good and bad parts; a multivariate model is the honest escalation."),
]
for i, (head, body) in enumerate(items):
    y = 1.95 + i * 1.22
    rect(s, MARGIN, y, 0.05, 0.74, fill=ACCENT if i < 3 else TEAL)
    text(s, MARGIN + 0.30, y, 6.4, 0.30, head, size=13, bold=True, color=INK)
    text(s, MARGIN + 0.30, y + 0.34, 11.4, 0.66, body, size=10.5, color=MUTED, spacing=1.25)
footer(s, 10)

# ================================================================== 11 thanks
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, W, H, fill=INK)
rect(s, 0, 0, 0.16, H, fill=ACCENT)
text(s, 1.15, 2.75, 11.0, 0.9, "Thank you", size=42, bold=True, color=WHITE)
text(s, 1.15, 3.75, 11.0, 0.45, "Questions are welcome", size=17, color=PALE)
rect(s, 1.15, 4.50, 1.5, 0.05, fill=ACCENT)
text(s, 1.15, 4.80, 11.0, 0.35, "Group 1  ·  ME 453 Fall 2026  ·  Part 4", size=11,
     color=MUTED)

prs.save(OUT)
print(f"wrote {OUT}  ({len(prs.slides._sldIdLst)} slides)")
