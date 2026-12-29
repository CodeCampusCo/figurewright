# Runbook: tools, settings, recipes

`characters/woman/` is the first character and the example to copy. Paths below start at the repo root. The checks need `python3 preview/serve.py` running (look first whether it already is) and `agent-browser`.

Values here were settled on one character: 1.58 m, natural proportions, shoulder-length hair, blouse and knee-length skirt. Take them as a start and measure again.

## A new character

1. `python3 tool/new.py <name> <height> drawing.png ...` makes `characters/<name>/` with the drawings in `sheets/`, a starter `parts.json` and an empty `sheet.json`. It moves the files; give it a copy if the original must stay.
2. Fill `sheet.json`. Each view has its `image`, the `box` round the figure and `points`, all in pixels of the image from the top left. The points, by the names in `tool/sheet.py`:
   - `FRONT` (all needed) and `SIDE` (each one marked adds depth or a check): `top` of the hair, `chin` (guess it under a beard), `neck` where it leaves the shoulders, `shoulder`, `elbow`, `wrist`, `fingertips`, `waist` at the narrowest place or just over the hip bones, `hip` the joint, a little above the crotch and halfway out to the side, `knee`, `ankle`, `floor` under the soles, `middle`. Joints go in the middle of the limb, on the character's left (the picture's right in the front view); under clothes, guess from the bends and the lengths.
   - `FRONT_EDGE` and `SIDE_EDGE` give thickness, and without them the dummy has a slim grown-up's. Mark the outline as drawn, then say in `"worn"` how much clothing lies over each edge (`{"waist edge": .022, "thigh edge": .008}`, metres: about 8 to 12 mm for one garment, 20 or more for armour over a shirt); it is taken off, for a body as wide as its clothes leaves them no room and no shape. Where the outermost garment is narrowest, usually the waist, the body must still fit inside it. `head edge` is the skull with hair, without ears. The side view says which way it `faces`. More views (`back`, `head front`) may be added without points, so that the person can mark spots on them.
   `python3 tool/sheet.py <name>` prints metres and `CHECK` lines where views disagree. Read each view by itself: copied heights always agree. Look at your points on the page before asking: an agent's reading of pixels can be off.
3. `python3 tool/ask.py <name> 2 "..." --show drawing` shows the points; the answer lists the moved ones with their new pixels. Write those into `sheet.json`.
4. `tool/build.sh <name>` builds what `source` in `parts.json` lists, at first only the dummy. Look at it with `check/sheet.sh <name> round,moves` beside the drawing, and mend `sheet.json` where a length or a thickness is off. The dummy has the body only, so a coat or armour makes the drawing look wider.
5. Write the real parts one at a time, each as `<part>.py` beside `parts.json`, and add it to `source`; `body` and `head` take the dummy's place together. `characters/woman/` is the example: `base.py` holds a character's curves and colours, `tool/kit.py` the shared geometry, `frame.md` the places where parts meet. A grid in millimetres laid over an enlarged drawing makes reading its curves exact. An unfinished character is a whole model, so motions, picking and checks work from the dummy on.
6. For each part add what it needs to `parts.json` (below), its materials to `layers`, and its measures to `checks.json`. Without `bones` in `parts.json` the joints come from `sheet.json`.

`tool/ask.py --view` takes the page's own address, such as `--view "motion=walk&yaw=30&surface=clay"`. `--done` takes the steps away.

## Prompts for the drawings

Each sheet in one go, so that its views agree; give the first sheet as the reference for the next ones. Fill in the character and the style.

- **Figure**: "A character model sheet of <character>, full body, three views side by side in a wide picture, all the same height, well apart: exactly from the front, exact side profile facing left, exactly from behind. A-pose, legs slightly apart, arms straight, 45 degrees down; in the side view they hang. No perspective, feet flat. <style>, plain white background, no text."
- **Head**: the same with the head only: front, side, three-quarter, back.
- **Moods**, two pictures of six heads: "An expression sheet of the very same character: six large heads in an even grid, 3 columns and 2 rows, each exactly from the front, the same size, upright and level, well apart, cut off at the neck. Only the expression changes. In reading order: <six from the list>. <style>, plain white background, no text, no frames." The names are those that every VRM player asks for; keep the order, since nothing is written in the picture, and describe each, since an image tool does not know what `aa` is:
  - `rest` neutral, lips closed; `relaxed` soft smile, lips closed; `happy` laugh, mouth wide open, eyes closed; `sad`; `angry`; `surprised` eyes wide, small round mouth
  - `blink` eyes closed, calm; speaking `aa` mouth open tall; `ih` a little open, teeth just seen; `ou` small round, lips pushed forward; `ee` wide and flat, teeth together; `oh` open and round
  - more of the character's own (a grin, shy, sly) in a third picture. Players elsewhere use them only when somebody sets that up; the eleven above besides `rest` are needed.
