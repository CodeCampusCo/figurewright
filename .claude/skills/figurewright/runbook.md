# Runbook: tools, settings, recipes

Characters live in `characters/`, which is the user's and not in git. If one is there already, its scripts are an example to start from. Paths below start at the repo root. The checks need `python3 preview/serve.py` running (look first whether it already is) and `agent-browser`.

Values here were settled on one character: 1.58 m, natural proportions, shoulder-length hair, blouse and knee-length skirt. Take them as a start and measure again.

## Agreeing on the character

Talk in the person's own language, a few questions at a time, and offer a suggestion with each, so that "yes" is enough of an answer. Skip what they have said or drawn already. Settle:

- **Who**: name, age, what they do, temper; what the character is for.
- **Build**: height in metres, proportions (natural, or how many heads tall), slim or stout.
- **Head**: face, eyes and their colour, brows, skin, hair with its length, colour and fringe, beard.
- **Clothes**: each layer from the inside out with its colours, shoes, things worn. Say so before it is drawn when the runbook lists something as not made yet.
- **Expressions**: how this one smiles, laughs, is angry; any of their own.
- **Style**: line width, shading, how realistic; pictures they like.
- **Whose it is**: the name to write into the file as its author, and what others may do with the character. Where they say nothing, only the author may use it, for nothing commercial, without changing it or passing it on.

Then write the description in one short paragraph and ask whether it is right. Change it until they agree; it goes word for word into every prompt below. Once the folder exists, keep it there as `about.md`.

**Sheets**, one at a time, the figure first: the others are drawn with the approved figure as their reference.

1. Fill in the prompt from "Prompts for the drawings".
2. Look among your own tools and skills for one that makes pictures. If there is one, draw the sheet into a temporary folder. If there is none, give the person the prompt in a code block of its own, with nothing left to fill in, say which picture to attach as the reference, and ask them to send the result back.
3. Look at the picture yourself first: the same person in every view, heads and soles level, the side view a true profile, hands and feet whole, everything in the description there. Draw again what fails; for a picture the person made, say what is wrong and give the mended prompt.
4. Show it, and ask what should change. Change the description too when the answer changes the character. Repeat until they say that they are satisfied, then go to the next sheet.

When all sheets are approved, go on below.

## A new character

1. `python3 tool/new.py <name> <height> "<author>" drawing.png ...` makes `characters/<name>/` with the drawings in `sheets/`, a starter `parts.json` and an empty `sheet.json`. It moves the files; give it a copy if the original must stay.
2. Fill `sheet.json`. Each view has its `image`, the `box` round the figure and `points`, all in pixels of the image from the top left. The points, by the names in `tool/sheet.py`:
   - `FRONT` (all needed) and `SIDE` (each one marked adds depth or a check): `top` of the hair, `chin` (guess it under a beard), `neck` where it leaves the shoulders, `shoulder`, `elbow`, `wrist`, `fingertips`, `waist` at the narrowest place or just over the hip bones, `hip` the joint, a little above the crotch and halfway out to the side, `knee`, `ankle`, `floor` under the soles, `middle`. Joints go in the middle of the limb, on the character's left (the picture's right in the front view); under clothes, guess from the bends and the lengths.
   - `FRONT_EDGE` and `SIDE_EDGE` give thickness, and without them the dummy has a slim grown-up's. Mark the outline as drawn, then say in `"worn"` how much clothing lies over each edge (`{"waist edge": .022, "thigh edge": .008}`, metres: about 8 to 12 mm for one garment, 20 or more for armour over a shirt); it is taken off, for a body as wide as its clothes leaves them no room and no shape. Where the outermost garment is narrowest, usually the waist, the body must still fit inside it. `head edge` is the skull with hair, without ears. The side view says which way it `faces`. More views (`back`, `head front`) may be added without points, so that the person can mark spots on them.
   `python3 tool/sheet.py <name>` prints metres and `CHECK` lines where views disagree. Read each view by itself: copied heights always agree. Look at your points on the page before asking: an agent's reading of pixels can be off.
