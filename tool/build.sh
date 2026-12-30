#!/bin/bash
# build.sh character [part ...]: makes those parts (all when none is named) side by side, drops the cloth on the body, lays the hair over it,
# then puts characters/<character>/out/<character>.vrm together: whatever parts.json lists, so a character can be looked at before it is whole. A part without a script of its own comes from tool/. BLENDER names another Blender than the one on PATH.
T=$(cd "$(dirname "$0")" && pwd); N=$1; shift; cd "$T/../characters/$N" || exit 1; B="${BLENDER:-blender} -b --factory-startup --python-exit-code 1"; mkdir -p out
command -v "${BLENDER:-blender}" > /dev/null || { echo "Blender is not on PATH: install it, or set BLENDER"; exit 1; }
P=${*:-$(python3 -I -c "import json;print(*[p[4:-4] for p in json.load(open('parts.json'))['source']])")}
one(){ local o=${2:-$1} s="$1.py"; [ -f "$s" ] || s="$T/$1.py"; rm -f "out/$o.glb"; $B --python-expr "import sys; sys.path[:0] = ['$PWD', '$T']" --python "$s" -- "$PWD/out/$o.glb" > "out/$1.log" 2>&1; [ -s "out/$o.glb" ] || { grep -A12 -E "Traceback|Error" "out/$1.log"; echo "FAILED $1"; }; }
drop(){ rm -f "out/$1.glb"; $B --python drape.py -- "$1" "$PWD/out/$1.glb" > "out/$1-drape.log" 2>&1; grep -hE "INSIDE|DRAPE" "out/$1-drape.log"; [ -s "out/$1.glb" ] || { grep -A12 -E "Traceback|Error" "out/$1-drape.log"; echo "FAILED $1"; }; }
L=$(python3 -I -c "import json;print(*[' '.join(w) for w in json.load(open('parts.json')).get('after', [])], sep='\n')")   # "after" in parts.json: parts that rest on others, one wave after another
for p in $P; do case " $(echo $L) " in *" $p "*) continue ;; esac; case $p in skirt|hair) ;; blouse) one blouse blouse-cut & ;; *) one "$p" & ;; esac; done; wait
for p in $P; do case $p in skirt|blouse) drop "$p" & ;; esac; done; wait
while read -r W; do for p in $W; do case " $P " in *" $p "*) one "$p" & ;; esac; done; wait; done <<< "$L"
for p in $L; do case " $P " in *" $p "*) grep -hE "^(INSIDE|DRAPE)" "out/$p.log" ;; esac; done
case " $P " in *" hair "*) one hair ;; esac
for p in $P; do [ -s "out/$p.glb" ] || exit 1; done
rm -f "out/$N.vrm"; $B --python "$T/assemble.py" -- "$PWD/parts.json" "$PWD/out/$N.vrm" > out/assemble.log 2>&1; grep -A12 -E "Traceback|Error" out/assemble.log; grep -E "^(REPORT|LACKING|FIT |MOVES|TERMS)" out/assemble.log; [ -s "out/$N.vrm" ] && python3 -I "$T/../check/file.py" "out/$N.vrm"
