# photo2blender

Turn photos and a plain-language description into a real 3D model in Blender, built
entirely in code, with product-photo renders and a `.glb` for the web.

The idea: an AI that can see images (e.g. Claude) looks at your photos, reads your
description and writes a short Blender Python script. You run the script, look at the
renders, say what's off, and repeat. Because the model is code with named measurements,
"make the handle 2 cm longer" is a one-line change, not an hour in the viewport.

This repo is the toolkit those scripts are built on:

| Path | What it does |
|---|---|
| `p2b/geo.py` | Geometry helpers: rounded boxes, cylinders, rings, tubes (straps, cords, piping), stitch rows, real-scale UVs, GLB export |
| `p2b/studio.py` | Product-photo studio: backdrop, lights, auto-framed camera, hero/front/side/top renders, colour palettes |
| `tools/sample_colors.py` | Read the true surface colour from photos (ignores highlights and shadows) |
| `tools/make_texture.py` | Turn a close-up photo of a surface into seamless colour + height maps |
| `tools/crop_swatches.py` | Cut material swatches out of photos |
| `tools/extract_frames.py` | Pull stills out of a video of the object |
| `SPEC.md` | The rules every model follows (axes, units, material names, quality) |
| `prompts/model_from_photos.md` | The prompt to give the AI with your photos |
| `examples/build_tote.py` | A complete example model |

## Requirements
- [Blender](https://www.blender.org/download/) 4.2 or newer (tested on 5.3), on the command line as `blender`.
- No Python packages to install; everything runs inside Blender.

## Try the example
```bash
blender -b --factory-startup -P examples/build_tote.py -- out --render
```
Writes `out/tote.glb`, three renders and `out/tote.blend`. Add `QUICK=1` in front for a
fast low-quality test render.

## Make your own model
1. Take 3–6 photos: front, side, back, plus close-ups of details. Note one real measurement.
2. Open `prompts/model_from_photos.md`, fill it in and give it to the AI with the photos
   and the files it asks for.
3. Save the script it writes as `build_<slug>.py` next to the example and run it the same way.
4. Send the renders back with what's wrong. Repeat until it matches.

Optional: `tools/sample_colors.py` on your photos gives exact colours, and
`tools/make_texture.py` turns a close-up into a texture for the `Main` material.

## Roadmap
- [ ] One command: photos + description in, model out (calls the AI API, runs Blender, retries on errors)
- [ ] Automatic compare-with-photos loop
- [ ] Web page with upload and a 3D viewer
- [ ] More examples beyond bags (furniture, packaging, small products)

Contributions welcome: open an issue with what you tried to model and where it fell short.

## License
MIT, see `LICENSE`.
