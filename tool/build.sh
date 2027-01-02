#!/bin/bash
# build.sh character[/outfit] [part ...]: makes those parts (all when none is named) side by side, those in "after" once what they rest on is there,
# then puts characters/<character>/out/<character>.vrm together: whatever parts.json lists, so a character can be looked at before it is whole. A part without a script of its own comes from tool/. characters/<character>/cover.png, if it is there, goes into the file as its cover. outfits/<outfit>.json holds what an outfit has other than parts.json; character/outfit builds that one into out/<outfit>/, with outfits/<outfit>.png as its cover, and character/all the first and every other, each part once. Where there are outfits, tool/outfits.py draws the pictures for the page. BLENDER names another Blender than the one on PATH.
T=$(cd "$(dirname "$0")" && pwd); IFS=/ read -r N O <<< "$1"; shift; cd "$T/../characters/$N" || exit 1; B="${BLENDER:-blender} -b --factory-startup --python-exit-code 1"
command -v "${BLENDER:-blender}" > /dev/null || { echo "Blender is not on PATH: install it, or set BLENDER"; exit 1; }
spec(){ python3 -I -c "import json,sys;S={k: v for f in sys.argv[1:] for k, v in json.load(open(f)).items()};$1" parts.json ${O:+"outfits/$O.json"}; }
MADE=; W=("$O"); [ "$O" != all ] || { W=(""); for f in outfits/*.json; do [ ! -f "$f" ] || W+=("$(basename "$f" .json)"); done; }
for O in "${W[@]}"; do [ -z "$O" ] || { [ "$O" != all ] && printf %s "$O" | LC_ALL=C grep -qxE '[A-Za-z0-9_-]+'; } || { echo "An outfit cannot be called '$O': letters, digits, - and _ only, and not all"; exit 1; }
[ -z "$O" ] || [ -f "outfits/$O.json" ] || { echo "No outfit characters/$N/outfits/$O.json"; exit 1; }; done; mkdir -p out
one(){ local s="$1.py"; [ -f "$s" ] || s="$T/$1.py"; rm -f "out/$1.glb"; $B --python-expr "import sys; sys.path[:0] = ['$PWD', '$T']" --python "$s" -- "$PWD/out/$1.glb" > "out/$1.log" 2>&1; grep -hE "^(INSIDE|DRAPE)" "out/$1.log"; [ -s "out/$1.glb" ] || { grep -A12 -E "Traceback|Error" "out/$1.log"; echo "FAILED $1"; }; }
# The page finds the outfits that are built in characters/index.json, as "character/outfit" after their character, and their pictures in out/outfits.json.
listed(){ [ ! -d outfits ] || $B --python "$T/outfits.py" -- "$PWD" 2>&1 | grep -E "^NO PICTURE|Error"
python3 -I - "$N" <<'P'
import fcntl, json, os, re, sys
n, file, new = sys.argv[1], "../index.json", f"../index.json.{os.getpid()}"; lock = os.open("..", os.O_RDONLY); fcntl.flock(lock, fcntl.LOCK_EX)   # two builds at once: one after the other, held until this ends
was = json.load(open(file)) if os.path.exists(file) else []; now = [x for x in was if not x.startswith(n + "/")]
if n in now: at = now.index(n) + 1; now[at:at] = [f"{n}/{o}" for o in sorted(f[:-5] for f in (os.listdir("outfits") if os.path.isdir("outfits") else []) if re.fullmatch(r"(?!all\.)[A-Za-z0-9_-]+\.json", f)) if os.path.exists(f"out/{o}/{n}.vrm")]
if now != was:
    with open(new, "w") as f: f.write(json.dumps(now) + "\n")
    os.replace(new, file)
P
}
trap listed EXIT   # after a build that fails, too
for O in "${W[@]}"; do D=out${O:+/$O}; C=${O:+outfits/$O.png}; C=${C:-cover.png}
[ ! -f "$C" ] || python3 -I "$T/cover.py" "$C" || exit 1
A=$(spec "print(*[p[4:-4] for p in S['source']])") || exit 1; P=; for p in ${*:-$A}; do case " $MADE " in *" $p "*) continue;; esac; [ ${#W[@]} = 1 ] || case " $A " in *" $p "*) ;; *) continue;; esac; P="$P $p"; done; MADE="$MADE$P"
L=$(spec "print(*[' '.join(w) for w in S.get('after', [])], sep='\n')")   # "after" in parts.json: parts that rest on others, one wave after another
for p in $P; do case " $(echo $L) " in *" $p "*) ;; *) one "$p" & ;; esac; done; wait
while read -r W; do for p in $W; do case " $P " in *" $p "*) one "$p" & ;; esac; done; wait; done <<< "$L"
for p in $P; do [ -s "out/$p.glb" ] || exit 1; done
mkdir -p "$D"; rm -f "$D/$N.vrm" "$D/$N-release.vrm"; for f in "$D/$N-"*.json; do rm -f "$f" "${f%.json}.glb"; done; E=0; $B --python "$T/assemble.py" -- "$PWD/parts.json" "$PWD/$D/$N.vrm" ${O:+"$PWD/outfits/$O.json"} > "$D/assemble.log" 2>&1 || E=1; grep -A12 -E "Traceback|Error" "$D/assemble.log"; grep -E "^(REPORT|LACKING|FIT |MOVES|WEIGHTS|TERMS|TRIM)" "$D/assemble.log"; [ $E = 0 ] && [ -s "$D/$N.vrm" ] || { echo "FAILED assemble: the reason is above, or in characters/$N/$D/assemble.log"; exit 1; }
[ ! -f "$C" ] || for f in "$D/$N.vrm" "$D/$N-release.vrm"; do [ ! -s "$f" ] || python3 -I "$T/cover.py" "$f" "$C" || exit 1; done
for f in "$D/$N.vrm" "$D/$N-release.vrm" "$D/$N-"*.glb; do [ ! -s "$f" ] || python3 -I "$T/../check/file.py" "$f" || exit 1; done
listed
done; trap - EXIT; for p in "$@"; do case " $MADE " in *" $p "*) ;; *) echo "FAILED $p: no outfit lists it"; exit 1;; esac; done
