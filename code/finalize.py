#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fill in the group number / member names and build the submission package.

Usage
-----
1. edit ../group_info.json  (group number, peer groups, the members)
2. python finalize.py

Produces, in ../submission/:
  group<N>.pdf          the report, with Part 1 / Part 5 / peer-eval info filled in
  group<N>.ipynb        the source notebook (copy of notebooks/full_work.ipynb)
  part3b.csv            the feature table
  group<N>_slides.pptx  the deck with the names filled in
  group<N>_package.zip  everything above
"""

import json
import os
import re
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFO = os.path.join(ROOT, "group_info.json")
SUB = os.path.join(ROOT, "submission")
os.makedirs(SUB, exist_ok=True)

info = json.load(open(INFO, encoding="utf-8"))
group = str(info.get("group") or "").strip()
peers = [str(g) for g in info.get("peer_groups") or []]
members = info["members"]

# The assignment sheet says 4 students per ZJU group; group 1 was confirmed with the
# TA as a 3-student group, so 3 is accepted here.
if len(members) not in (3, 4):
    print(f"[!] group_info.json lists {len(members)} members "
          f"(expected 3 or 4) — continuing anyway.")
TAG = group if group else "TBD"

# ------------------------------------------------------------------ report
src_md = os.path.join(ROOT, "build", "report", "group_TBD_report.md")
md = open(src_md, encoding="utf-8").read()

# Part 1 table: replace the "(member i) | (netid) | (email)" rows
member_rows = "\n".join(
    f"| {m['name']} | {m['netid']} | {m['email']} |" for m in members
)
md, n1 = re.subn(r"(?:\| \(member \d\) \| \(netid\) \| \(email\) \|\n)+",
                 member_rows + "\n", md)

# Part 5 table: replace the "(member i) | <contribution>" rows
part5_rows = "\n".join(f"| {m['name']} | {m['part5']} |" for m in members)
md, n2 = re.subn(r"(?:\| \(member \d\) \| (?!\(netid\))[^|\n]*\|\n)+",
                 part5_rows + "\n", md)
print(f"replaced blocks: part1={n1}, part5={n2}")

# Part 1 explanatory paragraph
old_note = ("The list above was sent to `sn29@illinois.edu` before the November 4 deadline, and the\n"
            "group number / peer-evaluation assignment returned by the TA is to be filled in here.")
peer_txt = ", ".join(f"Group {g}" for g in peers) if peers else "(to be assigned)"
new_note = ("The group was formed by e-mail to `sn29@illinois.edu` before the November 4 deadline; the TA\n"
            f"assigned us **Group {group or '#'}**, and for Part 6 we peer-evaluate **{peer_txt}**.")
md = md.replace(old_note, new_note)

md = md.replace("Group # (to be assigned) — NetID jc152",
                f"Group {group or '#'} — NetID jc152")
md = md.replace('author: "Group # (to be assigned) — NetID jc152"',
                'author: "Group {0} — NetID jc152"'.format(group or "#"))
md = md.replace("(Fill in with the real names and adjust to what each member actually did.)",
                "All members reviewed the final report; the 6-minute video is recorded separately "
                "(see video_script) and is not part of this document.")

out_md = os.path.join(ROOT, "build", "report", f"group{TAG}.md")
open(out_md, "w", encoding="utf-8").write(md)

pdf = os.path.join(SUB, f"group{TAG}.pdf")
subprocess.run(["pandoc", out_md, "-o", pdf, "--pdf-engine=xelatex",
                "-V", "mainfont=Times New Roman",
                "-V", "CJKmainfont=PingFang SC",
                "-V", "colorlinks=true", "--resource-path", ROOT],
               check=True, cwd=ROOT)
print("wrote", pdf)

# ------------------------------------------------------------------ notebook
nb_src = os.path.join(ROOT, "notebooks", "full_work.ipynb")
nb_dst = os.path.join(SUB, f"group{TAG}.ipynb")

import nbformat

book = nbformat.read(nb_src, as_version=4)
header = f"{group or '#'} \u2014 " + ", ".join(m["name"] for m in members)
for cell in book.cells:
    if cell.cell_type == "markdown":
        cell.source = cell.source.replace("Group: (as assigned)",
                                          f"Group: {header}")
nbformat.write(book, nb_dst)
print("wrote", nb_dst)

# ------------------------------------------------------------------ slides
from pptx import Presentation

deck_src = os.path.join(ROOT, "build", "video", "ME453_project_slides.pptx")
deck_dst = os.path.join(SUB, f"group{TAG}_slides.pptx")
prs = Presentation(deck_src)
names_line = ", ".join(m["name"] for m in members)
for slide in prs.slides:
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        for para in shape.text_frame.paragraphs:
            for run in para.runs:
                t = run.text
                t = t.replace("Group #", f"Group {group or '#'}")
                t = t.replace("(member 1) (member 2) (member 3) (member 4)", names_line)
                for i, m in enumerate(members, 1):
                    t = t.replace(f"(member {i})", m["name"])
                run.text = t
prs.save(deck_dst)
print("wrote", deck_dst)

# ------------------------------------------------------------------ package
pkg = os.path.join(SUB, f"group{TAG}_package.zip")
csv_src = os.path.join(ROOT, "submission", "part3b.csv")
if os.path.exists(pkg):
    os.remove(pkg)
files = [pdf, nb_dst, csv_src, deck_dst]
subprocess.run(["zip", "-j", "-q", pkg] + files, check=True)
print("wrote", pkg)
for f in files + [pkg]:
    print(f"   {os.path.getsize(f)/1e6:6.2f} MB  {os.path.basename(f)}")
