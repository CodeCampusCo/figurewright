# Working here

Figurewright makes VRM characters by script. The user is agents; the preview is for the person who judges the result. Before making or changing a character, read `.claude/skills/figurewright/SKILL.md`. For a new one it has the steps from the first drawing on: you lead, the person follows on the page.

- When a person pastes a text that starts with `Figurewright:`, it answers the step shown, if it names one, and each numbered spot names its part: `characters/<character>/<part>.py` makes it. Places are metres in the T-pose, x to the character's left, y up, z forward. A spot numbered `D` lies on a drawing, in pixels. Open the link to see what they saw.
- Build with `tool/build.sh <character> [part ...]`. With the same Blender on the same system, the same sources give the same file, byte for byte: after a change that should change nothing, compare the hash.
- Check your own work from every side and in motion, then show the first round with its known faults (of a head, first mend what is plainly off); each fault gets a fixed number of tries, counted by `check/mends.py` ("Mending" in SKILL.md). Checks need the preview server.
- `characters/` belongs to whoever uses the tool and stays out of git, scripts, drawings and models alike. Nothing in the tool, the checks or the docs may need a particular character.
- Test motions are CC0 files, but for those that `motions/README.md` names with their terms. Add others only if anyone may reuse and pass them on, and note it there.
- The preview plays files as they are: mend a fault in the character, not in the page.
- Changing the tool, the checks or the docs: [CONTRIBUTING.md](CONTRIBUTING.md) has a way of checking your own work.
- All text in the repo and the page is English.
