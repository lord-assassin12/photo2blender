"""
Geometry helpers for building models 100 % in code with bmesh.

Import from a build script that runs inside Blender:

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from p2b import geo

Units are metres. Axes: x = right, -y = front, z = up. Objects stand on z = 0.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

UV_TILE = 0.14  # metres per texture tile, so photo textures map at real scale


# ---------------------------------------------------------------- scene / materials
def reset_scene():
    """Start from an empty file (use with blender --factory-startup)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, rgb=(0.5, 0.5, 0.5), metal=0.0, rough=0.5):
    """Simple Principled material. The NAME matters: studio.py and viewers recolour by name."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    return m


def standard_materials():
    """The six standard slots (see SPEC.md). Returns a dict name -> material."""
    return {
        'Main':   material('Main', (0.20, 0.12, 0.07), rough=0.45),
        'Trim':   material('Trim', (0.03, 0.02, 0.02), rough=0.35),
        'Metal':  material('Metal', (0.85, 0.66, 0.36), metal=1.0, rough=0.22),
        'Thread': material('Thread', (0.85, 0.80, 0.72), rough=0.8),
        'Lining': material('Lining', (0.15, 0.10, 0.08), rough=0.9),
        'Accent': material('Accent', (0.85, 0.66, 0.36), metal=1.0, rough=0.25),
    }


def to_object(name, bm, mats, smooth=True):
    """Turn a bmesh into a linked object. Face material_index refers to the order of mats."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def box_uv(bm, scale=UV_TILE):
    """Box-project UVs at real-world scale (scale metres per tile)."""
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            c = loop.vert.co
            u, v = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]
            loop[uv].uv = (u / scale, v / scale)


# ---------------------------------------------------------------- primitives
def _merge(bm, tmp, matrix):
    bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
    me = bpy.data.meshes.new('tmp')
    tmp.to_mesh(me)
    tmp.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def rounded_box(bm, size, radius, matrix=Matrix(), segments=3):
    """Box of size (x, y, z) centred at the origin of matrix, edges rounded by radius."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
    if radius > 0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=radius, segments=segments,
                        affect='EDGES', profile=0.5)
    _merge(bm, tmp, matrix)


def cylinder(bm, radius, depth, matrix=Matrix(), segs=40, bevel=0.0):
    """Capped cylinder along local z, optionally with bevelled cap edges."""
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=segs, radius1=radius, radius2=radius, depth=depth)
    if bevel:
        caps = [e for e in tmp.edges
                if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9
                and abs(abs(e.verts[0].co.z) - depth / 2) < 1e-9]
        bmesh.ops.bevel(tmp, geom=caps, offset=bevel, segments=3, affect='EDGES', profile=0.5)
    _merge(bm, tmp, matrix)


def torus(bm, matrix, major, minor, seg=48, sides=12):
    """Ring in the local xy plane (rings, D-rings, eyelets)."""
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c = Vector((math.cos(a) * major, math.sin(a) * major, 0))
        d = Vector((math.cos(a), math.sin(a), 0))
        ring = []
        for k in range(sides):
            b = 2 * math.pi * k / sides
            p = c + d * math.cos(b) * minor + Vector((0, 0, math.sin(b) * minor))
            ring.append(bm.verts.new(matrix @ p))
        rings.append(ring)
    for i in range(seg):
        r0, r1 = rings[i], rings[(i + 1) % seg]
        for k in range(sides):
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % sides], r0[(k + 1) % sides]))


def _frame(t, ref):
    t = t.normalized()
    n = t.cross(ref)
    if n.length < 1e-6:
        n = t.cross(Vector((0, 0, 1)))
    n.normalize()
    return t, n, t.cross(n).normalized()


def tube(bm, pts, radius, ref=Vector((0, 1, 0)), closed=False, seg=12, ry=None):
    """Tube along a list of Vector points (handles, straps, cords, piping).
    ry = optional second radius for an oval / flat cross-section."""
    ry = ry or radius
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        a = pts[(i + 1) % n] if (closed or i < n - 1) else p
        b = pts[i - 1] if (closed or i > 0) else p
        _, nn, bb = _frame(a - b, ref)
        rings.append([bm.verts.new(p + nn * math.cos(2 * math.pi * k / seg) * radius
                                   + bb * math.sin(2 * math.pi * k / seg) * ry) for k in range(seg)])
    last = n if closed else n - 1
    for i in range(last):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def stitch_line(bm, p0, p1, normal, step=0.004, length=0.0017, width=0.00055, height=0.00045):
    """Row of small slanted stitches from p0 to p1, lying on a surface with the given normal."""
    p0, p1, normal = Vector(p0), Vector(p1), Vector(normal).normalized()
    d = p1 - p0
    count = max(1, int(d.length / step))
    t = d.normalized()
    t2 = Matrix.Rotation(math.radians(18), 3, normal) @ t
    b2 = normal.cross(t2).normalized()
    for i in range(count + 1):
        p = p0 + d * (i / count)
        m = Matrix(((t2.x * length, b2.x * width, normal.x * height, p.x),
                    (t2.y * length, b2.y * width, normal.y * height, p.y),
                    (t2.z * length, b2.z * width, normal.z * height, p.z),
                    (0, 0, 0, 1)))
        bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=1.0, matrix=m)


# ---------------------------------------------------------------- export
def export_glb(path):
    """Export the whole scene as GLB (y-up, modifiers applied) for three.js / model-viewer."""
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True)
    print('EXPORTED', path)
