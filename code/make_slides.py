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
text(s, 1.15, 1.90, 10.5, 0.3, "ME 453  ·  DATA SCIENCE IN MANUFACTURING QUALITY CONTROL",
     size=11, bold=True, color=PALE)
text(s, 1.15, 2.35, 11.0, 1.9, "Quality monitoring of\nultrasonic welding",
     size=42, bold=True, color=WHITE, spacing=0.95)
rect(s, 1.15, 4.40, 1.5, 0.05, fill=ACCENT)
text(s, 1.15, 4.68, 10.8, 0.9,
     "From raw sensor signals to control limits and machine-learning classifiers",
     size=17, color=PALE, spacing=1.1)
text(s, 1.15, 5.90, 11.0, 0.9,
     [("Group 1  ·  Jiayang Chen  ·  Zhongrui Gong  ·  Gongzan Wei",
       {"size": 12, "color": WHITE}),
      ("Project report and 6-minute executive summary  ·  December 2026",
       {"size": 10, "color": MUTED})],
     spacing=1.5)

# ================================================================== 2 problem
s = new_slide("The problem", "A good weld is invisible from the outside",
              "Ultrasonic welding: 20 kHz lateral vibration, 0.3 s per weld, solid-state bond")
text(s, MARGIN, 2.02, 6.1, 0.26, "WHAT WE CAN MEASURE", size=10, bold=True, color=ACCENT)
bullet_block(s, MARGIN, 2.30, 6.05, [
    "Two signals per weld: electrical power (W) and clamping force (N)",
    "Quality only shows up in a destructive peel test",
    "Labels come from a peel test: Cold, Excessive or Good",
    "Same pressure can give a good and a bad weld → class limits are the hard part",
], size=14, gap=0.68)

figure_card(s, "p2_0.png", 7.00, 2.05, 5.60, 2.15,
            "The three failure modes (course material)")

card(s, 7.00, 4.45, 5.60, 1.55, fill=RGBColor(0xF0, 0xFD, 0xF4))
text(s, 7.25, 4.62, 5.1, 0.26, "THE CONSTRAINT", size=9, bold=True, color=TEAL)
text(s, 7.25, 4.92, 5.1, 0.95,
     "The label arrives only after the part is destroyed, so a monitoring rule has to be "
     "validated on 69 labelled welds and then trusted on unseen ones.",
     size=10.5, color=BODY, spacing=1.3)

for i, (lab, val, col) in enumerate([("Cold", "21", ACCENT), ("Excessive", "16", RED),
                                    ("Good", "32", TEAL)]):
    x = 7.00 + i * 1.90
    text(s, x, 6.18, 1.7, 0.26, val, size=15, bold=True, color=col)
    text(s, x + 0.62, 6.22, 1.2, 0.24, lab, size=10, color=MUTED)
footer(s, 2)

# ================================================================== 3 segmentation
s = new_slide("Part 3a  ·  preprocessing", "Keep only the 0.3 s that is actually welding",
              "Automatic segmentation of all 138 signals — no manual cropping")
bullet_block(s, MARGIN, 2.05, 5.30, [
    "Power: nothing is delivered outside the weld → longest run above 5 % of the peak",
    "Force: two vibration bursts; the last one is the weld (force collapses at horn retraction)",
    "Envelope + threshold 0.15, merge gaps < 4 ms, drop bursts < 0.15 s",
    "Self-check: force segment 0.291–0.307 s ≡ the programmed 0.3 s",
], size=14, gap=0.98)
figure_card(s, "p3a_segments.png", 6.40, 2.02, 6.20, 4.60,
            "Run 2: power 0.019–0.298 s, force 0.916–1.218 s")
footer(s, 3)

# ================================================================== 4 features
s = new_slide("Part 3b  ·  feature generation", "Twelve numbers per weld, three families",
              "Everything downstream is built on this table (part3b.csv)")

cards = [
    ("A", "Process outputs", ACCENT,
     ["pressure  (psi)", "pre_height  (mm)", "height  (mm)", "height_change  (mm)"],
     "how much material was consolidated"),
    ("B", "Power, time domain", PRIMARY,
     ["power_mean  (W)", "power_peak  (W)", "power_std  (W)", "power_slope  (W/s)"],
     "energy input, coupling, stability"),
    ("C", "Force, frequency domain", TEAL,
     ["f1 / a1  —  1st peak", "f2 / a2  —  2nd peak", "detrended + Hann window",
      "amplitude spectrum"],
     "how the joint transmits 20 kHz vibration"),
]

