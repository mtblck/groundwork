---
name: hit-feel
description: Make hits, attacks, jumps and other actions in a game feel strong and quick to respond. Use when combat feels weak, floaty, sluggish or cheap, when planning or reviewing attack animations, screen shake, hit effects, impact sounds or camera follow, or before calling a fight finished.
---

# Hit feel

A hit is felt when everything agrees for a fraction of a second: the pose, the pause, the mark, the sound and the shake. If one is missing, more damage numbers won't help.

Frame counts here are at 60 a second. They are starting points, so put every one in a setting that can be changed while the game runs. How many tries you get decides how good it feels.

## When a hit feels weak, check in this order

1. **The pause.** Freeze attacker and target for a moment on contact. Longer for stronger hits: try 3 to 5 frames for light and 8 to 12 for heavy. Shake the target clearly and the attacker barely, big then settling. Shake only what is drawn, never what can be hit. Sideways on the ground; up and down as well in the air.
2. **The hit mark.** Put it where the two shapes meet. Use two or three clear shapes (a burst, sparks, a ring) with some dark in them so they show on a bright background. Keep it moving through the pause, keep it off the faces, and clear it quickly.
3. **The sound.** A hard start and a short tail. For a heavy hit, the main part should land within the pause.
4. **The shake and flash.** Three patterns, not one at three sizes: small is up and down only. Strongest first, then settle, less when the camera is close. Give players a way to turn it down.
5. **The poses.** See below.

## Attack poses

Each attack is stance, wind-up, strike, follow-through.

- **Wind-up:** change the pose a lot on the **first frame** after the button. That frame tells the player they were heard. Then hold it.
- **Strike:** cross the distance in about one frame. Smooth blending between poses is what makes an attack look soft.
- **Contact pose:** it stays on screen through the pause, so it is the one people remember. Exaggerate it, twist the body, avoid symmetry, and check its outline in solid black from the game's camera.
- **Follow-through:** the longest part. The hit usually lands in the first quarter to third. Hold the end of the swing, then return, and let the player move again before the return is over. Big attacks need a long recovery, or there is no risk in using them.
- **Being hit:** the first frame should look nothing like the stance. Vary it by where and how hard.

If it looks right, push it further. Things look smaller and calmer in the game than in the editor.

## Reading the enemy

A wind-up on an enemy is a promise. Make it large enough to see at game size, different for each attack, and the same length every time. If players say a hit was unfair, look here before touching damage.

## Moving

- **Slow is worse than hard.** Count the seconds when the player can't act: recoveries, fades, menus, getting back up after losing. Cut those first.
- **Jumps** feel stronger when the fall is faster than the rise.
- **The camera** should not follow a jump up and down exactly, or the jump has no height.
- **Ledges:** small steps inside an attack or dodge shouldn't walk the player off an edge.

## In turn-based fights

The pause, mark, sound and contact pose matter just as much, since the player only watches. Keep the whole exchange short, let a repeated move play faster, and make the strongest moment a weakness or a clever order of moves, not every hit.

## Check it

Film the hit and step through it frame by frame. Write down the frame of the button, first pose change, contact, pause length, end of pause, and when the player can move again. Then watch at full speed, once with no sound and once with your eyes off the effects. Change one thing at a time.
