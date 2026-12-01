"""Charge plans use the existing battle engine for counters, timing, and energy."""
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from pogo.agents import Masher
from pogo.battle import Battle, CHARGED, FAST, Mon
from pogo.engine import Engine, _ChargePlan, _First
from pogo.evaluation import Evaluator
from pogo.tracker import Observation, Tracker
from tests.test_ice_beam_review import GD, LoggedView, Q, pa

ROOT = Path(__file__).resolve().parent.parent


class EngineChargePlans(unittest.TestCase):
    def setUp(self):
        self.positions = json.loads((ROOT / "tests/data/premature_charge_loss.json").read_text())
        self.evaluator = Evaluator.load(ROOT / "runs/eval/eval.npz")

    def position(self, index):
        return LoggedView(GD, self.positions[index]["view"])

    def test_scores_waiting_for_earthquake_against_both_recorded_targets(self):
        for i in (0, 1):
            with self.subTest(position=i):
                view = self.position(i)
                mon = view.me.mon
                mon.energy = max(mon.energy, mon.build.charged[0].energy)
                pilot = Engine(self.evaluator, GD.meta(50), horizon=40, samples=24, edge=.03, rollout="bot",
                               judge="turn", q=Q, seed=211, charge_plans=True)
                self.assertEqual(pilot._choose_move(view), FAST)
                scores = {(wait, move): score for wait, move, score in pilot.last_charge_plan["values"]}
                self.assertIn((0, CHARGED[0]), scores)
                waiting = [score for (wait, move), score in scores.items() if wait and move == CHARGED[1]]
                self.assertTrue(waiting)
                self.assertGreater(max(waiting), scores[0, CHARGED[0]])

    def test_waits_on_corrected_view_from_the_failed_swalot_replay(self):
        view = self.position(0)
        view.turn = 89
        view.me.mon.hp, view.me.mon.energy = 72, 55
        view.foe.hp, view.foe.energy, view.foe_busy = 141, 37, 1
        view.foe_energy_odds = {13: .083, 25: .125, 37: .333, 49: .333, 61: .125}
        for seed in (1711, 1721, 1724, 1726, 1730):
            with self.subTest(seed=seed):
                pilot = Engine(self.evaluator, GD.meta(50), horizon=40, samples=32, edge=.03,
                               rollout="bot", judge="turn", q=Q, seed=seed, charge_plans=True)
                self.assertEqual(pilot._choose_move(view), FAST)
                self.assertEqual(pilot.last_charge_plan["rounds"], 32)

    def test_only_legacy_decisions_add_margin_to_the_tracked_energy(self):
        view = self.position(0)
        player = object.__new__(pa.Player)
        player.engine = SimpleNamespace(charge_plans=True)
        player.paid_bounds = lambda: None
        tracked = SimpleNamespace(mon=view.foe, lo=25, hi=25)
        player.tracker = SimpleNamespace(me=view.me, foe=tracked)
        for live, expected in ((False, 25), (True, 37)):
            player.live = live
            with player.engine_sees():
                self.assertEqual((view.foe.energy, tracked.lo, tracked.hi), (expected,) * 3)
            self.assertEqual((view.foe.energy, tracked.lo, tracked.hi), (25,) * 3)

    def test_phase_uses_the_actual_hit_time_and_expires_on_a_pause(self):
        source = self.position(0)
        tracker = Tracker(GD, [mon.build for mon in source.me.team])
        tracker.update(Observation(0, foe_species="swalot"))
        tracker.foe.mon.build = source.foe.build  # Infestation takes three turns.
        tracker.update(Observation(1.49, foe_hits=1, foe_hit_at=1.0, my_hp=.98))
        view = tracker.view()
        self.assertGreater(view.foe_phase_odds[2], .5)
        self.assertEqual(view.foe_busy, 0)
        self.assertAlmostEqual(sum(view.foe_phase_odds.values()), 1.)
        tracker.tick(1.99)
        self.assertEqual(max(view.foe_phase_odds, key=view.foe_phase_odds.get), 1)
        tracker.update(Observation(5.5, paused=3.))
        self.assertEqual(view.foe_phase_odds, {})

    def test_phase_clears_after_the_fast_move_changes(self):
        source = self.position(0)
        tracker = Tracker(GD, [mon.build for mon in source.me.team])
        tracker.update(Observation(0, foe_species="swalot"))
        tracker.foe.mon.build = source.foe.build
        tracker.update(Observation(.5, foe_hits=1, foe_hit_at=.5))
        self.assertTrue(tracker.view().foe_phase_odds)
        tracker.foe.mon.build = GD.build("swalot", ["MUD_SHOT", "SLUDGE", "ICE_BEAM"])
        self.assertEqual(tracker.view().foe_phase_odds, {})

    def test_breaks_a_close_charge_score_on_alignment(self):
        view = self.position(0)
        view.foe_phase_odds = {0: 1.}
        pilot = Engine(self.evaluator, GD.meta(50), edge=.03, charge_plans=True)
        now, wait = (0, CHARGED[0]), (1, CHARGED[0])
        self.assertEqual(pilot._prefer_charge_timing(view, {now: .52, wait: .505}, now), wait)
        self.assertEqual(pilot._prefer_charge_timing(view, {now: .52, wait: .48}, now), now)

    def test_control_return_anchors_before_a_hit_is_seen(self):
        source = self.position(0)
        tracker = Tracker(GD, [mon.build for mon in source.me.team])
        tracker.update(Observation(0, foe_species="swalot"))
        tracker.foe.mon.build = source.foe.build
        tracker.update(Observation(10.25, foe_charged=True, foe_move="SLUDGE", controls_resumed_at=10.))
        odds = tracker.view().foe_phase_odds
        self.assertGreater(odds.get(0, 0), 0)
        self.assertGreater(odds.get(2, 0), 0)
        tracker.tick(13.6)
        self.assertEqual(tracker.view().foe_phase_odds, {})

    def test_long_missed_look_recovers_phase_without_mutating_the_legacy_clock(self):
        view = self.position(0)
        tracker = Tracker(GD, [mon.build for mon in view.me.team])
        tracker.update(Observation(0, foe_species="swalot"))
        tracker.foe.mon.build = view.foe.build
        tracker.turn, tracker.beat = 2, 0
        tracker.tick(10.5)
        tracked = tracker.view()
        old = Engine(self.evaluator, GD.meta(50), charge_phase_tracking=True)
        new = Engine(self.evaluator, GD.meta(50), charge_phase_tracking=True, charge_gap_recovery=True)
        self.assertEqual(tracked.foe_busy, 1)
        self.assertEqual(old._charge_phase_odds(tracked), {})
        self.assertEqual(new._charge_phase_odds(tracked), {0: .875, 1: .125})
        tracker.update(Observation(11.))
        self.assertEqual(tracked.foe_phase_after_gap, {})

    def test_window_options_distinguish_next_good_from_best_reachable(self):
        view = self.position(0)
        engine = Engine(self.evaluator, GD.meta(50), charge_window_search=True)
        for species, fast, busy, expected in (
            ("snorlax", "PSYWAVE", 0, [0]),
            ("swalot", "MUD_SHOT", 0, [0]),
            ("swalot", "INFESTATION", 0, [0, 1]),
            ("charjabug", "VOLT_SWITCH", 0, [0, 1]),
            ("talonflame", "INCINERATE", 0, [0, 1, 2]),
            ("talonflame", "INCINERATE", 4, [0, 1, 4]),
        ):
            with self.subTest(fast=fast, busy=busy):
                build = GD.default(species)
                view.foe = Mon(GD.build(species, [fast, *(c.id for c in build.charged)]))
                view.foe_phase_odds = {busy: 1.}
                self.assertEqual(engine._charge_window_starts(view, 0, 4), expected)

    def test_window_rollout_observes_donated_turns_and_stranded_energy(self):
        view = self.position(0)
        mine, foe = view.me.mon.build, view.foe.build
        engine = Engine(self.evaluator, GD.meta(50), horizon=3, charge_window_search=True)
        for wait, expected in ((0, (True, 2, False)), (1, (True, 0, False))):
            battle = Battle([mine], [foe], _ChargePlan(Masher(), view, wait, CHARGED[0]), Masher(),
                            shields=(0, 0))
            battle.sides[0].mon.energy = 55
            self.assertEqual(engine._play_charge_window(battle)[1], expected)
        battle = Battle([mine], [foe], _ChargePlan(Masher(), view, 1, CHARGED[0]),
                        _First(Masher(), CHARGED[1]), shields=(0, 0))
        battle.sides[0].mon.hp, battle.sides[0].mon.energy = 10, 55
        battle.sides[1].mon.energy = 100
        self.assertEqual(engine._play_charge_window(battle)[1], (False, 0, True))

    def test_timing_preference_preserves_the_immediate_charge(self):
        engine = Engine(self.evaluator, GD.meta(50), edge=.03, charge_window_search=True)
        now, later = (0, CHARGED[0]), (1, CHARGED[0])
        scores = {now: .60, later: .59}
        self.assertEqual(engine._prefer_charge_window(scores, {now: (8, 16, 0), later: (7, 0, 1)}, now), now)
        self.assertEqual(engine._prefer_charge_window(scores, {now: (8, 16, 0), later: (8, 0, 0)}, now), later)

    def test_partial_fast_forecast_advances_phase_and_books_energy_once(self):
        view = self.position(0)
        view.foe_phase_odds = {0: 1.}
        player = object.__new__(pa.Player)
        player.live = False
        player.engine = Engine(self.evaluator, GD.meta(50), charge_plans=True,
                               charge_phase_tracking=True, charge_window_search=True)
        forecast = player.fast_forecast(view, 1)
        self.assertEqual(forecast.turn, view.turn + 1)
        self.assertEqual(forecast.foe_phase_odds, {2: 1.})
        self.assertEqual(forecast.me.mon.energy, view.me.mon.energy + view.me.mon.build.fast.energy_gain)
        self.assertEqual(view.me.mon.energy, 48)

    def test_rollout_plan_is_dropped_when_the_opponent_switches(self):
        view = self.position(0)
        other = Mock()
        other.act.return_value = FAST
        plan = _ChargePlan(other, view, 2, CHARGED[1])
        self.assertEqual(plan.act(view), FAST)
        other.act.assert_not_called()
        view.foe = Mon(GD.default("azumarill"))
        self.assertEqual(plan.act(view), FAST)
        self.assertIsNone(plan.charge)
        other.act.assert_called_once_with(view)

    def test_no_complete_sample_returns_legal_fallback(self):
        view = self.position(0)
        view.me.mon.energy = 55
        pilot = Engine(self.evaluator, GD.meta(50), charge_plans=True, q=Q, seed=211)
        pilot._out_of_time = Mock(return_value=True)
        self.assertIn(pilot._choose_move(view), view.legal())
        self.assertIsNone(pilot.last_charge_plan)
        self.assertEqual(pilot.fell_back, 1)


if __name__ == "__main__":
    unittest.main()
