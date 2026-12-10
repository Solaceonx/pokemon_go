"""The live player's throws (2026-12-01): a low one throws only in danger (could_faint), and a throw the engine chose stands
against its own change of mind for KEEP_THROW_S (keep_throw)."""
import importlib.util
import sys
import time
import types
import unittest
from unittest.mock import patch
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


class CountOnlyThrow(unittest.TestCase):
    def test_unpaid_frame_leaves_fast_taps_running(self):
        p = player()
        p.phone = NS(frame=lambda: (None, 0))
        p.active, p.names = 0, NS(species="rillaboom")
        p.tapping = True
        p.charge_paid_on_frame = lambda *_: False
        for t in (1.0, 1.03, 1.07):
            p.throw(t, 1, GD.moves["MYSTICAL_FIRE"], count_only=True)
        self.assertTrue(p.tapping)
        self.assertEqual(p.logged, ["throw_cancelled"])

    def test_stale_name_after_faint_cannot_authorize_a_charge(self):
        p = player()
        p.tapping = True
        p.last_mon_count_at = 1.0
        p.names = NS(my_name_at=0.9)
        p.throw(1.1, 1, GD.moves["MYSTICAL_FIRE"])
        self.assertTrue(p.tapping)
        self.assertEqual(p.logged, ["throw_cancelled"])


class ChargePayment(unittest.TestCase):
    def setUp(self):
        self.p = p = player()
        p.active = p.energy_read_slot = 0
        p.team = [NS(charged=[GD.moves["EARTH_POWER"], GD.moves["DRUM_BEATING"]])]
        p.switching = p.queued = p.pending_mine = None
        p.energy_read = (36, time.time() - 0.4)
        p.paid_floor_now = lambda: 0
        p.visibly_paid = lambda _: []

    def paid(self, rims=(28, 125), current=None):
        with (patch.object(pa.screen, "header_visible", return_value=True),
              patch.object(pa.screen, "button_rim", side_effect=lambda _, k: rims[k]),
              patch.object(pa.screen, "my_energy", return_value=current)):
            return self.p.charge_paid_on_frame(object(), 1, 35)

    def test_recent_debounced_fill_survives_flashing_drawn_button(self):
        self.assertTrue(self.paid())

    def test_hidden_button_rejects_even_confirmed_energy(self):
        self.assertFalse(self.paid(rims=(28, 0)))

    def test_current_underpayment_overrides_cached_energy(self):
        self.assertFalse(self.paid(current=31))

    def test_a_switch_or_charge_invalidates_previous_fill(self):
        self.p.energy_read_slot = 1
        self.assertFalse(self.paid())
        self.p.energy_read_slot = 0
        self.p.spent_at = time.time()
        self.assertFalse(self.paid())

    def test_old_fill_needs_fresh_evidence(self):
        self.p.energy_read = (36, time.time() - 1)
        self.assertFalse(self.paid())
        self.assertTrue(self.paid(current=35))


class MangoEnergy(unittest.TestCase):
    def test_mango_sees_button_energy_and_restores_the_tracker(self):
        p = player()
        p.mango = "checkout"
        p.tracker = NS(me=NS(mon=NS(energy=47)), foe=None)
        p.paid_bounds = lambda: None
        p.paid_floor_now = lambda: 0
        p.energy = lambda: 31.8
        with p.engine_sees():
            self.assertEqual(p.tracker.me.mon.energy, 31)
        self.assertEqual(p.tracker.me.mon.energy, 47)

        p.paid_floor_now = lambda: 35
        with p.engine_sees():
            self.assertEqual(p.tracker.me.mon.energy, 35)
        self.assertEqual(p.tracker.me.mon.energy, 47)

    def test_native_engine_keeps_the_tracker_energy(self):
        p = player()
        p.mango = None
        p.tracker = NS(me=NS(mon=NS(energy=47)), foe=None)
        p.paid_bounds = lambda: None
        p.energy = lambda: 31.8
        with p.engine_sees():
            self.assertEqual(p.tracker.me.mon.energy, 47)


class HeldSwitch(unittest.TestCase):
    def setUp(self):
        self.p = p = player()
        p.active, p.decision, p.fight_total = 1, FAST, 20.0
        self.view = NS(foe=NS(build=NS(species_id="medicham")), legal=lambda: [FAST, SWITCH[2]])
        p.defer_switch(98.2, self.view, 2)

    def test_switch_survives_a_charged_animation(self):
        self.p.fight_total += 0.3
        self.p.resume_held_switch(109.0, self.view)
        self.assertEqual(self.p.decision, SWITCH[2])

    def test_switch_expires_on_a_new_matchup_or_during_fighting(self):
        self.view.foe.build.species_id = "azumarill"
        self.p.resume_held_switch(98.4, self.view)
        self.assertIsNone(self.p.held_switch)
        self.assertEqual(self.p.decision, FAST)
        self.p.defer_switch(98.5, self.view, 2)
        self.p.fight_total += 1.6
        self.p.resume_held_switch(100.2, self.view)
        self.assertIsNone(self.p.held_switch)
        self.assertEqual(self.p.decision, FAST)

    def test_held_switch_waits_through_isolated_button_like_frames(self):
        self.p.unlit_charge_outlines = lambda _look, rgb: rgb
        for t, visible in ((106.00, True), (106.03, False), (106.37, True), (106.40, False),
                           (108.57, True), (108.62, True)):
            self.assertFalse(self.p.held_switch_has_controls(t, None, visible))
        self.assertTrue(self.p.held_switch_has_controls(108.69, None, True))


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
