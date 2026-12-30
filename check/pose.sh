#!/bin/bash
# pose.sh character: does check/pose.py put every bone where the preview has it, in every test motion? OK or OFF lines, exit 1 when one is off. PYTHON names a python with numpy.
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; R="$HERE/out/$1-places.json"
page "preview/?bare&character=$1" "const out = {}; for (const m of stage.motions) { await stage.play(m.id, {fresh: true}); out[m.id] = [0.07, 0.31, 0.52, 0.78, 0.97].map(k => { const t = k * stage.clip.duration; stage.seek(t); stage.vrm.scene.updateMatrixWorld(true); return [t, Object.fromEntries(Object.keys(stage.vrm.humanoid.humanBones).map(b => [b, stage.vrm.humanoid.getRawBoneNode(b).matrixWorld.toArray()]))]; }); } return JSON.stringify(out)" > "$R"
grep -q '^{' "$R" || { cat "$R"; exit 1; }; "${PYTHON:-python3}" "$HERE/pose.py" "$HERE/../characters/$1/out/$1.vrm" "$R"
