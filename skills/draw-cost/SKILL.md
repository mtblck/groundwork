---
name: draw-cost
description: Find what a Godot 4 game spends its drawing time on, and cut what nobody sees while keeping the look. Use when speed-check says a view is slow or over the limit, when triangle or draw call counts look high, before lowering quality or resolution to gain speed, or after filling an area with buildings, grass, props or outlines.
---

# Draw cost

Guesses about what is slow are usually wrong. Switch things off one at a time, then start with the largest.

## Get the list

Use `speed.gd` from the `speed-check` skill next to this one, with the same views:

```
godot --path GAME --resolution 1920x1080 --script /full/path/to/speed-check/scripts/speed.gd -- --views=/full/path/views.json --out=/full/path/costs --costs
```

It hides each part of the scene in turn, and each part's shadow, and lists the triangles, draw calls and milliseconds that go away. Go a level deeper with `--costs=Village`, and into things listed together with `--costs=Village/Tree*`. Lines overlap, so don't add them up. One thing is missing: shadows that lamps cast of things that move. If a lamplit crowd plays slower than it draws, look there.

On a machine with no graphics chip, add `--no-times`: the counts are right, times would be nonsense. The two table rows about half the width and height need times, so skip them then. Counts tell you where to look. Only times on the real machine tell you whether it matters.

## Read it

| What the list shows | What it means | What to do |
|---|---|---|
| "half the width and height" saves a lot | Each pixel is dear: heavy shaders, layers of see-through leaves, smoke or washes, full-screen passes | Fewer layers, simpler shader, effects at half size |
| "half the width and height" saves nothing | Shapes, shadows or the number of objects | Go down the list |
| A few things hold most of the triangles | Drawn at full detail however far away | A lighter version for distance |
| "all of it" equals "its shadow" | It is out of view, and only its shadow is being drawn | Fine if the shadow can be seen; otherwise turn it off |
| "its shadow" is large for small things | Grass, pebbles, trim and wall ornament cast shadows nobody can pick out | Turn their shadows off |
| Many draw calls, few triangles | Hundreds of small separate objects | Join what never moves; one MultiMesh for copies |
| Something you can't see in the picture is on the list | One big mesh, or a MultiMesh across the whole map, is drawn if any of it is in view | Split it into patches |
| Drawing is quick, but playing is slow in `speed-check` | It isn't the picture. It is scripts, physics or animation | Godot's profiler, not this |

## Hidden costs in a drawn or painted look

- **An outline made of a second, inside-out shell draws the model twice,** plus its shadow. Keep it off things too far away for the line to show, and never let the shell cast a shadow.
- **Paint texture doesn't need geometry.** A thatched roof with modeled straw took a house to 124,000 triangles. Straw painted on see-through ribbons took 46,000 and looked closer to the painting.
- **See-through ribbons and leaves are the opposite trade:** few triangles, but pixels are painted again for each layer. Trim them close to what is drawn on them.
- **Every separately moving mesh has a price, however small.** Ten worn pieces on one character cost 2.5 ms a frame. Join what moves together.
- **A second camera or a mirror draws the scene again.** Give it only the layers it needs, and stop it when it isn't in view.
- **Meshes built in code get no lighter versions by themselves.** Godot makes those when it imports a glTF, .blend or FBX scene. A MultiMesh uses one level of detail for all its copies, so spread-out copies belong in several.

## Cut without being seen

1. Take the largest line. Try the change alone.
2. Run `speed-check` before and after, three runs each. If the gain is within the noise, undo it: it only adds something to maintain.
3. Compare the pictures, and walk toward the thing in the game. Lighter versions give themselves away by popping while you move, which a still picture never shows.
4. If anyone could see the difference, it isn't a free saving. Show both pictures and the milliseconds, and let whoever owns the look decide. The same goes for lowering resolution or distance.

Stop when every view is under the limit. A big number on the list isn't a problem by itself.