3. `python3 tool/ask.py <name> 2 "..." --show drawing` shows the points; the answer lists the moved ones with their new pixels. Write those into `sheet.json`.
4. `tool/build.sh <name>` builds what `source` in `parts.json` lists, at first only the dummy. Look at it with `check/sheet.sh <name> round,moves` beside the drawing, and mend `sheet.json` where a length or a thickness is off. The dummy has the body only, so a coat or armour makes the drawing look wider.
5. Write the real parts one at a time, each as `<part>.py` beside `parts.json`, and add it to `source`; `body` and `head` take the dummy's place together. `base.py` holds a character's curves and colours, `tool/kit.py` the shared geometry, `frame.md` the places where parts meet. A grid in millimetres laid over an enlarged drawing makes reading its curves exact. An unfinished character is a whole model, so motions, picking and checks work from the dummy on.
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
- `parts.json`: `"shut"` names the expressions with closed eyes (gaze and blinking fade out in them; winks belong in it too: they hold back the gaze, but not blinking, since a player counts them as blinks, so do not blink during a wink), `"gaze": [40, 30, 30]` the degrees to the side, up and down at which the iris has gone all the way.
- Blinking is VRM's too: `blink`, and `blinkLeft`, `blinkRight` for winks (`lidL`, `lidR`). When to blink is the player's business.
- Check: `check/sheet.sh <name> gaze`, and in the preview Look, Eyes look: Pointer.

## Expressions from the drawing

