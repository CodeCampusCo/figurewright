#!/bin/bash
# pieces.sh character: do pieces of the clothes that lie on each other at rest cut into each other in any motion? Prints which, how much, and where at worst.
. "$(dirname "$0")/browser.sh"; [ -s "$HERE/../characters/$1/out/$1.vrm" ] || { echo "FAILED: no built character called '$1'"; exit 1; }; N=4; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
one(){ local s="fw-$$-$1"; ab(){ agent-browser --session "$s" "$@"; }; ab open "$SITE/preview/?bare&character=$2" > /dev/null 2>&1; ab wait --fn 'window.ready === true' > /dev/null 2>&1
  ab eval "import('/check/pieces.js').then(() => pieces({part: $1, parts: $N})).then(r => window.said = r, e => window.said = {error: String(e.stack)}); 1" > /dev/null 2>&1
  for _ in 1 2 3 4 5 6; do ab wait --fn 'window.said !== undefined' > /dev/null 2>&1 && break; done; ab eval 'JSON.stringify(window.said ?? {error: "no answer in time"})' > "$T/$1.json" 2>&1; ab close > /dev/null 2>&1; }
for ((i = 0; i < N; i++)); do one $i "$1" & done; wait
python3 -I - "$T"/*.json <<'P'
import json, sys
R = [json.loads(json.loads(open(f).read())) for f in sys.argv[1:]]; bad = [r["error"] for r in R if "error" in r]
if bad: sys.exit("FAILED " + bad[0])
looked = sum(r["looked"] for r in R); of = R[0]["of"]; by = {}
for f in (f for r in R for f in r["found"]):
    b = by.setdefault(f["key"], {"sum": 0, "worst": {"n": 0}}); b["sum"] += f["sum"]; b["worst"] = max(b["worst"], f["worst"], key=lambda w: w["n"])
print("PIECES", sum(b["sum"] for b in by.values()), "points cut in", looked, "moments;", sum(of.values()), "points lie against another piece at rest")
for k, b in sorted(by.items(), key=lambda x: -x[1]["sum"]): w = b["worst"]; print(f"  {k}: mean {100 * b['sum'] / looked / of[k]:.1f}% of {of[k]} points, worst {w['n']} in {w['m']} {w['t']} s, up to {1000 * w['deep']:.0f} mm at {w['at']}")
P
