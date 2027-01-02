"""The pictures on the page's outfit buttons: draws each outfit that is built, from its finished file, and writes them all into out/outfits.json, {outfit, "" for the first: {"build": the first 8 digits of the file's hash, "picture": a PNG as data address}}. An outfit whose file is still the same keeps its picture. tool/build.sh runs it where there is more than one outfit. Needs numpy, no graphics card.

    blender -b --factory-startup --python tool/outfits.py -- characters/<character>"""
import base64, hashlib, json, os, sys, tempfile
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../check"))
import look, pose
from look import draw

ARMS, YAW = 55, 25      # degrees: the arms this far down, so that sleeves and waist both show; seen from a little to the figure's left
HIGH, WIDE = 300, 200      # pixels, at least two for each point of the button


def picture(file):
    """From the neck to the floor; the bones are the same in all outfits, and so is the scale."""
    vrm = look.Vrm(file)
    bones = {k: b["node"] for k, b in vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"].items()}
    def down(side): c, s = np.cos(np.radians(ARMS)), side * np.sin(np.radians(ARMS)); return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    stood = pose.stand(vrm, {"leftUpperArm": down(1), "rightUpperArm": down(-1)})
    top = stood[bones["neck"]][1, 3] * 1.03
    centre = [0, -top / 2, -stood[bones["hips"]][2, 3]]
    a = vrm.picture({}, YAW, centre, top * 1.04, HIGH, stood=stood)[:, (HIGH - WIDE) // 2:(HIGH + WIDE) // 2]
    with tempfile.TemporaryDirectory() as t:
        draw.save(a, os.path.join(t, "a.png")); return "data:image/png;base64," + base64.b64encode(open(os.path.join(t, "a.png"), "rb").read()).decode()


if __name__ == "__main__":
    home = os.path.abspath(sys.argv[-1]); out = os.path.join(home, "out"); name = os.path.basename(home); listed = os.path.join(out, "outfits.json")
    draw.LIGHT = np.array([-.12, -.35, .93])
    was, now = json.load(open(listed)) if os.path.exists(listed) else {}, {}
    for outfit in ["", *sorted(f[:-5] for f in os.listdir(os.path.join(home, "outfits")) if f.endswith(".json"))]:
        file = os.path.join(out, outfit, name + ".vrm")
        if not os.path.exists(file): continue
        build = hashlib.sha256(open(file, "rb").read()).hexdigest()[:8]
        try: now[outfit] = was[outfit] if was.get(outfit, {}).get("build") == build else {"build": build, "picture": picture(file)}
        except Exception as e: print(f"NO PICTURE of {outfit or 'the first outfit'}: {type(e).__name__} {e}")      # a build does not fail for it
    with open(listed + ".new", "w") as f: json.dump(now, f)
    os.replace(listed + ".new", listed)