- **Open mouth from the side**: the same grid, "top row exactly from the front, bottom row the same three in exact side profile facing left, at the same height: `rest`, `happy`, `oh`. In profile the jaw has dropped and the open mouth is a clear notch between the lips." It tells how far the corners go back and the jaw drops, which no front view shows.

## Eyes that turn

VRM's LookAt: a player says where to look, the file says how the eyes get there. Drawn eyes are not balls, so here the iris slides over the white (`lookLeft`, `lookRight`, `lookUp`, `lookDown` as expressions), and no bone turns.

- In `E_`: `"lookLeft": dict(gx=11)`, `"lookRight": dict(gx=-11)`, `"lookUp": dict(gy=-8, brow=3)`, `"lookDown": dict(gy=9, lid=.14)`: how far the iris goes; at the side it should touch the corner. With all four there, `assemble.py` writes the LookAt part.
- `eye()` in `tool/eyes.py` makes white, iris, glint and lids from the opening's two edges and the iris's place; only the lashes are drawn in the character's `head.py`. Its `lids()` lays skin over the iris above and below the opening, so that lids hide it whatever expression is added. Cut the iris by the opening only where the eye closes. From the face outwards: white, iris, glint, lids, lash, brow and blush, each at least .4 mm above the last.
- Expressions add up. Let a look move the iris and as little else as possible: a lid that two of them move goes wrong when they meet.
- `parts.json`: `"shut"` names the expressions with closed eyes (gaze and blinking fade out in them), `"gaze": [40, 30, 30]` the degrees to the side, up and down at which the iris has gone all the way.
- Blinking is VRM's too: `blink`, and `blinkLeft`, `blinkRight` for winks (`lidL`, `lidR`). When to blink is the player's business.
- Check: `check/sheet.sh <name> gaze`, and in the preview Look, Eyes look: Pointer.

## Expressions from the drawing

