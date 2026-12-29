# Runbook: tools, settings, recipes

`characters/woman/` is the first character and the example to copy. Paths below start at the repo root. The checks need `python3 preview/serve.py` running (look first whether it already is) and `agent-browser`.

Values here were settled on one character: 1.58 m, natural proportions, shoulder-length hair, blouse and knee-length skirt. Take them as a start and measure again.

## A new character

1. Make `characters/<name>/` with `frame.md`, `kit.py` (general), `base.py` (this character's curves and colours `C`), one file per part, `parts.json`, `checks.json`, `limits.json`; put the drawings in `sheets/`. Add the name to `characters/index.json`.
2. `tool/build.sh <name>` makes everything side by side and writes `out/<name>.vrm`; name parts to make only those again (`skirt` or `blouse` also drops that cloth again).
3. Look at it in the preview: `/preview/?character=<name>`. The address holds motion, moment and view.

Rebuild order: a changed body means clothes, then hair; a changed blouse or collar means hair.

## Parts

| Part | How | File |
|---|---|---|
| Face depth | fits front, side and three-quarter together; writes the curves | `face_depth.py` |
| Head | `Shell`: rows of half width, front, back, widest depth, squareness | `base.py`, `head.py` |
| Eyes, mouth, brows | flat pieces lying on the skin; an expression is the same piece with other numbers | `head.py` |
| Body | lofts fused into one closed skin | `body.py` |
| Shirt | tubes as the cut, then dropped | `blouse.py`, `drape.py` |
| Skirt | cone as the cut, then dropped | `drape.py` |
| Free locks | `strand(rows)`: closed lens-shaped lock along (x, depth, v, half width, facing), pushed out of the clothes; gives the guide its chain follows | `lock.py` |
| Hair mass | `tress()`: closed core with grooves cut in; also the base under a fringe, which gaps if made of locks alone | `kit.py`, `hair.py` |
| Hands, shoes | closed solids from rings | `hands.py`, `shoes.py` |

Not made yet, so try small first: trousers, open jackets, hoods, braids, long skirts, hats, short spiky hair.

## Still tied to the first character

Generalise these when the second character needs them, before building on them:

| Where | What is fixed |
|---|---|
| `base.py`, `blouse.py`, `lock.py` | height 1.58 m and .000824 m a pixel, written in each |
| `tool/fit.py`, `seen()` | clothed surface measured only at her shoulders, z 1.15 to 1.30, half width .115; must cover every place hair or a braid touches |
| `tool/assemble.py` | needs a `ring`, so hair without hanging mass fails; `legs` and `skirt` weights know no trousers |
| `tool/build.sh`, `drape.py` | cloth is `blouse` and `skirt` only |
| `face_depth.py`, `limits.json` | the rows and windows are read off her head sheet |

First put a plain dummy with the new joints through the test motions: short arms or a large head can make hands miss or collide, which changes the proportions or calls for new motion files.

## Cloth settings (`drape.py`)

- Bending 12 for the skirt, 40 for the blouse, chosen by eye; softer gave pleats and crumples.
- Arms 45 degrees down while falling.
- `EVEN = 25` rounds of evening out; seams, pins and edges are held.
- Read its log: `INSIDE ... at rest 0` and `arms out 0` are required.

## `parts.json`

- `guides` (locks): `joints` 4, `pull` .26, `drag` .6, `hit` [.003, .011], `colliders` 48 fitted, mirrored after.
- `ring` (hair mass): chains round the head, with a gap at the face.
- `skirt`: `centre` hips (it swings relative to them), `chains` 28, `joints` 4, `pull` .2, `drag` .6, `gravity` .5 (share of the pull), `hit` [.006, .035], `from` = the hip joint's height or a little above, `follow` -.2 (chains whose direction has a cosine above this hang from the thigh on their side; 1 is straight ahead, -1 behind). Leave `chains` out and the skirt only follows the thighs.
- `covered`: the box of skin left out of the file; keep it clear of collar, cuff and hem. A skirt or a coat is open below, so keep the body under it as far up as can be seen from there, and leave out the band at the hips where the cloth lies close: that band breaks through when a thigh rises. The skin left out goes to `out/<name>-under.glb`; `under` says which heights the preview shows when which layer is hidden.
- `layers`: what the preview shows and hides together, by material name; the first that fits counts. Keep the names general (Upper wear, Lower wear), so that they hold for trousers and armour too.
- `outline`, `edge`, `unlit`: line width, shade edge and which materials take no light, by material name.
- stiffness = `pull` * bone length * 60, so `pull` is the share of the way back per step at 60 frames a second.
- Expressions: `assemble.py` sets each one's override to `none`. With any other value, blinking and speech stop while `relaxed` or `happy` shows.

Hair of characters made by others, for reference: 3 to 7 joints, 4 to 7 cm a bone, stiffness .4 to .85, drag .4, gravity about 0.

## Checks

Pictures and reports go to `check/out/`. Each script's second line says what it prints.

| Question | Command |
|---|---|
| One part, in clay, and is it closed? | `check/part.sh woman head` (`Art`, `Eye` and `Brow` pieces are open by design); `check/part.sh woman hair _L` for some pieces |
| Like the drawings? | `check/like.sh woman`, against `limits.json` |
| How does it look? | `check/sheet.sh woman round,head,moves,upper,legs`; third argument `'{"clay":true,"hide":["hair"]}'` for clay or a bare head |
| Hair under the clothes, legs through the skirt, jelly? | `check/measure.sh woman [sunk, through or swing] [motion,...]`, as listed in `checks.json` |
| Joints starting inside colliders? | `python3 -I check/springs.py characters/woman/out/woman.vrm`, no `INSIDE` lines |
| How are the springs set? | `python3 -I check/chains.py model.vrm` |
| Does the head reach through the hair? | `blender -b --python check/poke.py -- head.glb hair.glb` |

Add a moment worth looking at to `check/sheets.json`.

Known traps: a hand in front of a lock counts as sunk, and so does a lock that swung behind the shoulder: look at the worst moment before mending. Over 40 mm apart is the far side of the garment or the body and is not counted. A wider limit counts bare legs under the hem as coming through.

Readings of the first character, mean over a motion. Body through the skirt: stand, walk, walk forward and dance .3% or less, run 2.4%, bend 3%, sit 3.5%, twist 4.6%, jump 6%, crouch 15%. Front locks sunk: stand and walk under 1%, walk forward 3%, dance 4%. Waves of the front hair: walk .16, dance .30. The skirt is not yet good enough for running, jumping, sitting and crouching.

## Who does what

- Reading pictures for faults: a fresh reader with no hint of what changed, a model of another maker when there is one.
- A bounded solid (hand, shoe) from the frame file can go to a smaller model. Hair and face stay with the one who holds the whole; handed out, they came back as claws or a helmet.
