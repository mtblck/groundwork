---
name: model-check
description: Check a 3D model before it is rigged, animated or shown to someone. Use when a model comes back from Meshy, Blender or an artist, when comparing two versions, when someone says a model looks off, flat or unlike the drawing, or before calling a creature, character or prop finished. Photographs it from every side and measures it against the approved picture.
---

# Model check

Nobody can judge a model from one flattering angle. This photographs it from every side, takes the paint away so the shape has to stand alone, and lays its outline over the approved drawing.

## Run it

`shoot.py` is in this skill's `scripts/` folder. It opens .glb, .gltf, .fbx, .obj and .blend files, never changes them, and takes about fifteen seconds without a graphics card.

```
blender -b --factory-startup --python scripts/shoot.py -- model.glb out --match approved.png
python scripts/shoot.py model.glb out --match approved.png      # with the bpy package
```

- `--match` finds the angle the drawing was made from. Blender's own Python has no Pillow, which this and the sheets need. If it is missing, make a virtual environment with `bpy`, `pillow` and `numpy` and use the second form.
- `--front` if the model doesn't face -Y in Blender. Look at the sheet: if "front" isn't the front, this is why.
- `--paint picture.jpg` when the paint is kept in a separate file. Without it such a model comes out white.
- `--game 96` is how tall the creature is on the player's screen, in pixels. Ask or measure; don't guess.
- `--clip walk --at 0.5` poses it. `--all-clips` makes a sheet of every movement.

It writes `sheet.png`, `match.png`, `report.json` and, with `--all-clips`, `clips.png`. **Open the pictures.** The numbers can't see a bad face.

## What to look at, in this order

Stop at the first one that fails. Detail added on top of wrong proportions is wasted.

1. **Outline.** Cover the name: is it still obvious what this is? Write down the three to five features that make it itself, before looking, then find each one in black.
2. **Proportions.** In `match.png`, red is only in the drawing and blue only in the model. A thin even rim is fine. A thick patch on one side is a real difference: say what it is ("head turned", "hind legs 10% short"), not "slightly off".
3. **Every side.** Is it as deep as the animal should be, or flat? Is the back finished, or guessed?
4. **Gray.** Does the form hold up with no paint? Lumps, dents and seams hide under stripes.
5. **Game size.** At the size the player sees, can you tell which way it faces and what it is doing?
6. **Face.** Look at it large. People forgive a leg and never a face.
7. **Movement,** once rigged. In `clips.png`, look at the most extreme pose of each movement for pinched joints, a collapsed belly, feet off the floor, and a head or tail passing through the body.

## Reading the numbers

- **outlines agree:** 1 is identical. Two good models of the same cat scored 0.81 and 0.88, and the lower one was low only because its head faces another way. So there is no pass mark. Use it to compare versions against the same drawing, and let `match.png` say why. Below about 0.7, suspect a wrong angle, a different pose or a wrong shape.
- **triangles:** compare with what the game can afford for this kind of thing, and with its neighbors.
- **pieces:** separate shapes. Eyes and teeth are fine. Tiny stray ones are usually whiskers or debris.
- **open edges:** holes. Few and hidden is fine; many means it will show gaps when it bends.
- **width / length:** under about 0.15 for an animal means flat as a card. A tail held to one side adds to the width.

## Report

Show the sheet and the match picture first. Then say what passes, what doesn't, and the one thing most worth fixing, each tied to a picture. Say what you couldn't check. When comparing two versions, use the same drawing, size and options for both.

If the person approved a drawing, matching it is the goal. If you think the drawing itself is the problem, say so separately and let them choose.
