# Test motions

The `.vrma` files are clips of the Universal Animation Library [1](https://quaternius.com/packs/universalanimationlibrary.html) (`ual1_`) and [2](https://quaternius.com/packs/universalanimationlibrary2.html) (`ual2_`) by [Quaternius](https://quaternius.com), converted to VRM Animation. They are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): free for any use, credit not required, given with thanks.

`motions.json` names what the checks play, and the preview besides the pose as drawn, which needs no file. One entry may join several files. `seconds` plays only that much of a file, holding its last pose when it is shorter; `travel` moves the character forward at the pace of its feet.

`poses.json` holds the poses that test the joints, made here and free under the same terms as the rest of this repo. `turns` gives each bone its turns in degrees, the first done first, about the axes of the T-pose: x to the character's left, y up, z forward. That is how three-vrm turns its normalized bones, so a player can use them as they are. Part of the way into a pose, each turn has that part of its own degrees, counted from the turn about the same axis in `stand`; one that only `stand` has comes first and fades out. `look` names the joints that a pose tests.
