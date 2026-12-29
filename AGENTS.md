# Working here

Figurewright makes VRM characters by script. The user is agents; the preview is for the person who judges the result. Before making or changing a character, read `.claude/skills/figurewright/SKILL.md`.

- When a person pastes a text that starts with `Figurewright:`, each numbered spot names its part: `characters/<character>/<part>.py` makes it, or `drape.py` for how cloth fell. Places are metres in the T-pose, x to the character's left, y up, z forward. Open the link to see what they saw.
- Build with `tool/build.sh <character> [part ...]`. The same sources give the same file, byte for byte: after a change that should change nothing, compare the hash.
- Check your own work from every side and in motion before showing it. Checks need the preview server.
- `out/` and `sheets/` stay out of git. Commit a model or a drawing only when its owner has said so.
- Test motions are CC0 files. Add others only with a licence that lets anyone reuse them, and note it in `motions/README.md`.
- The preview plays files as they are: mend a fault in the character, not in the page.
- All text in the repo and the page is English.
