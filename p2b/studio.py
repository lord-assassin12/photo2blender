"""
Product photo studio: drop any model into a dark cyclorama, frame it automatically
and render hero / front / side / top stills with Cycles.

Use at the end of a build script, after exporting the GLB:

    from p2b import studio
    studio.render_previews('tote', out_dir='out', palette='tan', metal='brass')

- Recolours materials BY NAME for the render only (Main, Trim, Metal, Thread, Lining, Accent).
  Pass palette=None to keep the model's own colours.
- Writes <out_dir>/<slug>-<view>.png and <out_dir>/<slug>.blend.
- Env var QUICK=1 renders fast test images (few samples, 40 % size, '-quick' suffix).
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

PALETTES = {   # Main, Trim, Thread, Lining
    'tan':      ('#A0663A', '#2E1A0E', '#EFE6D6', '#4A3022'),
    'wine':     ('#4A1218', '#1E0709', '#D9C7A8', '#2B1012'),
    'forest':   ('#1F3A2C', '#0B1510', '#D9C7A8', '#3A2A1C'),
    'black':    ('#0E0B0A', '#070505', '#C9A45C', '#5A1A1F'),
    'sand':     ('#C9A57E', '#4A2E17', '#F1E8D8', '#6B4A33'),
    'navy':     ('#1C2436', '#090C14', '#E6DCCB', '#7A5A3A'),
}
METALS = {'brass': ('#C9A25A', 0.26), 'gold': ('#D8B46A', 0.18), 'silver': ('#BFBDB8', 0.2)}
BACKDROP = '#1A1714'


def rgba(hex_color, a=1.0):
    """sRGB hex -> linear RGBA."""
    h = hex_color.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c], a)


# ---------------------------------------------------------------- render materials
def _reset(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return nt, b


def _grained(mat, col, grain=0.1):
    """Main surface: slight tone variation plus a fine grain bump (reads as leather / coated fabric)."""
    nt, b = _reset(mat)
    b.inputs['Roughness'].default_value = 0.42
    b.inputs['Coat Weight'].default_value = 0.15
    b.inputs['Coat Roughness'].default_value = 0.28
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 7
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.35
    mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Max'].default_value = 0.4
    nt.links.new(n.outputs['Fac'], mr.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = rgba(col)
    mix.inputs['B'].default_value = [c * 0.68 for c in rgba(col)[:3]] + [1]
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    if grain:
        v = nt.nodes.new('ShaderNodeTexVoronoi')
        v.inputs['Scale'].default_value = 420
        nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = grain
        nt.links.new(v.outputs['Distance'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
        nt.links.new(bump.outputs['Normal'], b.inputs['Coat Normal'])


def _plain(mat, col, rough=0.5, metal=0.0, coat=0.0, sheen=0.0):
    _, b = _reset(mat)
    b.inputs['Base Color'].default_value = rgba(col)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Sheen Weight'].default_value = sheen


def apply_palette(palette='tan', metal='brass'):
    main, trim, thread, lining = PALETTES[palette]
    hw, hr = METALS[metal]
    for m in bpy.data.materials:
        base = m.name.split('.')[0]
        if base == 'Main':
            _grained(m, main)
        elif base == 'Trim':
            _plain(m, trim, 0.45, coat=0.15)
        elif base in ('Metal', 'Accent'):
            _plain(m, hw, hr, metal=1.0)
        elif base == 'Thread':
            _plain(m, thread, 0.7, sheen=0.5)
        elif base == 'Lining':
            _plain(m, lining, 0.95, sheen=0.15)


# ---------------------------------------------------------------- studio
def _link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def _bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    mn, mx = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        for v in me.vertices:
            w = oe.matrix_world @ v.co
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
        oe.to_mesh_clear()
    return mn, mx


def _studio(scale):
    """Curved backdrop and four area lights, sized to the object (scale = its radius in metres)."""
    k = max(scale / 0.2, 0.05)  # layout was tuned for a ~0.2 m radius product
    bm = bmesh.new()
    r = 1.2 * k
    prof = [(-8.0 * k, 0.0)] + [(1.0 * k + r * math.sin(math.radians(i * 7.5)),
                                  r - r * math.cos(math.radians(i * 7.5))) for i in range(13)] + [(1.0 * k + r, 4.0 * k)]
    rows = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-6.0 * k, 6.0 * k)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    me = bpy.data.meshes.new('cyclorama')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    _link(bpy.data.objects.new('cyclorama', me))
    m = bpy.data.materials.new('Backdrop')
    _plain(m, BACKDROP, 0.85)
    me.materials.append(m)

    def area(name, loc, size, energy, color=(1, 0.95, 0.88)):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.size = size * k
        ld.energy = energy * k * k
        ld.color = color
        lo = _link(bpy.data.objects.new(name, ld))
        lo.location = Vector(loc) * k
        lo.rotation_euler = (Vector((0, 0, 0.12 * k)) - lo.location).to_track_quat('-Z', 'Y').to_euler()

    area('Key', (-1.1, -1.3, 1.4), 1.4, 110)
    area('Fill', (1.4, -0.9, 0.6), 1.8, 30, (0.9, 0.93, 1.0))
    area('Rim', (0.7, 1.2, 1.4), 0.9, 130, (1, 0.88, 0.7))
    area('Top', (0, -0.2, 2.0), 2.2, 25)
    w = bpy.data.worlds.new('World')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = rgba(BACKDROP)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3
    bpy.context.scene.world = w


VIEWS = {
    'hero':  Vector((0.55, -1.0, 0.32)),
    'front': Vector((0.0, -1.0, 0.10)),
    'side':  Vector((1.0, -0.2, 0.14)),
    'top':   Vector((0.25, -0.6, 1.0)),
}


def _camera(objs, view, focal=85, margin=1.15):
    sc = bpy.context.scene
    mn, mx = _bbox(objs)
    c = (mn + mx) / 2
    r = (mx - mn).length / 2
    cd = bpy.data.cameras.get('StudioCam') or bpy.data.cameras.new('StudioCam')
    cd.lens = focal
    cd.sensor_width = 36
    cam = bpy.data.objects.get('StudioCam') or _link(bpy.data.objects.new('StudioCam', cd))
    w, h = sc.render.resolution_x, sc.render.resolution_y
    half = math.atan((18 * min(w, h) / max(w, h)) / focal)
    dist = r * margin / math.sin(half)
    cam.location = c + VIEWS[view].normalized() * dist
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cd.dof.use_dof = True
    cd.dof.focus_distance = dist
    cd.dof.aperture_fstop = 8
    cd.clip_end = max(100, dist * 10)
    sc.camera = cam


def _settings(samples, res):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    try:  # use the GPU when there is one (Metal on Mac, otherwise CUDA / OptiX / HIP)
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP'):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                if any(d.type == kind for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = 'GPU'
                    break
            except TypeError:
                continue
    except Exception as ex:
        print('GPU not available, rendering on CPU:', ex)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'


def render_previews(slug, out_dir='out', palette='tan', metal='brass',
                    views=('hero', 'front', 'side'), samples=160, res=(1200, 1500)):
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]
    if palette:
        apply_palette(palette, metal)
    _settings(samples, res)
    mn, mx = _bbox(objs)
    _studio((mx - mn).length / 2)
    quick = os.environ.get('QUICK') == '1'
    if quick:
        bpy.context.scene.cycles.samples = 24
        bpy.context.scene.render.resolution_percentage = 40
    os.makedirs(out_dir, exist_ok=True)
    for v in views:
        _camera(objs, v)
        png = os.path.join(out_dir, f"{slug}-{v}{'-quick' if quick else ''}.png")
        bpy.context.scene.render.filepath = png
        bpy.ops.render.render(write_still=True)
        print('RENDERED', png)
    _camera(objs, 'hero')
    blend = os.path.join(os.path.abspath(out_dir), f'{slug}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print('SAVED', blend)
