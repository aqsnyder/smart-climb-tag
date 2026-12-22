#!/usr/bin/env python3
"""Draws the app icon (the tag's orange bezel ring around a grade) at every size both phones want.

    pip install pillow && python3 app/tool/make_icons.py
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FONT = os.environ.get('ICON_FONT', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
BACK, ORANGE, SCREEN, INK = (23, 26, 32), (255, 138, 42), (245, 245, 244), (11, 13, 16)
N = 2048


def draw(ring, background):
    """The icon at N px. `ring` is the bezel's outer diameter as a share of the width."""
    im = Image.new('RGBA', (N, N), background + (255,) if background else (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = ring * N / 2

    def disc(radius, fill):
        d.ellipse([N / 2 - radius, N / 2 - radius, N / 2 + radius, N / 2 + radius], fill=fill)
    disc(r, ORANGE)
    disc(r * 0.78, INK)
    disc(r * 0.70, SCREEN)
    font = ImageFont.truetype(FONT, int(r * 0.66))
    d.text((N / 2, N / 2), 'V4', font=font, fill=INK, anchor='mm')
    return im


def save(im, px, path, alpha):
    im = im.resize((px, px), Image.LANCZOS)
    # The App Store refuses an icon with an alpha channel.
    (im if alpha else im.convert('RGB')).save(os.path.join(APP, path))


full = draw(0.80, BACK)
ios = 'ios/Runner/Assets.xcassets/AppIcon.appiconset/'
for i in json.load(open(os.path.join(APP, ios, 'Contents.json')))['images']:
    save(full, round(float(i['size'].split('x')[0]) * int(i['scale'][0])), ios + i['filename'], False)

# Android masks the outer third away, so the ring stays inside the 66 of 108 dp that always show.
front = draw(0.58, None)
for name, scale in {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}.items():
    res = 'android/app/src/main/res/mipmap-%s/' % name
    os.makedirs(os.path.join(APP, res), exist_ok=True)
    save(full, round(48 * scale), res + 'ic_launcher.png', False)
    save(front, round(108 * scale), res + 'ic_launcher_foreground.png', True)

for px in (192, 512):
    save(full, px, 'web/icons/Icon-%d.png' % px, False)
    save(full, px, 'web/icons/Icon-maskable-%d.png' % px, False)
save(full, 32, 'web/favicon.png', False)
