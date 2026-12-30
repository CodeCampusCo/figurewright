#!/bin/bash
# apart.sh character [file, <character>-release] [moments in each motion, 7]: does characters/<character>/out/<file>.vrm look the same as the whole character (<character>-whole when "under" in parts.json left skin out, else <character>), to the pixel, in all motions, from all round and close into collar, cuffs and hems? Prints where it does not.
. "$(dirname "$0")/browser.sh"; F=${2:-$1-release}; W=$1; [ -s "$HERE/../characters/$1/out/$1-whole.vrm" ] && W=$1-whole; for f in "$W" "$F"; do [ -s "$HERE/../characters/$1/out/$f.vrm" ] || { echo "FAILED: no file out/$f.vrm of '$1'"; exit 1; }; done; N=4; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
one(){ local s="fw-$$-$1"; ab(){ agent-browser --session "$s" "$@"; }; ab open "$SITE/preview/?bare&character=$2" > /dev/null 2>&1; ab wait --fn 'window.ready === true' > /dev/null 2>&1
  ab eval "import('/check/apart.js').then(() => apart({part: $1, parts: $N, second: '$3', times: $4, whole: '$W'})).then(r => window.said = r, e => window.said = {error: String(e.stack)}); 1" > /dev/null 2>&1
  for _ in 1 2 3 4 5 6 7 8; do ab wait --fn 'window.said !== undefined' > /dev/null 2>&1 && break; done; ab eval 'JSON.stringify(window.said ?? {error: "no answer in time"})' > "$T/$1.json" 2>&1; ab close > /dev/null 2>&1; }
for ((i = 0; i < N; i++)); do one $i "$1" "$F" "${3:-7}" & done; wait
python3 -I - "$T"/*.json <<'P'
import json, sys
R = [json.loads(json.loads(open(f).read())) for f in sys.argv[1:]]; bad = [r["error"] for r in R if "error" in r]
if bad: sys.exit("FAILED " + bad[0])
F = sorted((f for r in R for f in r["found"]), key=lambda f: -f["n"]); print("APART", sum(f["n"] for f in F), "pixels in", len(F), "of", sum(r["looked"] for r in R), "pictures; besides,", sum(r["through"] for r in R), "where the whole shows the body through the clothes")
for f in F[:12]: print("  {m} {t} s, {from}: {n} px about {x}, {y} of the picture, by up to {big} of 255".format(**f))
sys.exit(bool(F))
P
