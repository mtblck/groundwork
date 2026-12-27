---
name: mesh-cleanup
description: Make a heavy or messy 3D model light enough for a game while keeping its face, outline and paint. Use when a model from Meshy, a sculpt or a scan has too many triangles, when making lighter versions for distance, when a model has holes, stray bits or dark patches, or before giving a model its skeleton.
---

# Mesh cleanup

Sculpted and generated models arrive with up to millions of triangles, a copy of every point along each paint seam, and loose scraps. Clean them **before** the skeleton goes in: afterwards every change risks the weights.

## Run it

```
blender -b --factory-startup --python scripts/lighten.py -- heavy.glb light.glb --triangles 14000 --keep 0,1,0,.2,.6,1
python scripts/lighten.py heavy.glb light.glb --triangles 14000 --keep 0,1,0,.2,.6,1      # with the bpy package
```

It joins split points, cuts triangles, makes a new paint layout and copies the color over from the original, which it never changes. A model of 1.4 million triangles took under a minute. It refuses models that already have a skeleton.

- `--keep` is a box around the part people look at, usually the face: left to right, front to back, bottom to top, each from 0 to 1. Without it, eyes and mouths go first, because they are small.
- `--drop .02` removes loose pieces smaller than that share of the height, and lists each one. **Eyes and teeth are often loose pieces too.** On a cat, `.1` took an eye along with the whiskers and left a black socket; `.03` took only scraps.
- Run it again with a smaller number for a lighter version to use at a distance.

## How many triangles

Start from what the game can afford and what stands next to it, not from a rule. Then go down until the outline breaks, and step back up once. The outline and the bending joints need triangles; flat flanks don't. A cat cut from 14,000 to 5,000 looked the same at the size a player sees it.

## Check it

Run `model-check` on both versions with the same drawing. Compare the outlines, then the face at full size. Look for:

| What you see | Cause | What to do |
|---|---|---|
| Fingers or toes welded | Too few triangles there | Put them in `--keep`, or raise the total |
| Dark or smeared patch in the paint | Color copied from the wrong surface: a deep fold, or a piece that was dropped | Look at the list of dropped pieces first; then patch the paint |
| Black hole where an eye was | The eye was dropped as a loose piece | Lower `--drop` |
| Shape collapses when it bends | Joints have no spare edges | Rebuild the joint by hand with three or more edge loops round it |
| Faint line across the skin | Paint seam | Move the seam underneath, or paint over it |

Cutting triangles never gives tidy edge loops. That is fine for creatures that walk and run. A face that has to talk or emote deserves hand-built topology round the eyes and mouth.
