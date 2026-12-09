"""Make the e-paper screen textures used by render_tag.py.

Usage: python3 renders/make_screens.py <tex_dir>    (needs: pip install cairosvg)
"""
import sys
from pathlib import Path

import cairosvg

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def screen(grade, colour, zone, init, community, votes, hist, setter_idx):
    bars = labels = ""
    first = int(grade[1:]) - 2
    for i, h in enumerate(hist):
        x = 16 + i * 29
        g = first + i
        bars += f'<rect x="{x}" y="{186 - h}" width="23" height="{h}" fill="#1b1b1b"/>'
        labels += f'<text x="{x + 11.5}" y="197" font-size="8" text-anchor="middle">{"" if g < 0 else g}</text>'
    sx = 16 + setter_idx * 29 + 11.5
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" font-family="DejaVu Sans, sans-serif" fill="#1b1b1b">
<rect width="200" height="200" fill="#e8e5dd"/>
<text x="100" y="21" font-size="11" font-weight="bold" text-anchor="middle">{colour} · {zone}</text>
<text x="100" y="98" font-size="72" font-weight="bold" text-anchor="middle" letter-spacing="-3">{grade}</text>
<text x="100" y="114" font-size="10" text-anchor="middle">setter · {init}</text>
<line x1="14" y1="122" x2="186" y2="122" stroke="#1b1b1b" stroke-width="1.2"/>
<text x="16" y="139" font-size="12" font-weight="bold">Community {community}</text>
<text x="184" y="139" font-size="10" text-anchor="end">{votes} votes</text>
{bars}<path d="M{sx} 146 v42" stroke="#1b1b1b" stroke-dasharray="2 2"/>{labels}
<path d="M2 96 h8 l-4 7 z"/><path d="M190 103 h8 l-4 -7 z"/>
<path d="M94 5 l3 3 l6 -7" stroke="#1b1b1b" stroke-width="1.8" fill="none"/>
</svg>'''


DATA = {
    "v4": ("V4", "ORANGE", "CAVE", "JR", "V4.5", 23, [4, 14, 26, 34, 18, 6], 2),
    "v0": ("V0", "YELLOW", "SLAB", "MK", "V0.5", 41, [0, 10, 30, 22, 8, 3], 2),
    "v2": ("V2", "GREEN", "ARETE", "AS", "V2.0", 17, [3, 12, 28, 12, 4, 0], 2),
    "v6": ("V6", "BLUE", "CAVE", "JR", "V5.5", 31, [6, 20, 34, 22, 8, 2], 2),
    "v8": ("V8", "PURPLE", "ROOF", "TL", "V8.5", 9, [0, 4, 10, 16, 8, 4], 2),
}

for name, args in DATA.items():
    cairosvg.svg2png(bytestring=screen(*args).encode(), write_to=str(OUT / f"{name}.png"),
                     output_width=800, output_height=800)
