# Figurewright

A character maker for AI agents. An agent reads drawings, writes a character as scripts and numbers, builds it into a VRM 1.0 model, and checks its own work. A person looks at the result in the preview, marks what should change, and pastes that to the agent.

There is no modelling by hand and no online service: Blender runs in the background and everything stays on your computer.

> Early days. One character has been made with it so far; clothes and hair tools still lean on that one.

## Needs

- [Blender](https://www.blender.org) 5.2, as `blender` on PATH, or named in `BLENDER`
- Python 3, for the preview's server
- For the checks: [agent-browser](https://github.com/vercel-labs/agent-browser)

## Start

```sh
tool/build.sh woman          # about a minute; makes characters/woman/out/woman.vrm
python3 preview/serve.py     # http://127.0.0.1:8797/preview/
```

`FIGUREWRIGHT_PORT` moves the server to another port.

## A new character

Tell your agent that you want a new character and send it the drawings: one figure from the front and the side at least, better with a back view, a larger head and the head in different moods. The agent asks for a name and a height, then leads you through seven steps. The page shows what to look at and what to do; you copy your answer from it and paste it to the agent.

## Preview

Pick a motion, turn the character, and click where something should change. **Copy for agent** gives a text like this, which names the exact part and opens the same view again:

```
Figurewright: woman, build 7eee2bf1
Motion: run at 0.35 of 0.92 s
Seen from: 40° towards its left side, whole body
1. Lower wear (part skirt, piece Skirt, material skirt) at x -0.008, y 0.548, z 0.076; near the right upper leg, bones skirt27_1 67%, skirt27_2 23%
   Change: hem too sharp
Open: http://127.0.0.1:8797/preview/?character=woman&motion=run&t=0.35&yaw=40&spots=...
```

The page shows a new build by itself.

## For agents

Start with [AGENTS.md](AGENTS.md). The way of working, for any style, is in [the skill](.claude/skills/figurewright/SKILL.md).

| Folder | Holds |
|---|---|
| `characters/<name>/` | one character: a script for each part, its numbers, its checks |
| `tool/` | what puts any character together |
| `check/` | measures and picture sheets |
| `preview/` | the page and its player |
| `motions/` | test motions |

## Licence

The code is [MIT](LICENSE). The motions are CC0, by Quaternius: [motions/README.md](motions/README.md). Libraries under `preview/vendor` keep their own: [LICENSES.md](preview/vendor/LICENSES.md).
