#!/bin/bash
# through.sh character: does skin show where clothes should cover it, in any motion, from any side? Prints the worst places and pictures them.
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; [ -s "$HERE/../characters/$1/out/$1.vrm" ] || { echo "FAILED: no built character called '$1'"; exit 1; }; N=4; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
one(){ local s="fw-$$-$1"; ab(){ agent-browser --session "$s" "$@"; }; ab open "$SITE/preview/?bare&character=$2" > /dev/null 2>&1; ab wait --fn 'window.ready === true' > /dev/null 2>&1
  ab eval "import('/check/through.js').then(() => through({part: $1, parts: $N})).then(r => window.said = r, e => window.said = {error: String(e.stack)}); 1" > /dev/null 2>&1
  for _ in 1 2 3 4 5 6; do ab wait --fn 'window.said !== undefined' > /dev/null 2>&1 && break; done; ab eval 'JSON.stringify(window.said ?? {error: "no answer in time"})' > "$T/$1.json" 2>&1; ab close > /dev/null 2>&1; }
for ((i = 0; i < N; i++)); do one $i "$1" & done; wait
python3 -I - "$T"/*.json <<'E' || exit 1
import json, sys
R = [json.loads(json.loads(open(f).read())) for f in sys.argv[1:]]; bad = [r["error"] for r in R if "error" in r]
if bad: sys.exit("FAILED " + bad[0])
if not R[0]["marked"]: sys.exit("FAILED: no skin counts as covered, so nothing was looked at")
F = sorted((f for r in R for f in r["found"]), key=lambda f: -f["n"]); by = {}
for f in F: by[f["m"]] = by.get(f["m"], 0) + f["n"]
print("THROUGH", sum(by.values()), "pixels in", len(F), "of", sum(r["looked"] for r in R), "pictures;", R[0]["marked"], "of", R[0]["of"], "skin points are covered"); print(" ", by)
for f in F[:12]: print("  {m} {t} s, yaw {yaw}, pitch {pitch}: {n} px about {x}, {y} of the picture".format(**f))
E
W=$(python3 -I -c 'import json, sys
F = sorted((f for p in sys.argv[1:] for f in json.loads(json.loads(open(p).read()))["found"]), key=lambda f: -f["n"]); seen, out = {}, []
for f in F:
    if seen.get(f["m"], 0) < 2: seen[f["m"]] = seen.get(f["m"], 0) + 1; out.append([f["m"], f["t"], "body", f["yaw"], f["pitch"]])
print(json.dumps(out[:18]))' "$T"/*.json); [ "$W" = "[]" ] && exit
P="$HERE/out/$1-through.png"; r=$(page "preview/?bare&character=$1" "await import('/check/through.js'); await through({part: -1}); await import('/check/sheet.js'); stage.show = () => {}; await sheet({cols: 6, size: [420, 700], shots: $W}); return 'ok'" "$P"); [ "$r" = ok ] || { echo "FAILED picture: $r"; exit 1; }; echo "check/out/$1-through.png: the two worst moments of each motion, covered skin in red"
