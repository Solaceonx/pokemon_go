import json
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.test_ice_beam_review import GD, Q, Learner, LoggedView
from tests.test_foe_between_looks import look, player
from pogo.android_screen import species_lookup
from pogo.battle import damage
from pogo.tracker import Tracker


class ShieldRisk(unittest.TestCase):
    def test_corviknight_damage_gets_a_second_opinion(self):
        path = Path(__file__).parent / "data/corviknight_shields.json"
        near_ko, confirmed = json.loads(path.read_text())
        for row in (near_ko, confirmed):
            with self.subTest(t=row["t"]):
                view = LoggedView(GD, row["view"])
                sky_attack = GD.moves["SKY_ATTACK"]
                self.assertLess(damage(view.foe, sky_attack, view.me.mon), view.me.mon.hp)
                agent = Learner(q=Q, margin=.02, seed=2, shield_evidence=True, shield_uncertain=True)
                with patch.object(agent, "_decide", return_value=0):
                    self.assertTrue(agent.shield(view, row["foe_hi"]))
                self.assertTrue(agent.last_shield_evidence)

    def test_confirmed_near_ko_requires_two_shields_and_affordable_energy(self):
        near_ko = json.loads((Path(__file__).parent / "data/corviknight_shields.json").read_text())[0]
        view = LoggedView(GD, near_ko["view"])
        agent = Learner(q=Q, margin=.02, seed=2, shield_evidence=True, shield_uncertain=True)
        self.assertTrue(agent._shield_confirmed_ko_risk(view, near_ko["foe_hi"]))
        self.assertFalse(agent._shield_confirmed_ko_risk(view, GD.moves["SKY_ATTACK"].energy - 1))
        view.me.shields = 1
        self.assertFalse(agent._shield_confirmed_ko_risk(view, near_ko["foe_hi"]))

    def test_ice_punch_spends_a_shield_when_the_bench_cannot_fight(self):
        record = json.loads((Path(__file__).parent / "data/sandslash_ice_punch_shield.json").read_text())
        view = LoggedView(GD, record["view"])
        agent = Learner(q=Q, margin=.02, seed=2, shield_evidence=True, shield_uncertain=True,
                        shield_nonlethal_odds=True)
        self.assertEqual(view.foe.build.species_id, "sandslash_alolan")
        self.assertEqual(view.me.team[2].hp, 11)
        with patch.object(agent, "_decide", return_value=0):
            with patch.object(agent, "_shield_last_active", return_value=False):
                self.assertFalse(agent.shield(view, record["foe_hi"]))
            self.assertTrue(agent.shield(view, record["foe_hi"]))
        self.assertTrue(agent.last_shield_evidence)
        view.me.team[2].energy = view.me.team[2].build.charged[0].energy
        self.assertFalse(agent._shield_last_active(view, record["foe_hi"]))

    def test_final_opponent_bait_does_not_use_the_endgame_shield(self):
        record = json.loads((Path(__file__).parent / "data/sandslash_ice_punch_shield.json").read_text())
        view = LoggedView(GD, record["view"])
        view.foe_move_odds = [(GD.moves["AERIAL_ACE"], 1.)]
        agent = Learner(q=Q, shield_evidence=True, shield_uncertain=True)
        self.assertFalse(agent._shield_last_active(view, record["foe_hi"]))


class ChargedBanner(unittest.TestCase):
    def test_repairs_a_move_letter_but_never_spends_on_an_illegal_banner(self):
        bot = player("corviknight", "corviknight")
        bot.gd = GD
        bot.team = [GD.default("araquanid")]
        bot.names.names = species_lookup(GD)
        bot.names._lock = threading.Lock()
        bot.names.resolved = {}
        bot.my_move_names = {"MIRRORCOAT"}
        bot.my_throw_at = 0
        bot.used_names = {"SKYATTACK": ["SKY_ATTACK"], "MIRRORCOAT": ["MIRROR_COAT"]}
        bot.used_last = (None, 0)
        bot.pending_lock = threading.Lock()
        bot.pending_theirs = False
        bot.prompt_seen = bot.their_throw_at = time.time()
        bot.pause_switch = lambda seconds: None

        bot._used_text(5, [(None, "Araguanid used Mirror Coat", .9)])
        self.assertFalse(bot.pending_theirs)
        self.assertEqual(bot.logged, [])
        bot._used_text(6, [(None, "Corviknight used Ky Attack", .9)])
        self.assertEqual(bot.late_move, "SKY_ATTACK")
        bot._used_text(6.1, [(None, "Corviknight used Sky Attack", .9)])
        self.assertEqual(sum(kind == "their_charged_named" for kind, _ in bot.logged), 1)


