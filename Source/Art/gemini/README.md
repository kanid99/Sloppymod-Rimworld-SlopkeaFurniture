# Gemini furniture art: prototypes

Not in the mod yet: this branch waits for the owner's review. Pictures are Gemini's (chat "Furniture Sprite Sheet"); `proto.py` makes the sprites from them.

**Goal from the owner:** Claude and Gemini both rate each piece at least 95% consistent with RimWorld's style.

| Set | Picture | Sprites | Gemini's score so far |
|---|---|---|---|
| Rocking chairs | chairs-v4 | round 2, plus closed gaps in the rocker's back | 44, 76, 78, 80 |
| Wardrobe, cube shelf, bookcase | storage-v1 | round 2 | 83, 86 |
| Tall kitchen, swings, sofa, table/desk/bench, planter/divider/rug | to do | | |

**Measured from the game's own art:** outline 3.1% of a tile; a cabinet's front starts at 52% of its height and is 80% as bright as its top; door lines are 69% as bright as the front;
surfaces get lighter towards the viewer (205 to 246); shelf frames are about half as bright as the shelf; left and right views are mirrored.
What works in a prompt: flat matte colours, soft darker edges, no grain, no shine, very few thin inner lines, one even heavy black outline, big simple shapes, #00FF00 background.
