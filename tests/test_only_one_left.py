"""Player.only_one_left: 20261201-093104, where Clodsire had fainted, the tracker kept it at 7 HP, and with Snorlax the last one
out the bot tapped a switch to it 16 times."""
import unittest
from tests.test_throw_commit import GD, Mon, NS, player


class OnlyOneLeft(unittest.TestCase):
    def setUp(self):
        self.p = p = player()
        p.team = [GD.build("clodsire", ["POISON_STING", "STONE_EDGE", "EARTHQUAKE"]),
                  GD.build("araquanid", ["BUG_BITE", "MIRROR_COAT", "BUG_BUZZ"]),
                  GD.build("snorlax", ["LICK", "BODY_SLAM", "EARTHQUAKE"])]
        p.tracker = NS(me=NS(team=[Mon(p.team[0], hp=7), Mon(p.team[1], hp=0), Mon(p.team[2], hp=100)]))
        p.active, p.active_changed_at = 2, 137.6
        p.names = NS(my_name="Snorlax", my_name_at=138.0)

    def hps(self):
        self.p.only_one_left(140.0)
        return [m.hp for m in self.p.tracker.me.team]

    def test_the_others_have_fainted(self):
        self.assertEqual(self.hps(), [0, 0, 100])
        self.assertIn("only_one_left", self.p.logged)

    def test_not_on_a_header_read_before_the_change(self):
        self.p.names.my_name_at = 137.0
        self.assertEqual(self.hps(), [7, 0, 100])

    def test_not_when_the_header_names_another(self):
        self.p.names.my_name = "Clodsire"
        self.assertEqual(self.hps(), [7, 0, 100])


if __name__ == "__main__":
    unittest.main()
