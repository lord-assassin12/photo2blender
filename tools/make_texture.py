"""Turn a close-up photo of a surface (leather, wood, fabric, stone ...) into tileable texture maps.

Run:  blender -b --factory-startup -P tools/make_texture.py -- <photo> <out-folder> [name] [size=1024]
Writes <name>_color.png  - the photo, evened out and made seamless
       <name>_height.png - greyscale height (dark = groove) for a Bump node
Crop the photo to a flat, evenly lit area first for best results.
"""
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
photo, out = args[0], args[1]
name = args[2] if len(args) > 2 else os.path.splitext(os.path.basename(photo))[0]
size = int(args[3]) if len(args) > 3 else 1024
os.makedirs(out, exist_ok=True)

im = bpy.data.images.load(photo)
w, h = im.size
a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[..., :3]

# square centre crop, resampled to size x size
s = min(w, h)
a = a[(h - s) // 2:(h - s) // 2 + s, (w - s) // 2:(w - s) // 2 + s]
idx = np.linspace(0, s - 1, size).astype(int)
a = a[idx][:, idx]


def blur(x, r):
    """Cheap separable box blur with wrap-around (keeps it tileable)."""
    k = 2 * r + 1
    for axis in (0, 1):
        x = sum(np.roll(x, d, axis=axis) for d in range(-r, r + 1)) / k
    return x


# 1. even out lighting: divide by a very blurred copy, keep the mean colour
low = blur(blur(a, size // 16), size // 16)
mean = a.reshape(-1, 3).mean(axis=0)
even = np.clip(a / np.maximum(low, 1e-4) * mean, 0, 1)

# 2. make seamless: blend with a half-shifted copy, weighted towards the centre
yy, xx = np.mgrid[0:size, 0:size] / (size - 1)
wgt = (np.minimum(xx, 1 - xx) * np.minimum(yy, 1 - yy) * 4)[..., None]
wgt = np.clip(wgt * 2.5, 0, 1)
shifted = np.roll(np.roll(even, size // 2, 0), size // 2, 1)
color = even * wgt + shifted * (1 - wgt)

# 3. height from local luminance contrast
lum = color @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
hp = lum - blur(lum[..., None], 6)[..., 0]
height = np.clip(0.5 + hp / (np.abs(hp).max() + 1e-6) * 0.5, 0, 1)


def save(arr, fname):
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[..., :3] = arr if arr.ndim == 3 else arr[..., None]
    img = bpy.data.images.new(fname, size, size)
    img.pixels = rgba.ravel()
    img.filepath_raw = os.path.join(out, fname)
    img.file_format = 'PNG'
    img.save()
    print('SAVED', img.filepath_raw)


save(color, f'{name}_color.png')
save(height, f'{name}_height.png')