1. In `sheet.json`: `"expressions": {"image": "faces.jpg", "faces": {"happy": [x, y, x, y], ...}}`, the middle of the pupil at the picture's left, then at its right, in pixels. `"side": {"happy": [x, y]}`: the pupil in each profile facing left. For closed eyes take the places from the open ones in the grid. `rest` is the neutral face. Also add the sheet as a view, `"views": {"expressions": {"image": "faces.jpg"}}`, so that the person sees it under Drawing. A second picture goes in the same way after the first is done.
2. `check/drawn.sh <name> [happy,...]` puts each drawn face beside the model making it, on one grid in eye distances, and says how long an eye distance is. Read the drawing off the grid: mouth corners, top and bottom of the opening, teeth, tongue, lids, both ends of the brows.
3. Write them into `REST` and `E_` in `base.py` (`tool/mouth.py` explains the mouth's numbers), build the head, compare again. The first pass gets sizes right, the second the feel.

Use `Lips` in `tool/mouth.py`: the lips are a slit in the head's own skin, with a hollow, teeth and a tongue behind, so an open mouth is right from every side. `mouth()` only draws one on the face, and looks pasted on from the side.

What decides whether a mouth is the drawn one:

- Take its outline out of the drawing by machine (OpenCV), and measure drawing and model in the same way. By eye one is off by enough to change the mood: a corner a little too blunt or too sharp is already another feeling.
- The depth of the corners needs a drawing of the open mouth from the side. Without one, add an even share of the opening's height to the face's own curve, and let the person choose among three strengths; about a fifth was right on one head, twice that far too deep.
- The line round an open mouth is thin and fades into the skin. Too wide, it reads as dark lips.
- Left and right wink may be drawn differently, one a blink, one a smile: compare each with its own drawing.

Worth looking for: how much the upper lip rises (`rise`), whether the closed line is broken in the middle (`gap`), how full the tongue is, how far the inner brow drops in anger.

Rebuild order: a changed body means clothes, then hair; a changed blouse or collar means hair.

## Parts

Files without a folder are the character's own.

| Part | How | File |
|---|---|---|
| Face depth | fits front, side and three-quarter together; writes the curves | `face_depth.py` |
| Head | `Shell`: rows of half width, front, back, widest depth, squareness | `base.py`, `head.py` |
| Mouth | `mouth()`: lips, both rows of teeth, tongue and dimples from about 15 numbers | `tool/mouth.py` |
| Eyes, brows | flat pieces lying on the skin; an expression is the same piece with other numbers | `head.py` |
| Body | lofts, made one closed skin by `fuse()`; give a new body `even`, faces of one size, about 6 mm for each metre of height | `body.py`, `tool/kit.py` |
| Shirt | tubes as the cut, then dropped | `tool/wear.py` |
| Skirt | cone as the cut, then dropped | `tool/wear.py` |
| Free locks | `strand(rows)`: closed lens-shaped lock along (x, depth, v, half width, facing), pushed out of the clothes; gives the guide its chain follows | `lock.py` |
| Hair mass | `tress()`: closed core with grooves cut in; also the base under a fringe, which gaps if made of locks alone | `tool/kit.py`, `hair.py` |
| Hands | shared; `HAND` in the character's `base.py` sizes them, and the finger joints follow | `tool/hands.py` |
| Shoes | closed solids from rings | `shoes.py` |

Not made yet, so try small first: trousers, open jackets, hoods, braids, long skirts, hats, short spiky hair.

## Still tied to the first character

Where a character needs more than these give, treat it as a gap in the tool ("Checking" in SKILL.md):

| Where | What is fixed |
|---|---|
| `tool/fit.py`, `seen()` | clothed surface measured only at the shoulders, 1.15 to 1.30 m up and .115 m to each side on a figure whose head joint is 1.335 m high, scaled to others; must cover every place hair or a braid touches |

The dummy shows this first: short arms or a large head can make hands miss or collide, which changes the proportions or calls for new motion files.

## Clothes (`tool/wear.py`)

One script for each layer in the character's folder: `upper.py`, `lower.py`, `shoes.py`, `outer.py` for armour or a coat. Start each from the numbers of the body beneath.

0. Measure before cutting: read the garment's outline off the drawing at every height, front and side, and compare the body's rows with it. If the body is wider, mend the body first. Take colours from the drawing's own pixels, and compare them with the pixels of a picture of the model.
1. **Cut**: `loft` (trunk), `sleeve`, `leg` take rows of sizes. Copy the body's rows and add the room the drawing shows, never under 8 mm for a shirt. Pieces overlap; `drape` fuses them, opens them at `planes` and `hole`, and drops them on the body.
2. **Pin** what holds the garment (waist, neck, cuffs), and also a hem shorter than about 10 cm: falling only crumples it, or it catches on the garment below.
3. **Tuck** one garment into another by size: trousers narrow above the boot's top and run on inside it. Do not drop cloth on cloth.
4. **Stiff things** (armour, belts, boots) are solids from rows of sizes and do not fall. Straps follow rays shot from inside at whatever lies outermost. Shine and shade are flat patches 1 mm above, in materials named `_gloss`, `_inner`, `line_`.
5. `parts.json`: `"after": [["upper", "lower"], ["outer"]]` are the waves in which parts that rest on others are built, the hair last if it lies on clothes; parts it does not name are built first, all at once; how each piece moves is said in `"moves"` (below). `"trunk": "even"` spreads a bend over the whole belly: needed for a stout body or armour, where a short bend shows as a line and lets the shirt through.
6. `bash check/through.sh <character>` finds skin that shows where clothes cover it at rest, in every motion and from 16 sides, and pictures the worst in red. Skin seen inside a cuff or a collar is as it should be; anything else is a fault. Then look at bend, twist, swing, arms up and sit yourself: the check does not see one garment coming through another.
7. A dark slit in front of a raised arm is the shirt's fold turned inside out, not a tight shirt. Widen the passage from trunk to arm: `"armpit": [half width sideways, how far below the joint it starts, over what height]` in `parts.json`, as lengths on a figure whose head joint is 1.335 m high (default .035, .11, .05; .07, .15, .11 for a slim body in a blouse; .12, .22, .2 for a stout one with short arms). Letting the cloth out does not help. Between the legs it is `"crotch"`, the width over which one leg passes into the other (default .03; .10 for the same stout body).
8. A waistband must reach well above the hem that hides it, or a bend shows the body between them.

9. **Folds**: the falling gives only soft ones. Those the drawing shows (armpit, elbow, crotch, above and round the boots) are strokes: `creases()` lays them on the finished garment at places read off the drawing, a dark line about 4 mm wide with a broader stroke in the shade colour beneath. For an arm drawn hanging, count along and across the arm from its joints. A soft light, as on metal, is a patch a millimetre above the surface run through `soften()`; stacked patches of rising brightness show as rings. A strap or edge the drawing shows from the front and from the back has to come round far enough to be seen in both.
10. `bash check/beside.sh <character>` sets the drawing beside the character in the drawn pose, at the same size, and lays one over the other. Go through it piece by piece from the front, the side and the back, boots and small straps too: outline, colour, folds, ends, edges, lines, lights. When you ask for a judgement, say where it still differs.

Keys of a size curve must rise; a falling height list gives giant shapes.

## Cloth settings of a blouse and a skirt

- Bending 12 for the skirt, 40 for the blouse, chosen by eye; softer gave pleats and crumples.
- Arms 45 degrees down while falling.
- 25 `rounds` of evening out; seams, pins and edges are held.
- Read its log: `INSIDE ... at rest 0` and `arms out 0` are required.

## How each piece moves: `moves` in `parts.json`

An ordered list. The first entry whose `parts`, a pattern searched in the piece's name, fits a piece counts, so put the special before the general. A piece that no entry fits fails the build. `Body`, `Neck`, `Hand_*`, `Finger_*` and the pieces that `face` names need none.

    "moves": [
     {"parts": "^UpperCrease", "like": "^UpperShirt"},
     {"parts": "^(Upper|Lower|Shoe)", "with": "skin"},
     {"parts": "^Outer", "with": "trunk"},
     {"parts": "^Hair", "with": "head"}
    ]

| Key | The piece | For |
|---|---|---|
| `"with": "skin"` | moves like the skin nearest to it | shirts, trousers, boots |
| `"with": "trunk"` | bends with the trunk, without arms and legs | a breastplate, a belt |
| `"with": "<bone>"` | is rigid on that bone, by VRM's name | a helmet on `head`, a sword on `rightHand` (with `grip`, below) |
| `"like": "<pattern>"` | takes the weights of the nearest surface among the pieces it names | folds, lines, shine, buttons: they stay on what they lie on. It may name a piece that is itself `like` another; a loop fails |

The build prints which entry took which pieces: read it, since a pattern that is too wide takes pieces from the entries after it. A shape made on a piece that `face` does not name also fails, for it would be lost.

### What a hand holds: `grip`

Model the thing in place, in the T-pose, and say where the hand has it:

    {"parts": "^Hammer", "with": "rightHand",
     "grip": {"name": "hammer", "at": [-0.654, 1.189, -0.01], "up": [0, 0, 1], "front": [-1, 0, 0]}}

| Key | Meaning |
|---|---|
| `name` | what the thing is called in the files, letters only |
| `at` | the middle of the grasp: metres, x to the character's left, y up, z forward. The palm looks down in the T-pose, so it lies under the roots of the fingers |
| `up`, `front` | directions at right angles: along the handle to the head or the tip, and to the striking side or the edge, which mostly looks away from the arm |
| `"release": false` | beside `grip`: the release leaves the thing out and keeps the empty grip node |

One thing in each hand at most. The things keep all their triangles in the release. The build writes:

- in the `.vrm`: `rightHand` > `rightHandGrip` > `hammer`, a mesh without a skin. A program that knows nothing shows it; one that knows hides or swaps what is under the grip node.
- `out/<character>-hammer.glb`: the thing alone, origin at the grip, +Y along the handle, +Z the striking side, metres.
- `out/<character>-hammer.json`, for characters without a grip node: `{"version": 1, "bone": "rightHand", "translation": [x, y, z], "rotation": [x, y, z, w]}`, from the hand joint, in the character's axes in the T-pose (glTF: metres, right-handed, +Y up, facing +Z), rotation first.

To hang the `.glb` by these numbers, use the raw bone, not the normalized one. If the raw bone has a rest rotation R in the character's space, its translation is R⁻¹ t and its rotation R⁻¹ q; characters made here have none, so the numbers go in as they are. The thing takes the scale of the character. On another figure the place in the palm has to be fitted by eye.

Tested only in three-vrm, in this preview. UniVRM and all other players are untested. For Unity, the documentation of UniVRM (vrm.dev, not tried here) says that it turns VRM 1.0 by X and a plain `.glb` by Z unless told otherwise: load the `.glb` with the VRM 1.0 way too.

The fingers follow the motion: where a motion opens the hand, the thing stays in the palm and the fingers let go of it.

### What hangs: `hang`

    {"parts": "^Skirt", "hang": {"name": "skirt", "from": "hips", "thighs": 101.5, "centre": "hips", "chains": 28, "joints": 4,
      "start": 0.82, "pull": 0.2, "gravity": 0.5, "drag": 0.6, "pushed_by": ["legs"], "hit": [0.006, 0.035]}}

With `chains` it is a curtain, with `along` each piece follows a curve, with neither all the pieces share one chain. The last joint is only the tip. Above `start` a piece is rigid on `from`, or moves as a `with` beside `hang` says.

| Key | Meaning |
|---|---|
| `name` | what its joints are called, letters only; curves take the names in their file |
| `from`, `joints` | the bone it hangs from; joints of each chain, 2 or more |
| `pull`, `gravity`, `drag` | the way back to rest, gravity as a share of that pull, how fast a swing dies |
| `pushed_by`, `hit` | names in `colliders`, `[]` for none; least and most thickness of a joint, metres |
| `start`, `end` | heights of the first joint and the tip; left out, the ends of the piece |
| `centre` | the bone it swings relative to; without it, the world |
| `chains`, `gap`, `axis` | curtain: how many, the whole opening in front in degrees, the [x, z] it goes round (the bone's place if left out) |
| `thighs` | curtain: chains up to this many degrees from straight ahead hang from the thigh on their side |
| `along`, `closer` | a file in the character's folder with a curve for each name a piece begins with; how much shorter the bones get toward the tip |
| `up` | one chain that stands instead of hanging, such as an ear |

A skirt that starts too high lets the hip through beside the waist, one that starts too low lets the thigh through: try heights 2 cm apart round the hip joint and measure. Fewer than 20 chains let the legs through. A tight skirt needs no chains: `with: skin`.

`colliders` gives names to what pushes: a list of `{"bone", "at", "radius"}`, with `"to"` for a capsule, or one that is fitted: `{"fit": "chest", "over": "^Blouse", "count": 48}`, `{"fit": "upperArms", "over": "^Blouse"}`, `{"fit": "legs"}` (with `"over"` for trousers). `over` names the clothes that lie between.

The hair still has keys of its own (`guides`, `ring`, below); these come before `moves`.

## `parts.json`

- `authors`: one name or more; the build fails without. `terms`: what others may do, by VRM's names (`avatarPermission`, `commercialUsage`, `creditNotation`, `modification`, `allowRedistribution` and the rest: a wrong one prints the list). What is left out gets VRM's default, the strictest; the build prints them all.
- Places (`bones`) are metres as everywhere else: x to its left, y up, z forward. What scripts write into `out/` (`hair.json`, `hands.json`) has Blender's axes instead: y to its back, z up.
- `guides` (locks): `file`, `joints` 4, `from` (height), `closer`, `pull` .26, `drag` .6, `hit` [.003, .011]. They and `ring` are pushed by the colliders `head`, `neck`, `chest` and `arms`, which must be there.
- `release`: `{"margin": .084}` also writes `out/<character>-release.vrm`, without the skin that lies for good under clothes that move `with: skin`. `margin` (metres) is how much more skin stays round all that can be seen at rest through a collar, a cuff or a hem: at least as far as the cloth slides over the skin. `bash check/apart.sh <character>` must then find no hole; a lone pixel on the rim of a spot where cloth has sunk into the body can occur, so look at what it names. Under wide sleeves little goes, so look at what `TRIM` prints before giving it.
- `release`: `{"off": .0005}` also thins it, piece by piece, as far as 99.5 % of the surface stays within that distance (metres on a figure whose head joint is 1.335 m up, scaled to others), at rest, in one bent pose and in each expression; the face at half that distance, since people look at it closest. Open edges, borders between materials and folds over 60 degrees do not move; pieces under 500 triangles stay whole. All these numbers are choices: at .0005 a figure loses a quarter to a half of its triangles, nearly all from what does not bend (armour, hair, face), and at .001 collars tear. `"whole": "^Hair"` names pieces to leave alone, where a loss shows or another version is to come; a face that must stay whole is named there too, all its pieces: `^(Head|Eye|Ear|Brow|Art)`. `THIN` lines in `out/assemble.log` say what each piece lost. `apart.sh` cannot pass once `off` is used: look at whole and release side by side, near, with an arm raised and sitting, mouth and eyes in each expression, at half and in pairs, and run `pieces.sh` and `through.sh` on the release as a character of its own.
- `ring` (hair mass): chains round the head, with a gap at the face.
- `layers`: what the preview shows and hides together, by material name; the first that fits counts. Keep the names general (Upper wear, Lower wear), so that they hold for trousers and armour too.
- `outline`, `edge`, `unlit`: line width in metres (read it off the drawing: a bold cartoon line is about three times a fine one), shade edge and which materials take no light, by material name. An `outline` entry may carry the drawn line's colour as a third value, `[regex, width, [r, g, b]]`, 0 to 1 as displayed; without it the line is a dark shade of the material's own colour.
- stiffness = `pull` * bone length * 60, so `pull` is the share of the way back per step at 60 frames a second.
- `expressions`: expression name to shape name. Names VRM does not know become the character's own, so one character can have several smiles.
- Expressions: an override other than `none` weakens blinking, gaze or speech while that expression shows. The tool sets it only for closed eyes (`shut`), never for the mouth. Name every expression that closes the eyes there, or a player that blinks by itself pushes the lids past each other. It writes `blend`: blinking fades as the expression grows, so at half strength half a blink still comes through and the two together just close the eyes. Players that know only all or nothing leave the blink out.

Hair of characters made by others, for reference: 3 to 7 joints, 4 to 7 cm a bone, stiffness .4 to .85, drag .4, gravity about 0.

## Checks

Pictures and reports go to `check/out/`. Each script's second line says what it prints.

| Question | Command |
|---|---|
| One part, in clay, and is it closed? | `check/part.sh <character> head` (`Art`, `Eye` and `Brow` pieces are open by design); `check/part.sh <character> hair _L` for some pieces |
| Like the drawings? | `check/like.sh <character>`, against `limits.json`; expressions: `check/drawn.sh <character>` |
| How does it look? | `check/sheet.sh <character> round,head,faces,moves,upper,legs`; third argument `'{"clay":true,"hide":["hair"]}'` for clay or a bare head |
| Hair under the clothes, legs through the skirt, jelly, stretched or folded cloth? | `check/measure.sh <character> [sunk, through, swing or stretch] [motion,...]`, as listed in `checks.json` |
| Is the file whole: required fields there, every index pointing at something? | `python3 -I check/file.py characters/<character>/out/<character>.vrm`, `OK` or `FAULT` lines. `tool/build.sh` runs it |
| Joints starting inside colliders? | `python3 -I check/springs.py characters/<character>/out/<character>.vrm`, no `INSIDE` lines |
| How are the springs set? | `python3 -I check/chains.py model.vrm` |
| Is it like the drawing, dressed? | `bash check/beside.sh <character>` |
| Does skin show through the clothes in any motion? | `bash check/through.sh <character>` |
| Does the release look like the whole character, to the pixel? | `bash check/apart.sh <character>` |
| Pieces that lie on each other cutting into each other: a shirt and its armour, cloth and its folds? | `bash check/pieces.sh <character>`: names both, the motion, the moment and the place at rest. Skin and hair are not in it. Three choices decide what counts, scaled to the figure: within 20 mm at rest (less loses loose layers), looked for 30 mm deep (deeper cuts are lost), under 1 mm let through. Totals compare builds of the same clothes only. A sleeve that a motion presses over the edge of a stiff piece is listed too: look before mending |
| Does the head reach through the hair? | `blender -b --python check/poke.py -- head.glb hair.glb` |

Add a moment worth looking at to `check/sheets.json`.

Known traps: a hand in front of a lock counts as sunk, and so does a lock that swung behind the shoulder: look at the worst moment before mending. Over 40 mm apart is the far side of the garment or the body and is not counted. A wider limit counts bare legs under the hem as coming through.

Readings of the first character, mean over a motion. Body through the skirt: stand and walk .3%, dance .9%, run 2%, sit 4%, bend and jump 6%, twist 7%, crouch 13%. Its edges stretched by half or more: stand 2%, walk 3%, others up to 10%. Front locks sunk: stand and walk under 1%, walk forward 3%, dance 4%. Waves of the front hair: walk .16, dance .30. The skirt is not yet good enough for running, jumping, sitting and crouching.

## Who does what

- Reading pictures for faults: a fresh reader with no hint of what changed, a model of another maker when there is one.
- A bounded solid (hand, shoe) from the frame file can go to a smaller model. Hair and face stay with the one who holds the whole; handed out, they came back as claws or a helmet.
