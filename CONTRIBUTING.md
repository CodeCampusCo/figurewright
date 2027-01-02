# Working on the tool

This is for agents, and people, who change the tool, its checks or its docs. It describes a way of checking one's own work that has worked here. It is not a duty: work differently if that suits you, and say in the pull request how you made sure. Only one thing is a rule: `main` takes pull requests, no direct pushes.

How to make a character, and how to judge one, is in [SKILL.md](.claude/skills/figurewright/SKILL.md) and is not repeated here.

## Before a pull request

What you need is under "Needs" in the [README](README.md#needs); what each check answers is in the table under "Checks" in the [runbook](.claude/skills/figurewright/runbook.md#checks). A fresh clone has no character, and most checks want one: make one as the README says, or begin with `python3 check/mouth.py`, which needs none, as do `check/mouth_inside.py` and `check/mesh.py`.

- `python3 check/repo.py` tells in a few seconds whether the tool itself is in order: scripts, data, motions, poses, links. It needs numpy (the runbook says where to find it), bash and node 22.15 or later, but no character and no Blender. GitHub runs it for every pull request. It says nothing about how a character looks. `blender -b --factory-startup --python-exit-code 1 --python check/thigh.py` tells whether a made-up thigh stays full and without a fold when the hip bends, and whether skin turns over in a patch at its left outer hip, all in a few fixed poses: run it after a change to `tool/weights.py`, and `check/armpit.py` the same way for a lowered arm. `check/rolls.py`, run the same way, puts a made-up figure together and rolls its hands and forearms: after a change to how weights, joints or chains are made or written. `check/fan.py`, the same way, raises the arms of made-up figures with `"shoulder": "fan"`, with the constraints and without: after a change to the weights of shoulder, elbow, neck or toes. `check/soles.py`, the same way, compares one that `lift` puts up onto its soles with the same one unlifted: after a change to what has a place in the file. `check/joints.py`, the same way, asks whether a garment hangs on the arms by joints of its own: after a change to `joints` or `by`. `check/press.py`, the same way, lets the arms of a made-up figure press on its breasts with `"bust_press"` (needs node): after a change to that, to the weights, or to how springs and constraints are written or played. `check/flat.py`, the same way, asks whether flat pieces and the colours of several parts come through: after a change to how parts are put together.
- Test first, then open it. Say in it what you ran, on what, and what you did not run.
- `characters/` is not in git, so nobody else has yours. Describe the kind of figure you tested on instead of naming it.
- **A change that should change nothing**: build before and after, and compare the hashes. Both times build all parts from the same sources into an empty `out/`, since what an earlier build left there can be read again, and write the first hash down before you empty it. With the same Blender on the same system, the same sources give the same file, byte for byte.
- **A change that should change something**: compare before and after on the same input, and count the same things in both. If the change also shifts what a check looks at, hold that fixed.
- **A new measure** counts only after it has caught a fault that you planted. Until then a reading of zero says nothing.
- Look at pictures too. A build can pass every number and look wrong.

## Mending

Mending without a limit goes round in circles. So we limit the tries, and count them where everybody sees them. This is about the tool; for the faults of a character SKILL.md counts.

- Each fault gets a fixed number of tries before the first one. Kept or undone, a try is spent; a new name for the fault gives no new ones.
- Before each try, write down:
  1. how many are left
  2. the cause, and how you made sure of it
  3. what you change
  4. what should be seen afterwards
- Without a known cause, a try is mostly wasted: look further, or report the fault as it is.
- Afterwards, write whether it was seen, and whether the change stays.
- A mend that harms something else is undone at once.
- When the tries are used up, the best state so far stays, and the fault goes into a report: what is seen, the cause if known, what was tried, and what somebody has to decide.

## Review

- The one who judges is best not the one who built it, and better still an agent of another model maker: models from one maker may miss the same things.
- The reviewer leaves a comment in the pull request. It begins with who reviewed (maker and model) and which commit, then the findings, or that there are none.
- It says what the reviewer ran and what was only read.
- Every push to an open pull request is tested like the first one, on the state that is pushed, with its base merged in. The answer to the review says what was run again and what was not.
- Commits after a review get another look.
- Check a finding against the code before acting on it; reviewers are wrong at times.

## Pull requests

- Small enough to be reviewed alone.
- One that needs another is stacked on it: its base is the other's branch, and its text says so. There is no need to wait for a merge.
- In this repo a person merges.

## Handing over

Somebody else may have to go on with your work. For a character, "Handing over" in SKILL.md says what to write down. For the tool, the pull request is the place: what is done, what is open, and what was tried and failed.
