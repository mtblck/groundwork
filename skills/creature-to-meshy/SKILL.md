---
name: creature-to-meshy
description: Turn an approved drawing of a creature or character into a Meshy 3D model. Use when writing the picture prompt, choosing between one picture and several, picking Meshy models and settings, estimating credits, or working out why a Meshy model came back flat, fused or wrong. Covers preparing and judging the model, not rigging.
---

# Creature to Meshy

A Meshy model is only as good as the picture it is given. Most bad models start as a picture that hid something. So spend the effort on the picture, look at it hard, and buy the model once.

**Credits are the person's money.** Before each paid step, say what it costs and wait for a yes. A yes covers that step once: a second try is a new question. If a paid request seems to hang, look for the task before sending it again.

## 1. The picture

Ask for one creature, whole, with:

- **Every limb visible, with background showing between them.** Limbs that touch in the picture are welded in the model.
- **Head, neck and body all pointing the same way.** If the head is turned toward the viewer, the model is built with a twisted neck, and it has to be straightened before it can be animated.
- **Tail, wings, horns and ears clear of the body, and thicker than looks natural.** Thin sheets tear or vanish edge-on.
- **Mouth slightly open** if it will bite or call. A shut mouth is only painted on.
- **Empty hands, arms away from the body**, for anything on two legs. Held things are sculpted into the hand.
- **No whiskers or loose hairs.** They come back as a dozen loose slivers.
- **Even light, plain flat background, no shadow, text or border.** Shadows get baked into the paint.

Lead with the shapes that make it itself, then color by part, then style. Name three to five features that must survive and check for each by name. If a drawing style is wanted, give a style picture and say to copy only its line and color, not its subject.

**Things that open, such as wings, are built separately.** Make the body without wings, and one open wing by itself to use on both sides. Cutting a folded wing off a finished body leaves holes and looks torn.

**Look at the picture before going on.** Count the legs, horns and toes. An extra one will be modeled faithfully.

## 2. One picture or several

| Send | When |
|---|---|
| One three-quarter picture | Ordinary animals and props, where the hidden side is easy to guess |
| Front, side and back | Anything strange: two heads, a pattern or object on the back, a body plan nobody has seen |

One picture of an unfamiliar body can come back as flat as a card. When making more views, draw them **from the approved picture**, not from words, or they disagree with each other. Never pass a mirrored copy off as the other side.

## 3. Settings

Checked 2026-12-27. Read the current price before asking for a yes.

| | Light | Detailed |
|---|---|---|
| Shape model | `meshy-t2.5` | `meshy-7.1` |
| Paint model | `meshy-n1` | the default |
| Credits | 15 | 30 |
| Pictures | one only | one to four |
| Triangles | you choose, 100 to 30,000 | a million or more, so it has to be reduced |
| Paint | 2K color only | color, and shine and bump maps if asked |

Start with **light** for an ordinary animal in a game with hand-drawn paint, which has no use for shine maps. Use **detailed** when it needs several pictures, or when the light one failed.

A picture costs about 3 to 12 credits on top, depending on the model that draws it. Leave humanoid pose settings off for anything on four legs.

**One trial behind this:** a striped cat, made both ways from the same drawing. Light gave 14,383 triangles for the 14,000 asked, clean paint on every side, and eyeballs as separate pieces that can be turned. It followed the drawing's turned head, where the front and side pictures of the detailed version had straightened it. That is one ordinary animal, so treat a strange one as untested.

## 4. When it comes back

1. Download it at once. Meshy deletes its copy after about three days. Write down the task number, settings and credits.
2. Run the `model-check` skill on it, against the approved drawing.
3. Look for these before any more work:

| What you see | Cause | What to do |
|---|---|---|
| Thin as a card from the front | One picture of a strange body | Front, side and back |
| Legs or arms welded together | They touched in the picture | Redraw with a gap |
| Neck twisted | Head was turned in the picture | Redraw facing the way the body does |
| A tuft, horn or toe missing | Too thin or hidden | Redraw it thicker and clear of the body |
| Round scales where feathers should be | Feathers drawn as round shapes | Long, separate, overlapping feathers |
| Shadow painted on the skin | Shadow in the picture | Redraw in even light |

Fix the picture, not the model, unless the fault is small. Show the person the checked result before rigging: a face or proportion they dislike is cheap to change now and expensive later.
