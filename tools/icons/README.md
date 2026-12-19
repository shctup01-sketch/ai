# Item and skill icons

The scripts here build the inventory and skill icons in `rpg/icons/*.webp`. Each icon is a 128x128 lossy WebP with alpha.

- `make.py` builds the items: potions, scrolls, equipment, amulet, belt and ring. Each one is a procedural 3D model rendered in Blender (bpy as a Python module, Cycles on CPU, transparent background) at 256 px. A 2D pass then turns the render into a painted sprite (`paint()`). That pass does Kuwahara smoothing, ink lines on edges, a colour and contrast boost, a LANCZOS downscale with sharpening, hardened alpha and a solid dark outline.
  The sword and the wooden shield reuse `tools/autorig/weapons/*.glb`. Everything else is modelled in code.
  The scrolls are a curled parchment sheet. Their texture (torn edges, faux script, red crossed-blades or blue shield sigil) is painted with numpy at render time and written to Blender's temp folder.
  The 2D pass also desaturates the image, deepens shadows, warms the midtones and adds a fine grain.
- `skills.py` builds the skill icons. It uses PIL and numpy only. Each icon is a vector glyph on a dark stone tile with a bevelled rim, a soft glow in the class colour and white bevel shading on the glyph. Glyphs stay inside the centre circle because the game crops skill buttons to a disc.

```sh
python3 tools/icons/make.py                       # all items (about 6 min on 4 CPU cores)
python3 tools/icons/make.py pot_hp eq_sword       # only these items
python3 tools/icons/make.py --raw /tmp/r --out /tmp/o --samples 32   # quick preview elsewhere
python3 tools/icons/make.py --post-only pot_hp --raw /tmp/r          # re-run the 2D pass on existing renders
python3 tools/icons/make.py --out rpg/icons --sheet /tmp/sheet.png [--ref ref.jpg]   # contact sheet, 48 px and 96 px
python3 tools/icons/skills.py [skill_bash ...] [--out DIR]
```

The raw 256 px renders go to `/tmp/icons_raw` by default. Never write test output into `rpg/`.

To add an item, write a builder `def foo(M): ...` that creates objects around the origin. `M` is the shared material library. The builder returns `dict(el=<camera elevation in degrees>, frame_rot=False)`. Register it in `ICONS`. The camera frames the object and the lights scale to it automatically.
