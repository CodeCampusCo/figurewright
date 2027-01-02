"""The pictures on the page's outfit buttons: draws each outfit that is built, from its finished file, and writes them all into out/outfits.json, {outfit, "" for the first: {"build": the first 8 digits of the file's hash, "picture": a PNG as data address}}. One that check/file.py refuses is left out. An outfit whose file is still the same keeps its picture. tool/build.sh lists the same outfits in characters/index.json. It is run where there is more than one outfit. Needs numpy, no graphics card.

    blender -b --factory-startup --python tool/outfits.py -- characters/<character>"""
import base64, hashlib, json, os, re, subprocess, sys, tempfile
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../check"))
import look, pose
from look import draw

ARMS, YAW = 55, 25      # degrees: the arms this far down, so that sleeves and waist both show; seen from a little to the figure's left
HIGH, WIDE = 300, 200      # pixels, at least two for each point of the button


def picture(file, out):
    """From the neck to the floor, at the scale of the bare figure, which is the same in all outfits: thick soles leave less of the neck."""
    vrm = look.Vrm(file)
    bones = {k: b["node"] for k, b in vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"].items()}
    def down(side): c, s = np.cos(np.radians(ARMS)), side * np.sin(np.radians(ARMS)); return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    stood = pose.stand(vrm, {"leftUpperArm": down(1), "rightUpperArm": down(-1)})
    top = (stood[bones["neck"]][1, 3] - vrm.lift) * 1.05
    centre = [0, -top / 2, -stood[bones["hips"]][2, 3]]
    draw.save(vrm.picture({}, YAW, centre, top * 1.04, HIGH, stood=stood)[:, (HIGH - WIDE) // 2:(HIGH + WIDE) // 2], out)


def entry(outfit, file, last):
    """What the list says of a finished file, or None if check/file.py refuses it. The same bytes are hashed, checked and drawn."""
    b = open(file, "rb").read(); build = hashlib.sha256(b).hexdigest()[:8]
    if isinstance(last, dict) and last.get("build") == build: return last
    with tempfile.TemporaryDirectory() as t:
        copy, png = os.path.join(t, "a.vrm"), os.path.join(t, "a.png"); open(copy, "wb").write(b)
        if subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(look.__file__), "file.py"), copy], capture_output=True).returncode: return None
        try: picture(copy, png); return {"build": build, "picture": "data:image/png;base64," + base64.b64encode(open(png, "rb").read()).decode()}
        except Exception as e: print(f"NO PICTURE of {outfit or 'the first outfit'}: {type(e).__name__} {e}"); return {"build": build}      # a build does not fail for it


if __name__ == "__main__":
    home = os.path.abspath(sys.argv[-1]); out = os.path.join(home, "out"); name = os.path.basename(home); listed = os.path.join(out, "outfits.json"); new = f"{listed}.{os.getpid()}"
    draw.LIGHT = np.array([-.12, -.35, .93])
    try: was = dict(json.load(open(listed)))
    except (OSError, ValueError, TypeError): was = {}
    names = sorted(f[:-5] for f in os.listdir(os.path.join(home, "outfits")) if re.fullmatch(r"(?i)(?!(all|first)\.)[a-z0-9_-]+\.json", f, re.ASCII))      # as in tool/build.sh
    now = {o: entry(o, file, was.get(o)) for o in ["", *names] if os.path.exists(file := os.path.join(out, o, name + ".vrm"))}
    with open(new, "w") as f: json.dump({o: e for o, e in now.items() if e}, f)
    os.replace(new, listed)
