"""Split a video into evenly spaced stills (no ffmpeg needed, only Blender).
Handy when someone films an object instead of taking photos.

Run:  blender -b --factory-startup -P tools/extract_frames.py -- <video> <out-folder> [count=24]
"""
import os
import sys

import bpy

argv = sys.argv[sys.argv.index('--') + 1:]
video, out = argv[0], argv[1]
count = int(argv[2]) if len(argv) > 2 else 24
os.makedirs(out, exist_ok=True)

clip = bpy.data.movieclips.load(video)
w, h = clip.size

scn = bpy.context.scene
scn.sequence_editor_create()
seq = scn.sequence_editor
strips = seq.strips if hasattr(seq, 'strips') else seq.sequences
strip = strips.new_movie('v', video, channel=1, frame_start=1)
n = strip.frame_final_duration
print(f'INFO frames={n} size={w}x{h}')
scn.frame_start, scn.frame_end = 1, n
scn.render.resolution_x, scn.render.resolution_y = w, h
scn.render.resolution_percentage = 100 if max(w, h) <= 1600 else int(1600 / max(w, h) * 100)
scn.render.image_settings.file_format = 'JPEG'
scn.render.image_settings.quality = 88
try:
    scn.view_settings.view_transform = 'Standard'
except Exception:
    pass

for i in range(count):
    f = 1 + round(i * (n - 1) / max(1, count - 1))
    scn.frame_set(f)
    scn.render.filepath = os.path.join(out, f'frame_{i:02d}_f{f:05d}.jpg')
    bpy.ops.render.render(write_still=True)
print('DONE', count, 'frames')
