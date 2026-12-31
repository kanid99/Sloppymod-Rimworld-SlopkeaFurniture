# Block layouts for Gemini

`blocks.py` builds a piece from simple solids with real sizes and renders it from the game's angle. Upload the picture, then send its prompt. Afterwards, lay the result over the
blocks to see whether any edge moved. Trial pieces: the single sofa chair and the papasan.

**Both prompts start with:**
Create an image by painting over the attached picture. It is an exact layout: keep the size, the position and every edge of every shape where it is, in all three views, and keep the empty green corner empty. Do not change the angle, do not add or remove parts, do not add perspective. Same style and checklist as before: flat matte colors, soft darker edges, no grain, no shine, very few thin soft inner lines, one even heavy pure black outer outline, flat #00FF00 background.

**Chair (`chair-blocks.png`):** The three views are one armchair from the front, facing right, and from behind. All of it is blue cloth: a thick padded back, two padded arms that are lower than the back, one plump seat cushion that is lower than the arms, and a darker front panel under the cushion. Round the padding softly inside its edges.

**Papasan (`papasan-blocks.png`):** The three views are one papasan chair from the front, facing right, and from behind. The large round shape is a thick, plump, blue cloth cushion with one button in the middle and a few soft folds running to it. The tan ring and bowl round it are rattan, drawn plain with only a few soft weave lines. The brown part at the bottom is a round rattan drum base.

## Result, 2026-12-31 (waiting for the owner)
| Piece | View | Overlap with the blocks | Typical edge movement | Worst |
|---|---|---|---|---|
| Chair | front, right, back | 97.9%, 97.7%, 96.5% | 0.5-0.6% of a tile | 2.0% |
| Papasan | front, right, back | 100%, 95.0%, 90.4% | 0% | 0%, 7.2%, 10.1% |

The papasan's side and back gained a drum base and more bowl that weren't in the layout. `overlay.py` measures, `painted.py` cuts the sprites. Not in the mod.
