#!/bin/bash
# cover.sh character [look]: draws the head for the character's cover into check/out/<character>-cover.png. look: '{"ground":"#d4d6da","face":{"relaxed":0.7}}', and "scale" and "eyes" (check/cover.js) to frame several alike.
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; L=${2:-{\}}; O=check/out/$1-cover.png
[[ $1 != *[!a-z0-9-]* && -s $HERE/../characters/$1/out/$1.vrm ]] || { echo "No finished file characters/$1/out/$1.vrm: is the name right, and is it built (tool/build.sh $1)?"; exit 1; }
r=$(page "preview/?bare&character=$1" "await import('/check/cover.js'); if (stage.name !== '$1') throw Error('the preview does not list $1, see characters/index.json'); return cover($L)") || { echo "$r"; exit 1; }
printf %s "${r#*,}" | python3 -I -c 'import base64, sys; open(sys.argv[1], "wb").write(base64.b64decode(sys.stdin.read()))' "$HERE/../$O" && echo "$O"
