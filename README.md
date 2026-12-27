# Groundwork

A Claude Code plugin with foundational skills for making a game. Each skill is a page of rules learned by doing the work, plus a script where a script can check something better than an opinion can.

| Skill | What it does |
|---|---|
| `creature-to-meshy` | Turns an approved drawing into a Meshy model: how to draw the picture, which settings to pick, what they cost, and what to look for when it comes back |
| `model-check` | Photographs a model from every side, in color, gray, outline and at game size, and measures it against the approved drawing |

Planned next: `play-check` (is this ability, area or fight fun and fair?) and `story-check` (do the characters sound like themselves, and does the plot hold when paths rejoin?).

## Install

```
/plugin marketplace add mtblck/groundwork
/plugin install groundwork@groundwork
```

Or try it from a clone: `claude --plugin-dir path/to/groundwork`.

`model-check` needs Blender, or the `bpy` Python package. With Pillow and numpy it also makes contact sheets and compares outlines.

## Credits

MIT licensed. Ideas adapted from other MIT-licensed work are listed in [NOTICE](NOTICE).
