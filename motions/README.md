# Test motions

The `ual` files are clips of the Universal Animation Library [1](https://quaternius.com/packs/universalanimationlibrary.html) (`ual1_`) and [2](https://quaternius.com/packs/universalanimationlibrary2.html) (`ual2_`) by [Quaternius](https://quaternius.com), converted to VRM Animation. They are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): free for any use, credit not required, given with thanks.

**Not CC0: the `cmu_` files**, from the [Carnegie Mellon University Motion Capture Database](http://mocap.cs.cmu.edu/). They were taken from the BVH conversion by Bruce Hahne, who places "no additional restrictions" on it, and put onto the skeleton of the other clips. The arms were opened, because the people captured have wider shoulders for the length of their legs than our figures, whose hands passed into the body. One setting for each clip, tried on four different figures:

- `cmu_13_41` is a piece of motion 13_41, a jump. Arms: 10 degrees where they hang, fading out until they are level, and up to 9 more in the crouch.
- `cmu_02_03` is one stride of motion 02_03, a run, made into a loop, with the feet held to the floor and the head levelled. Arms: 16 degrees, forearm and hand 12 more.

The database says of its data:

> The motion capture data may be copied, modified, or redistributed without permission.

> This data is free for use in research projects. You may include this data in commercially-sold products, but you may not resell this data directly, even in converted form.

So these files and their lifted versions may be passed on and built into what you sell, but not sold themselves. Of those who publish results the database asks, without demanding it:

> If you publish results obtained using this data, we would appreciate it if you would send the citation to your published paper to jkh+mocap@cs.cmu.edu, and also would add this text to your acknowledgments section: The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

`motions.json` names what the checks play, and the preview besides three held poses, which need no file: as drawn, and with the arms up, slanting and overhead. What has a `group` has a button there, under that name; the button plays its version with lifted shoulders, if there is one. The rest still opens by its `id` in the address: `motion=swing`. One entry may join several files. `seconds` plays only that much of a file, holding its last pose when it is shorter; `travel` moves the character forward at the pace of its feet. Walking has two buttons, `walk-forward` and `walk` on the spot. The button "Run" plays `jog`; `run` on the spot and `run-forward` are faster and there for the checks. The button "Jump" plays `jump-plain`; `jump` is an older one of three clips.

## Your own

Put `.vrma` files of your own in `local/motions/`, which git ignores, with a `motions.json` in the same format. The preview shows them in their own groups, and while one plays its `credit`, if it has one, as a link to where it comes from:

```json
[{"id": "wave", "name": "Wave", "group": "Mine", "files": [{"file": "wave"}], "credit": {"text": "Made by ...", "link": "https://..."}}]
```

`file` is the name without `.vrma`. Give each an `id` that is not in `motions/motions.json`, nor `t-pose`, `arms-slanting` or `arms-overhead`, and that does not begin with `pose*`: one that is taken is left out. The checks play them only when you name them. Mind the terms of a clip: many may be used but not handed on, so keep them out of the repo and of any page that you publish.

`poses.json` holds the poses that test the joints, made here and under the [MIT licence](../LICENSE) of this repo. `turns` gives each bone its turns in degrees, the first done first, about the axes of the T-pose: x to the character's left, y up, z forward. That is how three-vrm turns its normalized bones, so a player can use them as they are. Part of the way into a pose, each turn has that part of its own degrees, counted from the turn about the same axis in `stand`; one that only `stand` has comes first and fades out. `look` names the joints that a pose tests.

## With lifted shoulders

A living shoulder rises with the arm. In these clips the shoulder bone hardly does. So there is an extra set beside the old one: each `id` ends in `-lifted`, and the buttons of the preview play it. `of` names the entry it was made from. The old clips and poses are unchanged and stay the ones that the checks play unless told otherwise. A pose in which nothing was missing, such as `stand`, has no lifted one.

**What was changed**: the `_lifted.vrma` files are the clips above with new keys for both shoulder bones and both upper arms, 30 a second and at the old keys; everything else in them is as it was. Each has the terms of the clip it was made from. The arm points where it did and keeps its roll. As its root moves, a hand ends up to 4 cm from where it was, and the distance between the hands changes by up to 3 cm. `python3 check/lift.py set` makes the set anew, `python3 check/lift.py in.vrma out.vrma` lifts a clip of your own.

**How far** is a choice made by eye beside photographs of people, not a measured law: nothing until the arm is 30 degrees above hanging, 9 degrees of lift with the arm level, 19 at 124, 35 at 168, 40 straight up; and forward by a fifth of the angle that the arm points forward.

### For makers of players

A motion tells how high the hips are as a share of their height in the T-pose. On thick soles a part of that height is no leg, and the soles sink into the floor as soon as the figure crouches. Such a file has that part, in metres, as `extras.lift` on the node of its hips. Take it off before the share is taken, and put it back on: the hips go to `share * (height - lift)`, and `lift` is added to y. Without `lift` all stays as it is.

What is left comes from the motion: in some the hips go lower than the legs allow, on any figure and on the one they were made for. Then mend the motion, not the figure; holding each foot to the floor would spoil jumps and raised heels.

Apply `VRMC_node_constraint`, a part of VRM 1.0, after the motion and before the springs: the joints in the arms hang on it, as `roll`, and with `elbow` in `parts.json` also as `rotation`; so do the chains of a skirt with `shares`. Not every program does: there such a skirt hangs from the hips, with only its springs and what pushes them.

A garment that hangs on the arms by `joints` of its own needs `aim` as well. Work out an aim after what carries the joint and what carries its source, since it is told in the world: three-vrm does. Without `aim` such a joint stays as in the T-pose on what carries it: a jacket slipped off the shoulders stands out to the sides while the arms come down through it.

Work out a spring that begins below a joint of another spring after that one: a tail of cloth over a skirt hangs so. `VRMC_springBone` allows it and leaves the order between two such springs open. Only three-vrm was tried.

Skin on the shoulder bone (`bare_shoulder`, `"shoulder": "fan"` and `bust` in `parts.json`) moves only if something turns that bone. If your motions never lift it, do the same in the player, after the motion and before the constraints and springs:

1. `S` and `U` are the turns of shoulder and upper arm away from the T-pose, about its axes (x to the character's left, y up, z forward), as three-vrm's normalized bones have them; all angles are in degrees in the space of the bone above the shoulder. The arm points along `d = S * U * x`, the shoulder bone along `v = S * x`, with -x on the right side. For each, `up` is its angle above level, and `ahead` its angle forward of straight out to its side, negative towards the back, up to 180 on the other side of the body.
2. Wanted are `40 * (max(up of d + 60, 0) / 150) ^ 1.6` degrees up and `0.2 * a * (length of d's level part)` forward, where `a` is the least of `ahead` of `d`, 120 and `4 * (180 - ahead)`, and never below 0. Take off what the shoulder has already, `up` and `ahead` of `v`, but take off nothing where these are negative: a lowered or drawn back shoulder is raised by the whole amount from where it is. What is left, never below 0, is `rise` and `come`.
3. On the left side `S' = Y(-(b + come)) * Z(rise) * Y(b) * S`, where `b` is `ahead` of `v`, and `Y` and `Z` turn about y and z; the rightmost is done first. So the bone is turned back to its side, raised, and brought forward. On the right side all three angles change sign.
4. Turn the upper arm back by as much, so that it points where it did: `U' = inverse(S') * S * U`.

`lifted()` in [check/lift.py](../check/lift.py) is this in full. Do not apply it to the lifted clips: where a shoulder was turned back it would add a few degrees more.
