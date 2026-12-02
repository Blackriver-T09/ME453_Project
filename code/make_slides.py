#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 6-minute Part 4 deck on the UIUC Grainger template.

The three slides of ``docs/Slides_templete.pptx`` are used as prototypes:

  * slide 1 -> title slide (45 pt title, 28 pt course, 18 pt group line, date)
  * slide 2 -> the reference content page (top bar, header, footer, logo) duplicated
               once per content page, then filled with our content
  * slide 3 -> closing page (background + logo) with a "Thank you" line

Typography follows the template's own reference page: Arial everywhere,
24 pt header, orange #E84B36 for the lead-in heading, navy #15264B for body text.
"""

import copy
import os

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "build", "figs")
TEMPLATE = os.path.join(ROOT, "docs", "Slides_templete.pptx")
OUT = os.path.join(ROOT, "build", "video", "ME453_project_slides.pptx")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# ---------------------------------------------------------------- template palette
ORANGE = RGBColor(0xE8, 0x4B, 0x36)   # template heading orange
NAVY = RGBColor(0x15, 0x26, 0x4B)     # template body navy
GREY = RGBColor(0x5A, 0x64, 0x72)
LIGHT = RGBColor(0xF2, 0xF4, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEAL = RGBColor(0x1F, 0x7A, 0x5A)

FONT = "Arial"
X0 = 0.55
W_CONTENT = 12.20

prs = Presentation(TEMPLATE)
title_src, ref_src, close_src = list(prs.slides)[0], list(prs.slides)[1], list(prs.slides)[2]


# ---------------------------------------------------------------- helpers
def dup(src):
    """Duplicate a slide, keeping its shapes (and re-linking picture parts)."""
    dest = prs.slides.add_slide(src.slide_layout)
    for shp in list(dest.shapes):
        shp._element.getparent().remove(shp._element)
    for shp in src.shapes:
        dest.shapes._spTree.insert_element_before(copy.deepcopy(shp._element), "p:extLst")
    for ss, ds in zip(src.shapes, dest.shapes):
        if ss.shape_type == MSO_SHAPE_TYPE.PICTURE:
            blip = ds._element.xpath(".//a:blip")[0]
            img_part = ss.part.related_part(blip.get(qn("r:embed")))
            blip.set(qn("r:embed"), ds.part.relate_to(img_part, RT.IMAGE))
    return dest


def set_header(slide, text):
    for sh in slide.shapes:
        if sh.has_text_frame and "Appendix" in sh.text_frame.text:
            tf = sh.text_frame
            tf.text = text
            for p in tf.paragraphs:
                for r in p.runs:
                    r.font.name = FONT
                    r.font.size = Pt(24)
                    r.font.color.rgb = WHITE
            return


def drop_body_placeholder(slide):
    for sh in list(slide.shapes):
        if sh.is_placeholder and sh.placeholder_format.idx == 1:
            sh._element.getparent().remove(sh._element)


def tb(slide, x, y, w, h, runs, size=15, color=NAVY, bold=False,
       align=PP_ALIGN.LEFT, spacing=1.15, anchor=MSO_ANCHOR.TOP):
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
            r = p.add_run()
            r.text = line
            r.font.name = FONT
            r.font.size = Pt(opts.get("size", size))
            r.font.bold = opts.get("bold", bold)
            r.font.color.rgb = opts.get("color", color)
    return box


def rule(slide, x, y, w, color=ORANGE, thick=0.035):
    shp = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(thick))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False


def bullets(slide, x, y, w, items, size=15, gap=0.62, color=NAVY):
    for i, it in enumerate(items):
        top = y + i * gap
        text = it
        box = tb(slide, x, top, w, gap, "•  " + text, size=size, color=color, spacing=1.2)
        box.text_frame.paragraphs[0].runs[0].font.color.rgb = color


def callout(slide, x, y, w, h, head, body, accent=ORANGE):
    shp = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = LIGHT
    shp.line.color.rgb = RGBColor(0xE3, 0xE7, 0xEE)
    shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    bar = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(0.06), Inches(h))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    bar.shadow.inherit = False
    tb(slide, x + 0.25, y + 0.14, w - 0.45, 0.26, head.upper(), size=9.5, bold=True,
       color=accent)
    tb(slide, x + 0.25, y + 0.42, w - 0.45, h - 0.5, body, size=11.5, color=NAVY,
       spacing=1.25)


def picture(slide, name, x, y, max_w, max_h):
    path = os.path.join(FIG, name)
    if not os.path.exists(path):
        return None
    iw, ih = Image.open(path).size
    w = min(max_w, max_h * iw / ih)
    h = w * ih / iw
    slide.shapes.add_picture(path, Inches(x), Inches(y), width=Inches(w),
                             height=Inches(h))
    return w, h


def figure(slide, name, x, y, w, h, caption=None, frame=True):
    if frame:
        bg = slide.shapes.add_shape(1, Inches(x - 0.08), Inches(y - 0.08),
                                    Inches(w + 0.16), Inches(h + 0.16))
        bg.fill.solid()
        bg.fill.fore_color.rgb = WHITE
        bg.line.color.rgb = RGBColor(0xDD, 0xE2, 0xE8)
        bg.line.width = Pt(0.75)
        bg.shadow.inherit = False
    res = picture(slide, name, x, y, w, h)
    if caption:
        tb(slide, x, y + h + 0.10, w, 0.30, caption, size=9.5, color=GREY, spacing=1.1)


def page(title):
    s = dup(ref_src)
    set_header(s, title)
    drop_body_placeholder(s)
    return s


# ================================================================== 1 title
t = title_src
for sh in t.shapes:
    if not sh.has_text_frame:
        continue
    txt = sh.text_frame.text
    if "DATE" in txt:
        sh.text_frame.text = "December 2026"
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                r.font.name = FONT
                r.font.size = Pt(15)
                r.font.color.rgb = RGBColor(0xDC, 0xE4, 0xF2)
    elif "Benchmark" in txt:
        specs = [
            ("Steel-plate defect classification", 40, True),
            ("ME 453 — Data Science in Manufacturing Quality Control", 22, False),
            ("", 12, False),
            ("Group 1  ·  Jiayang Chen  ·  Zhongrui Gong  ·  Gongzan Wei", 16, False),
            ("Part 4 — a leak-free machine-learning pipeline", 16, False),
        ]
        tf = sh.text_frame
        for i, (line, size, bold) in enumerate(specs):
            p = tf.paragraphs[i] if i < len(tf.paragraphs) else tf.add_paragraph()
            for r in list(p.runs):
                r._r.getparent().remove(r._r)
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = line
            r.font.name = FONT
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = WHITE if i == 0 else RGBColor(0xDC, 0xE4, 0xF2)

# ================================================================== 2 context
s = page("Why we escalated from control limits to a classifier")
tb(s, X0, 1.42, 6.1, 0.4, "Part 3 in one sentence", size=17, bold=True, color=ORANGE)
tb(s, X0, 2.00, 6.05, 2.4,
   "Power features separated the three weld classes best (Fisher ratio 8.6–10.3) and the power "
   "sensor was the one to trust — but static 3-sigma limits on a single feature still accepted "
   "35–62 % of the bad welds.",
   size=14.5, spacing=1.35)
tb(s, X0, 4.05, 6.05, 1.5,
   "The same pressure can produce a good and a bad weld, so the decision has to combine several "
   "features. That is what Part 4 does, on a larger and independent data set.",
   size=13, color=GREY, spacing=1.3)
tb(s, X0, 5.85, 12.1, 0.45,
   "Part 3 data: 69 welds, 7 pressure levels (10–75 psi), 0.3 s weld time, power and force recorded — "
   "labels from a destructive peel test.",
   size=10.5, color=GREY, spacing=1.2)
figure(s, "p2_0.png", 6.95, 1.25, 5.55, 1.85,
       "Cold / excessive / good — the labels of the Part 3 study")
for i, (lab, val, col) in enumerate([("Cold", "21", ORANGE), ("Excessive", "16", GREY),
                                    ("Good", "32", TEAL)]):
    x = 6.95 + i * 1.90
    tb(s, x, 3.55, 1.6, 0.32, val, size=16, bold=True, color=col)
    tb(s, x + 0.55, 3.60, 1.2, 0.28, lab, size=10.5, color=GREY)
callout(s, 6.95, 4.15, 5.55, 1.55, "the escalation",
        "Part 4: 1941 records, 27 features, 7 classes, and a supervised model instead of a "
        "single threshold.")

# ================================================================== 3 dataset
s = page("1941 defect records, 27 features, 7 classes")
tb(s, X0, 1.22, 7.2, 0.35, "UCI Steel Plates Faults — in-line vision inspection", size=15,
   color=GREY)
figure(s, "p4_classdist.png", X0 + 0.15, 1.75, 6.4, 3.05,
       "Class distribution: 55 (Dirtiness) … 673 (Other_Faults)")
for i, (v, lb) in enumerate([("1 941", "defect records"), ("27", "image features"),
                             ("7", "defect classes")]):
    x = 7.55 + i * 1.72
    tb(s, x, 1.72, 1.6, 0.45, v, size=20, bold=True, color=ORANGE)
    tb(s, x, 2.18, 1.6, 0.30, lb, size=9.5, color=GREY)
tb(s, 7.55, 2.72, 5.0, 1.0,
   "Each record is one defect region, described by geometric and luminometric features "
   "(bounding box, area, perimeter, luminosity, steel grade, plate thickness, shape indices).",
   size=12, spacing=1.3)
callout(s, 7.55, 3.95, 5.0, 1.35, "two limits we state up front",
        "Classes are imbalanced 12:1 (55 vs 673), and the documentation does not say how the "
        "labels were produced.", accent=ORANGE)
tb(s, 7.55, 5.55, 5.0, 0.8,
   [("Licence: CC BY 4.0  ·  archive.ics.uci.edu/dataset/198", {"size": 9.5, "color": GREY}),
    ("Labels treated as given ground truth, not as verified physics",
     {"size": 9.5, "color": GREY})], spacing=1.4)

# ================================================================== 4 feature selection
s = page("From 27 features to 21 — refitted inside every fold")
tb(s, X0, 1.22, 6.0, 0.32, "Top of the ANOVA F ranking", size=15, bold=True, color=ORANGE)
bars = [("Log_X_Index", 318.2), ("LogOfAreas", 286.1), ("Pixels_Areas", 210.1),
        ("Sum_of_Luminosity", 190.3), ("Edges_Y_Index", 178.9)]
for i, (nm, v) in enumerate(bars):
    y = 1.70 + i * 0.58
    tb(s, X0, y, 2.5, 0.30, nm, size=11.5, color=NAVY)
    wbar = 2.7 * v / 318.2
    bar = s.shapes.add_shape(1, Inches(X0 + 2.55), Inches(y + 0.05), Inches(wbar),
                             Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ORANGE if i == 0 else RGBColor(0xC9, 0xCF, 0xD9)
    bar.line.fill.background()
    bar.shadow.inherit = False
    tb(s, X0 + 2.55 + wbar + 0.10, y, 0.8, 0.30, f"{v:.0f}", size=10.5, bold=True,
       color=NAVY)
tb(s, X0, 4.70, 6.1, 1.2,
   "The top of the ranking repeats itself: area, log area, X perimeter and sum of luminosity "
   "all measure the same size effect.", size=12, color=GREY, spacing=1.3)
tb(s, X0, 5.90, 12.1, 0.45,
   "The six dropped columns were exactly those |r| > 0.9 duplicates, so the pruning is not "
   "cosmetic: it removes information that the models would otherwise count several times.",
   size=10.5, color=GREY, spacing=1.2)
callout(s, 6.85, 1.55, 5.75, 1.45, "pruning rule",
        "Walk down the ranking and drop a feature whose |r| with an already-kept feature exceeds "
        "0.9: 27 → 21 columns, no near-duplicates left.", accent=TEAL)
callout(s, 6.85, 3.15, 5.75, 1.55, "where it is fitted",
        "Inside the pipeline, refitted in every CV fold. Ranking once on the whole training set "
        "let validation folds pick the columns — in 3 of 5 folds the kept set changed.",
        accent=TEAL)
callout(s, 6.85, 4.85, 5.75, 1.30, "how many to keep",
        "Decided by the CV curve, not by taste: the error flattens from k ≈ 18 and SVM/KNN keep "
        "all 21 pruned columns.")

# ================================================================== 5 protocol
s = page("One split, one test, no information leaks")
tb(s, X0, 1.22, 8.0, 0.32, "Stratified 70 / 30 on 1941 records — 1358 train, 583 test",
   size=15, color=GREY)
steps = [("1", "Split", "stratified 70 / 30\n1358 / 583 records"),
         ("2", "Select", "F ranking + |r| > 0.9\nrefitted per fold"),
         ("3", "Train", "KNN · SVM (RBF) · CART\n5-fold grid search"),
         ("4", "Test", "583 records\ntouched once")]
for i, (num, name, sub) in enumerate(steps):
    x = X0 + i * 2.95
    box = s.shapes.add_shape(1, Inches(x), Inches(1.80), Inches(2.70), Inches(1.75))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT
    box.line.color.rgb = RGBColor(0xE3, 0xE7, 0xEE)
    box.line.width = Pt(0.75)
    box.shadow.inherit = False
    badge = s.shapes.add_shape(9, Inches(x + 0.22), Inches(1.96), Inches(0.34),
                               Inches(0.34))
    badge.fill.solid()
    badge.fill.fore_color.rgb = ORANGE
    badge.line.fill.background()
    badge.shadow.inherit = False
    tf = badge.text_frame
    tf.text = num
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    for r in tf.paragraphs[0].runs:
        r.font.name = FONT
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = WHITE
    tb(s, x + 0.22, 2.40, 2.3, 0.30, name, size=14, bold=True, color=NAVY)
    tb(s, x + 0.22, 2.75, 2.3, 0.70, sub, size=10, color=GREY, spacing=1.2)
    if i < 3:
        tb(s, x + 2.70, 2.45, 0.25, 0.3, "›", size=18, bold=True,
           color=RGBColor(0xC9, 0xCF, 0xD9))
callout(s, X0, 3.85, 6.0, 1.30, "why stratified",
        "The smallest class has 55 records; a plain random split could leave it almost absent "
        "from the test set and make the confusion matrices meaningless.", accent=TEAL)
callout(s, 6.75, 3.85, 5.95, 1.30, "why no leakage",
        "Scaler, pruning and k-selection live inside the pipeline; the test set is never used "
        "for a decision until the final table.", accent=ORANGE)
tb(s, X0, 5.40, W_CONTENT, 0.9,
   [("Search space", {"size": 11, "bold": True, "color": ORANGE}),
    ("k ∈ {6 … 18, all}  ·  KNN neighbours ∈ {3 … 21}, weights {uniform, distance}  ·  "
     "SVM C ∈ {1, 3, 10, 30}, gamma ∈ {scale, 0.02, 0.05, 0.1}  ·  tree depth ∈ {5 … 12, None}",
     {"size": 11, "color": GREY})], spacing=1.4)

# ================================================================== 6 classifiers
s = page("Three different biases on the same features")
tb(s, X0, 1.22, 9.0, 0.32, "All features standardised inside the pipeline; hyper-parameters "
   "tuned by 5-fold CV", size=15, color=GREY)
models = [("KNN", "local voting",
           ["k = 3 … 21 neighbours", "uniform / distance weights", "no training cost",
            "sensitive to irrelevant features"]),
          ("SVM (RBF)", "wide margin in a lifted space",
           ["C = 1 … 30 (margin strength)", "gamma = scale, 0.02, 0.05, 0.1",
            "handles overlapping classes", "smooth non-linear boundary"]),
          ("CART", "axis-aligned rules",
           ["max_depth = 5 … 12, None", "min_samples_leaf = 1, 3, 5",
            "rules are directly readable", "one tree has limited capacity"])]
for i, (name, tag, items) in enumerate(models):
    x = X0 + i * 4.10
    box = s.shapes.add_shape(1, Inches(x), Inches(1.80), Inches(3.85), Inches(3.40))
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = RGBColor(0xDD, 0xE2, 0xE8)
    box.line.width = Pt(0.75)
    box.shadow.inherit = False
    top = s.shapes.add_shape(1, Inches(x), Inches(1.80), Inches(3.85), Inches(0.07))
    top.fill.solid()
    top.fill.fore_color.rgb = [ORANGE, RGBColor(0x00, 0x4C, 0x8C), TEAL][i]
    top.line.fill.background()
    top.shadow.inherit = False
    tb(s, x + 0.25, 2.00, 3.3, 0.34, name, size=16, bold=True, color=NAVY)
    tb(s, x + 0.25, 2.36, 3.3, 0.30, tag, size=10.5, color=GREY)
    for j, it in enumerate(items):
        tb(s, x + 0.25, 2.85 + j * 0.55, 3.35, 0.50, "•  " + it, size=10.5,
           color=NAVY, spacing=1.2)
tb(s, X0, 5.45, W_CONTENT, 0.7,
   "The point is not which algorithm is fashionable: the three fail in different ways, so "
   "comparing them says something about the data.", size=12, color=GREY, spacing=1.25)

# ================================================================== 7 results
s = page("The SVM wins, and the gap to KNN is significant")
tb(s, X0, 1.22, 9.0, 0.32, "Held-out test set: 583 defect records, used exactly once",
   size=15, color=GREY)
figure(s, "p4_confusion.png", X0 + 0.10, 1.70, 11.95, 2.55,
       "Confusion matrices — errors concentrate on Other_Faults ↔ Bumps ↔ Pastry")
rows = [("Model", "k", "CV acc.", "Test acc.", "Macro-F1"),
        ("SVM (RBF)", "all", "0.741", "0.772", "0.802"),
        ("KNN", "all", "0.724", "0.736", "0.768"),
        ("CART", "15", "0.708", "0.702", "0.710")]
tx, ty = X0, 4.72
colx = [tx + 0.10, tx + 1.70, tx + 2.65, tx + 4.15, tx + 5.70]
for i, row in enumerate(rows):
    y = ty + i * 0.34
    if i == 0:
        band = s.shapes.add_shape(1, Inches(tx), Inches(y - 0.05), Inches(7.0),
                                  Inches(0.33))
        band.fill.solid()
        band.fill.fore_color.rgb = LIGHT
        band.line.fill.background()
        band.shadow.inherit = False
    for j, cell in enumerate(row):
        color = GREY if i == 0 else (TEAL if i == 1 else NAVY)
        tb(s, colx[j], y, 1.5, 0.28, cell, size=11, bold=(i <= 1), color=color)
callout(s, 8.35, 4.62, 4.35, 1.40, "is the gap real?",
        "Exact McNemar on the same 583 records: 52 right only for the SVM, 31 only for KNN → "
        "p = 0.028, a 3.6-point lead.")

# ================================================================== 8 per-class
s = page("Two classes are easy, three are hard")
tb(s, X0, 1.22, 8.0, 0.32, "Per-class F1 on the test set — the aggregate accuracy hides this",
   size=15, color=GREY)
figure(s, "p4_f1.png", X0 + 0.10, 1.68, 7.55, 3.05, "Per-class F1 of the three classifiers")
callout(s, 8.35, 1.65, 4.35, 1.35, "easy",
        "K_Scatch 0.93, Stains 0.93, Z_Scratch 0.85 — distinct geometry.", accent=TEAL)
callout(s, 8.35, 3.15, 4.35, 1.35, "hard",
        "Pastry 0.66, Bumps 0.70, Other_Faults 0.71 — overlapping shapes and positions.")
tb(s, X0, 5.45, W_CONTENT, 0.9,
   "This is a labelling ceiling as much as a modelling one: the 27 image features do not "
   "contain what distinguishes \u201csome other fault\u201d from a specific fault — and the label "
   "provenance is undocumented.", size=12, color=GREY, spacing=1.3)

# ================================================================== 9 curves
s = page("How the hyper-parameters were chosen")
tb(s, X0, 1.22, 9.0, 0.32, "5-fold cross-validated error, never the test set", size=15,
   color=GREY)
figure(s, "p4_errors.png", X0 + 0.10, 1.66, 7.90, 3.20,
       "Error vs number of features, KNN neighbours, SVM C, tree depth")
callout(s, 8.65, 1.65, 4.05, 1.20, "features k",
        "error falls until k ≈ 18 then flattens → keep all 21 pruned columns.", accent=TEAL)
callout(s, 8.65, 3.00, 4.05, 1.20, "KNN / SVM",
        "minimum at 5 neighbours; SVM flat between C = 3 and 30 → not sensitive.")
callout(s, 8.65, 4.35, 4.05, 1.35, "tree depth",
        "improves to depth ≈ 9 then plateaus: the capacity limit we expected. Its test number "
        "is the least stable.")
tb(s, X0, 5.85, W_CONTENT, 0.7,
   "CART's optimum is a plateau (depths 9 to unlimited within 0.004 CV accuracy), so the tie is "
   "broken by the grid order.", size=11.5, color=GREY, spacing=1.25)

# ================================================================== 10 conclusion
s = page("What we would hand to the line engineer")
items = [
    ("Use SVM(RBF) on the 21 pruned features",
     "77.2 % accuracy and 0.80 macro-F1; 3.6 points above KNN (significant on this split, "
     "p = 0.028) and 7.0 above a single tree."),
    ("Keep the feature selection inside the pipeline",
     "Refitting per fold changed the retained columns in 3 of 5 folds; doing it once on the "
     "whole training set would have quietly biased the cross-validation."),
    ("The remaining error is a labelling problem",
     "Other_Faults / Bumps / Pastry overlap and the label provenance is undocumented, so more "
     "model capacity will not fix it."),
    ("Why a classifier at all",
     "Static 3-sigma limits accepted 35–62 % of the bad welds once the same pressure produced "
     "good and bad parts; a multivariate model is the honest escalation."),
]
for i, (head, body) in enumerate(items):
    y = 1.55 + i * 1.28
    num = s.shapes.add_shape(9, Inches(X0), Inches(y + 0.02), Inches(0.40), Inches(0.40))
    num.fill.solid()
    num.fill.fore_color.rgb = ORANGE if i < 3 else TEAL
    num.line.fill.background()
    num.shadow.inherit = False
    tf = num.text_frame
    tf.text = str(i + 1)
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    for r in tf.paragraphs[0].runs:
        r.font.name = FONT
        r.font.size = Pt(13)
        r.font.bold = True
        r.font.color.rgb = WHITE
    tb(s, X0 + 0.60, y, 11.2, 0.32, head, size=15, bold=True, color=NAVY)
    tb(s, X0 + 0.60, y + 0.36, 11.2, 0.70, body, size=11.5, color=GREY, spacing=1.3)

# ================================================================== 11 closing
c = dup(close_src)
tb(c, 1.3, 5.55, 10.7, 0.5, "Thank you — questions are welcome", size=22, bold=True,
   color=NAVY, align=PP_ALIGN.CENTER)
tb(c, 1.3, 6.15, 10.7, 0.35, "Group 1  ·  ME 453 Fall 2026  ·  Part 4", size=12,
   color=GREY, align=PP_ALIGN.CENTER)

# ---- drop the two remaining prototypes (the title slide stays, it is slide 1) ----
# the slide part must be unreachable afterwards, so remove the relationship as well
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst)[1:3]:
    rId = sldId.get(qn("r:id"))
    sldIdLst.remove(sldId)
    prs.part.drop_rel(rId)

prs.save(OUT)
print(f"wrote {OUT}  ({len(prs.slides._sldIdLst)} slides)")