class FormCorrection(unittest.TestCase):
    def test_header_corrects_an_existing_slot_before_a_prompt(self):
        tracker = Tracker(GD, [GD.default("melmetal"), GD.default("altaria"), GD.default("jellicent")])
        for i, sid in enumerate(("corviknight", "machamp", "sandslash")):
            look(tracker, i, sid)
        foe = tracker.foe
        mon = foe.mon
        mon.hp = mon.build.hp // 2
        mon.atk_stage = 1
        foe.gain(43)
        switch_at = tracker.foe_switch_at

        tracker.their_active_seen(2.1, "sandslash_alolan")  # an ambiguous form reading
        self.assertEqual(tracker.order[-1], "sandslash")
        tracker.their_active_seen(2.2, "sandslash_alolan", form_confirmed=True)
        self.assertEqual(tracker.order, ["corviknight", "machamp", "sandslash_alolan"])
        self.assertIs(tracker.foe, foe)
        self.assertIs(foe.mon, mon)
        self.assertAlmostEqual(mon.hp / mon.build.hp, .5, delta=.01)
        self.assertEqual((foe.lo, foe.hi, mon.energy, mon.atk_stage), (43, 43, 43, 1))
        self.assertEqual(tracker.foe_switch_at, switch_at)
        self.assertIn("ICE_PUNCH", [m.id for m, _ in tracker.view().foe_move_odds])
        look(tracker, 2.5, "sandslash")
        self.assertEqual(tracker.order[-1], "sandslash_alolan")

    def test_move_confirmation_survives_a_conflicting_header(self):
        tracker = Tracker(GD, [GD.default("melmetal")])
        look(tracker, 0, "sandslash")
        tracker.their_move_named(1, "ICE_PUNCH")
        tracker.their_active_seen(2, "sandslash", form_confirmed=True)
        self.assertEqual(tracker.foe.mon.build.species_id, "sandslash_alolan")


if __name__ == "__main__":
    unittest.main()


class FormNamedPlainly(unittest.TestCase):
    """20261202-013518: "Hypno used Ice Punch" with Shadow Hypno out was logged charged_actor_unresolved 11 times and its
    move never reached the tracker; the game names a form by its plain name."""

    def bot(self, out):
        bot = player(out, out)
        bot.gd = GD
        bot.team = [GD.default("rillaboom")]
        bot.names.names = species_lookup(GD)
        bot.names._lock = threading.Lock()
        bot.names.resolved = {}
        bot.my_move_names = {"DRUMBEATING"}
        bot.my_throw_at = 0
        bot.used_names = {"ICEPUNCH": ["ICE_PUNCH"]}
        bot.used_last = (None, 0)
        bot.pending_lock = threading.Lock()
        bot.pending_theirs = False
        bot.prompt_seen = bot.their_throw_at = 0.0
        bot.pause_switch = lambda seconds: None
        bot.foe_now = lambda t, why: None
        return bot

    def test_shadow_form_takes_its_plain_name(self):
        bot = self.bot("hypno_shadow")
        bot._used_text(5, [(None, "Hypno used Ice Punch", .9)])
        kinds = [kind for kind, _ in bot.logged]
        self.assertNotIn("charged_actor_unresolved", kinds)
        self.assertIn("their_charged_named", kinds)
        self.assertEqual(bot.names.resolved.get("hypno"), "hypno_shadow")
