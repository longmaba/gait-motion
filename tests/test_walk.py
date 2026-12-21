"""Exercise the public command with the bundled measurements and no rig."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "references" / "profile.json"


class WalkTests(unittest.TestCase):
    def test_sample_cycle(self):
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
        for count in (32, 64, 128):
            with self.subTest(samples=count), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / "motion.json"
                run = subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "scripts" / "walk.py"),
                        str(PROFILE),
                        str(target),
                        "--samples",
                        str(count),
                    ],
                    cwd=tmp,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(run.returncode, 0, run.stderr)
                result = json.loads(target.read_text(encoding="utf-8"))
                self.assertEqual(result["metrics"], json.loads(run.stdout))
                self.assertAlmostEqual(result["duration"], 32 / 30)
                frames = result["frames"]
                self.assertEqual(len(frames), count)
                for i, frame in enumerate(frames):
                    self.assertAlmostEqual(frame["phase"], i / count)
                    for side, offset in (("L", 0), ("R", count // 2)):
                        leg, spec = frame[side], profile[side]
                        contact = (i - offset) % count <= 19 * count // 32
                        self.assertEqual(leg["contact"], contact)
                        hip, knee, ankle = (
                            np.asarray(leg[k]) for k in ("hip", "knee", "ankle")
                        )
                        self.assertAlmostEqual(
                            np.linalg.norm(hip - knee), spec["upper"]
                        )
                        self.assertAlmostEqual(
                            np.linalg.norm(knee - ankle), spec["lower"]
                        )
                        sole = np.array(spec["sole"]) @ np.array(leg["foot"]).T + ankle
                        lowest = float(sole[:, 1].min())
                        if contact:
                            self.assertAlmostEqual(lowest, 0.0)
                        else:
                            self.assertGreater(lowest, 0.0)


if __name__ == "__main__":
    unittest.main()
