#!/bin/bash
# drawn.sh character [expression,...]: each drawn expression beside the model making it, with a grid in eye distances: check/out/<character>-drawn.png. Reads "expressions" in the character's sheet.json.
. "$(dirname "$0")/browser.sh"; mkdir -p "$HERE/out"
page "preview/?bare&character=$1" "await import('/check/drawn.js'); const f = '../characters/$1/', s = await (await fetch(f + 'sheet.json', {cache: 'no-store'})).json(); return await drawn(s.expressions, f, '${2:-}'.split(',').filter(Boolean))" "$HERE/out/$1-drawn.png" && echo "check/out/$1-drawn.png"
