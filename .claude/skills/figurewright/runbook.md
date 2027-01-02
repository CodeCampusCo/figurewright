# Runbook: tools, settings, recipes

Characters live in `characters/`, which is the user's and not in git. If one is there already, its scripts are an example to start from. Paths below start at the repo root. The checks with `.sh` in their name need `python3 preview/serve.py` running (look first whether it already is) and `agent-browser`. For another port set `FIGUREWRIGHT_PORT` for the server, `tool/ask.py` and the checks alike.

Unless a passage names another figure, values here were settled on one character, the first: 1.58 m, natural proportions, shoulder-length hair, blouse and knee-length skirt. Take them as a start and measure again.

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

**Sheets**: best the master, one picture with everything, drawn from words alone. Never give a picture made earlier as its reference: refused, it is drawn anew from the mended prompt, whole. If the tool cannot get everything into one picture, single sheets, one at a time, the figure first: the others are drawn with the approved figure as their reference.

1. Fill in the prompt from "Prompts for the drawings".
2. Look among your own tools and skills for one that makes pictures. If there is one, draw the sheet into a temporary folder. If there is none, give the person the prompt in a code block of its own, with nothing left to fill in, say which picture to attach as the reference, if any, and ask them to send the result back.
3. Look at the picture yourself first: the same person in every view, heads and soles level, the side view a true profile, hands and feet whole, everything in the description there. Draw again what fails; for a picture the person made, say what is wrong and give the mended prompt.
4. Show it, and ask what should change. Change the description too when the answer changes the character. Repeat until they say that they are satisfied, then go to the next sheet, if there is one.

When all sheets are approved, go on below.

## A new character

Notes made before the folder exists (description, prompts, gaps) stay in a temporary folder and move in after `tool/new.py`, which refuses a folder that is there already.

1. `python3 tool/new.py <name> <height> "<author>" drawing.png ...` makes `characters/<name>/` with the drawings in `sheets/`, a starter `parts.json` and an empty `sheet.json`. It moves the files; give it a copy if the original must stay.
2. Fill `sheet.json`. Each view has its `image`, the `box` round the figure and `points`, all in pixels of the image from the top left. The points, by the names in `tool/sheet.py`:
   - `FRONT` (all needed) and `SIDE` (each one marked adds depth or a check): `top` of the hair, `chin` (guess it under a beard), `neck` where it leaves the shoulders, `shoulder`, `elbow`, `wrist`, `fingertips`, `waist` at the narrowest place or just over the hip bones, `hip` the joint, a little above the crotch and halfway out to the side, `knee`, `ankle`, `floor` under the soles, `middle`. Joints go in the middle of the limb, on the character's left (the picture's right in the front view); under clothes, guess from the bends and the lengths.
   - `FRONT_EDGE` and `SIDE_EDGE` give thickness, and without them the dummy has a slim grown-up's. Mark the outline as drawn, then say in `"worn"` how much clothing lies over each edge (`{"waist edge": .022, "thigh edge": .008}`, metres: about 8 to 12 mm for one garment, 20 or more for armour over a shirt); it is taken off, for a body as wide as its clothes leaves them no room and no shape. Where the outermost garment is narrowest, usually the waist, the body must still fit inside it. `head edge` is the skull with hair, without ears. The side view says which way it `faces`. More views (`back`, `head front`) may be added without points, so that the person can mark spots on them.
   `python3 tool/sheet.py <name>` prints metres and `CHECK` lines where views disagree. Read each view by itself: copied heights always agree. Look at your points on the page before asking: an agent's reading of pixels can be off.
   For a head made from the large drawings, find the scale here: how many times larger the large head is than the head on the figure, best by laying one over the other at several sizes. The head's metres in a pixel are the figure's divided by that. Write it down at once as `"over"` in the views of the large bald head: `check/overlay.py` needs it ("Checks").
3. `python3 tool/ask.py <name> 2 "..." --show drawing` shows the points; the answer lists the moved ones with their new pixels. Write those into `sheet.json`.
4. `tool/build.sh <name>` builds what `source` in `parts.json` lists, at first only the dummy. Look at it with `check/sheet.sh <name> round,moves` beside the drawing, and mend `sheet.json` where a length or a thickness is off. The dummy has the body only, so a coat or armour makes the drawing look wider.
5. Write the real parts one at a time, each as `<part>.py` beside `parts.json`, and add it to `source`; `body` and `head` take the dummy's place together. Do not call any other script there as one in `tool/` is called, such as `groove.py`: both folders are searched, and the tool's may be found instead. `base.py` holds a character's curves and colours (what the shared hands take from it: "Parts"), `tool/kit.py` the shared geometry, `frame.md` the places where parts meet. A grid in millimetres laid over an enlarged drawing makes reading its curves exact. An unfinished character is a whole model, so motions, picking and checks work from the dummy on.
6. For each part add what it needs to `parts.json` (below), its materials to `layers`, and its measures to `checks.json`. Without `bones` in `parts.json` the joints come from `sheet.json`.

`tool/ask.py --view` takes the page's own address, such as `--view "motion=walk&yaw=30&surface=clay"`. Without `motion` the page shows the figure as drawn, in the T-pose (`motion=t-pose`), to compare with the drawing by eye. `motion=arms-slanting` and `motion=arms-overhead` hold both arms up by the side, turned out as a person does it, to look at the shoulders; overhead is higher than any motion goes. No check counts these three as motions; `check/sheets.json` may name them. `surface=wireframe` draws every triangle's edges on the clay, `surface=rig` the joints over it: dots in blue on its left, orange on its right, white in the middle, small in violet for joints that help and in green for what springs move; pointing at one tells its name. There the person can pose the figure by hand, starting from one of those three held poses: drag a dot to swing the bone that leads to it, a bone's line to twist it. Elbow and knee are hinges: pulled at the wrist or the ankle they only bend, and the upper arm or thigh turns along. What moves, tilts or turns the hips leaves both feet where they stand, and the knees give way. Where the pose goes beyond what people's joints can do, the dot or the line turns red and nothing is held back; the limits are in `preview/limits.js`. Such a pose is a motion too, and its name holds all of it: `motion=pose*arms-slanting*leftUpperArm_0_-15_40*...`, the held pose that it came from, unless that is the T-pose, and for each bone that stands otherwise than there the axis of its turn from the T-pose times the degrees, x to the character's left, y up, z forward; `at` is how far the hips are from their place, in heights of them over the soles. Give that name to a shot in `check/sheets.json`, or in quotes to `check/look.py`, and the picture shows the same pose. `colliders` adds what hair and cloth keep off. `--done` takes the steps away.

## Prompts for the drawings

Each picture in one go, so that its views agree. Fill in the character and the style.

- **Master**, everything in one large wide picture, in rows well apart, nothing cut off or overlapping; say for each row how many drawings it has and what each is, from left to right:
  1. full-body figures, all the same height, in a strict T-pose, "both arms stretched straight out sideways exactly level at shoulder height, palms facing the floor, five straight fingers, feet flat and slightly apart": front, exact side profile facing left, back, dressed; then the same three without clothes and shoes, in a plain close-fitting vest and shorts, for the body
  2. large heads, all the same size: with hair from the front, three-quarter, side, back; bald from the front, three-quarter and side; bald in side profile with the mouth open for `aa`, `happy` and `ou`
  3. bald heads from the front, all the same size, in every mood named under **Moods**, each wink, and looking up, down, left and right
- **Another character's picture given as an example of style** carries its figure and its head over, too, whatever the prompt says about style only. Never give the bald heads of one person alone: the new head came out as the same one, almost line for line. Of the figure: a man came out with a woman's bust and hips. Describe the body in words (for a man: broad shoulders, flat chest, hips narrower than the shoulders) and write that the figure is not to be taken from the picture. Seen once.

Without a master, single sheets, the first as the reference for the next ones:

- **Figure**: "A character model sheet of <character>, full body, three views side by side in a wide picture, all the same height, well apart: exactly from the front, exact side profile facing left, exactly from behind. Strict T-pose, legs slightly apart, both arms stretched straight out sideways at shoulder height, palms facing the floor. No perspective, feet flat. <style>, plain white background, no text."
- **Head**: the same with the head only: front, side, three-quarter, back; then front, side and three-quarter once more, bald.
- **Moods**, two pictures of six heads: "An expression sheet of the very same character: six large heads in an even grid, 3 columns and 2 rows, each exactly from the front, the same size, upright and level, well apart, cut off at the neck. Only the expression changes. In reading order: <six from the list>. <style>, plain white background, no text, no frames." The names are those that every VRM player asks for; keep the order, since nothing is written in the picture, and describe each, since an image tool does not know what `aa` is:
  - `rest` neutral, lips closed; `relaxed` soft smile, lips closed; `happy` laugh, mouth wide open, eyes closed; `sad`; `angry`; `surprised` eyes wide, small round mouth
  - `blink` eyes closed, calm; speaking `aa` mouth open tall; `ih` a little open, the edge of the upper teeth just seen, dark below them; `ou` small round, lips pushed forward; `ee` wide and flat, teeth together; `oh` open and round
  - more of the character's own (a grin, shy, sly) in a third picture. Players elsewhere use them only when somebody sets that up; the eleven above besides `rest` are needed.
- **Open mouth from the side**: the same grid, "top row exactly from the front, bottom row the same three in exact side profile facing left, at the same height: `rest`, `happy`, `oh`. In profile the jaw has dropped and the open mouth is a clear notch between the lips." It tells how far the corners go back and the jaw drops, which no front view shows. Teeth and tongue are not read from it, and no drawing of the inside is needed ("Behind the lips", below).

## Eyes that turn

VRM's LookAt: a player says where to look, the file says how the eyes get there. Drawn eyes are not balls, so here the iris slides over the white (`lookLeft`, `lookRight`, `lookUp`, `lookDown` as expressions), and no bone turns.

- In the table of expressions that `Model` takes (`tool/kit.py`), the numbers that the character's `head.py` gives on to `eye()`: `"lookLeft": dict(gx=11)`, `"lookRight": dict(gx=-11)`, `"lookUp": dict(gy=-8, brow=3)`, `"lookDown": dict(gy=9, lid=.14)`: how far the iris goes; at the side it should touch the corner. With all four there, `assemble.py` writes the LookAt part.
- `eye()` in `tool/eyes.py` makes white, iris, glint and lids from the opening's two edges and the iris's place; only the lashes are drawn in the character's `head.py`. Its `lids()` lays skin over the iris above and below the opening, so that lids hide it whatever expression is added. Cut the iris by the opening only where the eye closes. From the face outwards: white, iris, glint, lids, lash, brow and blush, each at least .4 mm above the last.
- Expressions add up. Let a look move the iris and as little else as possible: a lid that two of them move goes wrong when they meet.
- `parts.json`: `"shut"` names the expressions with closed eyes (gaze and blinking fade out in them; winks belong in it too: they hold back the gaze, but not blinking, since a player counts them as blinks, so do not blink during a wink), `"gaze": [40, 30, 30]` the degrees to the side, up and down at which the iris has gone all the way.
- Blinking is VRM's too: `blink`, and `blinkLeft`, `blinkRight` for winks (`lidL`, `lidR`). When to blink is the player's business.
- `eye()` has not been tried yet on a head made from drawn lines, whose surface is a `Surface`; for its lids see "A head from its drawn lines".
- Check: `check/sheet.sh <name> gaze`, and in the preview Look, Eyes look: Pointer.

## Expressions from the drawing

1. In `sheet.json`: `"expressions": {"image": "faces.jpg", "faces": {"happy": [x, y, x, y], ...}}`, the middle of the pupil at the picture's left, then at its right, in pixels. `"side": {"happy": [x, y]}`: the pupil in each profile facing left. For closed eyes take the places from the open ones in the grid. `rest` is the neutral face. Also add the sheet as a view, `"views": {"expressions": {"image": "faces.jpg"}}`, so that the person sees it under Drawing. A second picture goes in the same way after the first is done.
2. `check/drawn.sh <name> [happy,...]` puts each drawn face beside the model making it, on one grid in eye distances, and says how long an eye distance is. It is for comparing: the outlines themselves are taken out of the drawing by machine ("A head from its drawn lines", below).
3. Build the head with them and compare again.

What decides whether a mouth is the drawn one:

- Take its outline out of the drawing by machine (OpenCV), and measure drawing and model in the same way. By eye one is off by enough to change the mood: a corner a little too blunt or too sharp is already another feeling.
- The depth of the corners needs a drawing of the open mouth from the side. Without one, add an even share of the opening's height to the face's own curve, and let the person choose among three strengths; about a fifth was right on one head, twice that far too deep.
- The line round an open mouth is thin and fades into the skin. Too wide, it reads as dark lips.
- Left and right wink may be drawn differently, one a blink, one a smile: compare each with its own drawing.

Worth looking for: how much the upper lip rises, whether the closed line is broken in the middle, how far the inner brow drops in anger.

## A head from its drawn lines

Work in the pixels of the master for the whole head, scaled so that it is about 150 high from crown to chin, and turn into metres once, at the end (`Model` in `tool/kit.py`). x runs from the middle of the face, y down, d (depth) from the front to the back.

**Reading the drawings.** The tool has no code for this; write it for the character, with OpenCV or whatever you have. Take the middle of the drawn line, and set the surface inside it by half a line, because the player draws its outline outside the surface.
- Bald head from the front: half the width at every height. From the side: profile, back of the head, neck, lower edge of the jaw. Turned: both outlines. Leave out the ears and the nose and bridge the gap with a smooth curve.
- Lay the views over each other by crown and chin before comparing anything. Do the same for each drawn mood: an image tool shifts heads by a pixel or two, and that must not become a movement of the eyes. Read the eyes, brows and mouths there too; a mouth is an outline ("The mouth", below).
- Find the angle of the turned drawing from marks seen in all three views (ends of brow and eye, iris, tip of the nose): x from the front, z from the side, and the angle t and axis c that fit u = c + x cos t + z sin t best over about a dozen of them. 42 degrees on one head, within 2 pixels. Leave out what does not fit the rest, there the mouth.
- Lay every reading over the drawing and look at it. Touching lines and shadows are taken for one shape easily, mostly at the nose and mouth in the side view.

**Surface.** Write the head as a function that is above 0 inside, and let `nets()` in `tool/field.py` make a closed mesh of it; `least()` joins two shapes with a rounded edge. At each height the section is the oval of "Tune the three-quarter view" in SKILL.md.

