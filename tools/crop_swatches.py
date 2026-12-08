"""Cut 4:5 portrait swatches out of photos (material samples for a website or a palette sheet).

Run:  blender -b --factory-startup -P tools/crop_swatches.py -- <out-folder> name=photo.jpg:x0,y0,width ...
x0, y0 and width are fractions of the photo size (0..1); the height follows from 4:5.
"""
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
os.makedirs(out, exist_ok=True)
for spec in args[1:]:
    name, rest = spec.split('=', 1)
    path, box = rest.rsplit(':', 1)
    x0, y0, bw = map(float, box.split(','))
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]  # top row first
    px0, py0, pw = int(x0 * w), int(y0 * h), int(bw * w)
    c = a[py0:py0 + int(pw * 5 / 4), px0:px0 + pw]
    H, W = 1000, 800
    ys = np.linspace(0, c.shape[0] - 1, H).astype(int)
    xs = np.linspace(0, c.shape[1] - 1, W).astype(int)
    c = c[ys][:, xs]
    c[..., 3] = 1
    o = bpy.data.images.new(name, W, H)
    o.pixels = c[::-1].ravel()
    o.filepath_raw = os.path.join(out, f'{name}.jpg')
    o.file_format = 'JPEG'
    o.save()
    print('SAVED', o.filepath_raw)
