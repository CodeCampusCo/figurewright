#!/bin/bash
# build.sh character [part ...]: makes those parts (all when none is named) side by side, those in "after" once what they rest on is there,
# then puts characters/<character>/out/<character>.vrm together: whatever parts.json lists, so a character can be looked at before it is whole. A part without a script of its own comes from tool/. characters/<character>/cover.png, if it is there, goes into the file as its cover. BLENDER names another Blender than the one on PATH.
T=$(cd "$(dirname "$0")" && pwd); N=$1; shift; cd "$T/../characters/$N" || exit 1; B="${BLENDER:-blender} -b --factory-startup --python-exit-code 1"; mkdir -p out
command -v "${BLENDER:-blender}" > /dev/null || { echo "Blender is not on PATH: install it, or set BLENDER"; exit 1; }
[ ! -f cover.png ] || python3 -I "$T/cover.py" cover.png || exit 1
P=${*:-$(python3 -I -c "import json;print(*[p[4:-4] for p in json.load(open('parts.json'))['source']])")}
one(){ local s="$1.py"; [ -f "$s" ] || s="$T/$1.py"; rm -f "out/$1.glb"; $B --python-expr "import sys; sys.path[:0] = ['$PWD', '$T']" --python "$s" -- "$PWD/out/$1.glb" > "out/$1.log" 2>&1; grep -hE "^(INSIDE|DRAPE)" "out/$1.log"; [ -s "out/$1.glb" ] || { grep -A12 -E "Traceback|Error" "out/$1.log"; echo "FAILED $1"; }; }
L=$(python3 -I -c "import json;print(*[' '.join(w) for w in json.load(open('parts.json')).get('after', [])], sep='\n')")   # "after" in parts.json: parts that rest on others, one wave after another
for p in $P; do case " $(echo $L) " in *" $p "*) ;; *) one "$p" & ;; esac; done; wait
while read -r W; do for p in $W; do case " $P " in *" $p "*) one "$p" & ;; esac; done; wait; done <<< "$L"
for p in $P; do [ -s "out/$p.glb" ] || exit 1; done
rm -f "out/$N.vrm" "out/$N-release.vrm"; for f in "out/$N-"*.json; do rm -f "$f" "${f%.json}.glb"; done; E=0; $B --python "$T/assemble.py" -- "$PWD/parts.json" "$PWD/out/$N.vrm" > out/assemble.log 2>&1 || E=1; grep -A12 -E "Traceback|Error" out/assemble.log; grep -E "^(REPORT|LACKING|FIT |MOVES|WEIGHTS|TERMS|TRIM)" out/assemble.log; [ $E = 0 ] && [ -s "out/$N.vrm" ] || { echo "FAILED assemble: the reason is above, or in characters/$N/out/assemble.log"; exit 1; }
[ ! -f cover.png ] || for f in "out/$N.vrm" "out/$N-release.vrm"; do [ ! -s "$f" ] || python3 -I "$T/cover.py" "$f" cover.png || exit 1; done
for f in "out/$N.vrm" "out/$N-release.vrm" "out/$N-"*.glb; do [ ! -s "$f" ] || python3 -I "$T/../check/file.py" "$f" || exit 1; done
