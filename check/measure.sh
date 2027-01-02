#!/bin/bash
# measure.sh character [sunk|through|swing|stretch] [motion,motion]: measures what characters/<character>/checks.json lists, a few pages at a time.
. "$(dirname "$0")/browser.sh"; C="$HERE/../characters/$WHO/checks.json"; T=$(mktemp -d); trap 'rm -r "$T"' EXIT; M=${3:-stand,walk,walk-forward,jog,run,dance,jump-plain,jump,crouch,sit,bend,arms-up,swing,twist}; i=100 bad=0 all=()
python3 -I -c 'import json,sys
for k,L in json.load(open(sys.argv[1])).items():
    if sys.argv[2] in ("",k): [print(k,s["name"],json.dumps(s),sep="\t") for s in L]' "$C" "$2" > "$T/list" || exit 1
while IFS=$'\t' read -r kind name spec; do i=$((i+1)); (echo "== $kind: $name"; page "preview/?bare&character=$1" "const m=await import('/check/measure.js');return Object.entries(await m.$kind($spec,'$M'.split(','))).map(x=>x.join(': ')).join('\n')") > "$T/$i" & all+=($!); while [ "$(jobs -rp | wc -l)" -ge 4 ]; do sleep .2; done
done < "$T/list"; for p in "${all[@]}"; do wait "$p" || bad=1; done; [ "$i" -gt 100 ] && cat "$T"/1* || echo "checks.json lists nothing of that kind."; exit $bad
