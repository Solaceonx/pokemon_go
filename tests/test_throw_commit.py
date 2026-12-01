"""The live player's throws (2026-12-01): a low one throws only in danger (could_faint), and a throw the engine chose stands
against its own change of mind for KEEP_THROW_S (keep_throw)."""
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
from pogo.battle import CHARGED, FAST, SWITCH, Mon  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402

GD = GameData()
NS = types.SimpleNamespace


def player():
    p = object.__new__(pa.Player)
    p.logged = []
    p.log = lambda kind, t, **kw: p.logged.append(kind)
    return p


class CouldFaint(unittest.TestCase):
    """20261128-090802 at 139 s: Clodsire on 78 of 213 threw Stone Edge into Houndoom on 21 of 118 with 23 energy."""

    def ask(self, hp, foe_hp, hi, shields=1):
        cl = GD.build("clodsire", ["POISON_STING", "STONE_EDGE", "EARTHQUAKE"])
        foe = Mon(GD.build("houndoom", ["SNARL", "FOUL_PLAY", "FLAMETHROWER"]), hp=foe_hp)
        p = player()
        p.tracker = NS(foe=NS(mon=foe, hi=hi))
        return p.could_faint(NS(me=NS(mon=Mon(cl, hp=hp), shields=shields), foe=foe), hp / cl.hp)

    def test_no_danger_at_78_with_no_move_in_reach(self):
        self.assertFalse(self.ask(78, 21, 10))

    def test_danger_when_fast_moves_alone_would_do_it(self):
        self.assertTrue(self.ask(4, 21, 0))

    def test_danger_when_a_charged_move_in_reach_would_do_it_shield_or_not(self):
        self.assertTrue(self.ask(40, 90, 100, shields=1))


class KeepThrow(unittest.TestCase):
    def setUp(self):
        cl = GD.build("clodsire", ["POISON_STING", "STONE_EDGE", "EARTHQUAKE"])
        self.p = p = player()
        p.team, p.active, p.energy = [cl], 0, lambda: 60.0
        self.foe = Mon(GD.default("houndoom"))
        self.view = NS(me=NS(mon=Mon(cl, energy=60)), foe=self.foe)
        p.tracker = NS(me=NS(mon=NS(energy=60)))

    def says(self, decision, t=1.0):
        self.p.decision = decision
        self.p.keep_throw(t, self.view)
        return self.p.decision

    def test_a_change_of_mind_does_not_stop_the_throw(self):
        self.says(CHARGED[0])
        self.assertEqual(self.says(FAST), CHARGED[0])
        self.assertIn("kept_throw", self.p.logged)

    def test_not_after_the_time_is_up(self):
        self.says(CHARGED[0])
        self.p.engine_throw = (self.p.engine_throw[0], time.time() - pa.KEEP_THROW_S - 0.1)
        self.assertEqual(self.says(FAST), FAST)

    def test_not_once_their_move_came(self):
        self.says(CHARGED[0])
        self.p.their_throw_at = time.time() + 0.01
        self.assertEqual(self.says(FAST), FAST)

    def test_not_when_it_is_no_longer_paid(self):
        self.says(CHARGED[0])
        self.p.energy = lambda: 20.0
        self.assertEqual(self.says(FAST), FAST)

    def test_not_when_our_fast_move_finishes_it(self):
        self.says(CHARGED[0])
        self.foe.hp = 1
        self.assertEqual(self.says(FAST), FAST)

    def test_not_against_another_pokemon(self):
        self.says(CHARGED[0])
        self.view.foe = Mon(GD.default("azumarill"))
        self.assertEqual(self.says(FAST), FAST)

    def test_a_switch_is_left_alone_and_ends_it(self):
        self.says(CHARGED[0])
        self.assertEqual(self.says(SWITCH[1]), SWITCH[1])
        self.assertEqual(self.says(FAST), FAST)

    def test_nothing_chosen_nothing_kept(self):
        self.assertEqual(self.says(FAST), FAST)


if __name__ == "__main__":
    unittest.main()
