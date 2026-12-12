"""ManGo on the phone, the fixes from the 2026-12-10 ranked logs (handoff/mango/IMPROVEMENTS.md, changes 9 to 11).

- look_ahead asks ManGo about the energy the fast move under way will bring, also with change 3 (engine_sees setting
  ManGo's energy to the buttons' reading): on 2026-12-10 it asked about the energy as it was, ManGo said 'fast' and
  no throw was armed in 898 looks ahead (53 armed on 2026-12-09).
- charge_attacker_unsafe reads our bar where bars() last found it (a thin red sliver at low health).
- charge_target_uncertain says which test held the throw, and holds an unread name for 1 s at most.
"""
import collections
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
from pogo import android_screen as screen  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402
from pogo.tracker import Observation, Tracker  # noqa: E402
from tests.test_android_bars import RED, frame  # noqa: E402

GD = GameData()
CLEFABLE = GD.build("clefable", ["FAIRY_WIND", "MOONBLAST", "MYSTICAL_FIRE"])


def player(read=37.0, hp_share=0.8):
    p = object.__new__(pa.Player)
    p.logged = []
    p.log = lambda kind, t, **kw: p.logged.append((kind, kw))
    p.team, p.active = [CLEFABLE, GD.default("vigoroth"), GD.default("melmetal")], 0
    p.tracker = Tracker(GD, p.team)
    p.tracker.update(Observation(t=0.0, my_species="clefable", foe_species="machamp", my_left=3, foe_left=3))
    p.tracker.me.mon.hp = max(1, int(hp_share * CLEFABLE.hp))
    p.tracker.me.mon.energy = int(read)
    p.tracker.foe.lo = p.tracker.foe.hi = 0
    p.active_changed_at = -10.0
    p.my_bar_seen = collections.deque([(4.8, hp_share), (4.9, hp_share), (5.0, hp_share)], maxlen=12)
    p.switching = p.switch_wanted = p.armed = p.slow_pause = None
    p.names_seen = None
    p.hold_ended_at = 0.0
    p.reading_new_at = time.time() - 0.7
    p.last_fast_tap = time.time() - 0.1
    p.energy_read = (read, time.time())
    p.farm_for, p.farm_since = None, 0.0
    p.energy = lambda: read
    p.paid_bounds = lambda: None
    p.paid_floor_now = lambda: 0
    p.foe_extra = lambda foe: 0
    p.engine_calls = 0
    p.name = lambda d: str(d)
    p.mango = object()
    p.gd = GD
    p.throw_rules = False  # change 4: the low-health throws off for ManGo
    return p


class LookAheadEnergy(unittest.TestCase):
    def test_mango_is_asked_about_the_energy_ahead(self):
        p = player(read=37.0)  # 37 + Fairy Wind's 9 = 46: Mystical Fire (45) paid by the move under way
        shown = []
        p.engine = types.SimpleNamespace(act=lambda view: shown.append(view.me.mon.energy) or pa.CHARGED[1], cap_ms=150)
        p.look_ahead(5.0, p.view())
        self.assertEqual(shown, [46])
        self.assertIsNotNone(p.armed)
        self.assertEqual(CLEFABLE.charged[p.armed[0]].id, "MYSTICAL_FIRE")
        self.assertFalse(p.tapping)
        self.assertEqual(p.tracker.me.mon.energy, 37)  # put back after asking


