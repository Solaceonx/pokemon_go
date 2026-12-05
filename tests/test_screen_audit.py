"""Task 57: the audit's run finder and its proofs from a live log (scripts/live/screen_audit.py)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "live"))
import screen_audit as sa  # noqa: E402


class Sustained(unittest.TestCase):
    def test_believed_after_the_hold(self):
        t = np.arange(0, 2, 0.1)
        on = (t >= 0.5) & (t < 1.2)
        self.assertEqual([round(x, 1) for x in sa.sustained(t, on)], [0.8])

    def test_flash_not_believed(self):
        t = np.arange(0, 2, 0.1)
        on = (t >= 0.5) & (t < 0.7)
        self.assertEqual(sa.sustained(t, on), [])

    def test_gap_restarts_the_run(self):
        t = np.array([0.0, 0.1, 0.2, 0.6, 0.7, 0.8, 0.9])
        on = np.ones(len(t), bool)
        self.assertEqual([round(x, 1) for x in sa.sustained(t, on)], [0.9])


class Audit(unittest.TestCase):
    def test_found_missed_and_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            saved = sa.FRAMES
            sa.FRAMES = tmp
            try:
                t = np.arange(0, 60, 0.1).astype(np.float32)
                cd = ((t > 10) & (t < 14)) | ((t > 40) & (t < 42))  # one before a banner, one alone
                flags = np.zeros((len(t), 4), bool)
                flags[:, 0] = cd
                flags[:, 2] = True
                rims = np.where(cd[:, None], 2.0, 50.0).astype(np.float16).repeat(2, 1)
                np.savez(tmp / "20261205-000001.npz", t=t, flags=flags, rims=rims,
                         top=np.zeros((len(t), 24, 24, 3), np.uint8))
                rows = [{"t": 0.0, "kind": "start", "epoch": 1.0},
                        {"t": 18.0, "kind": "their_charged_named", "move": "SHADOW_BALL", "prompted": False},
                        {"t": 30.0, "kind": "their_charged_named", "move": "SHADOW_BALL", "prompted": False}]
                (tmp / "20261205-000001.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
                s = sa.audit(["20261205-000001"], tmp, sa.Reader("today"))
            finally:
                sa.FRAMES = saved
        self.assertEqual((s["banners"], s["found"], s["unwarned_found"]), (2, 1, 1))
        self.assertEqual(s["false"], 1)
        self.assertEqual(s["missed"], [("20261205-000001", 30.0, "SHADOW_BALL")])


if __name__ == "__main__":
    unittest.main()
