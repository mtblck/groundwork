# Groundwork

A Claude Code plugin with foundational skills for making a game. Each skill is a page of rules learned by doing the work, plus a script where a script can check something better than an opinion can.

| Skill | What it does |
|---|---|
| `creature-to-meshy` | Turns an approved drawing into a Meshy model: how to draw the picture, which settings to pick, what they cost, and what to look for when it comes back |
| `model-check` | Photographs a model from every side, in color, gray, outline and at game size, and measures it against the approved drawing |
| `mesh-cleanup` | Makes a heavy model light enough for a game, keeping its face, outline and paint |
| `hair-and-fur` | Picks the right way to build hair, and lays hair cards that follow the skeleton |
| `hit-feel` | Makes hits, attacks and jumps feel strong and quick, checked in order and frame by frame |
| `speed-check` | Times a Godot game from fixed places, before and after a change, against a frame limit |
| `draw-cost` | Lists what each part of a scene costs to draw, and how to cut what nobody sees |
| `play-check` | Tests whether an ability, area, fight or reward will be fun, clear and fair |
| `dialogue` | Gives each character a voice of their own, and lists who sounds alike, who never notices what happened, and which lines don't fit the box |

## Install

```
/plugin marketplace add mtblck/groundwork
/plugin install groundwork@groundwork
```

Or try it from a clone: `claude --plugin-dir path/to/groundwork`.

The scripts in `model-check`, `mesh-cleanup` and `hair-and-fur` need Blender, or the `bpy` Python package. `speed-check` and `draw-cost` need Godot 4 (tried on 4.8). `dialogue` needs only Python. Contact sheets, before and after sheets, outline comparison and stand-in hair also need Pillow and numpy.

## Credits

MIT licensed. Ideas adapted from other people's work are listed in [NOTICE](NOTICE).
