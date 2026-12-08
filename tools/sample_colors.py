"""Measure the typical surface colour in photos, ignoring highlights and dark grooves.

Run:  blender -b --factory-startup -P tools/sample_colors.py -- <photo1> [photo2 ...]
Prints one line per photo:  COLOR <file> #rrggbb
Use the hex values for palettes in p2b/studio.py or as the Main colour in a build script.
"""
import os
import sys

import bpy
import numpy as np

for path in sys.argv[sys.argv.index('--') + 1:]:
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    c = a[int(h * 0.3):int(h * 0.7), int(w * 0.3):int(w * 0.7)].reshape(-1, 3)  # centre of the photo
    lum = c @ np.array([0.2126, 0.7152, 0.0722])
    lo, hi = np.percentile(lum, 30), np.percentile(lum, 70)  # drop highlights and shadows
    m = np.median(c[(lum >= lo) & (lum <= hi)], axis=0)
    print('COLOR', os.path.basename(path), '#' + ''.join(f'{int(round(min(1, max(0, v)) * 255)):02x}' for v in m))
