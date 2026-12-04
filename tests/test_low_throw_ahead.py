"""The low-health throw armed ahead (Player.low_throw_ahead, look_ahead): when ours is low and in danger and the fast move
under way pays for a charged move, the fast taps stop and the move goes the moment its button lights, without asking the
engine (2026-12-04, 031246: Clefable on 4%, the engine asked ahead said 'fast', the next Fairy Wind was queued, and the
throw tapped 0.6 s later did not go before it fainted). And the wider danger check (POGO_DANGER=wide, off by default)."""
import collections
import importlib.util
import sys
import time
import types
import unittest
from pathlib import Path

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


def player(hp_share, foe="machamp", read=37.0, foe_energy=0):
    p = object.__new__(pa.Player)
    p.logged = []
    p.log = lambda kind, t, **kw: p.logged.append((kind, kw))
    p.team, p.active = [CLEFABLE, GD.default("vigoroth"), GD.default("melmetal")], 0
    p.tracker = Tracker(GD, p.team)
    p.tracker.update(Observation(t=0.0, my_species="clefable", foe_species=foe, my_left=3, foe_left=3))
    p.tracker.me.mon.hp = max(1, int(hp_share * CLEFABLE.hp))
    p.tracker.me.mon.energy = int(read)
    p.tracker.foe.lo = p.tracker.foe.hi = foe_energy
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
    p.engine = types.SimpleNamespace(act=lambda view: (_ for _ in ()).throw(AssertionError("engine asked")), cap_ms=150)
    p.engine_sees = lambda: __import__("contextlib").nullcontext()
    p.engine_calls = 0
    p.name = lambda d: str(d)
    return p


class ArmedAhead(unittest.TestCase):
    def test_low_and_in_danger_arms_without_the_engine(self):
        p = player(0.04)  # 37 + Fairy Wind's 9 = 46: Mystical Fire (45) paid by the move under way
        p.look_ahead(5.0, p.view())
        self.assertIsNotNone(p.armed)
        self.assertEqual(CLEFABLE.charged[p.armed[0]].id, "MYSTICAL_FIRE")
        self.assertFalse(p.tapping)
        kind, kw = p.logged[-1]
        self.assertEqual(kind, "armed")
        self.assertTrue(kw.get("low"))

    def test_healthy_asks_the_engine(self):
        p = player(0.80)
        asked = []
        p.engine = types.SimpleNamespace(act=lambda view: asked.append(1) or pa.FAST, cap_ms=150)
        p.look_ahead(5.0, p.view())
        self.assertEqual(asked, [1])
        self.assertIsNone(p.armed)

    def test_not_paid_by_the_move_under_way(self):
        p = player(0.04, read=30.0)  # 30 + 9 = 39: nothing paid; the engine is not asked either
        p.look_ahead(5.0, p.view())
        self.assertIsNone(p.armed)

    def test_not_while_a_switch_is_wanted(self):
        p = player(0.04)
        p.switch_wanted = 1
        asked = []
        p.engine = types.SimpleNamespace(act=lambda view: asked.append(1) or pa.FAST, cap_ms=150)
        p.look_ahead(5.0, p.view())
        self.assertEqual(asked, [1])  # the usual way
        self.assertIsNone(p.armed)

    def test_no_view_is_the_usual_way(self):
        p = player(0.04)
        self.assertIsNone(p.low_throw_ahead(5.0, None, CLEFABLE, 37.0, 46.0))


class WideDanger(unittest.TestCase):
    def tearDown(self):
        pa.DANGER_WIDE = False

    def test_off_by_default(self):
        self.assertFalse(pa.DANGER_WIDE)

    def test_under_ten_percent_always(self):
        p = player(0.08, foe="jellicent")
        view = p.view()
        pa.DANGER_WIDE = True
        self.assertTrue(p.could_faint(view, 0.08))

    def test_their_charged_move_within_the_margin(self):
        # a charged move one margin past their count: only the wide check sees it
        p = player(0.30, foe="machamp", foe_energy=30)
        view = p.view()
        cheapest = min(m.energy for m in view.foe.build.charged)
        fast = view.foe.build.fast
        hits = -(-max(pa.DANGER_TURNS, CLEFABLE.fast.turns) // fast.turns)
        p.tracker.foe.lo = p.tracker.foe.hi = cheapest - hits * fast.energy_gain - 1  # just out of reach
        view = p.view()
        narrow = p.could_faint(view, 0.30)
        pa.DANGER_WIDE = True
        wide = p.could_faint(view, 0.30)
        # Machamp's Cross Chop (35, 36 damage) is out of reach by the count, in reach with the margin
        self.assertFalse(narrow)
        self.assertTrue(wide)


if __name__ == "__main__":
    unittest.main()
