# Figurewright

A character maker for AI agents. An agent reads drawings, writes a character as scripts and numbers, builds it into a VRM 1.0 model, and checks its own work. A person looks at the result in the preview, marks what should change, and pastes that to the agent.

There is no modelling by hand. The tool itself uses no online service: Blender, the preview and the checks run on your computer. Your agent and your image tool may send drawings and text to those who run them.

> Early days. Few characters have been made with it, and many of its values come from one figure each. Not made yet: open jackets, hoods, braids, hats, skirts to the ankle, short spiky hair. Characters were built and looked at on macOS only, and with three-vrm as the only player; UniVRM has not been tried.

## Needs

- An AI coding agent that can run commands and look at pictures, such as Claude Code, started in this folder
- [Blender](https://www.blender.org) 5.2, as `blender` on PATH, or named in `BLENDER` by a path without spaces
- Python 3 and bash
- For the checks: curl, and [agent-browser](https://github.com/vercel-labs/agent-browser) with a browser that has WebGL (`agent-browser install` fetches one)
- For the checks without a browser (`look.py`, `pose.py`, `stances.py`, `through.py`, `overlay.py`, `edges.py`, `mesh.py`, `mouth.py`, `mouth_inside.py`, `locks.py`, `repo.py`): numpy; the Python inside Blender has it. For `repo.py`, and for skirts and hair that swing in the others, also [node](https://nodejs.org) 22.15 or later (of 23, 23.5)
- Optional: an image tool for the agent, to draw the sheets; OpenCV, to read lines off them

## Start

```sh
git clone https://github.com/CodeCampusCo/figurewright && cd figurewright
python3 preview/serve.py     # http://127.0.0.1:8797/preview/
```

`FIGUREWRIGHT_PORT` moves the server to another port; set it for the agent too, since the tools and checks read it. The page is empty until the first character is made.

## A new character

Tell your agent that you want a new character. It first talks with you about who the character is, then draws character sheets and changes them until you are satisfied. If it has no image tool, it gives you prompts to copy into one of your choice. If you have drawings already, send them. Building starts only after you approve the sheets; the agent then leads you through the remaining steps. The page shows what to look at and what to do; you copy your answer from it and paste it to the agent.

## Preview

The page opens with the character standing as drawn, arms stretched out. Pick a motion, turn the character, and click where something should change. **Copy for agent** gives a text like this, which names the exact part and opens the same view again:

```
Figurewright: mira, build 7eee2bf1
Motion: run at 0.35 of 0.92 s
Seen from: 40° towards its left side, whole body
1. Lower wear (part skirt, piece Skirt, material skirt) at x -0.008, y 0.548, z 0.076; near the right upper leg, bones skirt27_1 67%, skirt27_2 23%
   Change: hem too sharp
Open: http://127.0.0.1:8797/preview/?character=mira&motion=run&t=0.35&yaw=40&spots=...
```

The page shows a new build by itself. Where a character has more than one outfit, each has a button with its picture. "Surface" shows the figure in colour, in clay, as a wireframe or with its joints; there, in one of the three standing poses at the top of the list, you can drag the joints to try a pose, and what goes beyond a real body turns red.

## For agents

Start with [AGENTS.md](AGENTS.md). The way of working, for any style, is in [the skill](.claude/skills/figurewright/SKILL.md). To change the tool itself, see [CONTRIBUTING.md](CONTRIBUTING.md).

| Folder | Holds |
|---|---|
| `characters/<name>/` | your characters, kept out of git: a script for each part, its numbers, its checks |
| `tool/` | what puts any character together |
| `check/` | measures and picture sheets |
| `preview/` | the page and its player |
| `motions/` | test motions, and [how to add your own](motions/README.md#your-own) |

## Problems

Open an [issue](https://github.com/CodeCampusCo/figurewright/issues) with your system, the version of Blender, the command and what it printed. A build prints the author and any contact you gave the character: take out what should not be public.

## Licence

The code is [MIT](LICENSE). The motion clips (`.vrma`) are CC0, by Quaternius, but for the `cmu_` ones, which may not be resold: [motions/README.md](motions/README.md). Libraries under `preview/vendor` keep their own: [LICENSES.md](preview/vendor/LICENSES.md). The characters you make are not covered by this licence. What others may do with one stands in its own file, from `authors` and `terms` in its `parts.json`; what you leave out gets the strictest term. Use only drawings you have the rights to.
