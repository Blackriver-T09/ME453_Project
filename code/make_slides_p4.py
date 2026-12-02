#!/usr/bin/env python3
"""Build the Part 4 presentation using the shared slide generator."""

from pathlib import Path
from runpy import run_path

if __name__ == "__main__":
    run_path(str(Path(__file__).with_name("make_slides.py")), run_name="__main__")
