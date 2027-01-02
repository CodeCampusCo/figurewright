#!/bin/bash
# beside.sh character [look]: drawing, character in the drawn pose, and both laid over each other, for front, side and back. Picture: check/out/<character>-beside.png. look: '{"hide":["outer"]}'
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; L=${2:-{\}}
r=$(page "preview/?bare&character=$1" "await import('/check/beside.js'); await beside('$WHO', $L); return 'ok'" "$HERE/out/$AS-beside.png"); [ "$r" = ok ] && echo "check/out/$AS-beside.png" || { echo "$r"; exit 1; }
