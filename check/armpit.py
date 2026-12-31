"""Does the inner side of a lowered arm keep its shape? On a made-up shoulder whose arm turns down by 70 degrees.

    blender -b --factory-startup --python-exit-code 1 --python check/armpit.py

Follows the underside of the arm outwards, from as far from the joint as the pit is deep (nearer, the lowered arm hides it), and prints how deep it is drawn into the arm, beside an arm that turns as one piece.
Ends with 1 when "armpit_under" leaves a bite of BITE or more, when the wide passage without it shows none (a control that the check still sees the bite), when the setting changes a place above the joint, or when it changes anything while it is as wide as "armpit"."""
import math
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tool"))
import weights

BITE = 15      # mm, chosen
DEEP = .06      # how far the pit lies under the joint
WIDE = [.12, .2, .17]      # a passage that a raised arm needed
BONES = {"hips": (None, (0, 0, .85)), "spine": ("hips", (0, 0, .95)), "chest": ("spine", (0, 0, 1.06)), "neck": ("chest", (0, 0, 1.29)), "head": ("neck", (0, 0, 1.335))}
for side, far in (("left", 1), ("right", -1)):
    for name, above, at in (("UpperArm", "chest", (.12, 0, 1.24)), ("LowerArm", "UpperArm", (.34, 0, 1.24)), ("Hand", "LowerArm", (.54, 0, 1.24)),
                            ("UpperLeg", "hips", (.08, 0, .85)), ("LowerLeg", "UpperLeg", (.08, 0, .45)), ("Foot", "LowerLeg", (.08, 0, .08))):
        BONES[side + name] = (above if above in BONES else side + above, (at[0] * far, at[1], at[2]))
BONES = {k: (p, Vector(v)) for k, (p, v) in BONES.items()}
JOINT = BONES["leftUpperArm"][1]


def shares(S): return weights.field(S, BONES, 1)[0]("Body")


def bite(S):
    f, turn, deep = shares(S), Matrix.Rotation(math.radians(70), 3, "Y"), []
    for x in np.arange(DEEP, .2, .005):
        p = Vector((x, 0, -DEEP))
        arm = sum(w for b, w in f(JOINT + p).items() if b in ("leftUpperArm", "leftLowerArm", "leftHand"))
        deep.append((turn.inverted() @ (turn @ p * arm + p * (1 - arm)) - p).z)
    return 1000 * max(deep)


def main():
    wide, both, same = {"armpit": WIDE}, {"armpit": WIDE, "armpit_under": DEEP}, {"armpit": WIDE, "armpit_under": WIDE[0]}
    a, b = bite(wide), bite(both)
    places = [Vector((x, 0, z)) for x in np.arange(-.3, .31, .02) for z in np.arange(.8, 1.32, .02)]
    f, g, h = shares(wide), shares(both), shares(same)
    results = [(a >= BITE, f"without the setting the arm is bitten {a:.0f} mm deep, as it should be seen"),
               (b < BITE, f"with it {b:.0f} mm"),
               (all(f(p) == g(p) for p in places if p.z >= JOINT.z), "at the joint's height and above nothing changes"),
               (any(f(p) != g(p) for p in places), "below it something does"),
               (all(f(p) == h(p) for p in places), "as wide as the rest it changes nothing")]
    for good, text in results: print("OK" if good else "WRONG", text)
    sys.exit(not all(good for good, _ in results))


main()
