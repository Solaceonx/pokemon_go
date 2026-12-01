"""Player.mind_opening: the opening switch is not made when the play-outs of check_opening had staying ahead (20261201-100057:
Clodsire out for Snorlax against Malamar; staying won 100 % in hindsight, the switch 38 and 50 %)."""
import unittest
from tests.test_throw_commit import FAST, NS, SWITCH, player


class Opening(unittest.TestCase):
    def setUp(self):
        p = self.p = player()
        p.team = [NS(name="Clodsire"), NS(name="Araquanid"), NS(name="Snorlax")]
        p.active, p.switching, p.switch_wanted, p.decision = 0, None, 2, FAST
        p.names = NS(species="malamar")
        p.opening = {"slot": 2, "active": 0, "foe": "malamar", "seen": "malamar", "done": True, "stay": True, "told": False,
                     "ms": 900}

    def after(self, t=1.6):
        self.p.mind_opening(t)
        return self.p.switch_wanted, self.p.decision

    def test_not_made_when_staying_won(self):
        self.assertEqual(self.after(), (None, FAST))
        self.assertIn("opening_check", self.p.logged)

    def test_nor_when_asked_again_in_the_first_seconds(self):
        self.p.switch_wanted, self.p.decision = None, SWITCH[0] + 2
        self.assertEqual(self.after(4.0), (None, FAST))

    def test_made_when_it_did_not(self):
        self.p.opening["stay"] = False
        self.assertEqual(self.after(), (2, FAST))

    def test_waits_for_the_check_to_two_seconds(self):
        self.p.opening.update(done=False)
        self.p.switch_wanted, self.p.decision = None, SWITCH[0] + 2
        self.assertEqual(self.after(1.6), (2, FAST))
        self.p.switch_wanted, self.p.decision = None, SWITCH[0] + 2
        self.assertEqual(self.after(2.1), (None, SWITCH[0] + 2))

    def test_stands_aside_later_and_for_others(self):
        for change in ({"t": 9.0}, {"seen": "azumarill"}, {"to": 1}):
            self.setUp()
            if "seen" in change:
                self.p.names.species = "azumarill"
            if "to" in change:
                self.p.switch_wanted = 1
            before = self.p.switch_wanted
            self.assertEqual(self.after(change.get("t", 1.6)), (before, FAST))


if __name__ == "__main__":
    unittest.main()
