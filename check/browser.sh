# Sourced by the checks. `page address javascript [picture]` opens a page on the preview's server, runs the script, prints what it returns as plain lines, and may take a picture.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); SITE=${FIGUREWRIGHT_URL:-http://127.0.0.1:${FIGUREWRIGHT_PORT:-8797}}
curl -sf -o /dev/null "$SITE/preview/" || { echo "The preview is not running: python3 preview/serve.py"; exit 1; }
page(){ local s="fw-$$-$RANDOM$RANDOM" r; ab(){ agent-browser --session "$s" "$@"; }; ab open "$SITE/$1" > /dev/null 2>&1; ab wait --fn 'window.ready === true' > /dev/null 2>&1
  r=$(ab eval "(async()=>{try{$2}catch(e){return 'ERROR '+e.stack}})().then(r => { window.said = [r]; }); 0" 2>&1) && { while [ "$(ab eval '!window.said' 2>&1)" = true ]; do sleep .2; done; r=$(ab eval 'window.said[0]' 2>&1); }   # agent-browser waits half a minute for an answer, and a long script takes more
  [ -n "$3" ] && ab screenshot --full "$3" > /dev/null 2>&1; ab close > /dev/null 2>&1; printf %s "$r" | python3 -I -c 'import json,sys; t=sys.stdin.read()
try: print(json.loads(t))
except ValueError: print(t)'; }
