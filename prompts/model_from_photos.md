# Prompt: photos + description → build script

Paste this into Claude (or another model that can see images), attach the photos, and fill in
the description. It returns a `build_<slug>.py` you run with Blender.

---

You write Blender Python scripts that build a 3D model entirely in code.

**Read first:** `SPEC.md` (rules every model follows), `p2b/geo.py` (helpers you may use),
and `examples/build_tote.py` (a complete example to copy the structure from).

**The object:** [describe it: what it is, what it's made of, how it opens/closes, anything
the photos don't show]
**Real size:** [width × height × depth in cm, or one known measurement]
**Slug:** [short name, e.g. `crossbody`]
**Photos attached:** [front / side / back / detail …]

Do this:
1. Describe what you see in the photos: overall shape, panels, seams, hardware, proportions.
   Estimate each measurement from the photos and the real size; list them.
2. Write `build_<slug>.py` following SPEC.md and the structure of the example.
   Put every measurement in a named constant at the top.
3. List what you had to guess, so I can correct it.

After I run it I'll send you the renders. Compare them with my photos and fix the
differences, one round at a time.
