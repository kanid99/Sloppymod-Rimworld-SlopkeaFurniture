# Slopkea 3D-modelled art

Some pieces are modelled in Blender (driven from Python, no .blend files) and finished in
2D the same way as the hand-drawn art, so they sit beside it, vanilla and VFE.

```sh
python3.13 -m pip install bpy pillow           # Blender as a Python module
python3.13 Source/Art3D/render3d.py            # re-render every 3D piece into Source/Art3D/out
python3.13 Source/Art3D/render3d.py papasan facing=south   # one piece / one view
python3.13 Source/Art/draw_sprites.py          # draws the 2D art, then place_3d() copies the renders in
python3.13 Source/Art/verify_art.py
python3.13 Source/Art3D/seamcheck.py           # sectional: how well every seam between seats lines up
python3.13 Source/Art3D/seamcheck_shapes.py    # table, desk, planter, divider, bench in L/T/U/plus shapes
python3.13 Source/Art3D/pit_layout.py OUT.png  # conversation pits (floor + seats) and their seams
python3.13 Source/Art3D/seamcheck_kitchen.py   # kitchen runs, side by side and stacked
python3.13 Source/Art3D/sect_layout.py PREFIX OUT.png   # sofa, L, U, island, post and column layouts
```

The renders in `out/` are committed, so the textures rebuild with Pillow alone. Which render
becomes which texture is `art3d_targets()` in `Source/Art/draw_sprites.py`.

## The RimWorld style, kept

* **Fits its footprint.** A sprite is exactly its building's size (192px a cell). The camera
  frames the footprint's south edge at the floor up to its north edge at the piece's top, and
  that is squeezed into the cell - height pushes down into the cell, as in the 2D art. No
  def or C# needs a bigger drawSize.
* **No floor shadow.** RimWorld casts building shadows itself. Parts shade each other softly.
* **Light grey stuff.** Tinted faces are light greys (median ~220, highlights ~240), which the
  stuff colour multiplies; measured against VFE.
* **The 2D finish** (`post3d.finish`): the airbrushed edge light, then the 7px black ring
  inside the silhouette. Black is the silhouette and nothing else.
* **Joins stay clean.** Joined tiles render their neighbours as invisible shadow casters that
  show in the mask pass, so the outline and edge light run round the joined shape, never
  across a seam. A joined side's geometry runs a little past the cell; neighbours stop at
  the seam and sit a hair lower, so no shared plane shadows the edge.
* **3D + hand-drawn.** `finish(paint2d=...)` gets the region of parts flagged with
  `scene3d.mark_part` to draw on - the papasan's rattan weave is drawn this way, and the
  kitchen's sink and hob are the hand-drawn fittings (draw_kitchen.fitting) painted onto
  the rendered worktop, placed where the worktop lands on screen.
* **Matte, not chrome.** RimWorld's metal is painted: no metallic or glossy materials.
* **Joined pieces share one frame.** Every cell of a joining piece is framed the same way
  whatever it is joined to - the sectional at one height (S_J), the drag-to-shape pieces
  and the divider from the floor at the south edge to the top at the north - so
  neighbours are drawn at the same scale and meet at the seams. Across a joined
  north/south edge the camera sees past the cell, so joined parts run on that far (the
  height times the tilt), and the invisible neighbours are built with the joins they
  really have. Check with the two seamcheck scripts after any change.
* **The conversation pit** (build 0.9.42) is the 3D lounge pit modelled after the owner's
  reference: `pit2_floor` / `pit2_seat` in render3d.py (`render3d.py pit2`), placed over
  draw_pit.py's 2D one. Three levels - the frame, a ledge and platform at seat height,
  the carpet well - all framed at the room floor; seat outlines only on the pit's outside
  (finish `ring_only`). The older `pit` renderer is kept but not placed.
* **Flat boxes are flat-shaded** (since 0.9.42). Masters rendered before then used smooth
  shading on square boxes, which shades flat tops darker towards their edges; re-render
  a piece to pick up the fix.
* **The pit shares one frame.** Floor and seats are neighbours, so every pit cell is framed
  at the room floor's height; the lip is room floor, so it gets no outline.
* **No shared planes.** Two faces in one plane shade each other black: invisible neighbours
  sit a hair low (and, in the pit, their walls a hair thinner), and walls that cross stop
  short of each other.
* **Views are model turns.** The camera and the light never move; the model is turned.
