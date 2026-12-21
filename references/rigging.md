# Rig checks in motion

Use these tests with the [phase table](phases.md). The walk and jog timing examples come from [Nabe's illustrated breakdown](https://x.com/i/article/2134484442400067584). The checks below apply the ideas to a new character.

## Measure the right thing

- Use the **3D distances** between joint centres to solve the legs. Measure a **projected angle** only when matching a profile drawing. A turned-out stance changes the projection. Keep the camera perpendicular to the travel direction.
- Put a forward-pointing marker on the foot that is horizontal in the neutral shoe pose. In the article's frame 15, the shin is 24° ahead of vertical and the shoe points 7° down. Their relative tilt in profile is 17°, while the difference between the thigh and shin gives roughly 9° of knee flexion. A high heel or offset ankle joint makes the ankle-to-toe vector a poor substitute for the marker.
- A hoof, rigid boot and flexible sneaker have different contact patches. For flexible shoes, distribute toe flex across several rows near the ball of the foot. Transform the sole samples **after** that bend and recompute the support and translation. Keep small internal ankle rolls from driving a rigid sole through the floor.

## Diagnose the mesh before changing the gait

| What you see | Check | Adjustment |
|---|---|---|
| Waist leans to the same side on both footfalls | Compare the rest mesh, both contact poses and the pelvis-to-chest line. Hide loose sleeves and props. | If the bones are centred but the torso is curved at rest, level and centre matching cross sections on a mesh copy. Include belt, seams and accessories that should move with the waist. Fade the correction at both ends and across the shoulders. Preserve split normals with the inverse transpose of the deformation gradient. Keep the alternating weight shift. |
| A knee snaps near extension | Plot hip-to-ankle reach, the hinge direction and angular speed across the seam. | Retain a little flexion. Shorten the stride or lower the pelvis smoothly. Maintain a stable knee pole through the passing pose. |
| The skeleton is sound but a bent knee pinches | Check the front, profile and rear three-quarter silhouette when straight, loaded and most flexed. | Blend the kneecap area toward a helper partway between thigh and shin. Allow a smaller patellar arc. Keep the crease behind the knee clear of broad calf influences. Test the actual exported skin. |
| Calf volume changes on the wrong beat | Compare the knee and ankle separately. A muscle path crossing both joints can shorten while one crossing only the ankle lengthens. | Use length as a shape cue. Drive apparent tension with a separate phase curve. A geometric path alone cannot establish muscle force. |
| A sleeve, skirt or tail crosses a prop | Inspect the mesh in side and rear views through both complete steps. | Attach each rigid prop to a real socket. Preserve grip, move loose geometry around the solved limbs and retest clearance. A nearest-vertex distance is a warning metric. Use triangle intersections if a collision guarantee is needed. |

## If a walk needs to transition to a jog

The bundled solver outputs a walk. Author a separate jog with its own support intervals. In the 20-frame example at 30 fps, one knee flexes from about 19° at contact to 45° at frame 3, then extends toward 26° by frame 7. Both feet leave the floor on frames 8–9 and 18–19. At frame 13 the recovering leg folds to approximately 99° before the thigh reaches its forward peak near 15.

1. Set phase 0 at left contact and 0.5 at right contact in both motions. Integrate phase using the changing cycles per second.
2. Prepare the trunk and arms first. Blend the lower body while both clips share the same support foot. In this example, just after 19/32 to just before 0.5 + 7/20 offers a shared right-support interval. Recompute it for different clips.
3. Evaluate the blended pose. Pin the planted patch in world space and solve the leg again if interpolation pulled it away. Release the floor constraint in flight. Check for a velocity jump when changing contact or wrapping phase.
