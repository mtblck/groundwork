---
name: speed-check
description: Time a Godot 4 game from fixed places and say whether a change made it slower. Use before and after adding buildings, grass, lights, shaders or effects, when a game feels slow or stutters, when setting a frame limit, when comparing two versions, or before calling an area finished. To find out what the time is spent on, use draw-cost.
---

# Speed check

"It feels fine" doesn't survive the next ten things you add. Time the same places before and after, on the machine the limit is meant for.

## Run it

```
godot --path GAME --resolution 1920x1080 --script /full/path/to/scripts/speed.gd -- --views=/full/path/views.json --out=/full/path/new1
python scripts/compare.py --before old1 old2 old3 --after new1 new2 new3 --limit 16.7 --sheets sheets
```

Nothing is added to the project. The top of `speed.gd` shows what goes in `views.json`. It handles 3D games, not 2D ones or ones that draw their 3D in a SubViewport. It saves a picture of each view and two kinds of time:

- **Drawing:** one picture drawn over and over, off screen. Steady, so use it to compare versions. It is a still, so the shadows lamps cast of moving things only show in the playing times.
- **Playing:** ordinary frames with the game running, and how long the slowest 1% take. Use it for the limit. A good average hides a stutter; the slowest 1% shows it. A single long freeze is rarer than that, so `compare.py` names it separately.

On a Mac, `godot` is usually `/Applications/Godot.app/Contents/MacOS/Godot`.

## Choosing views

- **The heaviest places,** not the prettiest: the longest look across an area, the middle of a crowd, a fight with every effect going. Four to eight.
- **Where the player's eyes really are.** A view from above misses what stands behind a wall.
- **Keep them.** Store `views.json` with the game, so next month's numbers are of the same places.
- **Bring the player along** in the setup script if anything follows them. In one game the painted hills did. With the player left behind, they stood in the wrong place in every timing.

## A fair comparison

- **Three runs of each version, in turns:** old, new, old, new, old, new. The same place varied by several milliseconds between runs of one game, more than most changes cost. `compare.py` calls a change real only when it is bigger than that. With one or two runs it is wrong more often.
- **Same machine, same size, plugged in,** nothing else working. It refuses to compare runs from different machines, sizes or places, but it can't tell a laptop on battery.
- **Keep the game window in front.** Systems slow down a window that is covered, and one set of timings had to be thrown away for it. The tool notices and won't pass the limit.
- **A machine without a graphics chip gives meaningless times,** and doesn't count toward the limit. Triangles and draw calls still hold there: add `--no-times`.
- **Look at the pictures too.** A version that lost its trees is faster.

## The limit

Agree on it once with whoever owns the game: 16.7 ms for 60 frames a second, 8.3 for 120. Then it is a limit, not a wish. A change that goes over is made cheaper or taken out, or the owner decides to pay for it, knowing the number. Ordinary frames stay a tenth under it, to leave room.

It holds only for the machine it was measured on. Say which one that was. The editor's Godot is also slower than an exported game.

## Say what you found

One line per view that changed, with both times and the noise: "the square went from 5.4 to 7.0 ms, noise 0.3". If it is within the noise, say it can't be told apart. Don't report it as a gain.
