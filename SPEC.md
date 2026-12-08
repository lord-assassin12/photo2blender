# Modelling rules

Every model follows these rules, so the studio, the exporters and any web viewer can handle it
without special cases. Give this file to whoever (or whichever AI) writes a new build script.

## One script per model
- `build_<slug>.py`, runs with `blender -b --factory-startup -P build_<slug>.py -- <out> [--render]`.
- Starts from an empty scene (`geo.reset_scene()`), builds everything in code, then `geo.export_glb(...)`.
- Measurements live at the top of the script as named constants, in metres, with a comment each.
  Changing one number must change the model consistently.

## Space
- Units: metres. x = right, -y = front, z = up.
- The object stands on z = 0 and is centred on x = 0, y = 0.

## Materials (by name)
Use only these names. The studio and viewers recolour them by name.

| Name     | Use for                                             |
|----------|-----------------------------------------------------|
| `Main`   | the main surface (leather, fabric, wood, plastic)    |
| `Trim`   | edges, piping, binding, secondary panels             |
| `Metal`  | all hardware: rings, buckles, feet, rivets, zips     |
| `Thread` | stitching                                            |
| `Lining` | visible interior                                     |
| `Accent` | a small logo plate or emboss (optional)              |

## Quality
- Real thickness everywhere (2.5–4 mm for leather-like material). No paper-thin planes.
- Rounded edges; no z-fighting, no floating parts, no parts passing through each other.
- Stitching as real small dashes, about 4 mm apart and 3–4 mm in from an edge, on every seam.
- UVs at real scale (`geo.box_uv`, ~0.14 m per tile) so photo textures map correctly later.
- GLB under 4 MB.

## Originality
Build from the user's own photos and description. Don't reproduce a famous brand's
signature design, logo or trademark shape, even if asked to make "something like" it.
