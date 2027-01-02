# Sourced by the checks. `page address javascript [picture]` opens a page on the preview's server, runs the script, prints what it returns as plain lines, and may take a picture. What goes wrong is printed instead, and the status is 1.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); SITE=${FIGUREWRIGHT_URL:-http://127.0.0.1:${FIGUREWRIGHT_PORT:-8797}}
curl -sf -o /dev/null "$SITE/preview/" || { echo "The preview is not running: python3 preview/serve.py"; exit 1; }
WHO=${1%%/*} BUILT="$HERE/../characters/${1%%/*}/out" AS=${1//\//.}; [[ $1 != */* ]] || BUILT="$BUILT/${1#*/}"   # the first argument is character or character/outfit: whose folder, where its files are, what its pictures are called, with a dot, which no name has
LONGEST=600   # seconds that a script may take; chosen, far above the longest check
page(){ local s="fw-$$-$RANDOM$RANDOM" r bad; ab(){ agent-browser --session "$s" "$@" 2>&1; }
  r=$(answer "$@"); bad=$?; ab close > /dev/null; [ $bad = 0 ] || { echo "$r"; return 1; }
  printf %s "$r" | python3 -I -c 'import json,sys; said, threw = json.load(sys.stdin); print(said); sys.exit(threw)'; }
# What the script returned or threw, and whether it threw. agent-browser waits half a minute for an answer, and a script may take longer: so it is started, and asked until it is done.
answer(){ local r p end=$((SECONDS + LONGEST))
  r=$(ab open "$SITE/$1") && r=$(ab wait --fn 'window.ready === true') && r=$(ab eval "window.said = null; (async()=>{$2})().then(r => { window.said = [r, false]; }, e => { window.said = ['ERROR ' + (e?.stack ?? e), true]; }); 0") || { echo "$r"; return 1; }
  while r=$(ab eval 'window.said') || { echo "$r"; return 1; }; [ "$r" = null ]; do [ $SECONDS -lt $end ] || { echo "FAILED: no answer in $LONGEST seconds"; return 1; }; sleep .2; done
  [ -z "$3" ] || p=$(ab screenshot --full "$3") || { echo "$p"; return 1; }
  echo "$r"; }
