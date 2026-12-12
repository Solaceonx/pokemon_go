"""Frozen live choices from the loss to Swalot, Wigglytuff and Stunfisk."""
import json
import unittest
from pathlib import Path
from unittest.mock import Mock

from tests.test_foe_between_looks import pa, player
from tests.test_ice_beam_review import GD, LoggedView

POSITIONS = json.loads((Path(__file__).parent / "data" / "premature_charge_loss.json").read_text())


class ChargeJudgment(unittest.TestCase):
    def position(self, index):
        row = POSITIONS[index]
        view = LoggedView(GD, row["view"])
        bot = player(view.foe.build.species_id, seen=view.foe.build.species_id)
        bot.tracker.foe.hi = view.foe.energy
        return bot, view, row["t"]

    def test_waits_for_earthquake_against_swalot_and_stunfisk(self):
        for index in (0, 1):
            with self.subTest(index=index):
                bot, view, t = self.position(index)
                mon = view.me.mon
                self.assertEqual(mon.build.charged[1].id, "EARTHQUAKE")
                self.assertEqual(bot.better_soon(t, view, mon.build, mon.energy, [0], mon.hp / mon.build.hp), 1)

    def test_throws_available_move_when_a_fast_attack_would_faint_us(self):
        bot, view, t = self.position(2)
        mon = view.me.mon
        self.assertIsNone(bot.better_soon(t, view, mon.build, 40, [0], mon.hp / mon.build.hp))

    def test_avoids_alignment_only_with_a_recent_hit_and_time_to_wait(self):
        bot, view, t = self.position(0)
        mon = view.me.mon
        bot.hp_now = Mock(return_value=mon.hp / mon.build.hp)
        move = mon.build.charged[0]
        bot.their_hits = [t - .1]
        self.assertTrue(bot.wait_for_charge_timing(t, view, move, 55))
        view.foe_busy = 1
        self.assertFalse(bot.wait_for_charge_timing(t, view, move, 55))
        view.foe_busy = 0
        bot.their_hits = [t - 5]
        self.assertFalse(bot.wait_for_charge_timing(t, view, move, 55))

    def test_no_window_when_one_fast_move_knocks_us_out(self):  # 20261211-180445: Clefable on 7% held Moonblast
        bot, view, t = self.position(0)
        mon = view.me.mon
        move = mon.build.charged[0]
        bot.their_hits = [t - .1]
        one_hit = pa.damage(view.foe, view.foe.build.fast, mon) / mon.build.hp
        bot.hp_now = Mock(return_value=one_hit * 0.9)
        view.foe_busy = 3  # their next hit guessed past the window: the old test let it wait
        self.assertFalse(bot.wait_for_charge_timing(t, view, move, 55))

    def waits(self, **attrs):
        bot, view, t = self.position(0)
        mon = view.me.mon
        bot.hp_now = Mock(return_value=mon.hp / mon.build.hp)
        for k, v in attrs.items():
            setattr(bot, k, v)
        out = []
        for i in range(40):
            bot.their_hits = [t + .1 * i - .1]
            out.append(bot.wait_for_charge_timing(t + .1 * i, view, mon.build.charged[0], 55))
        return out

    def test_one_window_only(self):  # 20261201-083420: put off from window to window until their move came first
        out = self.waits()
        self.assertTrue(out[0])
        self.assertFalse(out[-1])
        self.assertLess(sum(out), 25)

    def test_none_when_a_rule_wants_the_throw_now(self):
        self.assertFalse(self.waits(throw_now_t=self.position(0)[2])[0])


if __name__ == "__main__":
    unittest.main()
