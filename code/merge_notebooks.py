#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge the Part 3 and Part 4 working notebooks into one submission notebook."""

import os

import nbformat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P3 = os.path.join(ROOT, "notebooks", "part3_work.ipynb")
P4 = os.path.join(ROOT, "notebooks", "part4_work.ipynb")
OUT = os.path.join(ROOT, "notebooks", "full_work.ipynb")

a = nbformat.read(P3, as_version=4)
b = nbformat.read(P4, as_version=4)

# drop the duplicated title cell of the Part 4 notebook (cells[0]) and keep the rest
cells = list(a.cells) + list(b.cells[1:])

nb = nbformat.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = a.metadata
nbformat.write(nb, OUT)
print(f"merged {len(a.cells)} + {len(b.cells) - 1} cells -> {OUT}")
