# Gait Motion

A Codex skill and Python solver for creating a looping humanoid walk from leg lengths and shoe measurements. The solver moves the point of contact from heel to forefoot, fits the pelvis to the reach of both legs, and coordinates the shoulders and arms with the stride.

The output is a JSON file of pose targets and measurements. To animate a character, map the targets to the character’s bones and bake the result in your 3D tool or engine. The [skill](SKILL.md) explains how to do that. The sample runs without a model, renderer or API key.

## Try the solver

With Python available, run these commands from a terminal. Use a virtual environment if you prefer to keep the two Python dependencies separate.

```sh
git clone https://github.com/longmaba/gait-motion.git
cd gait-motion
python -m pip install -r requirements.txt
python scripts/walk.py references/profile.json motion.json --samples 64
```

You should get 64 poses over 1.067 seconds. The terminal prints the largest bone-length error, stance-height error, minimum swing clearance and knee angle range for each leg. With the included profile at 64 samples, expect about 2.16 mm of minimum swing clearance and knee flexion from 7° to 61°. Check the final skinned shoes separately after retargeting.

## Use with Codex

For a personal installation, clone the repository into your Codex skills directory instead of the working directory above.

```sh
git clone https://github.com/longmaba/gait-motion.git "$HOME/.codex/skills/gait-motion"
cd "$HOME/.codex/skills/gait-motion"
python -m pip install -r requirements.txt
```

Start a new session with your character project open and try this prompt.

> Use $gait-motion to make a 60 fps walk for my rig. Measure the shoe soles and both legs, preserve the original asset, and bake an in-place loop plus a forward-moving version. Check foot sliding and knee shape from the front and side.

## Adapt the walk

1. Copy [profile.json](references/profile.json). Enter measurements in metres with +Y up, +Z forward and +X toward the character’s left. Each shoe point is relative to its own ankle.
2. Set `stride` to the distance between two successive contacts of the same heel. The sample uses 1.22 m. Set `width` to the lateral distance between ankles during flat support.
3. Choose 32, 64 or 128 samples for 30, 60 or 120 fps. The duration stays fixed. Frame zero is left heel strike. Right heel strike occurs halfway through the cycle.
4. Map the targets into your rig’s local axes. For an in-place loop, repeat pose zero at the exact end time. For a travelling clip, add one stride of forward displacement over that interval.

The bundled solver covers straight, level walking with rigid shoes. The [phase guide](references/phases.md) and [rigging notes](references/rigging.md) cover the gait phases, knee volume, waist alignment, flexible shoes and how to approach a transition to jogging.

## Verify

```sh
python -m unittest discover -s tests -v
```

Tested with Python 3.11, NumPy 1.26 and SciPy 1.15.

## Credits

The gait timing and animation cues draw on [Nabe’s illustrated breakdown](https://x.com/i/article/2134484442400067584) and [companion project](https://github.com/na-bey/gait-motion). This repository contains an independent solver and a sample shoe profile.
