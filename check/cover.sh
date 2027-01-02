#!/bin/bash
# cover.sh character [look]: draws the head for the character's cover into check/out/<character>-cover.png. look: '{"ground":"#d4d6da","face":{"relaxed":0.7}}', and "scale" and "eyes" (check/cover.js) to frame several alike.
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; L=${2:-{\}}; O=check/out/$1-cover.png
r=$(page "preview/?bare&character=$1" "await import('/check/cover.js'); return cover($L)") || { echo "$r"; exit 1; }
printf %s "${r#*,}" | python3 -I -c 'import base64, sys; open(sys.argv[1], "wb").write(base64.b64decode(sys.stdin.read()))' "$HERE/../$O" && echo "$O"
