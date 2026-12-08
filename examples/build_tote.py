"""
Example: a simple open tote, built 100 % in code. Use it as a template for new models.

Run:  blender -b --factory-startup -P examples/build_tote.py -- out [--render]
      QUICK=1 blender -b --factory-startup -P examples/build_tote.py -- out --render   (fast test render)

Writes out/tote.glb, and with --render: out/tote-hero.png, -front.png, -side.png and out/tote.blend.
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from p2b import geo, studio  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv and not argv[0].startswith('--') else os.getcwd()
RENDER = '--render' in argv
os.makedirs(OUT, exist_ok=True)

geo.reset_scene()
M = geo.standard_materials()

# ---------------------------------------------------------------- measurements (metres)
W, D, H = 0.34, 0.14, 0.28     # width, depth, height of the body
T = 0.003                      # material thickness
R = 0.012                      # corner rounding
FOOT = 0.006                   # height of the metal feet; the body sits on them
Z0 = FOOT
STITCH_IN = 0.0035             # stitch rows sit this far in from an edge

# ---------------------------------------------------------------- body: base + four walls
bm = bmesh.new()
geo.rounded_box(bm, (W, D, T), R * 0.6, Matrix.Translation((0, 0, Z0 + T / 2)))
for sy in (-1, 1):                                  # front and back
    geo.rounded_box(bm, (W, T, H), 0.0015, Matrix.Translation((0, sy * (D - T) / 2, Z0 + H / 2)))
for sx in (-1, 1):                                  # sides
    geo.rounded_box(bm, (T, D - 2 * T, H), 0.0015, Matrix.Translation((sx * (W - T) / 2, 0, Z0 + H / 2)))
geo.box_uv(bm)
geo.to_object('Body', bm, [M['Main']])

# ---------------------------------------------------------------- lining (inside faces)
bm = bmesh.new()
li = 0.0008
geo.rounded_box(bm, (W - 2 * T - li, D - 2 * T - li, li), 0, Matrix.Translation((0, 0, Z0 + T + li / 2)))
for sy in (-1, 1):
    geo.rounded_box(bm, (W - 2 * T - li, li, H - T - 0.004),
                    0, Matrix.Translation((0, sy * (D / 2 - T - li / 2), Z0 + T + (H - T - 0.004) / 2)))
geo.box_uv(bm)
geo.to_object('Lining', bm, [M['Lining']])

# ---------------------------------------------------------------- piping along the top edge
top = Z0 + H
hw, hd = W / 2 - T / 2, D / 2 - T / 2
rim = [Vector((x, y, top)) for x, y in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
pts = []
for i in range(4):  # densify so the tube follows straight edges cleanly
    a, b = rim[i], rim[(i + 1) % 4]
    pts += [a.lerp(b, k / 8) for k in range(8)]
bm = bmesh.new()
geo.tube(bm, pts, T * 0.9, ref=Vector((0, 0, 1)), closed=True, seg=10)
geo.to_object('Piping', bm, [M['Trim']])

# ---------------------------------------------------------------- handles: flat straps on rings
bm_h, bm_r, bm_s = bmesh.new(), bmesh.new(), bmesh.new()
HX = 0.065            # handle attachment half-spacing from the centre
DROP = 0.13           # how high the handle rises above the top edge
for sy in (-1, 1):
    y = sy * (D / 2 + 0.006)
    for sx in (-1, 1):  # metal ring at each attachment point, standing in the xz plane
        geo.torus(bm_r, Matrix.Translation((sx * HX, y, top - 0.012)) @ Matrix.Rotation(math.pi / 2, 4, 'X'),
                  0.011, 0.0022)
        # tab holding the ring, stitched to the wall
        geo.rounded_box(bm_h, (0.016, 0.003, 0.034), 0.001, Matrix.Translation((sx * HX, sy * (D / 2 + 0.0015), top - 0.03)))
        geo.stitch_line(bm_s, (sx * HX - 0.005, sy * (D / 2 + 0.0031), top - 0.044),
                        (sx * HX + 0.005, sy * (D / 2 + 0.0031), top - 0.044), (0, sy, 0))
    # the strap: an arch from ring to ring
    arch = []
    for k in range(25):
        t = k / 24
        a = math.pi * t
        arch.append(Vector((-HX * math.cos(a), y, top - 0.003 + math.sin(a) * DROP)))
    geo.tube(bm_h, arch, 0.009, ref=Vector((0, 1, 0)), seg=12, ry=0.0022)
geo.box_uv(bm_h)
geo.to_object('Handles', bm_h, [M['Main']])
geo.to_object('Rings', bm_r, [M['Metal']])

# ---------------------------------------------------------------- stitching under the top edge
for sy in (-1, 1):
    y = sy * (D / 2 + 0.0001)
    geo.stitch_line(bm_s, (-W / 2 + 0.01, y, top - STITCH_IN - 0.003), (W / 2 - 0.01, y, top - STITCH_IN - 0.003), (0, sy, 0))
for sx in (-1, 1):
    x = sx * (W / 2 + 0.0001)
    geo.stitch_line(bm_s, (x, -D / 2 + 0.01, top - STITCH_IN - 0.003), (x, D / 2 - 0.01, top - STITCH_IN - 0.003), (sx, 0, 0))
geo.to_object('Stitching', bm_s, [M['Thread']])

# ---------------------------------------------------------------- four metal feet
bm = bmesh.new()
for sx in (-1, 1):
    for sy in (-1, 1):
        geo.cylinder(bm, 0.006, FOOT, Matrix.Translation((sx * (W / 2 - 0.025), sy * (D / 2 - 0.022), FOOT / 2)),
                     segs=24, bevel=0.0015)
geo.to_object('Feet', bm, [M['Metal']])

# ---------------------------------------------------------------- export (+ optional renders)
geo.export_glb(os.path.join(OUT, 'tote.glb'))
if RENDER:
    studio.render_previews('tote', out_dir=OUT, palette='tan', metal='brass')
