# Sourced by the checks. `page address javascript [picture]` opens a page on the preview's server, runs the script, prints what it returns as plain lines, and may take a picture. What goes wrong is printed instead, and the status is 1.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); SITE=${FIGUREWRIGHT_URL:-http://127.0.0.1:${FIGUREWRIGHT_PORT:-8797}}
curl -sf -o /dev/null "$SITE/preview/" || { echo "The preview is not running: python3 preview/serve.py"; exit 1; }
LONGEST=600   # seconds that a script may take; chosen, far above the longest check, which takes half a minute
page(){ local s="fw-$$-$RANDOM$RANDOM" r bad; ab(){ agent-browser --session "$s" "$@" 2>&1; }
  r=$(answer "$@"); bad=$?; ab close > /dev/null; printf %s "$r" | python3 -I -c 'import json,sys; t=sys.stdin.read()
try: print(json.loads(t))
except ValueError: print(t)'; return $bad; }
# agent-browser waits half a minute for an answer, and a script may take longer: so it is started, and asked until it is done.
answer(){ local r end=$((SECONDS + LONGEST))
  r=$(ab open "$SITE/$1") && r=$(ab wait --fn 'window.ready === true') && r=$(ab eval "(async()=>{$2})().then(r => { window.said = [r]; }, e => { window.said = ['ERROR ' + (e?.stack ?? e)]; window.failed = true; }); 0") || { echo "$r"; return 1; }
  while r=$(ab eval '!window.said') && [ "$r" = true ]; do [ $SECONDS -lt $end ] || { echo "FAILED: no answer in $LONGEST seconds"; return 1; }; sleep .2; done
  [ "$r" = false ] && r=$(ab eval 'window.said[0]') && printf %s "$r" || { echo "$r"; return 1; }
  [ -z "$3" ] || r=$(ab screenshot --full "$3") || { echo; echo "$r"; return 1; }
  [ "$(ab eval '!window.failed')" = true ]; }
