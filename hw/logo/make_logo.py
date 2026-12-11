#!/usr/bin/env python3
"""Render the title-block logo (title-logo.svg -> title-logo.png, 800 px wide) and put it in the drawing sheet.

    pip install cairosvg
    python3 hw/logo/make_logo.py          # then the drawing sheet copies carry it (hw/tools/titleblock.py)
"""
import os
import subprocess
import sys

import cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
png = os.path.join(HERE, 'title-logo.png')
cairosvg.svg2png(url=os.path.join(HERE, 'title-logo.svg'), write_to=png, output_width=800)
subprocess.check_call([sys.executable, os.path.join(HW, 'tools', 'titleblock.py'), HW, '--logo', png])
