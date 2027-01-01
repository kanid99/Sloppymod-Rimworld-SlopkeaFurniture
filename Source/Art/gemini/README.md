# Gemini furniture art: prototypes

Not in the mod yet: this branch waits for the owner's review. Pictures are Gemini's (chat "Furniture Sprite Sheet"); `proto.py` makes the sprites from them.

**Goal from the owner:** Claude and Gemini both rate each piece at least 95% consistent with RimWorld's style.

| Set | Picture | Sprites | Gemini's score so far |
|---|---|---|---|
| Rocking chairs | chairs-v4 | round 2, plus closed gaps in the rocker's back | 44, 76, 78, 80 |
| Wardrobe, cube shelf, bookcase | storage-v1 | round 2 | 83, 86 |
| Hanging swings | swings-v1 | cut from the picture | not scored yet |
| Sectional sofa | sofa-v1 | redrawn on tiles | not scored yet |
| Tall kitchen (hutch, oven, fridge, wall cabinets) | kitchen-v1 | redrawn on tiles | not scored yet |
| Counter, hob, sink | none: drawn to match the tall units | redrawn on tiles | not scored yet |
| Table, desk, bench | tables-v1 | redrawn on tiles | not scored yet |
| Planter, room divider, rug | planter-v1 | redrawn on tiles | not scored yet |

**Measured from the game's own art:** outline 3.1% of a tile; a cabinet's front starts at 52% of its height and is 80% as bright as its top; door lines are 69% as bright as the front;
surfaces get lighter towards the viewer (205 to 246); shelf frames are about half as bright as the shelf; left and right views are mirrored.
What works in a prompt: flat matte colours, soft darker edges, no grain, no shine, very few thin inner lines, one even heavy black outline, big simple shapes, #00FF00 background.


**Scripts** (run in a folder with the pictures beside them and a `proto/` folder for output): `proto.py` chairs and storage; `proto2.py` everything else; `scenes.py` rooms with the old and new sprites
(`SLOPKEA` = this repository's folder); `joins.py` measures the seams on random shapes; `review.py` the before/after picture (`pictures/slopkea-prototype-review.png`); `gemsheet.py` the sheets for scoring.

**To do when these go into the mod**
- Swings are taller than their tiles: `drawSize` becomes (2,2), with the sprite moved up so its base stays on the tiles.
- The rug gets a mask, so its cream stripe keeps its colour: shader `CutoutComplex`, and the C# must load it.
- Copy sprites to the mod's names, update `verify_art.py`, and check in game.
- No prototypes yet: papasan, bookends. The conversation pit was redrawn in 0.9.43.

## Gemini's scores, 2026-12-31 evening (build 0.9.47's sprites)
Storage 80, table and bench 78, planter 76, desk 74, sofa 72, divider 68, rug 66, tall kitchen 62, rocking chairs 58, swings 54. Single couch chair: 74 now, 82 painted over blocks. Papasan: 68 now, 76 painted.
Earlier rounds gave the chairs 80 and storage 86, so the numbers wander by ten or more from one asking to the next. The aim of 95 from Gemini hasn't been met.
Tried as prototypes (`pictures/slopkea-gemini-fixes.png`), waiting for the owner: quieter desk mat, plain soil, softer divider with a wider end, plainer wardrobe doors, muted rug stripe with a coarser fringe.
Not followed: squarer sofa (its note for the same chair asks for softer steps), and removing the oven's knobs and vents.

## Second round with blocks, 2026-12-31 evening (waiting for the owner)
- **Couch in the softer style:** `sofa2.py`, all 108 pieces, `pictures/slopkea-softer-couch.png`. Drawn on exact tiles after the painted chair, so it joins like the current one.
- **Swings and rocking chairs painted over blocks:** `blocks2.py`, `painted2.py`, `pictures/slopkea-swings-rockers-blocks.png`. Edges stayed put (99.9-100% overlap), but the swings lost the
  character the freely painted ones have (square pillows, long ropes, splayed frames). Blocks keep heights and angles right; they also keep out what wasn't modelled.
- In the mod since 0.9.48: the painted papasan and the five fixes.
- **Owner's decision, 2026-12-31:** keep the swings (especially their pillows) and both rocking chairs as they are in the mod. The block versions aren't used. The softer couch is still waiting for an answer.

## The couch painted by Gemini, 2027-01-01 (waiting for the owner)
`sofa3.py` cuts all pieces from `blocks/couch-ring-painted.jpg` and `blocks/couch-ends-painted.jpg`; joined edges share one blended seam. `pictures/slopkea-painted-couch.png`.
Before it goes in: `verify_art.py` on a copy of the mod reports 16 small outline faults at inside corners (1-2 px gaps, and 15 px of outline on the corner pieces' joined edge). The round-post pieces are still the drawn ones.
- The owner approved the painted couch, with the top corners reshaped to flow like the bottom ones. In the mod since 0.9.52.
