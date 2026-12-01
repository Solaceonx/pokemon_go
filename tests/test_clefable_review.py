"""Regression tests for the ranked Clefable fight and late Clodsire switch."""
import json
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests.test_ice_beam_review import GD, Q, Learner, LoggedView, pa
from tests.test_switch_retap import player

FIXTURE = json.loads((Path(__file__).parent / 'data' / 'clefable_live.json').read_text())


class ClefableReview(unittest.TestCase):
    def test_nonlethal_shield_uses_known_move_odds(self):
        view = LoggedView(GD, FIXTURE['shield'])
        original = Learner(q=Q, margin=.02)
        candidate = Learner(q=Q, margin=.02, shield_nonlethal_odds=True)
        self.assertTrue(original.shield(view, 81))
        self.assertFalse(candidate.shield(view, 81))
        self.assertTrue(candidate.last_shield_evidence)
        candidate.force('shield', 1)
        self.assertTrue(candidate.shield(view, 81))

    def test_different_replay_count_does_not_flip_nonlethal_shield(self):
        view = LoggedView(GD, FIXTURE['shield_replay'])
        original = Learner(q=Q, margin=.02, odds=True)
        self.assertTrue(original.shield(view, 90))
        candidate = Learner(q=Q, margin=.02, shield_nonlethal_odds=True)
        self.assertFalse(candidate.shield(view, 90))
        self.assertEqual(view.foe.energy, 90)
        view.me.mon.hp = 47
        self.assertEqual(candidate.shield(view, 90), Learner(q=Q, margin=.02).shield(view, 90))

    def test_small_energy_premium_is_worth_two_fast_hits(self):
        view = LoggedView(GD, FIXTURE['throw'])
        bot = object.__new__(pa.Player)
        bot.active = 0
        bot.team = [view.me.mon.build]
        bot.tracker = SimpleNamespace(me=view.me, foe=view.foe)
        bot.decision = pa.CHARGED[0]
        bot.log = lambda *a, **kw: None
        bot.energy = lambda: 53
        bot.paid_bounds = lambda: None
        bot.no_weaker_move(106.457, view)
        self.assertEqual(bot.decision, pa.CHARGED[1])
        bot.decision = pa.CHARGED[0]
        bot.energy = lambda: 49
        bot.no_weaker_move(106.457, view)
        self.assertEqual(bot.decision, pa.CHARGED[0])

    def test_two_fast_hits_can_keep_energy_with_both_shields_up(self):
        view = LoggedView(GD, FIXTURE['farm'])
        bot = object.__new__(pa.Player)
        bot.tracker = SimpleNamespace(foe=SimpleNamespace(hi=44))
        bot.farm_for, bot.farm_since, bot.farm_checked = None, 0., 0.
        bot.log = lambda *a, **kw: None
        bot.now = lambda: 119.6
        build = view.me.mon.build
        self.assertFalse(bot.farm_down(view, build, 45., 119.6, build.charged[0]))
        # An attack debuff can turn 9 HP into three Infestations. At 8 HP,
        # two will still finish it even if the debuff lands through our shield.
        view.foe.hp = 8
        self.assertTrue(bot.farm_down(view, build, 45., 119.6, build.charged[0]))
        view.me.shields = 0
        self.assertFalse(bot.farm_down(view, build, 45., 119.6, build.charged[0]))
        view.me.shields = 1
        view.me.mon.hp = 9
        self.assertFalse(bot.farm_down(view, build, 45., 119.6, build.charged[0]))

    def test_target_header_confirms_even_during_charge_pause(self):
        bot = player(None)
        bot.t0 = bot.switching[1] - 186.8
        bot.switch_pause_until = time.time() + 3
        bot.names.my_name_at = 186.9
        bot.header_says = lambda: 1
        self.assertFalse(bot.confirm_switch_header(187.0))
        bot.names.my_name_at = 189.2
        self.assertTrue(bot.confirm_switch_header(189.3))
        self.assertEqual(bot.active, 1)
        self.assertIsNone(bot.switching)
        self.assertEqual(bot.taps, [])
