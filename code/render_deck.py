#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render a .pptx to PNG pages so the design can be checked visually.

Uses the installed Microsoft PowerPoint (AppleScript export to PDF) and PyMuPDF,
so no LibreOffice is required.  Usage:

    python code/render_deck.py build/video/ME453_project_slides.pptx /tmp/deck
"""

import os
import subprocess
import sys

import fitz

SCRIPT = '''tell application "Microsoft PowerPoint"
    activate
    close every presentation saving no
    open POSIX file "%(pptx)s"
    delay 2
    set p to active presentation
    try
        save p in POSIX file "%(pdf)s" as save as PDF
        set msg to "ok"
    on error errMsg number errNum
        set msg to "ERR " & errNum & ": " & errMsg
    end try
    close p saving no
    return msg
end tell
'''


def export_pdf(pptx, pdf):
    script = SCRIPT % {"pptx": os.path.abspath(pptx), "pdf": os.path.abspath(pdf)}
    path = "/tmp/_export_deck.scpt"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(script)
    out = subprocess.run(["osascript", path], check=True, capture_output=True, text=True)
    msg = out.stdout.strip()
    if msg != "ok":
        raise RuntimeError(f"PowerPoint export failed: {msg}")


def main(pptx, outdir, dpi=90):
    os.makedirs(outdir, exist_ok=True)
    pdf = os.path.join(outdir, "_deck.pdf")
    export_pdf(pptx, pdf)
    doc = fitz.open(pdf)
    for i, page in enumerate(doc, 1):
        page.get_pixmap(dpi=dpi).save(os.path.join(outdir, f"slide{i:02d}.png"))
    print(f"{len(doc)} slides -> {outdir}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
