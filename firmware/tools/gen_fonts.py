#!/usr/bin/env python3
"""Rasterise the tag's fonts to 1-bit C tables (src/fonts/fonts.c). Needs Pillow and the Inter fonts (SIL OFL).

    python3 firmware/tools/gen_fonts.py [--inter DIR]

The output is committed, so a firmware build needs neither.
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'fonts', 'fonts.c')
GRADE = [c for c in map(chr, range(0x20, 0x7F))]
LATIN = GRADE + [chr(c) for c in range(0xA0, 0x100)]
FONTS = [  # name, file, cap height in px, characters
    ('font_grade_l', 'Inter-ExtraBold.otf', 70, GRADE),
    ('font_grade_m', 'Inter-ExtraBold.otf', 46, GRADE),
    ('font_grade_s', 'Inter-ExtraBold.otf', 28, LATIN),
    ('font_title', 'Inter-Bold.otf', 13, LATIN),
    ('font_bold', 'Inter-Bold.otf', 9, LATIN),
    ('font_text', 'Inter-SemiBold.otf', 8, LATIN),
]


def size_for(path, cap):
    size = 4
    while True:
        f = ImageFont.truetype(path, size)
        box = f.getbbox('H', anchor='ls')
        if -box[1] >= cap:
            return f
        size += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inter', default='/usr/share/fonts/opentype/inter')
    a = ap.parse_args()
    out = ['/* Written by tools/gen_fonts.py from Inter (SIL Open Font License 1.1). Do not edit. */',
           '#include "fonts.h"', '']
    for name, file, cap, chars in FONTS:
        f = size_for(os.path.join(a.inter, file), cap)
        bits, glyphs = bytearray(), []
        for ch in chars:
            adv = round(f.getlength(ch))
            x0, y0, x1, y1 = f.getbbox(ch, anchor='ls')
            w, h = max(0, x1 - x0), max(0, y1 - y0)
            off = len(bits)
            if w and h and ch not in ' \xa0':
                im = Image.new('L', (w, h), 0)
                ImageDraw.Draw(im).text((-x0, -y0), ch, font=f, fill=255, anchor='ls')
                for y in range(h):
                    row = 0
                    for x in range(w):
                        row = row << 1 | (im.getpixel((x, y)) >= 118)
                    row <<= -w % 8
                    bits += row.to_bytes((w + 7) // 8, 'big')
            else:
                w = h = 0
            glyphs.append('{%d, %d, %d, %d, %d, %d}' % (off, w, h, x0, y0, adv))
        out.append('static const uint8_t %s_bits[] = {' % name)
        out += ['\t' + ', '.join('0x%02x' % b for b in bits[i:i + 20]) + ',' for i in range(0, len(bits), 20)]
        out += ['};', 'static const struct glyph %s_glyphs[] = {' % name]
        out += ['\t' + ', '.join(glyphs[i:i + 4]) + ',' for i in range(0, len(glyphs), 4)]
        asc = -min(f.getbbox(c, anchor='ls')[1] for c in 'H0')
        out += ['};', 'const struct font %s = {%s_bits, %s_glyphs, %d, %d};' % (
            name, name, name, asc, 1 if len(chars) > len(GRADE) else 0), '']
        print('%-13s %5d bytes' % (name, len(bits)))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', newline='\n').write('\n'.join(out))


if __name__ == '__main__':
    main()