class BarSeen(unittest.TestCase):
    """On test_android_bars' drawn frames: our bar read once with its borders, then a red sliver without them."""

    def setUp(self):
        for d in (screen._HINTS, screen._ACCEPTED, screen._DROPS):
            d.clear()
        screen.bars_held(frame(0.1, RED), 0.0)  # read with all its checks: its place is kept

    def test_sliver_where_the_bar_was(self):
        a = frame(0.04, RED, borders=False)
        self.assertNotIn("mine", screen.bars(a))  # what the guard went by
        self.assertTrue(screen.bar_seen(a, "mine"))
        self.assertTrue(screen.bar_seen(frame(0.5), "mine"))  # a whole bar, as bars() finds it

    def test_orange_sliver_where_the_bar_was(self):  # 20261211-180117: all that was left of Clefable's bar was orange
        a = frame(0.05, (250, 155, 10))
        self.assertNotIn("mine", screen.bars(a))
        self.assertTrue(screen.bar_seen(a, "mine"))

    def test_empty_outline_where_the_bar_was(self):  # 20261211-185904: Vigoroth's bar at a health or two, no fill
        a = frame(0.0)
        self.assertNotIn("mine", screen.bars(a))
        self.assertTrue(screen.bar_seen(a, "mine"))

    def test_gone_bar(self):
        self.assertFalse(screen.bar_seen(frame(0.0, RED, borders=False), "mine"))

    def test_no_place_yet(self):
        screen._HINTS.clear()
        self.assertFalse(screen.bar_seen(frame(0.04, RED, borders=False), "mine"))

    def test_nothing_given_out_or_kept(self):
        accepted, hints = dict(screen._ACCEPTED), dict(screen._HINTS)
        screen.bar_seen(frame(0.5), "mine")
        self.assertEqual((screen._ACCEPTED, screen._HINTS), (accepted, hints))

    def test_count_catching_up_with_a_known_faint(self):  # 20261211-191628: Vigoroth's faint counted after Clefable came in
        p = player(hp_share=0.5)
        p.my_left_seen = 2
        for i in (1, 2):
            p.tracker.me.team[i].hp = 0  # Vigoroth and Melmetal known down: Clefable, the last, is out
        orig = (screen.left, screen.header_types)
        screen.left, screen.header_types = (lambda a, s: 1), (lambda a, s: [])
        try:
            self.assertFalse(p.charge_owner_changed(frame(0.5)))
            p.tracker.me.team[1].hp = 50  # Vigoroth not known down: the count falling is the one out fainting
            self.assertTrue(p.charge_owner_changed(frame(0.5)))
        finally:
            screen.left, screen.header_types = orig

    def test_guard_lets_a_low_one_throw(self):
        p = player(hp_share=0.05)
        p.my_left_seen = 3
        orig = (screen.left, screen.header_types)
        screen.left, screen.header_types = (lambda a, s: 3), (lambda a, s: [])
        try:
            self.assertFalse(p.charge_attacker_unsafe(frame(0.05, RED, borders=False)))
            self.assertTrue(p.charge_attacker_unsafe(frame(0.0, RED, borders=False)))
        finally:
            screen.left, screen.header_types = orig


class TargetUncertain(unittest.TestCase):
    def player(self, known):
        p = player()
        p.names = types.SimpleNamespace(species="machamp", read_sig=object(), known=lambda rgb: known)
        return p

    def run_with_hud(self, fn):
        orig = (screen.header_visible, screen.header_types)
        screen.header_visible, screen.header_types = (lambda a: True), (lambda a, s: ["fighting"])
        try:
            return fn()
        finally:
            screen.header_visible, screen.header_types = orig

    def test_unread_name_says_so_then_lets_go(self):
        p = self.player(known=False)
        rgb = np.zeros((4, 4, 3), np.uint8)
        self.assertEqual(self.run_with_hud(lambda: p.charge_target_uncertain(rgb, "machamp")), "their name unread")
        p._charge_name_unknown_since = time.time() - pa.CHARGE_NAME_HOLD_S - 0.1
        self.assertIsNone(self.run_with_hud(lambda: p.charge_target_uncertain(rgb, "machamp")))

    def test_another_species_still_holds(self):
        p = self.player(known=True)
        p.names.species = "lapras"
        rgb = np.zeros((4, 4, 3), np.uint8)
        self.assertEqual(self.run_with_hud(lambda: p.charge_target_uncertain(rgb, "machamp")), "their name reads another")

    def test_read_name_and_types_pass(self):
        p = self.player(known=True)
        rgb = np.zeros((4, 4, 3), np.uint8)
        self.assertIsNone(self.run_with_hud(lambda: p.charge_target_uncertain(rgb, "machamp")))


if __name__ == "__main__":
    unittest.main()
