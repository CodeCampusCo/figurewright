#!/bin/bash
# like.sh character: how near the head is to the drawings, view by view, against characters/<character>/limits.json. Picture: check/out/<character>-like.png (drawing, model, difference).
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"; R="$HERE/out/$1-like.json"
page "check/like.html?character=$1" "return JSON.stringify(await like())" "$HERE/out/$1-like.png" > "$R"; grep -q '^{' "$R" || { cat "$R"; exit 1; }; python3 -I "$HERE/judge.py" "$HERE/../characters/$1/limits.json" "$R"
