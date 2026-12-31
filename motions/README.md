# Test motions

The `.vrma` files are clips of the Universal Animation Library [1](https://quaternius.com/packs/universalanimationlibrary.html) (`ual1_`) and [2](https://quaternius.com/packs/universalanimationlibrary2.html) (`ual2_`) by [Quaternius](https://quaternius.com), converted to VRM Animation. They are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): free for any use, credit not required, given with thanks.

`motions.json` names what the checks play, and the preview besides the pose as drawn, which needs no file. One entry may join several files. `seconds` plays only that much of a file, holding its last pose when it is shorter; `travel` moves the character forward at the pace of its feet.

`poses.json` holds the poses that test the joints, made here and under the [MIT licence](../LICENSE) of this repo. `turns` gives each bone its turns in degrees, the first done first, about the axes of the T-pose: x to the character's left, y up, z forward. That is how three-vrm turns its normalized bones, so a player can use them as they are. Part of the way into a pose, each turn has that part of its own degrees, counted from the turn about the same axis in `stand`; one that only `stand` has comes first and fades out. `look` names the joints that a pose tests.

## With lifted shoulders

A living shoulder rises with the arm. In these clips the shoulder bone hardly does. So there is an extra set beside the old one: in the preview it stands last, under "Shoulders lifted", and each name ends in "lifted". `of` names the entry it was made from. The old clips and poses are unchanged and stay the ones that the checks play unless told otherwise. A pose in which nothing was missing, such as `stand`, has no lifted one.

**What was changed in the CC0 files**: the `_lifted.vrma` files are the clips above with new keys for both shoulder bones and both upper arms, 30 a second and at the old keys; everything else in them is as it was. They are CC0 as well. The arm points where it did and keeps its roll. As its root moves, a hand ends up to 4 cm from where it was, and the distance between the hands changes by up to 3 cm. `python3 check/lift.py set` makes the set anew, `python3 check/lift.py in.vrma out.vrma` lifts a clip of your own.

**How far** is a choice made by eye beside photographs of people, not a measured law: nothing until the arm is 30 degrees above hanging, 9 degrees of lift with the arm level, 19 at 124, 35 at 168, 40 straight up; and forward by a fifth of the angle that the arm points forward.

### For makers of players

Skin on the shoulder bone (`bare_shoulder` in `parts.json`) moves only if something turns that bone. If your motions never lift it, do the same in the player, after the motion and before the constraints and springs:

1. Take the upper arm's direction `d` in the space of the bone above the shoulder. `rise` is its angle above hanging (0 hanging, 90 level, 180 up); `ahead` its angle forward of straight out to the side, 0 to 120, and 0 behind the back.
2. The shoulder bone should stand `40 * (max(rise - 30, 0) / 150) ^ 1.6` degrees up and `0.2 * ahead * (length of d's level part)` degrees forward. Turn it only by what it lacks: `S' = R * S`.
3. Turn the upper arm back by as much, so that it points where it did: `U' = inverse(S') * S * U`.

`lifted()` in [check/lift.py](../check/lift.py) is this in full. Do not apply it to the lifted clips: where a shoulder was turned back it would add a few degrees more.
