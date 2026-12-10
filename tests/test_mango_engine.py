"""Regression checks for the opt-in Android integration."""

import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pogo.battle import Mon, Side, View
from pogo.gamedata import DATA, GameData

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "live"))
from mango_engine import MangoEngine


@unittest.skipUnless(os.environ.get("POGO_MANGO"), "requires the ManGo checkout")
class MangoEngineTest(unittest.TestCase):
    def setUp(self):
        self.data = GameData(DATA)
        self.fallback_calls = []
        self.logs = []
        fallback = SimpleNamespace(cap_ms=300, act=self.fallback)
        with patch.dict(os.environ, {"POGO_MANGO_FORMAT": ""}):
            self.engine = MangoEngine(self.data, os.environ["POGO_MANGO"], fallback, self.log, seed=7)

    def fallback(self, view):
        self.fallback_calls.append(view)
        return 0

    def log(self, kind, timestamp, **fields):
        if kind not in ("mango_search", "mango_charge_comparison"):
            self.logs.append((kind, fields))

    def view(self, foe):
        own = Side([Mon(self.data.default(s), energy=60) for s in ("clodsire", "araquanid", "snorlax")])
        their = Side([Mon(self.data.default(foe), energy=58)])
        view = View(SimpleNamespace(sides=[own, their], turn=15), 0)
        view.foe_energy_odds = {44: 0.35, 58: 0.65}
        view.foe_phase_odds = {0: 0.25, 1: 0.75}
        return view

    def test_mega_league_uses_its_data_and_pvpoke_team_list(self):
        from mango_pomdp.team_prior import TeamListPrior

        self.data.league_name = "Great League: Mega"
        fallback = SimpleNamespace(cap_ms=300, act=self.fallback)
        with patch.dict(os.environ, {"POGO_MANGO_FORMAT": ""}):
            engine = MangoEngine(self.data, os.environ["POGO_MANGO"], fallback, self.log, seed=7)
        self.assertEqual(engine.format, "mega_great_league")
        self.assertIsInstance(engine.planner.prior, TeamListPrior)
        self.assertTrue(engine.planner.prior.teams)
        self.assertTrue(all(team.source == "pvpoke" for team in engine.planner.prior.teams))
        view = self.view("clefable")
        self.assertIn(engine.act(view), view.legal())
        self.assertFalse(self.fallback_calls)
        self.assertEqual(self.engine.format, "great_league")

    def test_species_missing_from_old_pokedex_can_search_and_shield(self):
        from mango_pomdp.gamedata import load

        view = self.view("plusle")
        self.assertNotIn("plusle", load().species)
        self.assertIn(self.engine.act(view), view.legal())
        self.assertIsInstance(self.engine.shield(view, 58), bool)
        self.assertFalse(self.logs)
        self.assertFalse(self.fallback_calls)
        self.assertNotIn("plusle", load().species)
        self.assertEqual(self.engine.planner.belief.counter.energy["plusle"], 58)

    def test_form_change_abilities_are_loaded_for_great_league(self):
        for foe, ability in (("mimikyu", "disguise"), ("cramorant", "gulp_missile"),
                             ("morpeko_full_belly", "hunger_switch")):
            with self.subTest(foe=foe):
                view = self.view(foe)
                self.assertEqual(self.engine._snapshot(view).foe_species.ability, ability)
                self.assertIn(self.engine.act(view), view.legal())
        self.assertFalse(self.logs)

    def test_shield_prompt_rules_out_impossible_energy_samples(self):
        view = self.view("sceptile")
        view.foe_charge_floor = 35
        view.foe_energy_odds = {26: 0.55, 34: 0.25, 38: 0.20}
        state = self.engine._snapshot(view, 38)
        self.assertEqual(dict(state.energy_odds), {35: 0.8, 38: 0.2})

    def test_december_move_parameters_match_the_live_tracker(self):
        for key, cost, gain, turns in (("TRIPLE_AXEL", 40, 0, 1), ("ROCK_SLIDE", 40, 0, 1),
                                       ("MUD_BOMB", 50, 0, 1), ("ROCK_THROW", 0, 4, 2)):
            with self.subTest(move=key):
                move = self.engine.data.moves[key]
                self.assertEqual((move.energy, move.energy_gain, move.turns), (cost, gain, turns))

    def test_paid_charge_comparison_records_the_paired_gain(self):
        view = self.view("medicham")
        rilla = self.data.build("rillaboom", ["SCRATCH", "EARTH_POWER", "DRUM_BEATING"])
        view.me.team[0] = Mon(rilla, energy=60)
        state = self.engine._snapshot(view)
        planner = self.engine.planner
        candidates = [("charged", 0), ("charged", 1)]
        planner._store = SimpleNamespace(values=[[1.0, 0.0], [0.45, 0.45]])
        planner.note_paid_charge_comparison(state, candidates, candidates[0])
        self.assertEqual(planner.charge_comparison, {"expensive": "EARTH_POWER", "cheaper": "DRUM_BEATING",
                                                      "gain": 0.05, "se": 0.5, "n": 2})

    def test_unsupported_form_falls_back_and_next_call_recovers(self):
        view = self.view("aegislash_shield")
        self.assertIn(self.engine.act(view), view.legal())
        self.assertEqual(self.fallback_calls, [view])
        self.assertEqual(self.logs[0][0], "mango_fallback")
        self.assertIn("form changes", self.logs[0][1]["reason"])
        view = self.view("pinsir")
        self.assertIn(self.engine.act(view), view.legal())
        self.assertEqual(len(self.logs), 1)

    def test_replacement_uses_live_bench_slots(self):
        view = self.view("plusle")
        view.me.mon.hp = 0
        self.assertIn(self.engine.replace(view), view.me.bench())
        self.assertFalse(self.logs)

    def test_realtime_reuses_rounds_after_pondering_same_screen(self):
        view = self.view("plusle")
        for _ in range(8):
            self.engine.ponder(view)
        self.assertIn(self.engine.act(view), view.legal())
        kind, ready, rounds, _ = self.engine.planner.asked[-1]
        self.assertEqual(kind, "act")
        self.assertGreater(ready, 0)
        self.assertGreaterEqual(rounds, ready)
        self.assertFalse(self.logs)

    def test_new_health_read_can_reuse_tree_but_not_old_scores(self):
        view = self.view("plusle")
        self.engine.planner.rollouts = 12
        for _ in range(20):
            self.engine.ponder(view)
        view._battle.turn += 1
        view.foe.hp -= 3
        action = self.engine.act(view)
        self.assertIn(action, view.legal())
        self.assertTrue(self.engine.planner.warm_used)
        _, ready, rounds, _ = self.engine.planner.asked[-1]
        self.assertEqual(ready, 0)
        self.assertGreater(rounds, 0)
