---
name: gait-motion
description: Design, retarget, bake and check grounded 3D humanoid walk cycles on existing rigs in Blender, glTF or game engines. Use for character walking demos, gait timing from Nabe’s article, foot sliding, heel-to-toe contact, knee popping, pelvic sway, spine counterrotation, arm swing or matching a moving floor to a loop. Includes a walk solver for measured shoes, plus guidance for running transitions.
---

# Gait motion

Start with a copy of the user's rig. Preserve the mesh, skin, accessories, rest transforms and material identities. Prefer the character already used by the game. Confirm the cast visually and inspect existing clips for hand grips, twist axes, corrective bones and prop attachments.

## Measure in a common frame

1. Work in metres, Y up, +Z forward, +X anatomical left. Rotations multiply column vectors. Normalize the root once. Keep a rigid basis conversion back into the imported armature. Check facing using the nose **and** toes.
2. Locate the centres of the two femoral heads, knees and ankle pivots in world space. Measure 3D hip separation and individual hip–knee and knee–ankle distances. Shift the root by the offset between its pivot and the hip midpoint. Preserve each bone's roll.
3. Use the actual deformed shoe vertices. Subtract the ankle, undo each boot's bind yaw and wedge pitch, then measure heel, ball and toe in this neutral frame. A convex hull of the YZ projection retains the support points of a rigid sole. Exclude straps and cloth. A flat shoe has negative Y at the sole. Test heel strike, flat support and heel lift separately.
4. Read [phase notes](references/phases.md) for timing, contact order, spine distribution and source attribution. Treat its angles as starting values and check the specific character. Use the [rig checks](references/rigging.md) for waist offsets, pinched knees, ankle measurements, deforming shoes, costume collisions or a walk-to-jog transition.

## Generate a walk

With Python, NumPy and SciPy available, copy [the profile](references/profile.json) to a working folder. Replace the sample values, then run from the skill directory.

```sh
python scripts/walk.py path/to/profile.json path/to/motion.json --samples 64
```

- `hips` is the distance between hip joints. `stride` is the distance between successive contacts of the **same foot**. `width` is the side-to-side ankle separation at flat support. All are metres. `amplitude` scales pelvis and shoulder twist plus arm swing. `bias` optionally sets static pelvic roll in degrees, otherwise the solver estimates it from standing heights.
- Each of `L` and `R` needs positive `upper` and `lower` lengths plus `sole`, a list of ankle-relative XYZ points. Optional `yaw` is positive toward the character's left. `heel` and `lift` are positive heel-contact and push-off pitch magnitudes in degrees. `reach` is ankle Z at contact.
- The solver targets a human-like, forward, level walk with rigid footwear. Keep stride around 1.5–1.65 times the hip-to-ankle length initially. Inspect the result before increasing it. For a flexible toe joint, transform the forefoot samples separately and re-solve the rolling contact with the changed sole.
- Output contains duration in seconds, frames in [0,1) and diagnostics. 32, 64 and 128 samples play at 30, 60 and 120 fps respectively. For scripting, import `generate(profile, samples=64)` and `metrics(profile, frames)` from `scripts/walk.py`. With no numerical libraries, use the phase notes and an existing two-bone IK rig in the target DCC.

## Bind and bake

1. In each frame `pelvis` is the hip midpoint. `hips`, `chest` and `head` are upright anatomical world rotation matrices. Correct the imported bind axes before using them. For each side `hip`, `knee` and `ankle` are world points in the translating character frame. Align thigh and shin to the solved segments with a shared lateral hinge axis. Match `foot` to the neutral shoe frame and undo its bind correction. Preserve the existing knee and elbow volume helpers.
2. Use `spine_share(hips, chest, fraction)` for cumulative rotation through the spine. Stabilize the head via the neck. `arm` gives upper arm forward pitch, elbow flexion, outward abduction, forward clavicle swing and wrist curl in degrees. Swing opposite the same-side leg. Respect a carrying hand's grip and adjust that side's arc.
3. Drive skirts from the solved legs. Add delayed hair, tail and sleeve follow-through. Make attachments follow their real sockets. Use periodic inputs or preroll secondary motion to convergence.
4. Convert targets to **local** transforms with the evaluated parent's inverse. Normalize quaternion signs across samples. Write a duplicate of frame zero at the exact duration. In-place playback needs a floor moving at minus stride divided by duration. For a travelling clip, add phase times stride to the root's forward axis and end one stride ahead. Apply travel once.

## Verify after import

Check both sides at each contact, compression, passing pose and peak swing. Scrub front, profile and rear at normal speed and quarter speed. Check shoes against a marked floor, leg lengths, knee direction, shoulder counterrotation and secondary overlap. Measure the **skinned vertices** again after export. For a human-scale asset aim for less than 2 mm stance height error, no swing penetration and less than 2 mm sliding during flat support. During a roll, compare one material point across an interval. The index of the lowest point may change. Inspect angular velocity through the loop seam. Report measured errors and untested cases separately. Deliver the playable result with source or baked clips, retaining the originals.
