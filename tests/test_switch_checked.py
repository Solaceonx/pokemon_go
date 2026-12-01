"""Player.switch_checked: a later switch of the engine's waits for its play-outs and is not made when staying won them
(20261201-111038: Clodsire on 125 of 213 with 65 energy out for Snorlax as Altaria came in)."""
import threading
import time
import unittest
from unittest import mock

from tests.test_throw_commit import FAST, NS, SWITCH, pa, player


class Workers:
    def __init__(self, gap, n=100):
        self.gap, self.n, self.go, self.asked = gap, n, threading.Event(), 0

    def ask(self, view, slot, seconds):
        self.asked += 1
        self.go.wait(2)
        return {"gap": self.gap, "n": self.n, "error": None}


class SwitchChecked(unittest.TestCase):
    def start(self, gap, n=100):
        p = self.p = player()
        p.team = [NS(name="Clodsire"), NS(name="Araquanid"), NS(name="Snorlax")]
        p.active, p.switching, p.switch_wanted, p.decision = 0, None, None, SWITCH[0] + 2
        p.names, p.switch_last_tap, p.openings = NS(species="altaria"), 0.0, Workers(gap, n)
        for patch in (mock.patch.object(pa, "view_record", lambda v: {}), mock.patch.object(pa, "OPENING_CHECK", 0.03)):
            patch.start()
            self.addCleanup(patch.stop)
        return p

    def ask(self, t=18.3, slot=2):
        return self.p.switch_checked(t, object(), slot)

    def answered(self):
        self.p.openings.go.set()
        while not self.p.switch_check["done"]:
            time.sleep(0.01)

    def test_waits_then_stays(self):
        p = self.start(0.2)
        self.assertFalse(self.ask())
        self.assertEqual((p.switch_wanted, p.decision), (2, FAST))
        self.answered()
        p.decision = SWITCH[0] + 2
        self.assertFalse(self.ask())
        self.assertEqual((p.switch_wanted, p.decision), (None, FAST))
        self.assertFalse(self.ask())  # asked again at the next look: not played out again
        self.assertEqual(p.openings.asked, 1)

    def test_waits_then_switches(self):
        self.start(-0.1)
        self.assertFalse(self.ask())
        self.answered()
        self.assertTrue(self.ask())

    def test_too_few_battles_switches(self):
        self.start(0.5, n=10)
        self.ask()
        self.answered()
        self.assertTrue(self.ask())

    def test_no_answer_in_time_switches(self):
        self.start(0.2)
        self.assertFalse(self.ask())
        self.p.switch_check["at"] -= 1.0
        self.assertTrue(self.ask())
        self.p.openings.go.set()

    def test_the_owners_rules_and_retaps_are_not_asked(self):
        self.start(0.2)
        self.p.rule_switch = (2, time.time())
        self.assertTrue(self.ask())
        self.p.rule_switch = (None, 0.0)
        self.p.switch_tapped_to, self.p.switch_last_tap = 2, time.time() - 2
        self.assertTrue(self.ask())
        self.assertEqual(self.p.openings.asked, 0)

    def test_off_unless_asked_for(self):
        self.start(0.2)
        with mock.patch.object(pa, "OPENING_CHECK", 0.0):
            self.assertTrue(self.ask())
        self.assertEqual(self.p.openings.asked, 0)

    def test_a_stale_wish_is_let_go(self):
        for change in ("old", "foe", None):
            p = self.start(0.2)
            self.ask()
            if change == "old":
                p.switch_check["at"] -= 2.5
            if change == "foe":
                p.names.species = "kingdra"
            p.drop_stale_wish()
            self.assertEqual(p.switch_wanted, 2 if change is None else None)
            p.openings.go.set()


if __name__ == "__main__":
    unittest.main()