**Depth of the features.** For brow, eye, nose and mouth:
1. Read both ends of the mark in the front view (x), the side view (d) and the turned view (u, across the picture from the head's axis, growing to the back).
2. The turned view gives d = (u - x cos t) / sin t, x positive on the side turned to the viewer. At 45 degrees that is 1.41 u - x on the near side and 1.41 u + |x| on the far one.
3. Take the mean of what the turned and the side view say. Drawings disagree here by several pixels; this is a choice, not a measurement.
4. Two limits. Brow, nose and mouth: no deeper than the straight line from the profile to the cheek that makes the far outline at 45 degrees, or the face gets pointed. Eye: its inner corner no deeper than the profile at that height plus its own x, less the line's half width, or the bridge hides the far eye at 45 degrees; if it is, bring both corners forward by the excess.
5. Draw a smooth curve over x through these depths, with no change at the middle and at the outline, so that front and side outlines stay.
6. Between the four heights go over softly. Used on one head and chosen by eye, in shares of the height from crown to chin: fades in from .18 to .03 above the brow; brow to eye from .02 below the brow to .08 above the eye's middle; eye to nose from .07 below the eye to just above the nose's tip; nose to mouth from .03 below the nose to .04 above the mouth; fades out from .04 to .20 below the mouth.
7. Solve the squareness n again from the turned outline: pressing the face in changes it.

The brow is a mark, not a part of the socket: lay it on the surface as it is at the brow's height, or its lower edge dips into the hollow.

Known faults: closed mouth, eye and brow stay narrower from the side than drawn, and the far eye narrower at 45 degrees; on a second head the nose line grew (SKILL.md, "Tune the three-quarter view").

**The mouth.** `Slit` in `tool/mouth.py` cuts a slit into the head's mesh and opens it to the outlines you took from the drawings, with a hollow, tongue and teeth behind, so an open mouth is right from every side. Each mouth is 120 points round the lips; the class text says in which order, and what else it takes. `check/mouth.py` is a whole example on an egg, and shows how the parts go on to `Model`. How far the corners go back (`deep`) and the chin goes down (`chin`) come from the side drawing.
- Where shut lips are modelled in the skin, open mouths need the face without them, or the lips show as bumps in the opening's edge: `open_face`. Take a copy of the face's `Surface` and smooth its `map` round the mouth, wider than the lips' relief and no wider than the space between nose and chin (on one head a Gaussian of 2.5 pixels at a head height of 154, from under the nose to the top of the chin and 32 to each side). Leave `nan`, where there is no surface, out of the mean. Proven on one head.
- Its materials are `mouth_in`, `mouth_tongue`, `mouth_teeth`, `mouth_line`, `mouth_line_mid`, `mouth_line_soft`. The starter's patterns in `parts.json` know everything with `mouth` in its name: no outline, no shade. A name of your own without it gets both.

**Behind the lips.** For a head whose mesh has a ring of points round the lips by itself, without `Slit`: `Mouth` in `tool/mouth_inside.py` makes teeth, tongue and hollow from the head's own measures, never from a drawing; its text says which. `Slit` brings its own inside, and the two have not been tried together. From the one finished head made with it:
- `turn`: `turn_to()` with a height .085 of the jaw's length below the lower lip's edge, with shut lips too, or half open mouths bare the lower teeth. Where the teeth are bitten together (`ee`), 0. `drop` .115 in `ee`, .045 in `ih`, given to `turn_to()` as well as to `build()`; `lift` -.1 in `oh`.
- The mouth's corners slide along the face's own section at rest. Pulled straight back they let the teeth through.
- `build()` gives grids with a material's name each; put `mouth_` before it.
- Cut your head down the middle and from above, in full and half shapes. The piece knows the face at one height only. Where it falls back above the lips, the upper teeth's gum may come through. Nor does it know the chin: on made-up heads the hollow's floor came through under it where lips and chin lie less than about .4 of the jaw's length apart, or .42 with a pointed chin, and the lower lip sinks by .2. Open the mouth less there.

**Parts on the face.** `Surface` in `tool/surface.py` tells where the skin is under a point of the drawing, and `on()` lifts a piece off it. The shapes in `tool/kit.py` (`between`, `disc`, `stroke`) take it as their surface. Beside the outline a `Surface` has no place and gives nan; `Model.add` refuses it. A piece that has to run over the edge needs the map's empty places next to it filled from their neighbours first.

**Lids** have no shared code for a head made this way. What worked on one head: the eye is an opening in a ring of skin that lies over white and iris; shutting it draws the opening together to the line the closed eye has in the drawing. Do not make the white a ball: it was tried once and looked worse. Shapes add up, so `blink` on top of a wink breaks the lid, on all three heads made so far; this is not solved.

**Fewer points.** Such a mesh has over 100,000 points. `thin()` in `tool/thin.py` takes it down inside Blender and carries every expression over. The order: four-cornered faces from `nets()`, then `Slit`, then `thin()`; the slit needs the even mesh, and thinning needs the mouth. Give it the open mouth (`aa`) as `posed`, and keep the lips and the rings round them. Two ways worked: ten of the twelve rings, the outer two and the seam thinned with the rest (thick outline); or all rings and everything within about 4 pixels of the seam (thin outline). Points closer together than the outline is wide turn it inside out.

**Neck.** The finished head has none. The head is rigid on its bone and `Body` gets no share of the neck's and the head's bones, so only a piece named `Neck` bends between them. It is closed and belongs to the body's side. All its bend lies between the neck joint and the head joint, in two passages that overlap by half the way: where the second begins only as the first ends, a neck that turns far gets a ring round its foot. What is `like` `Neck`, and what is `like` that, bends the same way; a collar over it takes `"like": "^(Body|Neck)$"`, since `"with": "skin"` looks at `Body` alone.
- Read jaw line and nape from the bald head drawn with its neck. Make the head without one, or cut it off with a script of the character's: under the jaw and across the base of the skull. Do not merge double points in the cut head: that welds the shut lips, which no picture with the mouth shut shows, only `check/edges.py`.
- The neck goes on inside the head. Add it after `fuse()`, which joins all that was made before it. What `Body` has of a neck ends inside it, just above the neck joint, or it comes through when the neck bends.
- The head joint lies below the lowest point of the join, or a step opens under the jaw when the head goes back. `tool/sheet.py` puts it above the chin, so give the joints in `bones` of `parts.json`.
- A high collar takes its weights from `Neck` too, not only from the skin of `Body`: `"with": "skin"` asks `Body` alone, which has no share of the neck's and the head's bones, so such a collar stays while the neck inside it turns. `"like": "^(Body|Neck)$"` takes the nearer of the two; not yet tried on a collar.

Tried with these passages on closed necks, one bare and three in open or buttoned collars, with the head turned, tilted, bowed and far back and at moments of `twist`, `run`, `crouch` and `bend`. Every test motion was gone through on one closed neck only, before the passages overlapped. Not yet tried on an open neck. Known fault: a thin line at the nape when the figure crouches or bends, which short hair would not hide.

**Outline round the mouth.** The outline is the skin again, grown outwards; where skin folds or points crowd, it shows its inside as dark flecks. What helped: give the faces whose outline turns over in any expression (`folded()` in `tool/draw.py` finds them) a second skin material that has no outline (`"^skin$"` as pattern in `outline` leaves out one named `skin_fold`). With a thick outline (6 mm for each metre of height, on the one head that had it) this was not enough; not in the tool: also move crowded points to the middle of their neighbours first, and leave the outline out in a small area at the corners of the mouth, placed by hand.

**Looking.** `python3 check/look.py model.vrm out.png faces` (or `near`, `mouth`, `wink`, `under`) pictures the finished file, with neither Blender nor the preview; it needs numpy ("Checks"). It draws no images on materials. `tool/draw.py` makes the same kind of picture from meshes while you work: compare its outline with the drawn one height by height. That passes over single parts, so lay the finished file over the drawings too (`check/overlay.py`). While you sculpt, `relief()` in `tool/draw.py` shades the nearness that `picture()` gives as clay: dents and flat places show that two tones hide.

## A nose with a drawn line

A line drawn on the ridge of the nose belongs to the view from the front. When the head turns, the nose's true outline appears on its flank, and for a while both show side by side. `Groove` in `tool/groove.py` lays the drawn line on the floor of a groove in the skin: from the front one sees it, and once the head has turned the groove's wall hides it. It is form alone, so it needs nothing from the player.

`check/groove.py` is a whole example that runs, on a made-up nose. In a character's `head.py`, with the skin's places `P` at rest, its triangles `T`, the `Surface` they lie on and what makes a piece of points:

```python
rows = [(70, -.6, 0, 28), (74, -.7, .4, 28), (84, -.9, .5, 28), (92, -1.1, .5, 28), (97, -.8, .7, 28), (99, -.3, 0, 28)]      # height, the line's middle, half its width, the turn at which it is gone
slot = Groove(P, T, skin, rows, tip=94, deep=5)      # below tip the line has the nostril's darker colour
head = M.add("Head", lambda s: turned(slot.points(places(s)), slot.faces, slot.kinds(kinds)), sheet=True)
slot.add(M, head, turned)      # the floor's line ArtNose, the walls HeadGroove, and HeadLid
```

1. Find the turn at which the true outline comes, height by height: turn the head without the groove and look. Let the drawn line be gone 2 to 6 degrees later. Only at the very top, where the outline comes late, may it go earlier.
2. Read the line's middle and half width off the front drawing, in six rows or more: a smooth curve goes through them, and with four of the six above the line was still seen 2 degrees after its turn. The width is 0 at both ends and nowhere else. The groove is as deep as the width of the line divided by the tangent of the closing turn, so a wide line needs a deep groove.
3. `deep` says how far down the skin that was taken out lies (`HeadLid`). It must be below the deepest floor, by half a pixel at least, and still inside the nose. The build stops when it is not.
4. `HeadLid` draws the nose's outline from the side, with a line wider by that depth. The tool works the width out from the skin's own line (`outline` in `parts.json`); nothing is to be typed. The walls and the faces beside the line are `skin_fold` and must get no outline: with a rule such as `^skin`, put one that gives `skin_fold` a width of 0 before it, as `tool/starter.json` does.
5. No expression may move the skin beside the line: walls, floor and lid stay where they are at rest. The build stops when one moves it by more than .05 of a pixel (chosen).
6. Compare with a build without the groove, from both sides up to 90 degrees: only the drawn line may differ.

| Read on two noses, in the drawing's pixels (1.67 and 1.62 mm) | First | Second, narrower |
|---|---|---|
| the line's middle, beside the ridge | .1 to 1.15 | .45 to 2.35 |
| half its width at most | .8 | .75 |
| gone at, top / ridge / tip / nostril | 36 / 26 / 25 / 27 to 31 | 40 / 26 / 22 / 24 to 27 |
| the true outline comes at the same places | 39 / 23 / 19 to 21 / 23 to 29 | 53 / 23 / 18 / 20 to 23 |
| `deep` | 6 | 4.5: at 6 it came out at the other side |

Known: the drawn line gets thinner from the first degrees on, and at about 20 degrees both lines are thin. `check/look.py` works out its own normals and shows the walls as a faint line that a player does not show. `check/edges.py` counts the floor as one more open loop. Thinning (`release`) leaves lid and walls whole.

## Parts

Rebuild order: a changed body means clothes, then hair; a changed blouse or collar means hair.

Files without a folder are the character's own.

| Part | How | File |
|---|---|---|
| Head | a function above 0 inside the head, from the drawn outlines, made a closed mesh | `tool/field.py`, `head.py` |
| Placing parts on a face | the depth of the skin under a point of the drawing | `tool/surface.py` |
| Mouth | `Slit`: a slit in the head's mesh, opened to the drawn outlines | `tool/mouth.py` |
| Behind the lips | teeth, tongue and hollow from the head's own section, lips and jaw hinge | `tool/mouth_inside.py` |
| Line on the nose | `Groove`: on the floor of a groove that hides it as the head turns ("A nose with a drawn line", above) | `tool/groove.py` |
| Fewer points | thinned with the mouth open, expressions carried over | `tool/thin.py` |
| Pictures while you work | light, shade and outline of a mesh, nearly as a player shows them | `tool/draw.py` |
| Eyes, brows | flat pieces lying on the skin; an expression is the same piece with other numbers | `head.py` |
| Body | lofts, made one closed skin by `fuse()`; give a new body `even`, faces of one size, about 6 mm for each metre of height | `body.py`, `tool/kit.py` |
| Body planned by edges | rings cast onto a form and joined, never remeshed ("A body planned by edges", below) | `tool/mesh.py` |
| Neck | a closed piece named `Neck`, not fused with the body ("A head from its drawn lines") | `body.py` |
| Shirt | tubes as the cut, then dropped | `tool/wear.py` |
| Skirt | cone as the cut, then dropped | `tool/wear.py` |
| Locks between two traced edges | `wide_lock()`: closed, a groove along each side, laid on the head ("A lock between two traced edges", below) | `tool/locks.py`, `hair.py` |
| Slim locks | `lock()`: four points of a curve, a width and a height, laid on the head ("A slim lock from the drawing", below) | `tool/locks.py`, `hair.py` |
| Free locks, the older way | `lock()`: closed lens-shaped lock along points (x, depth, v). Pushing it out of the clothes and writing the guide its chain follows (`guides`, below) is up to the character's script | `tool/kit.py`, `hair.py` |
| Hair mass | a function from the read outlines, made a closed mesh ("Hair", below) | `tool/field.py`, `hair.py` |
| Hair mass, the older way | `tress()`: closed core with grooves cut in; also the base under a fringe, which gaps if made of locks alone | `tool/kit.py`, `hair.py` |
| Hands | shared; `HAND` in the character's `base.py` sizes them, and the finger joints follow | `tool/hands.py` |
| Shoes | closed solids from rings | `shoes.py` |

`tool/hands.py` takes from the character's `base.py`:
- `from kit import *`, which gives it `Piece`, `quads`, `curve` and `np`
- `M`, the character's `Model(scale, top_v, height, colours, expressions)`, with `skin` and `blush` among the colours
- `W(x, forward, up)`: metres to the kit's own places, `x / scale`, `forward / scale`, `top_v + (height - up) / scale`, stacked along the last axis, with the numbers given to `Model`
- `HAND`, if the hands are to be sized: the keys are in the script's first lines. Only with it are the finger joints written.

**A body planned by edges.** `tool/mesh.py` holds what such a body is laid with, instead of `fuse()`; the steps for a whole body are not written yet. You write the form, a function that says how far a place lies from the surface, from `section()`, `table()` and `soft()`. `cast()` lays rings on it, `Mesh` joins them (`strip()`, `join()`), evens them out (`relax()`), splits chosen faces (`refine()`) and mirrors the half (`whole()`); `cut()` cuts the edge of a colour into the faces. Where limbs touch, cast each onto its own part of the form first, as the script's text says. Thighs may then touch. On a made-up stout figure an arm could come within 8 mm of the trunk when lowered, and sink 9 mm into it in the T-pose; closer, faces folded at the armpit, and the rings there need another plan.

**Ring files.** Where two parts meet point for point, the one built first writes its edge for the other: `out/hands-ring.json` (by `tool/hands.py`), `out/neck-ring.json` (by a head planned this way). `{"order": "...", "rings": [{"points": [[x, y, z], ...], "normals": [...]}, ...]}`: the ring at the open end first; metres in Blender's axes (x to the character's left, y to its back, z up); point for point in the order that `order` names.
- Hands: the left palm's first two rings of 28, from below over the thumb's side and the back of the hand; the right ones mirror them. Numbers and normals as Blender reads them from `hands.glb`, not rounded.
- Neck: one ring, from the throat over the left side to the nape and back.

