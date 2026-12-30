# Working on the tool

This is for agents, and people, who change the tool, its checks or its docs. It describes a way of checking one's own work that has worked here. It is not a duty: work differently if that suits you, and say in the pull request how you made sure.

How to make a character, and how to judge one, is in [SKILL.md](.claude/skills/figurewright/SKILL.md) and is not repeated here.

## Before a pull request

- Test first, then open it. Say in it what you ran, on what, and what you did not run.
- `characters/` is not in git, so nobody else has yours. Describe the kind of figure you tested on instead of naming it.
- **A change that should change nothing**: build before and after, and compare the hashes. With the same Blender on the same system, the same sources give the same file, byte for byte.
- **A change that should change something**: compare before and after on the same input, and count the same things in both. If the change also shifts what a check looks at, hold that fixed.
- **A new measure** counts only after it has caught a fault that you planted. Until then a reading of zero says nothing.
- Look at pictures too. A build can pass every number and look wrong.

## Mending

Mending without a limit goes round in circles. So the tries are limited, and counted where everybody sees them.

- Each fault gets a fixed number of tries before the first one. Kept or undone, a try is spent; a new name for the fault gives no new ones.
- Before each try, write down:
  1. how many are left
  2. the cause, and how you made sure of it
  3. what you change
  4. what should be seen afterwards
- No cause, no try. Look further, or report the fault as it is.
- Afterwards, write whether it was seen, and whether the change stays.
- A mend that harms something else is undone at once.
- When the tries are used up, the best state so far stays, and the fault goes into a report: what is seen, the cause if known, what was tried, and what somebody has to decide.

## Review

- The one who judges did not build it. Best is an agent of another model maker: models from one maker may miss the same things.
- The reviewer leaves a comment in the pull request. It begins with who reviewed (maker and model) and which commit, then the findings, or that there are none.
- Commits after that need another look.
- Check a finding against the code before acting on it; reviewers are wrong at times.

## Pull requests

- Small enough to be reviewed alone.
- One that needs another is stacked on it: its base is the other's branch, and its text says so. There is no need to wait for a merge.
- A person merges.

## Handing over

Somebody else may have to go on with your work. For a character, "Handing over" in SKILL.md says what to write down. For the tool, the pull request is the place: what is done, what is open, and what was tried and failed.
