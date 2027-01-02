#!/bin/bash
# sheet.sh character sheet[,sheet] [look]: pictures in check/out/<character>-<sheet>.png, for the sheets in sheets.json. look: '{"clay":true,"hide":["hair"]}'
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; L=${3:-{\}}
bad=0 all=(); for n in ${2//,/ }; do (r=$(page "preview/?bare&character=$1" "await import('/check/sheet.js'); await sheet((await (await fetch('/check/sheets.json')).json())['$n'], $L); return 'ok'" "$HERE/out/$AS-$n.png"); [ "$r" = ok ] && echo "check/out/$AS-$n.png" || { echo "$n: $r"; exit 1; }) & all+=($!); done; for p in "${all[@]}"; do wait "$p" || bad=1; done; exit $bad
