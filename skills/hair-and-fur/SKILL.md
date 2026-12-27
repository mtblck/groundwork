---
name: hair-and-fur
description: Choose and build hair, fur, manes, feathers or grass-like fringes on a game model. Use when a mane or coat looks like rope, plastic or a helmet, when deciding between sculpted locks, painted fur and hair cards, or when hair cards need making, painting or attaching to a skeleton.
---

# Hair and fur

Hair is judged by its outline and its big clumps. Single strands are the last thing that matters and the first thing people build.

## Pick the method first

| Hair | Method | Why |
|---|---|---|
| Short coat | Paint it. No geometry | Strands this short never reach the outline |
| Curly or heavily styled mane, in one block | Sculpt it into the model, or have Meshy make it from a picture | Scripts lay locks too evenly. Three scripted tries at a curly mane came out as rope |
| Straight or shaggy fringe, ruff, tail tuft, thatch, straw | Hair cards, with the script below | Reads as loose hair for very few triangles. On a thatched roof, cards replaced modeled strands at under 2% of their triangles and looked closer to the painting |
| Long hair that must swing | Cards or sculpted locks on their own bones | A few bones per large clump is enough |

Mixing works well: a sculpted mass for the body of the hair, and one row of cards to break its edge.

## Make cards

```
blender -b --factory-startup --python scripts/cards.py -- body.glb out.glb --where 0,1,.1,.42,.48,.8 --count 260 --length .16 --width .06
```

or `python scripts/cards.py ...` with the `bpy` package. `--where` is a box on the body: left to right, front to back, bottom to top, each 0 to 1. The cards stay outside the skin and follow the bones under their roots. The 260 above cost 2,080 triangles.

Work in this order, and look at it with `model-check` after each step:

1. **Outline.** Use the stand-in brown strips. Get length, direction (`--flow`) and how far it stands off (`--lift`) right in solid black.
2. **Coverage.** Turn it round. Bare skin between cards means more or wider cards, or skin painted the hair's color underneath, which is cheaper.
3. **Unevenness.** Add a second, sparser run with longer cards and another `--seed`. Real hair has gaps and strays; an even row looks like a skirt.
4. **Paint.** Replace the stand-in with `--picture`: strips side by side, roots at the top, see-through between strands. Paint a few clear clumps, darker at the root, not a hundred equal hairs. Fill the see-through part with hair color too, or a pale rim appears.
5. **Movement.** Check the most extreme pose. Hair that crosses a joint will stretch or open there.

## What bites

- **Use a hard cut-out edge, not soft transparency.** Soft layers draw in the wrong order and flicker. The script sets this.
- **Light cards like the skin beneath them.** With their own flat lighting, each card flashes as it turns. The script copies the skin's direction.
- **Cards facing inward come out black.** Check that before blaming the paint.
- **Overlap costs more than triangles.** Ten see-through layers are ten times the drawing. Time it close up, where hair fills the screen.
- **Thin cut-outs vanish in the distance.** Use a simpler version there: sculpted, or painted on.
- In a game with drawn outlines, turn the outline off for cards, or every strip gets its own border.
