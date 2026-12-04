"""Retaps of a charged move not yet taken, with ours low (Player.throw's wait). 2026-12-04, the third account: Clefable on
15% (its last Pokémon) and on 19% tapped Mystical Fire once, the game did not take the tap, and with no retap under 20% of
our bar it stood 4 s with no fast moves; Altaria's Sky Attack and Forretress's Earthquake went first. The retap stays off
with our bar unread (2026-11-22: a retap with the bar unread for 3 s landed on the replacement prompt), unless ours is
the last one, when no prompt can come."""
import importlib.util
import sys
import time
import types
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "live"))
_stub = "cv2" not in sys.modules and importlib.util.find_spec("cv2") is None
if _stub:
    sys.modules["cv2"] = types.ModuleType("cv2")
try:
    import play_android as pa  # noqa: E402
finally:
    if _stub:
        del sys.modules["cv2"]
from pogo.gamedata import GameData  # noqa: E402
from pogo.tracker import Observation, Tracker  # noqa: E402

GD = GameData()
CLEFABLE = GD.build("clefable", ["FAIRY_WIND", "MOONBLAST", "MYSTICAL_FIRE"])


class Retapped(Exception):
    pass


def player(mine_bar, left):
    p = object.__new__(pa.Player)
    p.logged, p.touched = [], []
    p.log = lambda kind, t, **kw: p.logged.append(kind)
    p.now = lambda: 1.0
    p.names = types.SimpleNamespace(species="forretress", read_at=0.9, offer=lambda rgb, t: None, ocr=None)
    p.foe_seen_species = "forretress"
    p.team, p.active = [CLEFABLE, GD.default("rillaboom"), GD.default("clodsire")], 0
    p.tracker = Tracker(GD, p.team)
    p.tracker.update(Observation(t=0.0, my_species="clefable", foe_species="forretress", my_left=left, foe_left=1))
    p.my_left_seen = left
    p.queued, p.practised, p.tapping = None, {}, True
    p.label_move = lambda rgb, k: None
    p.header_says = lambda: 0
    p.clear_of_fast_taps = lambda: None
    p.foe_name_new = lambda: False
    p.paid_floor_now = lambda: 0
    p.read_energy = lambda rgb, when: None
    p.watch_hits = lambda t, bars: None
    p.queue_throw = lambda *a, **kw: None
    p.energy = lambda: None
    p._floors = lambda: {}
    p.t0, p.frame_t, p.off_time, p.fight_frame_t = 0.0, None, 0.0, 0.0
    p.their_move_until = 0.0
    black = np.zeros((2400, 1080, 3), dtype=np.uint8)

    def next_frame(last, timeout=0.3):
        time.sleep(0.1)
        return black, time.time()
    p.phone = types.SimpleNamespace(frame=lambda: (black, time.time()), next_frame=next_frame)

    def touch(point, note):
        p.touched.append(note)
        if "again" in note:
            raise Retapped
    p.touch = touch
    bars = {"theirs": 0.4} if mine_bar is None else {"mine": mine_bar, "theirs": 0.4}
    p.fakes = dict(bars=lambda rgb: dict(bars), header_visible=lambda rgb: True, button_rim=lambda rgb, k: 20,
                   my_energy=lambda rgb, costs: 30.0,  # under Mystical Fire's 45: the wait ends after three frames
                   button_labels=lambda rgb: [None, None], replace_prompt=lambda rgb: False,
                   shield_prompt=lambda rgb: False, countdown=lambda rgb: False, paid_shades=lambda rgb, k: None,
                   cue=lambda ocr, rgb: None)
    return p


class LowRetap(unittest.TestCase):
    def setUp(self):
        self.saved = {}
        self.minigame_on = pa.minigame_on
        pa.minigame_on = lambda rgb, move, any_type=False: False

    def tearDown(self):
        for name, f in self.saved.items():
            setattr(pa.screen, name, f)
        pa.minigame_on = self.minigame_on

    def run_throw(self, p):
        for name, f in p.fakes.items():
            self.saved.setdefault(name, getattr(pa.screen, name))
            setattr(pa.screen, name, f)
        p.throw(1.0, 1, CLEFABLE.charged[1])

    def test_retapped_with_ours_low_and_its_bar_showing(self):
        p = player(0.15, left=2)
        with self.assertRaises(Retapped):
            self.run_throw(p)

    def test_not_retapped_with_our_bar_unread(self):
        p = player(None, left=2)
        self.run_throw(p)
        self.assertEqual(p.touched, ["charged move 2: Mystical Fire"])
        self.assertIn("throw_not_taken", p.logged)

    def test_retapped_with_our_bar_unread_when_ours_is_the_last(self):
        p = player(None, left=1)
        with self.assertRaises(Retapped):
            self.run_throw(p)


if __name__ == "__main__":
    unittest.main()