Not made yet, so try small first: hoods, braids, skirts to the ankle, hats, short spiky hair.

## Still tied to the first character

Where a character needs more than these give, treat it as a gap in the tool ("Checking" in SKILL.md):

| Where | What is fixed |
|---|---|
| `tool/fit.py`, `seen()` | clothed surface measured only at the shoulders, 1.15 to 1.30 m up and .115 m to each side on a figure whose head joint is 1.335 m high, scaled to others; must cover every place hair or a braid touches |

The dummy shows this first: short arms or a large head can make hands miss or collide, which changes the proportions or calls for new motion files.

## Clothes (`tool/wear.py`)

One script for each layer in the character's folder: `upper.py`, `lower.py`, `shoes.py`, `outer.py` for armour or a coat. Start each from the numbers of the body beneath.

0. Measure before cutting: read the garment's outline off the drawing at every height, front and side, and compare the body's rows with it. Where the body is wider, compare it with the figure drawn without clothes: if it is as drawn there, the garment comes out wider than drawn; if not, mend the body first. Take colours from the drawing's own pixels, and compare them with the pixels of a picture of the model.
1. **Cut**: `loft` (trunk), `sleeve`, `leg` take rows of sizes. Copy the body's rows and add the room the drawing shows, never under 8 mm for a shirt. Pieces overlap; `drape` fuses them, opens them at `planes` and `hole`, and drops them on the body.
2. **Pin** what holds the garment (waist, neck, cuffs), and also a hem shorter than about 10 cm: falling only crumples it, or it catches on the garment below.
3. **Tuck** one garment into another by size: trousers narrow above the boot's top and run on inside it. Do not drop cloth on cloth.
4. **Stiff things** (armour, belts, boots) are solids from rows of sizes and do not fall. Straps follow rays shot from inside at whatever lies outermost. Shine and shade are flat patches 1 mm above, in materials named `_gloss`, `_inner`, `line_`.
5. `parts.json`: `"after": [["upper", "lower"], ["outer"]]` are the waves in which parts that rest on others are built, the hair last if it lies on clothes; parts it does not name are built first, all at once. A part whose script opens another part's file has to wait for it too, as shoes fitted to the bare foot do. Built alone it works, since that file is there from before; so build everything once into an empty `out/` before handing over. How each piece moves is said in `"moves"` (below). `"trunk": "even"` spreads a bend over the whole belly: needed for a stout body or armour, where a short bend shows as a line and lets the shirt through.
6. `python3 check/through.py model.vrm out.png` finds skin that comes through the clothes, in every motion and from 16 sides, and pictures the worst in red; with names of motions at the end, only in those, with `lifted` before them in the ones with lifted shoulders, `lifted` alone in all of these, which it leaves out otherwise, as `check/pieces.sh` and `check/apart.sh` always do. All three also leave out the motions that travel, whose poses are those on the spot; this one takes them when named or with `caught`. Skin seen under a hem, inside a cuff or a collar does not count, but cloth that sinks into a leg beside it does. Skin within 5.5 cm of what is bare at rest (on a figure whose head joint is 1.335 m up, scaled to others) is left out: look at hems, cuffs and collars yourself, in twist above all (on one figure skin showed at the cuffs at .40 and 2.44 s, and behind the collar between .25 and 1 s). Then look at bend, twist, swing, arms up and sit yourself: the check does not see one garment coming through another. A blouse that cut through the waistband gave it no pixel; it was seen in the poses `bow` and `squat` of `check/stances.py`.
7. A dark slit in front of a raised arm is the shirt's fold turned inside out, not a tight shirt. Widen the passage from trunk to arm: `"armpit": [half width sideways, how far below the joint it starts, over what height]` in `parts.json`, as lengths on a figure whose head joint is 1.335 m high (default .035, .11, .05; .07, .15, .11 for one slim body in a blouse, .095, .18, .15 for another, where .07 left a hole with the arm straight up and .12, .22, .2 dragged neckline and bust along; .12, .22, .2 for a stout one with short arms). Letting the cloth out does not help. **With the arms down, look at the bare pit from the front and the back**: so wide a passage can bite a round hollow into the arm's inner side. Where one shows, set `"armpit_under"`, to begin with, to the depth of the pit under the shoulder joint, as a length on the same figure, positive and below the first number of `armpit`: the passage then has that half width from .03 under the joint on, and stays as it was above the joint. It served two figures (.066 and .052); on a third, whose pit showed no hollow, it did more harm than good. Look at a raised arm again afterwards: the shirt can crumple a little at the pit. Between the legs it is `"crotch"`, the width over which one leg passes into the other (default .03; .10 for the same stout body).
   - **Bare or tightly dressed shoulders** may take `"bare_shoulder": {"line": [.062, .05, .5, .002], "slope": [.03, .115, .05]}` instead (off unless it is given; `armpit` and `armpit_under` then count for nothing). `line` is one passage that leans outwards below the joint: half width at the joint, half width from .03 under it on, how far it leans outwards for each metre down, how far outside the joint it begins, lengths as above. It ends .16 under the joint, so that a wide waist or a flared hem stays with the trunk. `slope` gives the skin between neck and joint to the shoulder bone: from where, to where it has all that the arm leaves of it (with these values about .7 at most), how far under the joint it has faded. It needs `leftShoulder` and `rightShoulder` among the bones, and the build stops without them. So bust edge and flank keep still when the arm goes up or across, and the slope of the neck rises where the shoulder bone does.
   - The shoulder joint can then sit further in and further back, which makes the round knob behind a raised arm smaller. On the one figure it was fitted to, slim with a full bust and the head joint 1.426 m up, it went from .138 out and .030 back to .120 and .050; at .112 the shoulders became too narrow. Keep the upper arm within 5 degrees of the x axis, or it gets no joints for its roll. With the second number of `slope` at .095 a raised arm showed a dark fleck in the fold in front.
   - **It needs motions that lift the shoulder bone**, as a living shoulder does. Where a motion leaves that bone still, the slope stays down and only the armpit gains. The test motions and poses hardly lift it, so judge such a figure in the motions whose `id` ends in `-lifted` (the buttons of the preview play them; `run-lifted`, `run-forward-lifted`, `jump-lifted` and `swing-lifted` open by link only), and tell whoever plays it elsewhere: [motions/README.md](../../../motions/README.md#with-lifted-shoulders) has the set and the rule for a player.
   - Not for loose sleeves: on two figures in shirts, with these values, it frayed the cloth at the pit.
   - It does not cure these: the tall square shoulder with an arm across the chest, broad shoulders with a fold behind when the arms are joined overhead, the narrow slit beside the neck with the arms straight up.
   - **What stands out before the ribs, as a full bust does, belongs to the chest.** Every passage above goes by width and height alone, so a lowered arm would draw it in. Give such a figure `"before_ribs": [0.04, 0.1, 0.04]` from its first build on, beside either passage (off unless it is given): how far before the shoulder joint the shares of arm and shoulder begin to run out, from where on nothing is left of them, and over what height under the joint this sets in, lengths as above. Read the first two off the body: where the ribs end at the armpit, and where the swell has come out. It works wholly only from the third length under the joint on and up to .02 outwards of it; from there the arm gets its share back, and has all of it from .07 on, as at the joint's height and above. So a bust that reaches further out is still drawn in, the arm may sink into what it is pressed against, and a wide sleeve that hangs down before the body inside .07 goes partly with the chest. Values from one figure.
8. A waistband must reach well above the hem that hides it, or a bend shows the body between them.

   Let a top that is tucked into a skirt end a little below the band's lower edge, not deep in the skirt, and give top and band the same weights where they meet (`like` in `moves` if the band is a piece of its own). The skirt swings from where its chains begin; a top that lies close under it further down moves differently, and the two cross. On one figure a top that reached about 5 cm below the band, with 1.4 mm of room, came through at the sides and behind in walk, run and dance; ending it about 2 cm below, at the upper edge of the briefs, cured these three with the skirt unchanged. Then look whether skin shows above the underwear when the skirt flies up. If the drawing needs a deeper tuck, widen the skirt's rows over it and look again. `bash check/pieces.sh <character>` lists top and skirt as a pair, perhaps as a small line among many, and samples only some moments: watch a run from both sides and behind as well.

9. **Folds**: the falling gives only soft ones. Those the drawing shows (armpit, elbow, crotch, above and round the boots) are strokes: `creases()` lays them on the finished garment at places read off the drawing, a dark line about 4 mm wide with a broader stroke in the shade colour beneath. For an arm drawn hanging, count along and across the arm from its joints. A soft light, as on metal, is a patch a millimetre above the surface run through `soften()`; stacked patches of rising brightness show as rings. A strap or edge the drawing shows from the front and from the back has to come round far enough to be seen in both.
10. `bash check/beside.sh <character>` sets the drawing beside the character in the drawn pose, at the same size, and lays one over the other. Go through it piece by piece from the front, the side and the back, boots and small straps too: outline, colour, folds, ends, edges, lines, lights. When you ask for a judgement, say where it still differs.

### Measured on one slim figure in blouse, skirt and flat shoes

Starting points for a figure 1.58 m tall to the crown, not rules.

- **Waist, from the inside out**: the shirt 8 to 12 mm over the body, the band 5 mm over the shirt. That makes the band wider than drawn: .109 from the middle to the side instead of .097. The shirt's bag above it must be wider than the band, or it cuts through it in a bow or a squat: at .106 it did, 6 to 9 mm more mended it and gave the overhang of the drawing.
- **Collar, the leaf that is turned down over the chest**: keep it clear of the shirt by a ray from straight above, which meets only the shirt's outer side, and push it along that side's normal. Pushed away from the nearest point of the shirt it got bumps: near the neckline that point is on the inner wall or the rim, whose normal looks the other way.
- **Shoes**: rigid solids, `with` the foot's bone, and the bare foot stays inside. That goes with bare feet that are rigid pieces of their own on the same bones, as here; feet that are part of `Body` bend above the ankle. In `moves` the entries for the shoes stand before the starter's `^(Upper|Lower|Shoe)`, which would take them `with: skin`. The sole ends at the floor, where the bare foot stands, so that nobody grows. Keep the leather off the foot by rays: 3.2 mm held, while a shape read by eye stood 8 mm off at the instep and showed as a hump. Make the section nearly square below, or the little toe comes out. Give the opening a rim of its own: cut across the mesh it is ragged. The foot decides the height over the toes, here 6 cm where 4.4 was drawn.
- **Heels and thick soles** make the wearer taller. Make the foot standing on its heel, toes down, and the shoe round it, with the whole body still at the bare height: the soles then reach below the floor. `"lift": 0.06` in `parts.json` (metres, from 0 to 1: how far the soles reach below the floor) puts the finished figure up onto them, with all that has a place: skin, shapes, bones, chains, colliders, what a hand holds. Scripts, drawings and `parts.json` keep the bare height, and so do the places that the page and `check/pieces.sh` name. The file says the lift, and a player needs it, or the soles sink in every crouch: [motions/README.md](../../../motions/README.md#for-makers-of-players). Add the lift to the heights that `check/overlay.py` and `check/like.sh` are given. `check/beside.sh` does not know it.
- **Soft boots round a stiff foot**: the nearest skin to a sole or a heel is often the body's edge at the ankle, and with it the sole slid up to 3 mm on the foot. `"with": "place"` gives each point the weights of its own place instead. Sole and heel go `with` the foot's bone.
- **Thick soles that still sink when the knees bend**: first see whether the player knows the `lift`; without it, 12.6 cm of sole went 5 cm deeper into the floor in sitting than with it. The preview does. Then look at the motion: in four of seven clips from elsewhere the ankles stood 2 to 4 % of the hips' height under their rest on the clip's own skeleton too, and flat shoes sank as thick soles did. Such a clip is mended by raising its hips.

### A skirt that fits

From one pleated skirt to the knee on the same slim figure: hip joint at .855, waistband from 1.028 to 1.052, hem at .505. Heights in metres; room is counted from the skin to the cloth's outer side.

- **Take the fit from the bare body, not from the dressed drawing.** Built from the drawn outline and only pushed outwards, the cloth stood up to 27 mm off the seat. The drawing gives the hem, the pleats and the flare.
- **Lay it over the body's hull.** At every 4 mm of height shoot rays from outside at an upright axis, in 180 directions: where they hit is the body's outline there. Span the hollows of each outline, add the room, then span the hollows downwards too. Each row of the skirt is that outline at its height, with the pleats cut in. Spanned direction by direction instead of as a whole outline, the hollow between hip bone and seat made a corner at 45 degrees.
- **Room to start with**, before the hollows are spanned, which adds to it: 6 mm down to .89, growing to 16 mm at .78, where the thigh pushes; with 6 mm all the way the outer thigh came through. Over a tucked blouse 5 mm.
- **Close only down to where the flare's own slope takes over**, here from .94, then taut to the hem. Begun higher, the straight line ran past the belly. At the sides the drawn flare comes in from .82 and is whole at .74; at the back it would make a shelf.
- **Room in the finished skirt**, mm:

| Height | ahead | side | behind |
|---|---|---|---|
| .94 | 6 | 6 | 5 |
| .90 | 9 | 6 | 7 |
| .86 | 14 | 9 | 14 |
| .82 | 24 | 12 | 39 |

- **It does not fall** (`drape`): that would blur the pleats. It moves as the example under "What hangs" does. When the skin's passage at the groin changed, its shape could stay: letting the cloth above the chains go with the skin in front was enough.
- Skin through it, by `check/through.py` without `caught` (eight moments of each of the 13 motions, held still, from 16 sides): 6261 pixels, of which crouch 3456, sit 1616, twist 497, bend 335, jump 185, run 172, the others 0. In the worst pictures of crouch and sit it is the front sunk between the raised thighs, seen from below; in twist a spot of the thigh comes through the cloth from behind.

### A narrow skirt, with a slit

From one skirt with its hem 75 mm below the knee and a slit up the left side to .700, on a slim figure with the hip joint at .895 and the knee at .508. Metres. Every value is that one figure's: measure all heights again from your own hip, knee, hem and slit. None of the 13 motions fits into a skirt drawn so narrow, so the cloth has to give between the legs, or open.

The skirt copies thin helper sheets that the garment's script makes beside it. They stay in the file and are drawn, so keep them inside the legs or behind the cloth. `parts.json` has one `moves` list already. Put these entries at its head, before the starter's `^(Upper|Lower|Shoe)`, since the first that fits counts; `colliders` stands beside the list, at the top level:

    "moves": [
      {"parts": "^LowerFlap", "with": "skin", "hang": {"along": "flap.json", "from": "leftUpperLeg", "centre": "hips", "joints": 4,
        "pull": 0.2, "gravity": 0.5, "drag": 0.6, "pushed_by": ["legs", "wall"], "hit": [0.006, 0.035]}},
      {"parts": "^Lower(Edge|Lap)", "like": "^LowerFlapOut$"},
      {"parts": "^LowerFall_L", "with": "leftUpperLeg", "hang": {"along": "flap.json", "from": "leftUpperLeg", "centre": "hips", "joints": 2,
        "pull": 0.06, "gravity": 15, "drag": 0.8, "pushed_by": ["shin_L"], "hit": [0, 0.008]}},
      {"parts": "^LowerKnee_L", "like": "^LowerFall_L$"},
      {"parts": "^LowerSide", "with": "leftUpperLeg"},
      {"parts": "^LowerWeb", "like": "^(Body|LowerFlap.*|LowerEdge|LowerKnee_[LR]|LowerSide)$"},
      {"parts": "^LowerBand", "with": "trunk"},
      {"parts": "^LowerSkirt", "like": "^LowerWeb"},
      {"parts": "^Lower", "like": "^LowerSkirt"},
      ... the entries that were there ...],
    "colliders": {"legs": {"fit": "legs"},
      "wall": [{"bone": "leftUpperLeg", "at": [-0.020, 0.620, -0.040], "to": [0.130, 0.620, -0.040], "radius": 0.05},
               {"bone": "leftLowerLeg", "at": [-0.020, 0.430, -0.043], "to": [0.130, 0.430, -0.043], "radius": 0.05}],
      "shin_L": {"bone": "leftLowerLeg", "at": [0.020, 0.450, -0.068], "to": [0.130, 0.450, -0.068], "radius": 0.05}}

and in `flap.json`, by the beginning of a piece's name, in Blender's axes (x to its left, y to the back, z up), while `at` and `to` above have y up and z forward:

    {"LowerFlapMid": [[0.068, 0.111, 0.690], [0.068, 0.107, 0.432]],
     "LowerFlapOut": [[0.105, 0.097, 0.690], [0.105, 0.101, 0.432]],
     "LowerFall_L": [[0.075, -0.010, 0.490], [0.075, -0.010, 0.450]]}

Add the other side, mirrored, for `LowerFall_L`, `LowerKnee_L` and `shin_L`. The wall has eight capsules, about 50 mm apart: on the thigh at .68, .62 and .56, on the calf at .48, .43, .38, .33 and .28, the last three at -.058, -.058 and -.055.

- **`LowerWeb`, the guide between the legs**, from waistband to hem: a sheet of two halves, each following the skirt's section just inside its own leg, joined before and behind by straight panels. A copy takes its shares from the nearest place on a face, so on a half they are one leg's, and across a panel they run evenly from one leg to the other: the cloth stays taut. `with: skin` alone would sink 46 to 48 mm in between the legs at stand and walk (calculated). Half the panels' width: 26 mm at the knee, 12 mm from the crotch up; at 74 mm the striding leg came through beside them. Rows 5 mm high at the knee, 10 mm above, or the seam runs in a zigzag. Beside the slit it is open.
- **`LowerFall` and `LowerKnee`, the front below the knee.** With the shin's shares a shin that swings back pulls the hem under the knee, and the front clings to it in every step. So the front rows of the web from .56 down have a copy of their own, `LowerKnee`, that goes with a chain from the thigh. Its joint lies near the knee's axis, not in the cloth, or the cloth does not bend over the knee in sitting. The stop on the shin takes it along when the leg swings forward. At `gravity` 5 and `drag` .5 the hem trailed behind the knee and jumped.
- **`LowerFlap`, the cloth behind the slit**, must stay with whichever leg is further back, which no fixed shares can say. Two chains from the slit's end down, behind the leg's middle and at its outer back: with unequal starts skin came through, with a start at the hip sitting had a tail. Their joints lie 30 mm behind the cloth, or the wall has no room to be as thick as the leg, and none may lie inside it at rest. From the round colliders of `legs` alone they slid off to both sides, and the leg came out between them.
- **`LowerEdge` and `LowerSide`** stand at the slit's back and front edge, each a little to its own side: the two edges lie on each other, and the nearest piece decides. `LowerLap` is a strip of cloth behind the closed slit, so that no skin shows in it.
- **Judge it in the running player**, in walk, run, sit, crouch and twist: a hem that trails or jumps shows in no held picture. `check/through.py` can count the thigh in the open slit.
- What still shows: with the knee folded far the calf comes through the flap, in the pose `knee-up` (`check/stances.py`) and in jump at .3 s, and no collider mends that. In twist at .27 s a corner of the flap stands through the calf; in run the hem kicks up for a moment.

### Trousers with a belt

From one pair with straight legs over a tucked shirt and low shoes, on a slim man, hip joint at .957. Heights in metres; every value is that figure's.

- **Only the seat falls.** Whole straight legs rippled under `drape` and lost their outline. So hold all above the hip joint and all from a little below the middle of the thigh down. The points come in Blender's axes, z up:

      def pinned(p): return (p[:, 2] > .955) | (p[:, 2] < .720)

- **Then fit waist and hem**, since `drape` knows only the body and gives the finished wall, inner and outer side. Shoot rays inward at an upright axis to find how far the garment beneath stands out in each direction. Where the trousers' inner side lies closer than that plus the room, move both sides out by the same amount. Waist: over the shirt, room 1 mm, axis in the middle of the waist (22 mm forward of 0), in full from 1.032 up and fading to nothing at 1.018. Hem: over the shoe, room 3 mm, an axis for each leg in the middle of its hem (.118 to the side, 10 mm back), fading to nothing at .170. The belt then goes round whatever of shirt and trousers stands out furthest. For this `lower.py` opens the files of shirt and shoes, so both stand in an earlier wave of `after` (step 5, above): `[["neck", "shoes"], ["upper"], ["lower"], ["hair"]]`. The neck has a wave here only because its script reads a file that `body.py` writes.
- **`parts.json`.** `crotch` stands at the top level, and the entries go to the head of the one `moves` list that is there, before the starter's `^(Upper|Lower|Shoe)`, since the first that fits counts:

      "crotch": 0.12,
      "moves": [
        {"parts": "^LowerSockFoot_L", "with": "leftFoot"},
        {"parts": "^LowerSockFoot_R", "with": "rightFoot"},
        {"parts": "^Lower(Sock|Lining)", "like": "^Body$"},
        {"parts": "^Lower(Belt|Buckle|Loop|Line_Belt)", "with": "trunk"},
        {"parts": "^LowerTrousers", "with": "skin"},
        {"parts": "^Lower", "like": "^LowerTrousers"},
        ... the entries that were there ...]

  With the trousers' own entry a lifted thigh would take the belt along. The last of the six is for seams, pockets and folds. Rigid shoes and feet need entries of their own ("Shoes", above).
- **`crotch`** is the width over which one leg passes into the other, as a length on a figure whose head joint is 1.335 m high. In twist at 2.89 s, looked at by itself, the torn seat showed 309 pixels of skin (2.6 mm each) at .03, 80 at .07 and 3 at .12. `groin` was left out.
- **Lining**, `LowerLining`: the body's own skin from .56 to 1.00 as one sheet, 1.2 mm above the skin, in the trousers' colour, so that white underwear does not come through at the front of the thigh in run. At the outer hip a lining did not help enough: carried up to 1.04 it left 25 of 38 white pixels. That slit was the skin turning over in the passage at the groin, and since the tool makes the passage longer there it was not seen in the four moments looked at.
- **The shirt's tail takes the trousers' colour** below 1.050, by a material of its own on those faces, since it can come through where the hip folds. `check/through.py` counts skin only: a white tail through dark trousers reads as 0. In their colour it can still come through, only it is not noticed.
- **Socks**, though none were drawn: from behind one sees up the trouser leg almost to the knee. `LowerSock` is the skin of the leg to just under the knee, lifted 1.2 mm, `LowerSockFoot_L` and `_R` that of a foot which is a rigid piece of its own.
- What still shows: thin dark lines under the belt at the outer hip in bend and twist, hard creases there in a full bow, a corner under the belt in a full side-step (`bow` and `side-step` in `check/stances.py`), and outer thighs up to 13 mm a side wider than drawn. Skin through all the clothes together, by `check/through.py` without `caught`: 1 pixel over the 13 motions. It looks at eight moments of each, so watch the running player too.

Keys of a size curve must rise; a falling height list gives giant shapes.

### Underwear

Under the clothes the model wears plain, opaque underwear, white unless the person asks for another colour, in the shape of a real garment: a woman a bra and briefs with a moderately high leg, a man boxer shorts, his chest bare. It is never left out. **A character who is under 18, or looks it, wears the plain vest and shorts on the model instead; so does one whose age is not clear.** The drawings of the bare figure keep vest and shorts for everyone: they are for reading the body, and their grey is not the colour of the model.

Bra and briefs were made on one slim figure, its hip joint at .855; heights in metres. Boxer shorts are at the end.

- **It is a colour on the body's own faces**, not a garment, and the form of the body stays the same. Begin the names of its materials with `underlayer`: the starter's shading, outline and layers, `check/through.py` and `check/pieces.js` then count it as skin. In an older `parts.json` give `edge` and `outline` a line for it, and name it in the `skin` patterns of `checks.json`. `check/edges.py` reads the skin alone and lists each edge of the underwear as an open loop.
- **Edges are named rows of (degrees round the body, height)**, from straight ahead to straight behind, mirrored for the other side, counted round an upright line in the middle of the body (here at z .04 for the bra, .01 for the briefs): top and bottom of the bra, waist of the briefs, their leg line in front and behind. Bare shoulders or a low neck are then a matter of other numbers; here the bra has no straps, since they would show at the neckline. By the distance from the middle instead of the angle, the leg line ran steep at the hip.
- **Heights are read off the body**: the bra from just above the bust to the ribs, at the side 2 to 3 cm under the armpit; the briefs from above the widest of the hips, the leg line from the crotch up to the hip.
- **Leg lines**: front and back blend into each other over the side. Between the thighs keep the angle small, so that both run on as one curve there; a strip of its own left square tabs.
- **Cutting**: one function says for each point how far it lies inside a piece. Split the faces that its zero line crosses; move a corner onto the line first where it lies within .3 of an edge's length, or slivers come out. A straight plane (`under` in `fuse()`) cannot follow such an edge.
- **Hem**: a faint line cut into the same faces, not laid on: 1.3 mm wide, 4.5 mm inside the edge, in a light grey of its own (`underlayer_seam`), and one more 15 mm above the lower edge of the bra for its band.
- **The lowest part between the thighs** gets the same white as light and as shade (`underlayer_even`), or the light leaves a round spot there.
- **Clothes fall on the body as it was before the edges were cut**, or each change of an edge moves them: .2 mm at a few points moved a blouse by up to 4.6 mm. Keep that body as a file of its own in the character's folder, not in `out/`, and give it to `drape()` in the garment's script. Only when the form changes, renew it and build the clothes again.
- **Prove that only the colour changed**: the largest distance between the old and the new surface, measured both ways (.25 mm here), the count of skin through the cloth for each motion, and the worst pictures of both side by side: an equal sum can hide a fault that moved.
- Known: where the shade of the seat meets the part without shade it ends short.
- **Boxer shorts**, on one slim man, his hip joint at .957 and his head joint at 1.47: waist at 1.030 all round, hem at .790 on the inside of the leg, rising evenly to .800 at .17 from the middle. Both follow from a point's height and its distance from the middle, so they need no rows of degrees. Seam lines 1.6 mm wide: 30 mm under the waist for its band, 16 mm above the hem, and one down the middle in front from the band on. Under trousers look for white at the outer hip in jump, bend and twist.

## Cloth settings of a blouse and a skirt

- Bending 12 for the skirt, 40 for the blouse, chosen by eye; softer gave pleats and crumples.
- Arms 45 degrees down while falling.
- 25 `rounds` of evening out; seams, pins and edges are held.
- Read its log: `INSIDE ... at rest 0` and `arms out 0` are required.

## Hair

From one head of hair: to the shoulder, fringe swept to one side, ears free, on a slim figure 1.59 m tall in a blouse. All numbers below are from it, places to begin and not rules. Short hair and hair put up are not written down yet.

**Order**: the bare mass over skull and shoulders, dividing on small samples, the swing on the bare mass, fringe and ears, back and loose locks, lines and light, then every motion and the readers. The swing before the detail paid: its colliders were kept, only its settings changed.

### Any hair

- **Mass**: half width, front and back by height, read off front, side and back, and how full the diagonal is, from the turned view (exponent 2.1; 2 is an oval). `tool/field.py` meshes it closed, at 3 mm. Even the read rows out over 12 mm, or they show as bands. Near the crown measure downwards, not sideways, or it gets a plate. Wall 7 mm at the crown, 10 mm below; 2 mm broke.
- **Locks**: closed, between two traced edges that meet in the tip (`wide_lock()` in `tool/locks.py`); neighbours share an edge until they part; roots 6 mm in the mass. Grooves cut into the one surface came out ragged, and free lens-shaped locks bulged like sausages. Lay the edges on the surface down its slope; by angle they pinch at the crown. Give all points of an edge one rule for their depth, or it creases where the rule changes.
- **Trace an edge in the view that shows it, then look at it in the turned view before building.** Front and side of the drawing differed by 4 cm for one sweep.
- **Fringe**: measure where the outer lash ends, and keep every lock outside it. A white gap between fringe and far cheek at 45 degrees is closed by a lock that runs back from the fringe's edge, edge-on to the front. Before calling a fringe too far forward, lay its outline on the drawing: here it was within 2 px, and a missing lock was the cause.
- **Skin**: stay 4 mm off it, along its evened normal; point by point it comes out faceted.
- **Free ears**: take an oval out of the mass, long below the lobe, or a step stays there. A strand from the temple back over the ear hides the level edge above it. In front of the ear the tip lies against the skin. No root in front of the edge behind the ear: its blunt end stands out over it.
- **The side that no drawing shows** came out like the rim of a cap, twice. Mirror the drawn temple there first.
- **Light and lines**: the band of light is flat pieces .6 mm over the highest hair, wide and single strokes in turn; few equal patches look stamped. Lines are ribbons 1.4 mm wide along the seams.
- **Look** from six sides beside the drawing at every draft, without a build. After any change to the fringe go through every expression again.

### A slim lock from the drawing

Tried on one head, for five locks of a fringe; the numbers are from there. A script fitted their points to edges already traced. Nobody has yet read them off a drawing by hand, as below.

For slim locks with a tip of their own, there up to about 25 mm wide. A wide sweep, or locks that share an edge over the skin, stay between two traced edges ("Locks", above): a loose lock beside an ear, made this way, opened a slit of skin behind it.

`lock(points, sight, inside, width, height, lift, skin=...)` in `tool/locks.py` takes metres:

- `points`: four times `(u, v, deep)`. `u` and `v` are pixels of one view, or whatever `sight` understands; `deep` is how far under the hair's outer surface.
- `sight(u, v)`: from where to where one looks at that pixel, two rows of points. This is where a view's scale goes in.
- `inside(x, y, z)`: how far under that surface a place lies, the function that the mass is made from.

For example, with x to the character's left, y up and z forward: in the front view a pixel is .0015 m, the middle of the head is column 128, and row 200 lies 1.5 m high. The character's left is on the picture's right, and rows count downwards:

    def front(u, v):
        x, y = (u - 128) * .0015, 1.5 - (v - 200) * .0015
        return np.column_stack([x, y, 0 * u + .2]), np.column_stack([x, y, 0 * u - .05])      # from .2 m in front of the head to .05 behind its middle

A tip at pixel (170, 260) is at x .063, y 1.41. Find the same tip in the side view, at the same height; say it is .07 in front of the head's middle there. Its third number is then `inside(.063, 1.41, .07)`, and the point is `(170, 260, inside(.063, 1.41, .07))`.

A line `points never get as deep as asked` means that a look passes beside the head or is too shallow there: the lock runs along the outline instead. Move the point inwards, or ask for less depth. Close to the outline a quarter of a pixel can move a place by 7 mm.

1. Enlarge the front view 6 to 8 times. Take one lock for each drawn tip.
2. Point 4 is the tip. Point 1 is the root: on the parting, or 5 mm above where the drawn line fades, inside the mass.
3. Points 2 and 3 are handles and lie off the lock's middle line: 2 from the root the way the lock sets out, 3 from the tip back the way it comes in, each about a third of its length. Draw the curve over the drawing and move them until it runs within 1 px of the middle between the lock's two drawn edges.
4. `deep` is 0 at the root. For a tip seen in two views `inside` gives it, as in the example. It is the shortest way to the surface, not the way along the look. Tips hidden there go in even steps between their neighbours: 0 at the temple to 23 mm at the parting. Begin the handles at 0 and a third of the tip's; they may be below 0.
5. `width`: as drawn, then wider until neighbours overlap down to where they part, for what does not overlap is a slit. 9 to 31 mm.
6. `height`: 2 mm for the thinnest, 4.5 for the widest.
7. `lift`: every other lock .8 to 1 mm, or two that overlap cut through each other in a ragged line.
8. Look from 0, 45, 90 and -45 degrees before building. A slit: wider. A knob at the root: deeper in the mass. A dark wedge under the fringe from the side: both handles 3 mm deeper. `skin` keeps the lock about 4 mm off the skin by itself, except at its root; where the skin slants by 40 degrees across the lock, about 2.
9. Lay the band of light over a copy of the locks with many more points (`rows` 80, `across` 21), or it sinks in between the points of the thin ones.

### A lock between two traced edges

`wide_lock(left, right, inside, skin=...)` in `tool/locks.py`, for sweeps, sheets and locks that share an edge. `sight` and `inside` are as for a slim lock, `front` is the one from its example. In the side view of the character's left, with the face to the picture's left, a pixel of .0015 m and the head's middle in column 300:

    def left_side(u, v):
        z, y = (300 - u) * .0015, 1.5 - (v - 200) * .0015
        return np.column_stack([0 * u + .2, y, z]), np.column_stack([0 * u, y, z])      # from .2 m beside the head to its middle

    tip = edge([(290, 272, .006)], left_side, inside)      # once, for both edges
    upper = np.vstack([edge([(138, 128, 0), (158, 140, 0)], front, inside),
                       edge([(262, 168, 0), (270, 215, 0), (283, 250, .003)], left_side, inside), tip])      # read on in the side view, where the front sees it edge-on
    lower = np.vstack([edge([(134, 134, 0), (150, 160, 0)], front, inside),
                       edge([(245, 205, 0), (262, 248, .003)], left_side, inside), tip])
    points, faces = wide_lock(upper, lower, inside, skin=skin, name="Sweep")

- An edge runs from the root to the tip, 4 to 10 points, 3 cm apart on that head; the two need not have the same number. `deep` as for a slim lock, in metres.
- Refused, with the row: edges that end apart in place or depth, begin in one point or cross. Which edge is called left does not matter.
- Two neighbours use the same rows down to where they part. Each edge is a smooth curve through all its points, so what comes after the fork bends it before the fork as well: give each its first own point about 1 cm on. On a made-up head that brought the seam from 2.6 mm apart to .4; the groove hides about 1.5.
- `bulge` and `groove`, 1.5 mm each: how round it is and how deep the seam. A thin loose one: `thick` .003, `root` .004. More `rows` where the head bends sharply; the 32 it has did for every lock there.
- `skin`: about the 4 mm asked for are left, 3 at the edges, 2 where the skin slants by 40 degrees across the lock; nothing is raised at the root. If less than half is left, that is printed with the lock's name: a larger `clear`, or edges further off the skin.

Its form comes from one head of 34 such locks; all figures here are from it or from the check. Seams there lay up to .9 mm apart at the edges as read, 1.1 on the finished locks, and 2.2 in one pair that is raised off the skin by different amounts: look at such a seam from the side. The skin was cleared in one pass there and one lock lay .9 mm inside it; the tool does two, which moved the five locks that touch skin by up to 3 mm and left them 1.7 mm or more.

### Hair that hangs

- **One curtain** (`hang` with `chains`) for all that hangs: locks, dark layer, lines, loose locks. Here 7 chains of 3 joints, from 1.42 to 1.30, rigid on the head above. Each chain needs hair within 2 cm of the height of its first joint, or the build stops; further down an empty place takes the radius above it. With free ears the hair began 103 to 115 degrees from straight ahead, so `gap` 220 held and 180 stopped. That figure's entries, as an example:

      {"parts": "^Hair(Front|Shine)", "with": "head"},
      {"parts": "^Hair(Mass|Inner|Back|Loose|Line)", "hang": {"name": "hair", "from": "head", "chains": 7, "gap": 220, "axis": [0, 0.005],
        "joints": 3, "start": 1.42, "end": 1.3, "pull": 0.45, "gravity": 0.35, "drag": 0.6,
        "pushed_by": ["head", "collar", "shoulders"], "hit": [0.006, 0.018]}}

- **`pull` and `gravity`**: with .26 the front lock lay level across the cheek in a fast turn, .45 mended it. Against that pull a `gravity` of .1 let the hair stand with the head in a bow; .35 let it fall.
- **Long hair that hangs in the air in a bow**: the pull back to rest holds it up. It looks like a collider's doing, but without the back's collider the hair only flopped to the sides, and with little pull it fell past the head with that collider on. A player adds gravity once a frame: at 60 frames a second a `gravityPower` (`gravity` * stiffness) of about .16 falls as real things do, as long as neither `drag` nor `pull` holds it. Many times that, with a pull to match, only stiffens.
  - One pull for the whole chain either holds the spread or lets the ends fall. Give a list: gravity below the pull at the root, several times the pull at the ends.
  - Weight then draws the hair straight down at rest too, narrow and flat. So shape it as it shall hang, and turn the rest pose back by what gravity turns each joint. That does not reach every shape: where `gravity` is over 1, a bone at rest cannot stand farther from straight down than the angle whose sine is 1 / `gravity`, 14 degrees at 4.
  - **What it costs**: the freer the ends, the farther a fast turn throws them, over the face too. More drag and weight calm that and take sway from the walk. A lock that lies on the ridge of the back stays there in a bow, whatever the pull.
- **Long hair that flows**: build it so from the start.
  - `along` with `soft`. Without it each joint's bend overshoots and turns back at the next joint, and the lock breaks into straight pieces; more joints alone leave that.
  - A joint every 7 to 9 cm. That spacing is a choice; 15 showed corners.
  - `pull` falls from root to tip by the same factor from joint to joint, `gravity` rises by it: so the weight, `pull` * `gravity` * bone length, stays equal as long as the bones are equally long. With `closer` they are not: divide `pull` by their length too. Too little pull at the ends curls them up like hooks in a run. For twice the joints take four times the `pull` and half the `gravity`: each joint then has half the bend to make, so it needs twice the stiffness, `pull` * bone length, at half the length. Worked out with the player's formula for a steady push from the side, the tip moved as far as before within 3 %; with the numbers left as they were, 1.5 to 2.5 times as far.
  - Begin the curve at least one bone above `start`, or hair above the first joint takes half of its turn. Where the first bend sets in, and at the tip, the line leans the other way by a fifth of that one joint's turn.
  - A point takes up to three joints of the chain. Where the piece also goes `with` the trunk or the skin, or `like` another piece, and has three bones or more from there, that is more than the four a file keeps: the lightest goes, which can leave a small step at the first joint. Hair that hangs from the head alone has three at most.
  - The rest pose is worked out from joints, `pull` and `gravity`, with the shares that `soft` gives: after a change to any of them build the hair again.
  - From one figure only, hair to the hip, 13 chains of 9 joints: `gravity` from .21 to .83, the pull set for a `gravityPower` of .7, `drag` .6. At .4, with a weaker pull at the ends, those curled up and more hair lay before the face in a fast turn. Known: in a run the outer locks swing wide round the arms.
- **Colliders** by hand, 6 mm over the cloth for the hair's own thickness: head, neck and upper back, and the shoulders on the bones of shoulder and upper arm, or they stay down when an arm goes up. On the upper back so much room pushed the ends up into a tuft in a bow; 8 mm less was the middle way.
- **Is it under the cloth?** No check of the tool answers that yet. In the preview's page, at several times of each motion, take every point of the hair below the collar, find the nearest point of the body's skin, and measure along the normal there: under 7 mm counts as inside, where the cloth lies 8 to 12 mm over the skin. Shrink the colliders to nothing once: the count must rise. Nearest point or rays against the garment read about 0 with hair plainly inside, for cloth has an inner side. `check/measure.sh` with `sunk` measures something else, what the clothes hide from one side, a raised shoulder too.
- **Tips** over the shoulders end above the cloth at rest, or they sink. Keep the lock's width for the first third below the seam, then curve in; straight tapering gave spikes. Smaller locks from beneath fill the gaps.
- **Dark layer**: 8 mm in and shorter than the tips, or it swallows them.
- **Beside a free ear** the outline pinches from the front, since the hair behind it already curves back: let the front seams stand 3 to 7 mm out there.
- Known: with both arms up 6 % of the hair stayed under the blouse, below the last joint.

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
| `"by": "out/weights.json"` | has the weights that its own script wrote into that file: `{piece: [[place in Blender's axes, {joint: share}], ...]}`, each place found again to .1 mm. What it gives to an arm's own bone is shared out to the joints for its roll, as on the skin | cloth that hangs on `joints` ("A jacket slipped off the shoulders", below) |
| `"with": "place"` | moves as skin would at the very place where it is, however far the body is | the shaft of a boot, where the nearest skin is that of the ankle ("Heels and thick soles", above) |
| `"with": "trunk"` | bends with the trunk, without arms and legs | a breastplate, a belt |
| `"with": "<bone>"` | is rigid on that bone, by VRM's name, or on a joint of a chain that any entry hangs, such as `skirt5_0` | a helmet on `head`, a sword on `rightHand` (with `grip`, below) |
| `"like": "<pattern>"` | takes the weights of the nearest surface among the pieces it names | folds, lines, shine, buttons: they stay on what they lie on. It may name a piece that is itself `like` another; a loop fails |

**The groin.** The skin passes from the hips to the thigh in one of three ways, and all that moves `with: skin` follows. Choose before the clothes are made: a skirt or trousers fitted to one do not fit the other.

| `"groin"` in `parts.json` | Sitting | Leg out to the side |
|---|---|---|
| left out: along the groin, from the crotch up to the outside of the hip | no fold line between thigh and belly from the front, seen on two slim figures; from the side a thin piece of one can show on bare skin, and a short dark mark at the outer hip | a sharp crease at the outer hip, 45 and 48 degrees on them; half-way into a squat a V over both groins |
| `"soft"` | a line from the belly down to the side of the hip | a soft bend, 15 and 21 degrees |
| `{"edge": ..., "over": ...}`: along the leg's edge of the briefs | no line, on the one slim figure that was tried | a soft bend there |

**Take the edge where bare skin and briefs are one piece and the briefs a colour on it.** With the other two their leg edge crosses the passage and zigzags in every deep pose, and the crotch goes with the legs: a broad flat floor in a wide squat. In this form:

    "groin": {"edge": [[0, .818, .804], [.02, .852, .821], [.062, .912, .857], [.11, .944, .908], [.16, .952, .951]],
              "over": [[.05, .09], [.13, .16], [.09, .16]]}

`edge` is read off the briefs, in metres on the figure itself, from the middle outwards: how far from the middle, the height in front, the height behind. `over` says how far above the edge the passage begins and how far below it ends, in front, behind and at the side, as lengths on a figure whose head joint is 1.335 m high. Keep the two near each other: their proportion alone says how far the edge itself goes with the leg, .29 of the way in front and at the side and .42 behind with these. With far more below than above it stays behind with the hips, the other way round it goes with the leg, and where front, side and back differ much it is no longer one line. Shorter behind, the seat ended square in the deepest squat. Left there: a small pouch of the briefs between the thighs. Not tried under clothes.

Without such briefs leave it out for a slim figure. Take `"soft"` for a stout one: along the groin the one that was tried, in memory only and before the passage was made longer at the outside, got creases at the flank and a dark fleck there with the knee up. The two slim figures were .14 wide from the middle to the side at the hip joint, the stout one .23, on a figure whose head joint is 1.335 m high; nothing between was tried, so look at sitting, a raised knee and a side-step there. A figure made before this whose `parts.json` leaves `"groin"` out changes at its next build: look again at its skirt, and at the trousers below the belt, which can rise over its lower edge. Take `lap` out of an older `parts.json`: the build no longer knows it, and trousers do not need it.

The build prints which entry took which pieces: read it, since a pattern that is too wide takes pieces from the entries after it. A shape made on a piece that `face` does not name also fails, for it would be lost.

### Arms that roll

Turn the palm over and the whole forearm goes round with it, little at the elbow and nearly all of it at the wrist. With the hand's joint alone the skin is wrung in one place, and an arm loses its thickness there. So `tool/assemble.py` gives each upper arm and each forearm two more joints, which take .4 and .8 of the roll of the next bone, and shares the bone's own weights out to them along its length (`rolls` in `tool/weights.py`). There is nothing to set.

**A bare elbow bent all the way** ends flat and square: half-way between two bones the skin behind the joint is drawn in to a quarter of its distance. `"elbow": [.04, .02]` in `parts.json` gives each elbow one more joint, `leftLowerArmBend`, which takes half of all that the forearm turns and carries the skin over the point: over what half length along the arm, and how far behind the joint it goes wholly with it, lengths on a figure whose head joint is 1.335 m high. Off unless it is given. Tried on one slim bare arm, by eye: the point is rounded, not sharp, and with crossed arms a very shallow dent beside it is left. Not tried under a sleeve. No elbow bends by 180 degrees, and none may here: half of a turn is taken the shorter way, so there the joint would jump to the other side. Where a program does not apply constraints, that skin stays with the upper arm: the elbow ends flat, as without the setting, with a small hard corner.

**A bare shoulder planned by edges**, or one in a close sleeve: `"shoulder": "fan"` in `parts.json`, off unless it is given. The skin from the neck's slope to the middle of the upper arm is handed on between joints that turn by a quarter, a half and three quarters of the arm's swing, and the arm's own roll begins below the cap, a quarter at a time; no place is averaged over the whole angle. Upper side and underside take up the swing at much the same rate, so that a raised arm keeps its thickness; chest and back go up with the shoulder bone, less and less down to .1 under the arm's joint, and what lies lower stays, as far out as the arm's joint; further out it goes with the arm's underside, a low and wide bust too. With that alone a full bust gets long when the shoulder goes up: give it `"bust"`, below. An arm about as thick as it is long to the elbow still loses a third of its thickness half-way there when it goes up by way of the front. It also brings the half joint of the elbow, the neck (with `out/neck-ring.json`, if the head writes it, wholly with the head at that ring; otherwise half-way between both joints) and the toes, which the tool leaves with the foot otherwise. All lengths follow the figure's own joints or its size.
- It takes the place of `elbow`, `bare_shoulder`, `armpit` and `armpit_under`: the build stops when one stands beside it. `groin`, `crotch`, `trunk` and `before_ribs` are set as before. It needs `leftShoulder` carrying `leftUpperArm`, a forearm and a hand, upper arms and forearms within 5 degrees of x, and a head joint above the neck joint, no more than 60 degrees off upright.
- **A bust that stands out** takes `"bust": [1.31, 1.145]` beside it, from the first build on: the height of its upper edge, where the swell begins, and of the fold under it, both read off the body, in metres (off unless it is given, and `null` in an outfit switches it off; a flat chest and a child need none). Each side gets a joint, `leftBust`, that follows the lift of its own shoulder bone, and goes up whole, about half as far as the arm's joint, the fold with it. The ribs under it take that up over .12 (a length on a figure whose head joint is 1.335 m high), the flank on the way to the back; the line between the two stays. The arm alone, lowered or brought forward, no longer draws it in, so `before_ribs` is not needed for it. Towards the arm's joint and past it the bust still goes partly with the arm: 5 mm short of it a lowered arm can still move the upper part by some 5 mm. Colliders that `{"fit": "chest"}` puts into its front go up with it. A garment that bridges the cleft is drawn up a little there by either side: 3 to 9 mm with one arm overhead, and nothing of it shows. The hem of a band that is part of the skin goes up with the fold and dips in the middle. Where a program does not apply constraints the bust stays with the chest. Looked at on one slim figure with a full bust.
- **A breast that gives way to an arm** takes `"bust_press": 0.02` beside `"bust"`: how deep an arm presses it in, in metres, above 0 and at most 0.025 (off unless it is given; `"bust": null` in an outfit switches it off too). Once the arm has come close enough to the middle of the breast, the near side goes in and the side across from it comes out; untouched, the breast keeps its form, and it comes back when the arm leaves. Each side and the arms are measured on the body, so there is nothing else to set. Worth it where arms come close to a full bust (folded arms, a hand on the other shoulder, a dance), not for a figure that only stands and waves: it costs 18 joints for each breast, 36 in all, with 4 springs and 10 colliders (8 on a figure without fingers).
   - **The skin gives way later than the arm touches it.** From straight in front the arm is about 30 and 40 mm past the free skin by then, on the two slim figures it was tried on; from outside about 15; from above later still, in most poses never. Beginning sooner, with the ball close under the skin, was tried once: the breast then came out half as far in one pose and no longer gave way at all in another. From the front look at it in clay, and keep the arm off the breast where that shows.
   - **Past the depth, too, the arm sinks in.** That is meant: from .03 on the skin got hollow beside the arm. A small or flat breast takes less, and the build says how much (`PRESS ...`): at most half of how far it stands out, and .15 of the distance between the two heights.
   - Nothing swells where the arm comes from outside and above, or with both arms crossed straight in front. The arms are measured bare: a thick sleeve sinks in by its own thickness. After an arm was driven right through, the breast may stay pushed to the other side until the arm leaves. Colliders on the chest that hold hair away do not give way with it.
   - With the arm raised and nothing pressing, a few points of the skin near the armpit stood up to 4 mm from where `"bust"` alone has them, on both figures.
   - The player works out constraints before springs, so the breast follows the arm one update late.
   - A player without springs or without constraints shows the breast as `"bust"` alone does. Looked at on two slim figures; look at a stout one from the front, above and the side with an arm across, in clay.
- Call the skin `Body`: clothes `"with": "skin"` then go with the fan by themselves. Over chest and armpit they want points about as close as a garment has them anyway, some 15 to 25 mm: shares are evened out between neighbours, so a panel of a few large faces goes up with the shoulder by less than the skin under it. A stiff ring high on the upper arm still goes with the arm's whole roll, which the skin there does not.
- Without constraints the skin goes with the arm from the joint on; cap and elbow fold then, and an arm straight up by way of the front is wrung at the shoulder.
- Known: with the arm straight up by way of the front, rolled by nearly half a turn, the upper arm is thin a third of the way down, .68 on a made-up arm, and a sleeve with 6 mm of room can show a fleck of skin there. One slim figure has been looked at.

- The joints for the roll are called `leftLowerArmTwist1` and so on, and are kept out of the file's list of a person's bones: no motion turns them. The player does, by `VRMC_node_constraint`, a part of VRM 1.0. Where a program does not know it, every point stands where it would without them (but for the skin over an elbow, above): a file keeps four bones at a point, and where these joints would make it more, they give way and the bones keep their shares. The preview and three-vrm do; UniVRM has not been tried.
- Clothes with `"with": "skin"` or `"like"` turn as the skin does. A stiff piece on an arm still names the arm, and what hangs from one too: the tool puts it on the bone itself or on one of its two joints, whichever turns most nearly as the skin does at the middle of the piece or at the first joint of the chain. Stiff pieces on one bone whose boxes come within 2 mm (chosen) of each other are one thing, such as a ring and its buckle, and go to one joint. A ring round the right upper arm: `{"parts": "^ArmRing_R", "with": "rightUpperArm"}`. Where the skin turns between two joints, the ring turns up to 18 degrees more or less than the skin under it when the forearm rolls by 90, so give what is not round some air.
- An arm that does not lie along x in the rest pose, by 5 degrees (chosen), gets none, and the build says so in a line that begins with `WEIGHTS`.
- Known: a hand that turns past half a circle against the forearm makes the forearm's skin jump, since a share of the roll is taken the shorter way round; the test motions reach 118 degrees. With the elbow bent by 150 degrees, a forearm that sways 10 degrees sideways is read as rolling by 36, and the skin of the upper arm slides to and fro; it moves outwards by less than 2 mm from one frame to the next.
- Thighs and shins have none.

### A jacket slipped off the shoulders

It goes where the arms go, but neither rolls with them nor lies down when they are level. No bone of the body moves so. `"joints"` in `parts.json` adds joints that follow others by a constraint; off unless it is given:

    "joints": {
     "leftBelow": {"from": "chest", "at": [0.19, -1.7, -0.06]},
     "leftSling": {"from": "leftShoulder", "at": [0.12, 1.33, -0.03], "aim": ["leftLowerArm", "x"]},
     "leftHang": {"from": "leftSling", "at": [0.19, 1.3, -0.06], "aim": ["leftBelow", "-y"]},
     "leftHalf": {"from": "leftSling", "at": [0.24, 1.33, -0.03], "roll": ["leftUpperArm", 0.5]}}

- `aim` turns the joint the shortest way until its axis points at the other's place; `roll` takes the other's roll about x. The last number is the share, 1 if left out. With neither it is a mark to aim at. What begins with `left` gets its mirror.
- A sling points at the elbow and so leaves out the roll. What hangs from it stays upright by a mark far below on the chest. To keep a front panel from turning sideways as the arm comes forward, give it one more joint that aims at a mark 3 m ahead, with a share of .5 to .75. `Half` carries the sleeve near the shoulder.
- A joint may name only bones of the body and joints before it, and follow none that follows another. In the T-pose the axis has to be the one of the six that points nearest to its aim. What is missing to pointing exactly turns the cloth at rest; the build says by how many degrees (`MOVES joints that aim ...`). Keep it small: thinning, `check/through.py` and `check/pieces.js` take the shape without that turn for the rest.
- **Draw it as worn**, arms hanging, give each point its shares, work out by them where it lies in the T-pose, and write place and shares for `by`. Drawn in the T-pose it folds wrongly once the arms come down. Build it again when a joint moves.
- From one slim figure, short jacket, front open. Known there: with both arms round the body a front panel swings open.
- What it needs of a player: [motions/README.md](../../../motions/README.md).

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

    {"parts": "^Skirt", "with": "skin", "hang": {"name": "skirt", "from": "hips", "thighs": 101.5, "centre": "hips", "chains": 28, "joints": 4,
      "start": 0.87, "pull": 0.2, "gravity": 0.3, "drag": 0.6, "pushed_by": ["legs"], "hit": [0.006, 0.035]}}

With `chains` it is a curtain, with `along` each piece follows a curve, with neither all the pieces share one chain. The last joint is only the tip. Above `start` a piece is rigid on `from`, or moves as a `with` or `like` beside `hang` says.

| Key | Meaning |
|---|---|
| `name` | what its joints are called, letters only; curves take the names in their file |
| `from`, `joints` | the bone it hangs from, or a joint of a chain that an earlier entry hangs, such as `skirt10_2` (chain 10, its third joint): what is sewn onto the skirt then goes where the skirt goes, and with `like` its upper end stays on the cloth (long cloth from the belt: below); joints of each chain, 2 or more |
| `pull`, `gravity`, `drag` | the way back to rest, gravity as a share of that pull, how fast a swing dies. `pull` and `gravity` may be a list, one value for each joint from the top, the last for those that follow; at most one fewer than `joints`, since the last joint is only the tip |
| `pushed_by`, `hit` | names in `colliders`, `[]` for none; least and most thickness of a joint, metres |
| `start`, `end` | heights of the first joint and the tip; left out, the ends of the piece |
| `centre` | the bone it swings relative to; without it, the world. A joint of a chain is refused. VRM forbids those of another chain and what hangs from them; the first joint of a chain that hangs from a bone it would allow as that chain's own centre |
| `chains`, `gap`, `axis` | curtain: how many, the whole opening in front in degrees, the [x, z] it goes round (the bone's place if left out) |
| `thighs` | curtain: chains up to this many degrees from straight ahead hang from the thigh on their side. It is also the middle of a passage: with `"with": "skin"` the cloth above the chains goes with the skin before it and with the trunk behind it, passing over within 15 degrees to each side. `"with": "trunk"` takes the trunk all round, and lets a bent thigh through in front. Only with `"from": "hips"` |
| `shares` | curtain, instead of `thighs`: how much of a thigh's turn a chain takes, as rows of [degrees from straight ahead towards that thigh's side, share], from -180 to 180, rising; between two rows it runs evenly, outside them it is 0. So the first and last share are 0, or they are equal and lie at -180 and 180. The cloth passes over as smoothly as the rows do: a steep step between two chains tears it as `thighs` does. Only with `"from": "hips"`. The same rows serve both thighs. The chain then turns about its own first joint, not about the hip |
| `along`, `closer` | a file in the character's folder with a curve for each name a piece begins with; how much shorter the bones get toward the tip |
| `soft` | `true` or `false`, with `along` only. True: each joint's turn is spread from one bone above it to one below, so that the chain bends as one curve |
| `up` | one chain that stands instead of hanging, such as an ear |

A skirt that starts too high lets the hip through beside the waist, one that starts too low lets the thigh through: try heights 2 cm apart round the hip joint and measure with `check/through.py`. The example is a pleated skirt to the knee on one slim figure, with the hip joint at .855, measured before the front of the thigh was shortened. Pixels in all motions, by start: .80 112464, .82 55660, .84 18265, .86 6988, .87 6107, .88 5156, .90 3401, .92 2789. From .86 on more than four fifths of it is the front sinking into the thighs at crouching and sitting, seen from below; at .92 flecks of the hip came out in a run. On another figure an earlier check, which left out skin more than 6 cm under the cloth, found the joint's own height best and each step up worse. So try it on yours. The count is not all: look at `check/sheet.sh <character> legs` too, which shows a few chosen moments, and at the running player for what lasts only an instant, above all at sitting, where a `gravity` of .5 pulled the front far into the lifted thighs and .3 did so only a little. On the slim figure a start of .82 with the part above it moving `with: skin` gave the lowest count of all in that earlier check, but a step in the seat when sitting. Two things did not help that skirt, tried with the values of the example: cloth 5 mm thick instead of 2.8 against its inner side showing through in a run, and a second collider down the shin against the calf coming through in a jump. Fewer than 20 chains let the legs through. A narrow skirt past the knee takes more than chains or `with: skin`: see "A narrow skirt, with a slit" under "Clothes". A skirt to the ankle was tried only on the made-up figure of `check/made_up.py`, on 24 chains of 14 joints: walking told a good start (.82: 0 pixels) from a bad one (.78: 1345), but in running, twisting and sitting the legs went through at every start from .78 to .94. A real one has to find its own way.

**A short skirt that flares.** With `thighs` each chain belongs wholly to a thigh or to the hips, and beside a raised leg the cloth between two such chains is torn: a step across the front in walking, pleats piled over the belt with the knee up. `shares` lets it pass over smoothly. From one slim figure with the hip joint at .918, the belt's lower edge at 1.012 and the hem at .75; take the values as a start:

    {"parts": "^Skirt", "with": "trunk", "hang": {"name": "skirt", "from": "hips", "centre": "hips", "chains": 28, "joints": 4,
      "shares": [[-180, 0], [-60, 0], [-20, 0.12], [0, 0.42], [20, 0.92], [30, 1], [62, 0.95], [80, 0.6], [100, 0.25], [125, 0], [180, 0]],
      "start": 1.015, "pull": 0.5, "gravity": 0.25, "drag": 0.7, "pushed_by": ["legs", "belly", "seat"], "hit": [0.014, 0.014]}}

- Begin the chains at the belt. Before the thigh they need nearly all of its turn: with .8 or .88 a thigh raised past level came through on top.
- Give belly and seat a capsule each, on the hips. Without the one at the seat, gravity drew the flared back in, and what is worn under it showed.
- Too little `gravity` and the front stands up in sitting, too much and it sinks into the thighs.
- Cloth with thickness, seen edge-on between a raised thigh and the other, showed ragged patches of its inner side and outline. The pleats in front as one layer without outline, their lines as faces, cured it.
- Not solved: with a thigh past level the cloth rises above the belt with it, since the thigh itself does. Chains that begin 4 cm lower stay below the belt and let the thigh through.

**Long cloth over a skirt**, such as a sash or tails from a belt:

    {"parts": "^Sash", "with": "hips", "hang": {"along": "out/sash.json", "from": "hips", "joints": 10, "pull": [0.9, 0.9, 0.9, 0.9, 0.7], "gravity": 0.3, "drag": 0.8,
      "pushed_by": ["under", "floor"], "hit": [0.02, 0.09]}}
    "colliders": {"under": {"fit": "chains", "of": "skirt", "radius": 0.05}, "floor": {"fit": "floor"}}

- Hang it where it is sewn on and nowhere else. Given any of the skirt's joints it swings from where they end, as if sewn on there.
- The skirt pushes it: `chains` puts capsules on the skirt's joints, their outer side on the chains' lines. Its entry comes after the skirt's.
- Around each footfall of a run the skirt can still go through it although it is pushed: on the made-up figure of `check/skirt.py` in 13 of 42 frames. That check looks at one moment of the run, between two footfalls, and does not see it, so look at the run yourself.
- Its form is held by one line along its edge, from the seam to the tip, without a break. Through waves the line runs straight down their middle, or each fold turns its own way and they open. Another edge that should flap hangs from a joint of that line; hung from the seam by itself it stretches the cloth into a wing.
- `floor` holds the ends up in sitting, but is no promise: only joints are tested, so let `hit` go up to the room that the cloth needs between two of them, and a bone that hangs exactly plumb stays under, since the player gives it its length back after the push. It is a plane (`VRMC_springBone_extended_collider`), which three-vrm reads, and by its source UniVRM. A player that does not gets a ball of 100 m: right at the figure's own size, but if it scales the figure and not the ball's radius, a smaller figure's cloth is thrown up and a larger one has no floor.
- three-vrm scales no collider's radius and no `hitRadius`. In a figure made smaller there, hair and cloth stand off whatever pushes them: at .9 by up to 30 cm on one figure. Build it in the size it is shown in.
- Weight pulls a slanting line upright: after a change of `pull` or `gravity` look at the stand again.
- three-vrm (3.5.5, and still 3.7.0) measures a spring joint's length to where its child stood a frame ago, so in fast moves hair and cloth jump and sink into what should push them. The constructor of `Player` in `preview/player.js` mends it; a page of your own on three-vrm needs the same.
- The skirt has to be moved before the cloth. VRM lets a collider sit on a joint that swings, but leaves the order between chains to the player. three-vrm sorts it by itself; no other player was tried. The build refuses a chain that is pushed by itself or by one hung later.

The values are from one figure with tails of 77 cm.

`colliders` gives names to what pushes: a list of `{"bone", "at", "radius"}`, with `"to"` for a capsule, or one that is fitted: `{"fit": "chest", "over": "^Upper", "count": 48}`, `{"fit": "upperArms", "over": "^Upper"}`, `{"fit": "legs"}` (with `"over"` for trousers), `{"fit": "floor"}`, `{"fit": "chains", "of": "skirt", "radius": 0.05}` (a curtain that an earlier entry hangs; `"which": [9, 10]` for only some of its chains). `over` is a pattern for the names of the pieces that lie between, as in `moves`. One that fits no piece raises no error, and the clothes are left out.

The hair still has keys of its own (`guides`, `ring`, below); these come before `moves`.

## `parts.json`

- `authors`: one name or more; the build fails without. `terms`: what others may do, by VRM's names (`avatarPermission`, `commercialUsage`, `creditNotation`, `modification`, `allowRedistribution` and the rest: a wrong one prints the list). What is left out gets VRM's default, the strictest; the build prints them all.
- Places (`bones`) are metres as everywhere else: x to its left, y up, z forward. What scripts write into `out/` (`hair.json`, `hands.json`, the ring files) has Blender's axes instead: y to its back, z up.
- `guides` (locks): `file` (such as `out/hair.json`: for each lock, by the name of its piece, the points of its curve from the root to the tip, in Blender's axes), `joints` 4, `from` (height), `closer`, `pull` .26, `drag` .6, `hit` [.003, .011]. They and `ring` are pushed by the colliders `head`, `neck`, `chest` and `arms`, which must be there.
- `"shoulder": "fan"`: shoulder, elbow, neck and toes of a skin planned by edges, in one word ("Arms that roll", above).
- `release`: `{"margin": .084}` also writes `out/<character>-release.vrm`, without the skin that lies for good under clothes that move `with: skin`. `margin` (metres) is how much more skin stays round all that can be seen at rest through a collar, a cuff or a hem: at least as far as the cloth slides over the skin. `bash check/apart.sh <character>` must then find no hole; a lone pixel on the rim of a spot where cloth has sunk into the body can occur, so look at what it names. Under wide sleeves little goes, so look at what `TRIM` prints before giving it.
- `release`: `{"off": .0005}` also thins it, piece by piece, as far as 99.5 % of the surface stays within that distance (metres on a figure whose head joint is 1.335 m up, scaled to others), at rest, in one bent pose and in each expression; the face at half that distance, since people look at it closest. Open edges, borders between materials and folds over 60 degrees do not move; pieces under 500 triangles stay whole. All these numbers are choices: at .0005 a figure loses a quarter to a half of its triangles, nearly all from what does not bend (armour, hair, face), and at .001 collars tear. `"whole": "^Hair"` names pieces to leave alone, where a loss shows or another version is to come; a face that must stay whole is named there too, all its pieces: `^(Head|Eye|Ear|Brow|Art)`. `THIN` lines in `out/assemble.log` say what each piece lost. `apart.sh` cannot pass once `off` is used: look at whole and release side by side, near, with an arm raised and sitting, mouth and eyes in each expression, at half and in pairs, and run `pieces.sh` on the release as a character of its own and `through.py` on its file.
- `ring` (hair mass): chains round the head, with a gap at the face: `{"parts": "Hair(Cap|Back)", "centre": [0, 0], "chains": 9, "front_gap": 110, "from": 1.4, "to": 1.21, "joints": 5}`. `parts` is a pattern for the pieces, `centre` the [x, z] it goes round, `front_gap` half the opening in degrees, `from` and `to` the heights of the first joint and the tip. It takes `pull`, `drag` and `hit` from `guides` and does nothing without them.
- `layers`: what the preview shows and hides together, by material name; the first that fits counts, so a new garment that none names lands in the one that takes all, if there is one. Keep the names general (Upper wear, Lower wear), so that they hold for trousers and armour too.
- `outline`, `edge`, `unlit`: line width in metres (read it off the drawing: a bold cartoon line is about three times a fine one), shade edge and which materials take no light, by material name. If `unlit` is written as all but some, `^(?!skin|...)`, add each new garment to it, or its cloth takes no light. An `outline` entry may carry the drawn line's colour as a third value, `[regex, width, [r, g, b]]`, 0 to 1 as displayed; without it the line is a dark shade of the material's own colour. An `edge` entry may carry a third value, `[regex, edge, soft]`: how far to either side of the edge light passes into shade, above 0 and at most 1, both told as the cosine between surface and light; without it .05, a hard edge, and below that harder still.
- **Hard pink patches on bare skin, behind the legs above all**: the shape is clean, the shade's edge lies where the limb faces. Seen on one slim figure with `edge` -.6 for the skin: the backs of her legs face the preview's light at a cosine of about -.69, just past that edge, so each small slope crossed it and got an outline of its own, in a shade far from the lit colour. Smoothing the mesh does not help. `["^skin", -0.6, 0.5]` and a shade nearer to the lit colour, and warmer, took the patches away. Name only the skin so; cloth looks drawn with a hard edge.
- stiffness = `pull` * bone length * 60, so at 60 frames a second each step pushes a joint along its rest direction by `pull` times the bone's length. Only near rest and with a small `pull` is that about this share of the way back. `gravityPower` = `gravity` * stiffness pushes straight down in the same way.
- `expressions`: expression name to shape name. Names VRM does not know become the character's own, so one character can have several smiles.
- Expressions: an override other than `none` weakens blinking, gaze or speech while that expression shows. The tool sets it only for closed eyes (`shut`), never for the mouth. Name every expression that closes the eyes there, or a player that blinks by itself pushes the lids past each other. It writes `blend`: blinking fades as the expression grows, so at half strength half a blink still comes through and the two together just close the eyes. Players that know only all or nothing leave the blink out.

Hair of characters made by others, for reference: 3 to 7 joints, 4 to 7 cm a bone, stiffness .4 to .85, drag .4, gravity about 0.

## More than one outfit

`parts.json` is the first outfit. Each further one is `characters/<character>/outfits/<outfit>.json` (letters, digits, `-` and `_`; not `all` or `first`), in the same form, with only the keys that differ: one that it names takes the place of the whole key in `parts.json`, all others hold for it too, so bones, joints and terms are written once.

    {"source": ["out/body.glb", "out/hands.glb", "out/head.glb", "out/gown.glb", "out/hair_gown.glb"], "after": [["gown"], ["hair_gown"]], "moves": [...]}

- `source` and `moves` are lists, so give them whole, with the entries of the body.
- All parts lie in one `out/`, so a garment of another cut needs a part name of its own, and so does what its script writes there (`hair_gown.json`). Long hair that lies on the clothes is made anew for each outfit.
- `tool/build.sh <character>/<outfit> [part ...]` makes `out/<outfit>/<character>.vrm`, an ordinary VRM, with its release and what it holds beside it. `tool/build.sh <character>/all [part ...]` makes the first and all others, each part once: use it after a change to a part they share, since `<character>` alone builds the first outfit only.
- Before it puts the first outfit together, the build clears `out/<character>-*.json` with the `.glb` of the same name, where held things go. So a part's script must not write files that begin so, here or with one outfit.
- Its cover is `outfits/<outfit>.png`. Without one it has none, for `cover.png` shows other clothes.
- The page shows the outfits that are built under "Outfit", each as a button with its picture, neck to floor, arms half down, all at one scale, that of the bare figure: on thick soles the figure stands higher and less of the neck is seen. The build draws them from the finished files (`tool/outfits.py`, about 1.5 to 2.5 seconds, only where `outfits/` is) and keeps them in `out/outfits.json`; host that file too. They are no part of the VRM. Skirts and long hair hang as at rest, pictures on materials and see-through materials are not shown, and what stands out more than about half a metre to the side is cut off. `NO PICTURE` in the build says why one is missing; its button then has the name alone, and so has the one shown while its file is not the one that was drawn, as after `tool/cover.py` by hand. An open page follows the builds, but reload it after the first further outfit of a character.
- The build writes the outfits into `characters/index.json` as `<character>/<outfit>`. Motion, moment, view and expression stay when the person changes it, and the spots whose material the other outfit has too. The link and the copied text then say `<character>/<outfit>`; for `tool/ask.py` put `character=<character>/<outfit>` into `--view`, together with a motion.
- The checks that take a character's name take `<character>/<outfit>` too, and call their pictures `<character>.<outfit>-...`. Two take the character alone: `part.sh`, since parts are shared, and `mends.py`, since tries are counted for the whole character. `checks.json`, `limits.json` and `sheet.json` are one for all outfits.

## The cover

`characters/<character>/cover.png` is a source like the drawings: if it is there, `tool/build.sh` puts it into the file and its release (`meta.thumbnailImage`), a square PNG; without it the file has none.

1. `check/cover.sh <character>` draws one from the finished file into `check/out/<character>-cover.png`: 1024 x 1024, front, arms down, eyes on the viewer. It finds eyes, chin and the top of the hair by itself; a figure without a gaze (`lookAt`) it refuses, and for that one `cover.png` may be any other square PNG. Its second argument changes ground and expression: `'{"ground":"#d5cef2","face":{"relaxed":0.4}}'`. Choose a ground that hair and collar stand out from, and a closed mouth.
2. Look at it enlarged and at 72 pixels. A strong smile can show breaks in the mouth's line: take a weaker one. Figures shown side by side look like a set with the same `"scale"` (eyes to chin as a share of the picture, about .3) and `"eyes"` (their height from the top, about .45); one with more hair then looks larger, so go by the eye.
3. When the person has accepted it, copy it to `characters/<character>/cover.png` and build, or put it into the finished file without building: `python3 -I tool/cover.py model.vrm cover.png`. That changes nothing else in the file, but its hash. Keep the picture: drawn elsewhere, it may differ by a pixel, and so would the file.

## Checks

Pictures and reports go to `check/out/`. The first lines of each script say what it prints.

| Question | Command |
|---|---|
| One part, in clay, and is it closed? | `check/part.sh <character> head` (`Art`, `Eye` and `Brow` pieces are open by design); `check/part.sh <character> hair _L` for some pieces |
| Like the drawings? | `check/like.sh <character>`, against `limits.json` (below), for a head with hair; expressions: `check/drawn.sh <character>` |
| How does it look? | `check/sheet.sh <character> round,head,faces,moves,upper,legs`; third argument `'{"clay":true,"hide":["hair"]}'` for clay or a bare head, `"clay":"wireframe"` or `"clay":"rig"` for these two |
| The head alone, without browser or Blender: every expression, near, open mouths from the side, winks, from below? | `python3 check/look.py model.vrm out.png faces` (or `near`, `mouth`, `wink`, `under`): prints the names row by row. Images on materials are not drawn |
| How does it stand in a motion, without a browser? | `python3 check/look.py model.vrm out.png walk .4`: the whole figure from eight sides, at that second of a motion in `motions/motions.json`, or of [your own](../../../motions/README.md#your-own), or in a pose that the page holds or that was made there by hand (`arms-overhead 0`); with a bone at the end, such as `leftLowerArm`, the same sides close to its joint. Skirts and long hair hang as the preview shows them after holding that moment; with `caught` at the end, as they are in the middle of the swing. Without node they stay stiff on the bone they hang from, and it says so; a pose of the page is not shown then. As in the preview, chains do not push each other, and nothing is pushed by a part without a collider |
| Do the joints hold? | `python3 check/stances.py model.vrm folder`: the eleven poses of `motions/poses.json`, half-way and in full, whole and close to each joint they test, and `form.md` for the one who judges. Skirts and long hair hang at rest (the preview holds a moment for one second only, so a skirt can hang up to 2 cm otherwise there); without node they are stiff; how they swing is judged in the motions. A pose's name at the end draws that one alone, `lifted` the ten with lifted shoulders, for a figure with `bare_shoulder` or the fan. All of them take about two minutes for a bald figure of 190,000 triangles, six for a dressed one of 590,000 |
| How many tries are left for a fault? | `python3 check/mends.py <character>`; its first lines say how to note a try before and after it |
| Does that picture stand as the preview does? | `check/pose.sh <character>`: `OK` or `OFF` for each motion. It compares the bones with the joints that follow them by a constraint, also by way of one another, and everything on springs, with the places of what follows that, held at the moment and caught in the swing, not the points of the skin. `python3 check/made_up.py out.vrm` writes a figure with springs of many kinds to try it on. Needs numpy and node as well; `PYTHON` names a python that has it |
| Do its lines lie on the drawn ones? | `python3 check/overlay.py <character> out.png [expression]`: red the outline, blue the edges inside it. For each view it needs `"over"` in `sheet.json`: `{"yaw": 45, "at": [x, y], "height": metres, "metre": metres in a pixel}`; `at` is the pixel where the file's own middle (x 0, depth 0) shows at that height. It reads only PNG with 8 bits a channel, no palette, not interlaced: save a JPEG sheet as such first |
| Has the skin holes, or faces wound the wrong way? | `python3 check/edges.py model.vrm`: a bald head has open loops at the neck, if it is open there, at the lips and at each ear laid on it, and no other. The skin's material is `skin`, or `skin_fold` where it has no outline. Pinched places in a mesh from `nets()` give a few wrongly wound edges that do not show |
| Do locks end in one point and lie on the head, off the skin? | `python3 check/locks.py`: `OK` lines, or `FAULT` and exit 1. Needs no character: for changes to `tool/locks.py` and to `lock()` or `tress()` in `tool/kit.py` |
| Does the mouth tool cut and sew cleanly? | `python3 check/mouth.py`: `OK` lines, or `FAULT` and exit 1. Needs no character |
| Do teeth, tongue and hollow stay under the skin on other heads, full, half and quarter open? | `python3 check/mouth_inside.py`: `OK` lines, or `FAULT` and exit 1. Three made-up heads, no character: it tests the tool, look at yours yourself. For changes to `tool/mouth_inside.py` |
| Is a skin laid with the mesh kit closed, unfolded and the same on both sides, also where thighs touch and an arm lies near the trunk? | `python3 check/mesh.py`: `OK` lines, or `FAULT` and exit 1. Three made-up figures, no character: it tests the tool, look at yours yourself. For changes to `tool/mesh.py` |
| Does the inner side of a lowered arm keep its shape, and what stands out before the ribs? | `blender -b --factory-startup --python-exit-code 1 --python check/armpit.py`: `OK` lines, or `WRONG` and exit 1. A made-up shoulder, no character: it tests the tool, look at yours yourself |
| Does the groove hide the nose's line as the head turns, and leave the true outline where it was? | `blender -b --factory-startup --python-exit-code 1 --python check/groove.py`: `OK` lines, or `FAULT` and exit 1. A made-up nose, no character. For changes to `tool/groove.py` or the outline in `tool/vrm.py` |
| Does an arm turn gradually when hand or forearm rolls, with its sleeve, a ring on it and what hangs from it? | `blender -b --factory-startup --python-exit-code 1 --python check/rolls.py`: `OK` lines, or `FAULT` and exit 1. A made-up figure put together by `tool/assemble.py`, no character. For changes to `tool/weights.py`, `tool/assemble.py`, `tool/chains.py` or `tool/vrm.py` |
| Do the chains of a skirt with `shares` keep together when a thigh is raised, in the release too, and does what hangs from one of their joints go with the cloth? Does each joint of a chain get its own `pull` and `gravity`? Does one with `soft` bend as one curve? Do skirt and floor push long cloth that hangs over them? | `blender -b --factory-startup --python-exit-code 1 --python check/skirt.py`: `OK` lines, or `FAULT` and exit 1. A made-up figure, no character. Needs node for the long cloth; the rest is asked without springs and colliders, and of what hangs from a joint the release is not asked: whether a leg comes through yours, `check/through.py` and your eyes tell. For changes to `tool/chains.py`, `tool/moves.py`, `tool/trim.py` or `tool/assemble.py` |
| Does `"shoulder": "fan"` carry skin and sleeve with the arm up, on a larger figure and with other arms too, and does the arm's skin stay with the arm without constraints? | `blender -b --factory-startup --python-exit-code 1 --python check/fan.py`: `OK` lines, or `FAULT` and exit 1. Made-up figures, no character. For changes to `tool/weights.py`, `tool/moves.py` or `tool/assemble.py` |
| Does a breast with `"bust_press"` give way no deeper than asked, come out across from the arm, and come back? | `blender -b --factory-startup --python-exit-code 1 --python check/press.py`: `OK` lines, or `FAULT` and exit 1. Made-up figures, no character; needs node. For changes to `tool/press.py`, `tool/weights.py`, `check/swing.mjs` and the springs or constraints that `tool/vrm.py` writes. Not whether it looks right: pictures tell that. |
| Do a character's own `joints` carry a garment that hangs on the arms, lifted and in the release too, and is refused what cannot work? | `blender -b --factory-startup --python-exit-code 1 --python check/joints.py`: `OK` lines, or `FAULT` and exit 1. A made-up figure, no character. For changes to `tool/moves.py`, `tool/assemble.py`, `tool/trim.py` or `tool/vrm.py` |
| Does `lift` put up all that has a place, and nothing else? Does `"with": "place"` give the weights of the place? | `blender -b --factory-startup --python-exit-code 1 --python check/soles.py`: `OK` lines, or `FAULT` and exit 1. A made-up figure, built with the lift and without, no character. For changes to `tool/assemble.py`, `tool/moves.py`, `tool/chains.py` or `tool/vrm.py` |
| Does a flat piece that takes no light and has no outline stay in one, and do parts leave each other's colours alone? | `blender -b --factory-startup --python-exit-code 1 --python check/flat.py`: `OK` lines, or `FAULT` and exit 1. A made-up figure, no character. For changes to `tool/assemble.py` or to materials in `tool/vrm.py` |
| Does a bent thigh stay full and whole, without a fold before the belly? Does the skin at the outer hip stay the right way out? | `blender -b --factory-startup --python-exit-code 1 --python check/thigh.py`: `OK` lines, or `WRONG` and exit 1. One made-up body, no character, in a few fixed poses; at the outer hip it looks at a patch on the left only. For changes to `tool/weights.py` |
| Hair under the clothes, legs through the skirt, jelly, stretched or folded cloth? | `check/measure.sh <character> [sunk, through, swing or stretch] [motion,...]`, as listed in `checks.json` (below); without a list of motions, all but `arms-crossed` and `run-forward` |
| Is the file whole: required fields there, every index pointing at something, sparse tables sound, the cover sound, if there is one? | `python3 -I check/file.py characters/<character>/out/<character>.vrm`, `OK` or `FAULT` lines. `tool/build.sh` runs it |
| Joints starting inside colliders? | `python3 -I check/springs.py characters/<character>/out/<character>.vrm`, no `INSIDE` lines |
| How are the springs set? | `python3 -I check/chains.py model.vrm` |
| Is it like the drawing, dressed? | `bash check/beside.sh <character>`. It takes the views `dressed front`, `dressed side` and `dressed back` of `sheet.json` where they are there. One without `points` of its own has to stand on the same rows of the picture as `front` |
| Does skin show through the clothes in any motion? | `python3 check/through.py model.vrm out.png`, with `caught` for the middle of the swing and names of motions for only those. It works on half of the processors (`PROCESSES=n` takes n) and needs numpy, and node for what swings |
| Does the release look like the whole character, to the pixel? | `bash check/apart.sh <character>` |
| Pieces that lie on each other cutting into each other: a shirt and its armour, cloth and its folds? | `bash check/pieces.sh <character>`: names both, the motion, the moment and the place at rest. Skin and hair are not in it. Three choices decide what counts, scaled to the figure: within 20 mm at rest (less loses loose layers), looked for 30 mm deep (deeper cuts are lost), under 1 mm let through. Totals compare builds of the same clothes only. A sleeve that a motion presses over the edge of a stiff piece is listed too: look before mending |
| Does the head reach through the hair? | `blender -b --python check/poke.py -- head.glb hair.glb`. The head must be named `Head` and the hair's core `HairCap`; it looks from the middle of the head at 1.46 m up, fixed for a figure of 1.58 m, so another needs that number changed |

`look.py`, `pose.py`, `stances.py`, `through.py`, `overlay.py`, `edges.py`, `locks.py`, `mesh.py`, `mouth.py`, `mouth_inside.py`, `made_up.py` and `repo.py` need numpy: any `python3` that has it, or the one Blender brings. This prints its folder, and the program is in `bin` there: `blender -b --factory-startup --python-expr "import sys; print(sys.prefix)"`. It has no OpenCV and no scipy; `tool/draw.py` reads and writes PNG. Tried on macOS only.

`checks.json` names what to measure; `name` is only a label:

    {"sunk": [{"name": "front locks, left", "chains": ["HairSide_L0_"], "from": 30}],
     "through": [{"name": "body through the skirt", "cloth": "^skirt", "skin": "^(skin|underlayer)",
       "bones": ["hips", "leftUpperLeg", "rightUpperLeg"], "about": "hips", "lower": 0.3}],
     "swing": [{"name": "skirt", "chains": "^skirt", "about": "hips"}],
     "stretch": [{"name": "skirt", "cloth": "^skirt"}]}

- `cloth` and `skin` are patterns for names of materials. `chains` goes by the names of joints, `<chain>_<number>`: in `sunk` a list of beginnings, in `swing` a pattern.
- `sunk`: how much of these locks lies under the clothes, seen from so many degrees (`from`) towards the character's left. Only materials that begin with `hair` count.
- `through`: how much of the skin held by `bones` comes through the cloth, seen from eight sides, aimed `lower` metres below the bone `about`.
- `swing`: measured against the bone `about`. `stretch`: edges half as long again as at rest, and faces folded over.

`limits.json` has to be written by hand. All places are pixels of the picture, a box is `[left, top, right, bottom]`:
- `sheet` the picture, `metre` in a pixel, `top` the pixel row that lies at `height` metres, `until` the last row compared.
- `views`, each with `yaw`, `centre` (column of the middle), `box`, `down` (rows by which this view lies lower in the picture than all the places given for it, 0 if none) and `features`, a box round each, such as `{"mouth": [225, 296, 297, 315]}`, or `{}`. If wanted: `patches`, boxes in which the amount of skin is compared; `contours`, `{"jaw left": {"of": "skin", "edge": "left", "rows": [288, 346], "columns": [160, 260]}}`, with `"of": "all"` for the whole figure; `outlineTo`, a last row of its own; `turn` (degrees) and `slide` (pixels), how far the view may be moved to fit.
- `limits`: `size`, by what share a feature may be wider or higher; `place`, by how many pixels it may lie off; `area`, least and most of the drawing's; `contour95` and `outline95`, the pixels within which 95 % of the rows must lie; `hair`, the least share of hair that agrees; `loose`, a list of views, `[]` for none, whose limits are multiplied by `looseness`. Used once, at .8 mm a pixel: .1, 4, [.75, 1.3], 5, 10, .88, and 2.5 for the turned view.

It reads skin by its colour. For a bald head `check/overlay.py` is enough.

Add a moment worth looking at to `check/sheets.json`.

Known traps: a hand in front of a lock counts as sunk, and so does a lock that swung behind the shoulder: look at the worst moment before mending. Over 40 mm apart is the far side of the garment or the body and is not counted. A wider limit counts bare legs under the hem as coming through.

Readings of the first character (top of this file), to compare with while you have none of your own, mean over a motion. Body through the skirt: stand and walk .3%, dance .9%, run 2%, sit 4%, bend and jump 6%, twist 7%, crouch 13%. Its edges stretched by half or more: stand 2%, walk 3%, others up to 10%. Front locks sunk: stand and walk under 1%, walk forward 3%, dance 4%. Waves of the front hair: walk .16, dance .30. The skirt is not yet good enough for running, jumping, sitting and crouching.

## Who does what

- Reading pictures for faults: a fresh reader with no hint of what changed, a model of another maker when there is one. How to ask: "Asking a judge" in SKILL.md.
- A bounded solid (hand, shoe) from the frame file can go to a smaller model. Hair and face stay with the one who holds the whole; handed out, they came back as claws or a helmet.
