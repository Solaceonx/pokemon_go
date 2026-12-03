"""set_end.SetEnd.run: a played set whose reward row is scrolled past its tiles to collect is scrolled back (twice at
most), not taken for a screen it does not know (2026-12-03: the 1-win tile hidden off the row's left edge)."""
import sys
import unittest
from pathlib import Path

from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "live"))
import set_end  # noqa: E402

PLAYED = ["GO BATTLE LEAGUE", "BASIC REWARDS", "2 wins", "3 wins", "BATTLE", "5/5 battles played"]


def runner(screens):
    s = object.__new__(set_end.SetEnd)
    s.collected, s.caught, s.throws = 0, False, 0
    s.events, s.screens = [], list(screens)
    s.shot = lambda: np.zeros((4, 4, 3), np.uint8)
    s.read = lambda a: [(t, 0.5, 0.5) for t in (s.screens.pop(0) if len(s.screens) > 1 else s.screens[0])]
    s.log = lambda kind, **kw: s.events.append((kind, kw.get("why")))
    s.swipe = lambda *a, **k: s.events.append(("swipe", a[-1]))
    s.tap = lambda *a, **k: s.events.append(("tap", a[2] if len(a) > 2 else None))
    s.save = lambda a, why: "saved"
    return s


class HiddenTile(unittest.TestCase):
    def test_scrolls_then_says_done(self):
        s = runner([PLAYED])
        with patch.object(set_end.time, "sleep"):
            why = s.run(10)
        self.assertIn("nothing is left to collect", why)
        self.assertEqual(sum(1 for e in s.events if e[0] == "swipe"), 2)

    def test_a_new_set_still_ends_it(self):
        s = runner([["GO BATTLE LEAGUE", "Choose a reward tier to enter the GO Battle League", "1/5 battles played"]])
        with patch.object(set_end.time, "sleep"):
            self.assertIn("offers a new set", s.run(5))


if __name__ == "__main__":
    unittest.main()