cw, gap = 3.86, 0.32
for i, (tag, name, col, items, why) in enumerate(cards):
    x = MARGIN + i * (cw + gap)
    card(s, x, 2.00, cw, 3.55)
    rect(s, x, 2.00, cw, 0.06, fill=col)
    rect(s, x + 0.28, 2.26, 0.40, 0.40, fill=col,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
    text(s, x + 0.28, 2.33, 0.40, 0.26, tag, size=13, bold=True, color=WHITE,
         align=PP_ALIGN.CENTER)
    text(s, x + 0.80, 2.34, cw - 1.05, 0.30, name, size=12, bold=True, color=INK)
    for j, it in enumerate(items):
        text(s, x + 0.28, 2.92 + j * 0.40, cw - 0.56, 0.30, it, size=11, color=BODY)
    rect(s, x + 0.28, 4.62, cw - 0.56, 0.01, fill=LINE)
    text(s, x + 0.28, 4.78, cw - 0.56, 0.68, why, size=10, color=MUTED, spacing=1.2)

card(s, MARGIN, 5.78, CONTENT_W, 0.85, fill=RGBColor(0xEF, 0xF6, 0xFF))
text(s, MARGIN + 0.28, 5.95, CONTENT_W - 0.56, 0.55,
     "12 features × 69 welds = the table part3b.csv, in the column order required by the "
     "assignment (run, label, A, B, C).",
     size=11, color=PRIMARY, spacing=1.25)
footer(s, 4)

# ================================================================== 5 Fisher
s = new_slide("Part 3c  ·  feature selection", "Which three features separate the classes?",
              "Fisher's ratio: distance between class centres over the spread inside them")
card(s, MARGIN, 2.00, 5.50, 1.00)
text(s, MARGIN + 0.28, 2.24, 0.9, 0.4, "F =", size=18, bold=True, color=INK)
text(s, MARGIN + 1.00, 2.20, 4.3, 0.6, "( μ₁ − μ₂ )²  /  ( σ₁² + σ₂² )", size=17,
     color=PRIMARY)
text(s, MARGIN, 3.18, 5.50, 0.62,
     "Good–Cold (FR1) and Good–Excessive (FR2);\nkeep the three features with the largest FR1 + FR2.",
     size=11, color=MUTED, spacing=1.3)

text(s, MARGIN, 4.02, 5.4, 0.24, "SELECTED", size=9, bold=True, color=ACCENT)
rows = [("a1", "10.30", TEAL, True), ("power_peak", "8.59", BODY, True),
        ("power_std", "7.84", BODY, True), ("pressure", "7.75", MUTED, False)]
for i, (name, val, col, taken) in enumerate(rows):
    y = 4.34 + i * 0.44
    text(s, MARGIN, y, 3.2, 0.28, name, size=12, bold=taken, color=col)
    text(s, MARGIN + 3.3, y, 1.5, 0.28, val, size=12, bold=taken, color=col,
         align=PP_ALIGN.RIGHT)
    rect(s, MARGIN, y + 0.32, 5.45, 0.008, fill=LINE)
text(s, MARGIN, 6.28, 5.45, 0.5,
     "Note: the three are correlated (r = 0.96–0.99) — they are all pressure proxies.",
     size=10, color=MUTED, spacing=1.2)

figure_card(s, "p3c_3d.png", 6.60, 2.00, 6.00, 4.60,
            "Three classes in the selected space — clusters touch mid-range")
footer(s, 5)

# ================================================================== 6 limits
s = new_slide("Part 3d  ·  monitoring limits", "Where to draw the line, and what it costs",
              "Good class as the in-control process → limits = mean ± 3 s")
stat(s, MARGIN, 1.92, 2.5, "35.1 %", "misdetection · power_peak", TEAL)
stat(s, MARGIN + 2.75, 1.92, 2.5, "43.2 %", "misdetection · a1", AMBER)
stat(s, MARGIN + 5.50, 1.92, 2.5, "62.2 %", "misdetection · power_std", RED)
card(s, MARGIN + 8.30, 1.88, 3.53, 1.05, fill=WHITE)
text(s, MARGIN + 8.52, 2.02, 3.1, 0.85,
     "0 % false alarm — by construction,\nbecause the limits come from the Good class",
     size=10, color=MUTED, spacing=1.25)
figure_card(s, "p3d_hist.png", MARGIN, 3.12, CONTENT_W, 3.30,
            "Histograms per class with the Good-class 3σ limits (dashed)")
text(s, MARGIN, 6.55, CONTENT_W, 0.26,
     "Bad welds the rule accepts: a1 and power_peak miss excessive welds; power_std misses "
     "every 20 psi cold weld.",
     size=10, color=MUTED)
footer(s, 6)

# ================================================================== 7 sensor
s = new_slide("Part 3e  ·  sensor analysis", "Trust the power signal, keep the force amplitude",
              "Fisher ratio (FR1 + FR2) of every feature, grouped by sensor")
card(s, MARGIN, 2.00, 5.75, 3.35)
text(s, MARGIN + 0.28, 2.18, 5.1, 0.26, "POWER", size=10, bold=True, color=ACCENT)
for i, (nm, v) in enumerate([("power_peak", 8.59), ("power_std", 7.84),
                             ("power_mean", 7.79), ("power_slope", 4.80)]):
    y = 2.58 + i * 0.62
    text(s, MARGIN + 0.28, y, 2.5, 0.28, nm, size=12, color=BODY)
    bar_w = 1.85 * v / 10.3
    rect(s, MARGIN + 2.85, y + 0.04, bar_w, 0.20, fill=ACCENT)
    text(s, MARGIN + 2.85 + bar_w + 0.10, y, 0.8, 0.28, f"{v:.2f}", size=11,
         bold=True, color=INK)

card(s, MARGIN + 6.03, 2.00, 5.77, 3.35)
text(s, MARGIN + 6.31, 2.18, 5.1, 0.26, "FORCE", size=10, bold=True, color=TEAL)
for i, (nm, v) in enumerate([("a1", 10.30), ("f1", 2.64), ("f2", 0.74), ("a2", 0.54)]):
    y = 2.58 + i * 0.62
    text(s, MARGIN + 6.31, y, 2.5, 0.28, nm, size=12, color=BODY)
    bar_w = 1.85 * v / 10.3
    fill = TEAL if i == 0 else RGBColor(0x94, 0xA3, 0xB8)
    rect(s, MARGIN + 8.88, y + 0.04, bar_w, 0.20, fill=fill)
    text(s, MARGIN + 8.88 + bar_w + 0.10, y, 0.8, 0.28, f"{v:.2f}", size=11,
         bold=True, color=INK)

card(s, MARGIN, 5.62, CONTENT_W, 0.92, fill=RGBColor(0xEF, 0xF6, 0xFF))
text(s, MARGIN + 0.28, 5.76, CONTENT_W - 0.56, 0.7,
     "Verdict: power first — three features above F = 5 and the lowest misdetection (35.1 %). "
     "The force peak frequencies are locked to the transducer and say nothing about quality.",
     size=11, color=PRIMARY, spacing=1.25)
footer(s, 7)

# ================================================================== 8 dataset
s = new_slide("Part 4  ·  a second dataset", "Steel plates: 1941 plates, 27 features, 7 defect types",
              "UCI Steel Plates Faults — in-line vision inspection of hot-rolled plate")
figure_card(s, "p4_classdist.png", MARGIN, 2.02, 6.60, 4.05,
            "Class distribution: 55 (Dirtiness) … 673 (Other_Faults)")
for i, (v, lb) in enumerate([("1 941", "plates"), ("27", "image features"),
                             ("7", "defect classes")]):
    x = 7.55 + i * 1.70
    card(s, x, 2.02, 1.55, 1.05)
    text(s, x + 0.16, 2.16, 1.25, 0.40, v, size=17, bold=True, color=INK)
    text(s, x + 0.16, 2.60, 1.25, 0.34, lb, size=9, color=MUTED)
text(s, 7.55, 3.28, 5.05, 0.80,
     "Labels are the inspectors' visual judgement;\nOther_Faults is a catch-all class.",
     size=11, color=MUTED, spacing=1.3)
card(s, 7.55, 4.22, 5.05, 1.05, fill=RGBColor(0xFF, 0xF7, 0xED))
text(s, 7.75, 4.38, 4.65, 0.75,
     "Caution: classes are imbalanced 12:1 and one label is ambiguous — this caps accuracy.",
     size=10, color=AMBER, spacing=1.25)
text(s, 7.55, 5.50, 5.05, 0.60,
     [("Source: archive.ics.uci.edu/dataset/198", {"size": 9, "color": MUTED}),
      ("License: public research data set (cite the UCI entry)", {"size": 9, "color": MUTED})],
     spacing=1.5)
footer(s, 8)

# ================================================================== 9 pipeline
s = new_slide("Part 4  ·  method", "A leak-free pipeline, three classifiers",
              "Split once, tune inside the training set, touch the test set only at the end")
steps = [("1", "Split", "stratified 70 / 30\n1358 / 583 plates"),
         ("2", "Select", "ANOVA F ranking\n|r| > 0.9 pruning: 27 → 21"),
         ("3", "Train", "KNN · SVM (RBF) · CART\n5-fold grid search"),
         ("4", "Evaluate", "confusion matrix\naccuracy + macro-F1")]
bw, bgap = 2.86, 0.28
for i, (num, name, sub) in enumerate(steps):
    x = MARGIN + i * (bw + bgap)
    card(s, x, 2.10, bw, 1.90)
    rect(s, x + 0.26, 2.32, 0.32, 0.32, fill=ACCENT,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
    text(s, x + 0.26, 2.37, 0.32, 0.24, num, size=11, bold=True, color=WHITE,
         align=PP_ALIGN.CENTER)
    text(s, x + 0.26, 2.78, bw - 0.48, 0.30, name, size=14, bold=True, color=INK)
    text(s, x + 0.26, 3.14, bw - 0.48, 0.70, sub, size=10, color=MUTED, spacing=1.25)
    if i < 3:
        text(s, x + bw + 0.03, 2.85, 0.22, 0.28, "›", size=18, bold=True, color=LINE)

card(s, MARGIN, 4.30, CONTENT_W, 1.15, fill=RGBColor(0xF0, 0xFD, 0xF4))
text(s, MARGIN + 0.28, 4.44, 5.0, 0.26, "NO DATA LEAKAGE", size=10, bold=True,
     color=TEAL)
text(s, MARGIN + 0.28, 4.72, CONTENT_W - 0.56, 0.62,
     "Scaler and SelectKBest live inside the pipeline, so they are refitted in every fold; the "
     "feature ranking uses the training rows only.",
     size=11, color=BODY, spacing=1.25)

text(s, MARGIN, 5.70, CONTENT_W, 0.80,
     [("Search space", {"size": 10, "bold": True, "color": ACCENT}),
      ("k ∈ {6 … 21}   ·   KNN neighbours ∈ {3 … 21}   ·   SVM C ∈ {1, 3, 10, 30}, "
       "γ ∈ {scale, 0.02, 0.05, 0.1}   ·   tree depth ∈ {5 … 12}",
       {"size": 10, "color": MUTED})],
     spacing=1.5)
footer(s, 9)

# ================================================================== 10 results
s = new_slide("Part 4  ·  results", "The SVM wins — and the gap to KNN is significant",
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

card(s, 8.85, 4.98, 3.73, 1.22, fill=WHITE)
text(s, 9.08, 5.12, 3.3, 1.30,
     "SVM beats KNN by 3.6 pp on the same 583 records\n(exact McNemar, p = 0.028).",
     size=10, color=MUTED, spacing=1.3)
footer(s, 10)

# ================================================================== 11 take-aways
s = new_slide("Conclusion", "What we would tell the process engineer")
items = [
    ("Segmentation is cheap and robust",
     "Envelope and plateau rules recover exactly the 0.3 s weld, and the result survives a 10× "
     "change of both thresholds."),
    ("Monitor power, not force",
     "Three of four power features reach F > 5; the force peak frequencies are locked to the "
     "transducer, so only the amplitude a1 adds information."),
    ("Static single-feature limits are not enough",
     "3σ limits on the Good class miss 38–65 % of the bad welds, because the same pressure "
     "produces good and bad parts."),
    ("On the steel plates, SVM + 21 features wins",
     "77.2 % accuracy and 0.80 macro-F1; the remaining errors sit in the ambiguous "
     "Other_Faults / Bumps / Pastry labels."),
]
for i, (head, body) in enumerate(items):
    y = 1.95 + i * 1.22
    rect(s, MARGIN, y, 0.05, 0.74, fill=ACCENT if i < 3 else TEAL)
    text(s, MARGIN + 0.30, y, 6.0, 0.30, head, size=13, bold=True, color=INK)
    text(s, MARGIN + 0.30, y + 0.36, 11.4, 0.62, body, size=10.5, color=MUTED,
         spacing=1.25)
footer(s, 11)

# ================================================================== 12 thanks
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, W, H, fill=INK)
rect(s, 0, 0, 0.16, H, fill=ACCENT)
text(s, 1.15, 2.80, 11.0, 0.9, "Thank you", size=42, bold=True, color=WHITE)
text(s, 1.15, 3.80, 11.0, 0.45, "Questions are welcome", size=17, color=PALE)
rect(s, 1.15, 4.55, 1.5, 0.05, fill=ACCENT)
text(s, 1.15, 4.85, 11.0, 0.35, "Group 1  ·  ME 453 Fall 2026", size=11, color=MUTED)

prs.save(OUT)
print(f"wrote {OUT}  ({len(prs.slides._sldIdLst)} slides)")
