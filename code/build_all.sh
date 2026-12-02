#!/usr/bin/env bash
# Rebuild every artefact from the raw data.
#
#   bash code/build_all.sh
#
# Steps: Part 3 pipeline -> notebooks -> merged notebook -> slides -> report PDF -> submission package.
# Notebooks are executed from the project root (so that data/ resolves).

set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
echo "project root: $ROOT"

PY=${PY:-python}
NB="$PY -m nbconvert --to notebook --execute --ExecutePreprocessor.timeout=1800"

echo "== 1/6 Part 3 pipeline (features, Fisher, limits, figures) =="
$PY code/run_part3.py

echo "== 2/6 build notebooks =="
$PY code/make_notebook_p3.py
$PY code/make_notebook_p4.py

echo "== 3/6 execute notebooks (from the project root) =="
for nb in part3_work part4_work; do
  cp "notebooks/$nb.ipynb" "_tmp_$nb.ipynb"
  $NB "_tmp_$nb.ipynb" --output "_tmp_$nb.ipynb"
  mv "_tmp_$nb.ipynb" "notebooks/$nb.ipynb"
  echo "   executed notebooks/$nb.ipynb"
done

echo "== 4/6 merge into full notebook and execute =="
$PY code/merge_notebooks.py
cp notebooks/full_work.ipynb _tmp_full.ipynb
$NB _tmp_full.ipynb --output _tmp_full.ipynb
mv _tmp_full.ipynb notebooks/full_work.ipynb
echo "   executed notebooks/full_work.ipynb"

echo "== 5/6 slides + report =="
# the cold/waste class photo is extracted from the assignment PDF when poppler is available;
# otherwise the previously extracted build/figs/p2_0.png is reused
if command -v pdfimages >/dev/null 2>&1; then
  pdfimages -f 2 -l 2 -png "docs/Project - ME 453 - Fall 2026.pdf" build/figs/p2
  mv build/figs/p2-000.png build/figs/p2_0.png
else
  echo "   pdfimages not found - reusing build/figs/p2_0.png"
fi
$PY code/make_slides.py
$PY code/make_report.py

echo "== 6/6 submission package =="
$PY code/finalize.py

echo "done."
