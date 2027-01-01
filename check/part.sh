#!/bin/bash
# part.sh character part[,part] [piece-pattern]: parts as last built, from six sides in clay and two in colour: check/out/<character>-part-<part>.png. Says which pieces are not closed.
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; O="$HERE/out/$1-part-${2//,/-}.png"; for p in ${2//,/ }; do "${BLENDER:-blender}" -b --factory-startup --python "$HERE/closed.py" -- "$HERE/../characters/$1/out/$p.glb" | grep -E "^CLOSED|^OPEN|^TRIANGLES" & done
page "check/part.html?character=$1&parts=$2&piece=$3" "return 'check/out/$(basename "$O")'" "$O"; bad=$?; wait; exit $bad
