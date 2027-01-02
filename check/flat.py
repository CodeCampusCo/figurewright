"""Does a flat piece that takes no light and has no outline keep one point where its faces meet, does one whose normals are seen keep its normals, and do parts leave each other's colours alone? Puts a made-up figure together with tool/assemble.py.

    blender -b --factory-startup --python-exit-code 1 --python check/flat.py

OK or FAULT for each question; with a fault it ends with 1."""
import json, os, subprocess, sys, tempfile
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pose

SIDE = 6      # points along each side of a flat piece
SHADE = .5      # of the skin, as displayed: half of its light
SPEC = {"name": "Made up", "authors": ["figurewright"], "source": ["one.glb", "two.glb"], "keep": ".", "face": ".", "edge": [[".", 0]], "unlit": "^(mark|drawn|gap)$", "outline": [["^(drawn|skin)$", .001], [".", 0]], "layers": {},
        "bones": {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, 1.15, 0]], "neck": ["chest", [0, 1.35, 0]], "head": ["neck", [0, 1.42, 0]],
                  "leftUpperLeg": ["hips", [.08, .9, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]],
                  "leftUpperArm": ["chest", [.16, 1.3, 0]], "leftLowerArm": ["leftUpperArm", [.4, 1.3, 0]], "leftHand": ["leftLowerArm", [.62, 1.3, 0]]}}


def part(file, pieces):
    """A part's file with flat pieces on a slant, each with a shape. pieces: material -> its own properties."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n, (name, own) in enumerate(pieces.items()):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(.02 * i + .2 * n, -.007 * i - .003 * j, 1.5 + .02 * j) for j in range(SIDE) for i in range(SIDE)], [], [(k, k + 1, k + SIDE + 1, k + SIDE) for j in range(SIDE - 1) for i in range(SIDE - 1) for k in [j * SIDE + i]])
        mesh.shade_smooth()
        mesh.materials.append(bpy.data.materials.new(name))
        if name == "gap":      # a slot without a material, which some faces have
            mesh.materials.append(None)
            for f in mesh.polygons[:SIDE]: f.material_index = 1
        for k, v in own.items(): mesh.materials[0][k] = v
        o = bpy.data.objects.new(name.title(), mesh)
        bpy.context.collection.objects.link(o)
        o.shape_key_add(name="Basis")
        for p in o.shape_key_add(name="up").data: p.co.z += .01 * p.co.x ** 2
    bpy.ops.export_scene.gltf(filepath=file, export_format="GLB", export_extras=True)


with tempfile.TemporaryDirectory() as home:
    part(os.path.join(home, "one.glb"), {"mark": {}, "drawn": {}, "gap": {}, "cloth": {}, "skin": {"light": [1., 1., 1.], "shade": [SHADE] * 3}, "scarf": {"deep": .002}})
    part(os.path.join(home, "two.glb"), {"skin": {}, "scarf": {"light": [1., 1., 1.], "shade": [SHADE] * 3}})
    json.dump(SPEC, open(os.path.join(home, "parts.json"), "w"))
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", os.path.join(home, "parts.json"), os.path.join(home, "made-up.vrm")], capture_output=True, text=True)
    if r.returncode: sys.exit("FAULT the figure does not go together: " + (r.stdout + r.stderr)[-1500:])
    vrm = pose.Glb(os.path.join(home, "made-up.vrm"))
made = {vrm.g["materials"][p["material"]]["name"] if "material" in p else None: p for m in vrm.g["meshes"] for p in m["primitives"]}
points = {name: len(vrm.table(p["attributes"]["POSITION"])) for name, p in made.items()}
def turned(name, by=np.eye(3)):
    """The most degrees between a normal, turned by a matrix first, and the face it stands on."""
    P, N, F = (vrm.table(i) for i in (made[name]["attributes"]["POSITION"], made[name]["attributes"]["NORMAL"], made[name]["indices"])); F = F.astype(int).reshape(-1, 3)
    out = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    return np.degrees(np.arccos(np.clip(((N[F] @ by) * (out / np.linalg.norm(out, axis=1, keepdims=True))[:, None]).sum(2), -1, 1))).max()
shade = {m["name"]: m["extensions"]["VRMC_materials_mtoon"]["shadeColorFactor"][0] / m["pbrMetallicRoughness"]["baseColorFactor"][0] for m in vrm.g["materials"]}
line = {m["name"]: m["extensions"]["VRMC_materials_mtoon"]["outlineWidthMode"] for m in vrm.g["materials"]}
bad = 0
for question, fault in (("a flat piece whose normals nobody sees keeps one point where faces meet", points["mark"] != SIDE ** 2 and f"{points['mark']} points, not {SIDE ** 2}"),
                        ("one in the light is seen not to", points["cloth"] == SIDE ** 2 and "it does too: this check sees nothing"),
                        ("one in the light, or with an outline, keeps its normals", max(turned("cloth"), turned("drawn")) > .1 and f"turned by {turned('cloth'):.1f} and {turned('drawn'):.1f} degrees"),
                        ("so does one that has no material in places", None not in made and "no such place is left: this check sees nothing" or max(turned("gap"), turned(None)) > .1 and f"turned by {turned('gap'):.1f} and {turned(None):.1f} degrees"),
                        ("all turned alike are seen", turned("cloth", pose.matrix(np.array([0, .1, 0, .995]))) < 5 and "not: this check sees nothing"),
                        ("a part without colours of its own leaves those of another", abs(shade["skin"] - ((SHADE + .055) / 1.055) ** 2.4) > 1e-3 and f"the skin's shade is {shade['skin']:.3f} of its light"),
                        ("of two parts that say something of a material the last one counts, as a whole", line["scarf"] != "none" and "a line is left of what the first one says")):
    bad += bool(fault)
    print("FAULT" if fault else "OK", question + (f": {fault}" if fault else ""))
sys.exit(bad > 0)
