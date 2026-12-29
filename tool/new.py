"""Starts a character: makes its folder and moves the drawings in. python3 tool/new.py <name> <man|woman> <height in metres> drawing [drawing ...]"""
import json, os, re, shutil, sys

if len(sys.argv) < 5 or sys.argv[2] not in ("man", "woman"): sys.exit(__doc__)
name, whose, height, drawings = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4:]; root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "characters"); home = os.path.join(root, name)
if not re.fullmatch(r"[a-z][a-z0-9-]*", name): sys.exit("The name is a folder's: small letters, digits and dashes.")
if os.path.exists(home): sys.exit(f"characters/{name} is there already.")
kinds = {b"\x89PNG": ".png", b"\xff\xd8\xff": ".jpg"}; found = []
for d in drawings:
    kind = next((k for m, k in kinds.items() if open(d, "rb").read(4).startswith(m)), None)
    if not kind: sys.exit(f"{d} is neither PNG nor JPEG.")
    found.append((d, re.sub(r"[^A-Za-z0-9_-]+", "-", os.path.splitext(os.path.basename(d))[0]) + kind))
if not found or len({f for _, f in found}) < len(found): sys.exit("Give at least one drawing, each with a name of its own.")
os.makedirs(os.path.join(home, "sheets")); [shutil.move(d, os.path.join(home, "sheets", f)) for d, f in found]
like = json.load(open(os.path.join(root, "woman", "parts.json")))
layers = {"upper": ["Upper wear", "^(upper|line_upper)"], "lower": ["Lower wear", "^(lower|line_lower)"], "feet": ["Footwear", "^shoe"], "hair": ["Hair", "^hair"], "body": ["Body", "^(skin|underlayer)"], "face": ["Face", "."]}
parts = {"name": name.capitalize(), "authors": [], "source": ["out/dummy.glb"], **{k: like[k] for k in ("keep", "face", "edge", "unlit", "outline", "digits", "legs", "whole")}, "body": "^(Upper|Hand_)", "layers": layers, "expressions": "all"}
save = lambda file, what: open(os.path.join(home, file), "w").write(json.dumps(what, indent=1, ensure_ascii=False) + "\n")
save("parts.json", parts); save("checks.json", {}); save("sheet.json", {"faces": whose, "height": height, "views": {v: {"image": found[0][1], "box": None, "points": {}} for v in ("front", "side")}})
index = os.path.join(root, "index.json"); names = json.load(open(index)); open(index, "w").write(json.dumps(names + [name]) + "\n")
print(f"characters/{name} is ready: sheets/ holds {', '.join(f for _, f in found)}. Next: the views and points in sheet.json.")
