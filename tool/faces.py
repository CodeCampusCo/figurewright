"""The expressions a character starts with, for a man or a woman; its base.py may change any of them: REST, E_ = faces(folder, mouth=27, eye=33)."""
import json, os

# Lengths belong to a face whose resting mouth is 51 from its middle to a corner and whose eyes are 44 high; faces() scales them.
# lid: how far closed; arch: the closed line's sag (+) or arch (-); wide: the opening's growth; low: the lower lid pushed up; brow: up, inner end up; cheek: 0..1, pushed up by a smile; blush: 0..1; jaw: dropped. The rest is the mouth's (mouth.py)
EYE = {"arch", "wide", "low", "brow", "inner"}; MOUTH = {"half", "corner", "open", "teeth", "bite", "jaw"}
SPEECH = {"blink": dict(lid=1, arch=8)}
FACES = {
    # broad: the corners go up, the lips part wide
    "man": (dict(half=51, corner=13, tick=1), {
        "relaxed": dict(half=54, corner=16, dimple=.5, cheek=.3, low=3, brow=2),
        "happy": dict(half=52, corner=12, open=43, flat=2.4, deep=2.5, sharp=.6, rise=.22, teeth=11, dimple=.8, cheek=1, lid=1, arch=-13, brow=8, jaw=14),
        "sad": dict(lid=.2, corner=-9, half=38, inner=13, brow=-2), "surprised": dict(wide=4, brow=14, corner=0, half=20, open=32, round=1, jaw=9), "angry": dict(lid=.18, corner=-6, half=42, inner=-13, brow=-7),
        "aa": dict(open=30, half=42, corner=6, teeth=7, jaw=9), "oh": dict(open=26, half=24, corner=0, round=1, jaw=7), "ou": dict(open=14, half=15, corner=0, round=1, jaw=2),
        "grin": dict(half=57, corner=15, open=23, flat=2.6, deep=3.2, sharp=.6, teeth=11, bite=10, tongue=0, dimple=1, cheek=1, low=8, brow=4, jaw=2),
        "warm": dict(half=59, corner=20, flat=2.3, dimple=1, cheek=1, low=9, brow=3),
        "lopsided": dict(half=50, corner=11, open=15, flat=2.4, skew=.6, teeth=9, tongue=0, dimple=1, cheek=.6, low=5, brow=4)}),
    # soft: the corners stay level and go outwards, the upper lip is nearly straight, the lower one and the eyes do the smiling
    "woman": (dict(half=45, corner=4, tick=0), {
        "relaxed": dict(half=49, corner=5.5, cheek=.3, low=2, brow=2),
        "happy": dict(half=48, corner=2.5, open=33, flat=2, deep=2, sharp=.62, rise=.12, teeth=8, cheek=1, blush=1, lid=1, arch=-12, brow=6, jaw=7),
        "sad": dict(lid=.2, corner=-5, half=34, inner=9, brow=-1), "surprised": dict(wide=4, brow=9, corner=0, half=17, open=26, round=1, jaw=7), "angry": dict(lid=.16, corner=-4, half=36, inner=-9, brow=-4),
        "aa": dict(open=26, half=37, corner=2, teeth=5, jaw=7), "oh": dict(open=23, half=21, corner=0, round=1, jaw=6), "ou": dict(open=12, half=13, corner=0, round=1, jaw=2),
        "grin": dict(half=52, corner=3, open=17, flat=2, deep=2.1, sharp=.7, rise=.1, teeth=12, tongue=0, cheek=.8, low=5, brow=3, jaw=2),
        "warm": dict(half=50, corner=7, flat=2, cheek=.8, blush=.6, lid=.22, low=5, brow=2),
        "shy": dict(half=36, corner=4.5, skew=.35, cheek=.6, blush=1, lid=.3, inner=6)})}

def faces(folder, mouth, eye):
    """The set that the character's sheet.json names under "faces" ("man" or "woman"), and the other one under names like "man/happy", for trying in the preview.
    mouth: the resting mouth's half width as a man of FACES would have it (a woman's comes out narrower); eye: the eyes' height; both in the character's own units."""
    size = lambda s: {k: v * (mouth / 51 if k in MOUTH else eye / 44 if k in EYE else 1) for k, v in s.items()}; own = json.load(open(os.path.join(folder, "sheet.json")))["faces"]; other = next(k for k in FACES if k != own)
    rest, made = FACES[own]; rest2, made2 = FACES[other]
    return size(rest), {**{n: size(s) for n, s in {**made, **SPEECH}.items()}, **{f"{other}/{n}": size({**rest2, **s}) for n, s in {"rest": {}, **made2}.items()}}