1. In `sheet.json`: `"expressions": {"image": "faces.jpg", "faces": {"happy": [x, y, x, y], ...}}`, the middle of the pupil at the picture's left, then at its right, in pixels. `"side": {"happy": [x, y]}`: the pupil in each profile facing left. For closed eyes take the places from the open ones in the grid. `rest` is the neutral face. Also add the sheet as a view, `"views": {"expressions": {"image": "faces.jpg"}}`, so that the person sees it under Drawing. A second picture goes in the same way after the first is done.
2. `check/drawn.sh <name> [happy,...]` puts each drawn face beside the model making it, on one grid in eye distances, and says how long an eye distance is. Read the drawing off the grid: mouth corners, top and bottom of the opening, teeth, tongue, lids, both ends of the brows.
3. Write them into `REST` and `E_` in `base.py` (`tool/mouth.py` explains the mouth's numbers), build the head, compare again. The first pass gets sizes right, the second the feel.

Use `Lips` in `tool/mouth.py`: the lips are a slit in the head's own skin, with a hollow, teeth and a tongue behind, so an open mouth is right from every side. `mouth()` only draws one on the face, and looks pasted on from the side.

Worth looking for: how much the upper lip rises (`rise`), whether the closed line is broken in the middle (`gap`), how full the tongue is, how far the inner brow drops in anger.

Rebuild order: a changed body means clothes, then hair; a changed blouse or collar means hair.

## Parts

| Part | How | File |
|---|---|---|
| Face depth | fits front, side and three-quarter together; writes the curves | `face_depth.py` |
| Head | `Shell`: rows of half width, front, back, widest depth, squareness | `base.py`, `head.py` |
| Mouth | `mouth()`: lips, both rows of teeth, tongue and dimples from about 15 numbers | `tool/mouth.py` |
| Eyes, brows | flat pieces lying on the skin; an expression is the same piece with other numbers | `head.py` |
| Body | lofts, made one closed skin by `fuse()`; give a new body `even`, faces of one size, about 6 mm for each metre of height | `body.py`, `tool/kit.py` |
| Shirt | tubes as the cut, then dropped | `blouse.py`, `drape.py` |
| Skirt | cone as the cut, then dropped | `drape.py` |
| Free locks | `strand(rows)`: closed lens-shaped lock along (x, depth, v, half width, facing), pushed out of the clothes; gives the guide its chain follows | `lock.py` |
| Hair mass | `tress()`: closed core with grooves cut in; also the base under a fringe, which gaps if made of locks alone | `tool/kit.py`, `hair.py` |
| Hands | shared; `HAND` in the character's `base.py` sizes them, and the finger joints follow | `tool/hands.py` |
| Shoes | closed solids from rings | `shoes.py` |

Not made yet, so try small first: trousers, open jackets, hoods, braids, long skirts, hats, short spiky hair.

## Still tied to the first character

Generalise these when the second character needs them, before building on them:

| Where | What is fixed |
|---|---|
| `base.py`, `blouse.py`, `lock.py` | height 1.58 m and .000824 m a pixel, written in each |
| `tool/fit.py`, `seen()` | clothed surface measured only at her shoulders, z 1.15 to 1.30, half width .115; must cover every place hair or a braid touches |
| the first woman's `drape.py` | her own copy of what is now `tool/wear.py`; new characters use the tool |
| `face_depth.py`, `limits.json` | the rows and windows are read off her head sheet |

The dummy shows this first: short arms or a large head can make hands miss or collide, which changes the proportions or calls for new motion files.

## Clothes (`tool/wear.py`)

One script for each layer in the character's folder: `upper.py`, `lower.py`, `shoes.py`, `outer.py` for armour or a coat. Start each from the numbers of the body beneath.

0. Measure before cutting: read the garment's outline off the drawing at every height, front and side, and compare the body's rows with it. If the body is wider, mend the body first. Take colours from the drawing's own pixels, and compare them with the pixels of a picture of the model.
1. **Cut**: `loft` (trunk), `sleeve`, `leg` take rows of sizes. Copy the body's rows and add the room the drawing shows, never under 8 mm for a shirt. Pieces overlap; `drape` fuses them, opens them at `planes` and `hole`, and drops them on the body.
2. **Pin** what holds the garment (waist, neck, cuffs), and also a hem shorter than about 10 cm: falling only crumples it, or it catches on the garment below.
3. **Tuck** one garment into another by size: trousers narrow above the boot's top and run on inside it. Do not drop cloth on cloth.
4. **Stiff things** (armour, belts, boots) are solids from rows of sizes and do not fall. Straps follow rays shot from inside at whatever lies outermost. Shine and shade are flat patches 1 mm above, in materials named `_gloss`, `_inner`, `line_`.
5. `parts.json`: `"after": [["upper", "lower"], ["outer"]]` are the waves in which parts that rest on others are built; `"wear"` (cloth and boots) moves like the skin nearest to it, `"stiff"` like the trunk without the arms. `"trunk": "even"` spreads a bend over the whole belly: needed for a stout body or armour, where a short bend shows as a line and lets the shirt through.
6. `bash check/through.sh <character>` finds skin that shows where clothes cover it at rest, in every motion and from 16 sides, and pictures the worst in red. Skin seen inside a cuff or a collar is as it should be; anything else is a fault. Then look at bend, twist, swing, arms up and sit yourself: the check does not see one garment coming through another.
7. A dark slit in front of a raised arm is the shirt's fold turned inside out, not a tight shirt. Widen the passage from trunk to arm: `"armpit": [half width sideways, how far below the joint it starts, over what height]` in `parts.json`, as lengths on a figure whose head joint is 1.335 m high (default .035, .11, .05; .12, .22, .2 for a stout body with short arms). Letting the cloth out does not help. Between the legs it is `"crotch"`, the width over which one leg passes into the other (default .03; .10 for the same stout body).
8. A waistband must reach well above the hem that hides it, or a bend shows the body between them.

9. **Folds**: the falling gives only soft ones. Those the drawing shows (armpit, elbow, crotch, above and round the boots) are strokes: `creases()` lays them on the finished garment at places read off the drawing, a dark line about 4 mm wide with a broader stroke in the shade colour beneath. For an arm drawn hanging, count along and across the arm from its joints. A soft light, as on metal, is a patch a millimetre above the surface run through `soften()`; stacked patches of rising brightness show as rings. A strap or edge the drawing shows from the front and from the back has to come round far enough to be seen in both.
10. `bash check/beside.sh <character>` sets the drawing beside the character in the drawn pose, at the same size, and lays one over the other. Do not ask for a judgement before it agrees in outline, colour and folds, from the front, the side and the back. Go through it piece by piece, boots and small straps too: outline, ends, edges, lines, lights.

Keys of a size curve must rise; a falling height list gives giant shapes.

## Cloth settings of the first woman (`drape.py`)

- Bending 12 for the skirt, 40 for the blouse, chosen by eye; softer gave pleats and crumples.
- Arms 45 degrees down while falling.
- `EVEN = 25` rounds of evening out; seams, pins and edges are held.
- Read its log: `INSIDE ... at rest 0` and `arms out 0` are required.

## `parts.json`

- `guides` (locks): `joints` 4, `pull` .26, `drag` .6, `hit` [.003, .011], `colliders` 48 fitted, mirrored after.
- `ring` (hair mass): chains round the head, with a gap at the face.
- `skirt`: `centre` hips (it swings relative to them), `chains` 28, `joints` 4, `pull` .2, `drag` .6, `gravity` .5 (share of the pull), `hit` [.006, .035], `from` = the hip joint's height or a little above, `follow` -.2 (chains whose direction has a cosine above this hang from the thigh on their side; 1 is straight ahead, -1 behind). Leave `chains` out and the skirt only follows the thighs.
- `layers`: what the preview shows and hides together, by material name; the first that fits counts. Keep the names general (Upper wear, Lower wear), so that they hold for trousers and armour too.
- `outline`, `edge`, `unlit`: line width in metres (read it off the drawing: a bold cartoon line is about three times a fine one), shade edge and which materials take no light, by material name.
- stiffness = `pull` * bone length * 60, so `pull` is the share of the way back per step at 60 frames a second.
- `expressions`: expression name to shape name. Names VRM does not know become the character's own, so one character can have several smiles.
- Expressions: an override other than `none` weakens blinking, gaze or speech while that expression shows. `assemble.py` sets it only for closed eyes (`shut`), never for the mouth.

Hair of characters made by others, for reference: 3 to 7 joints, 4 to 7 cm a bone, stiffness .4 to .85, drag .4, gravity about 0.

## Checks

Pictures and reports go to `check/out/`. Each script's second line says what it prints.

| Question | Command |
|---|---|
| One part, in clay, and is it closed? | `check/part.sh woman head` (`Art`, `Eye` and `Brow` pieces are open by design); `check/part.sh woman hair _L` for some pieces |
| Like the drawings? | `check/like.sh woman`, against `limits.json`; expressions: `check/drawn.sh woman` |
| How does it look? | `check/sheet.sh woman round,head,faces,moves,upper,legs`; third argument `'{"clay":true,"hide":["hair"]}'` for clay or a bare head |
| Hair under the clothes, legs through the skirt, jelly? | `check/measure.sh woman [sunk, through or swing] [motion,...]`, as listed in `checks.json` |
| Joints starting inside colliders? | `python3 -I check/springs.py characters/woman/out/woman.vrm`, no `INSIDE` lines |
| How are the springs set? | `python3 -I check/chains.py model.vrm` |
| Is it like the drawing, dressed? | `bash check/beside.sh <character>` |
| Does skin show through the clothes in any motion? | `bash check/through.sh <character>` |
| Does the head reach through the hair? | `blender -b --python check/poke.py -- head.glb hair.glb` |

Add a moment worth looking at to `check/sheets.json`.

Known traps: a hand in front of a lock counts as sunk, and so does a lock that swung behind the shoulder: look at the worst moment before mending. Over 40 mm apart is the far side of the garment or the body and is not counted. A wider limit counts bare legs under the hem as coming through.

Readings of the first character, mean over a motion. Body through the skirt: stand and walk .3%, dance .8%, run 2.6%, sit 3.7%, bend and jump 7%, twist 7%, crouch 15%; at the hips it shows from the first step on. Front locks sunk: stand and walk under 1%, walk forward 3%, dance 4%. Waves of the front hair: walk .16, dance .30. The skirt is not yet good enough for running, jumping, sitting and crouching.

## Who does what

- Reading pictures for faults: a fresh reader with no hint of what changed, a model of another maker when there is one.
- A bounded solid (hand, shoe) from the frame file can go to a smaller model. Hair and face stay with the one who holds the whole; handed out, they came back as claws or a helmet.
