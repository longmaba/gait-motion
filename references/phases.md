# Walking phase guide

Based on [Nabe's illustrated article on walking and running](https://x.com/i/article/2134484442400067584) (shared in [this post](https://x.com/nabe_ai_dev_pt/status/2134499594671366246)) and [the author's gait-motion example](https://github.com/na-bey/gait-motion). These are animation cues from a worked example. The solver in this skill independently fits a walk to a measured pair of shoes and a specified stride.

## One side, sampled at 30 fps

A stride is 32 frames (1.067 seconds, 112.5 steps/min). Offset the other side by 16 frames. Sample at twice this rate for 60 fps, preserving the duration.

| Frames | Phase | What to look for |
|---|---|---|
| 0 | Initial contact | Heel arrives before toes. The knee is a little bent, the hip flexed, the opposite arm forward. |
| 1–3 | Loading response | Lower the forefoot as body weight transfers and the knee yields toward 16°. Both feet touch the ground. |
| 4–10 | Mid stance | Pass over a stationary sole. The stance knee lengthens toward 5°. Raise the body without locking the knee. |
| 11–15 | Terminal stance | Let the shin advance, then lift the heel. The ball begins to act as the pivot. |
| 16–19 | Pre-swing | Opposite heel arrives. Reduce the load on the trailing foot, then release its toes. Knee flexion approaches 44°. |
| 20–24 | Initial swing | Lift the foot and bring the thigh forward. Knee flexion peaks near 63° around frame 23. |
| 25–27 | Mid swing | Clear the floor while the ankle passes the support side. Start extending the knee. |
| 28–31 | Terminal swing | Decelerate the thigh and extend the shank, then tip the toes up before the next heel strike. |

## Coordinate the body

- Place weight over the stance leg. The sideways shift can peak around frame 5 and the frontal tilt around 6. A useful first pass at the author's scale is about 24 mm to each side, 33 mm total rise and fall, 3.4° roll and 4.8° yaw. Check the dimensions and timing independently.
- Derive pelvis height from bent-knee reach and actual ankle height. For thigh and shank lengths a,b and flexion k, the hip-to-ankle distance squared is a² + b² + 2ab cos(k). Subtract squared horizontal separation before taking the square root for vertical reach. Both legs constrain height in double support.
- A toe-up shoe rotates down about the heel. In flat support pin the contact while the shin travels forward. Roll over the forefoot at push-off. Integrate motion of the current contact to avoid dragging the shoe as the pivot changes.
- Lead with one hip and the opposite shoulder. For an eight-link spine the sample progresses through about 9%, 16%, 24%, 31%, 39%, 55%, 78%, 100% of the total pelvis-to-chest turn. Interpolate this curve over the actual spine. These are cumulative targets. The neck can cancel roughly a third and then three quarters of the remaining head error over two links.
- Give the ribcage a small forward inclination and counter-yaw. Allow forward reach at the clavicle, a soft elbow near 10° to the rear and around 30° to the front. Delay wrist and loose costume motion.

## Changes of gait

The example run has 20 frames at 30 fps, with contact through 7 and flight at 8–9 before the other foot lands. A faster walk still has double support. To build a run separately, add flight and a springier stance, increase trunk inclination, flex the elbows and recover the heel higher. Align transitions by planted side and normalized phase. Let torso preparation precede the lower-body transition. Recheck the final blended foot endpoints and solve any residual slide. The bundled script generates level walking only.
