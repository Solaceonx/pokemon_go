"""Player.countdown_up: 20261201-081657, where Forretress's Volt Switch flashes passed for their charged move's countdown on
1 to 5 frames, six times in 15 s, and each held the fast taps 3 s with both our buttons up."""
import unittest
from tests.test_throw_commit import NS, player


class CountdownUp(unittest.TestCase):
    def setUp(self):
        self.p = player()
        self.both = False
        self.p.charge_buttons_present = lambda look, rgb: self.both

    def run_of(self, n, t=10.0, countdown=True):
        return [self.p.countdown_up(t + i / 30, NS(countdown=countdown), None) for i in range(n)][-1]

    def test_a_flash_of_five_frames_is_not_one(self):
        self.assertFalse(self.run_of(5))

    def test_nor_one_with_both_buttons_up_however_long(self):
        self.both = True
        self.assertFalse(self.run_of(100))

    def test_a_quarter_second_unbroken_with_the_buttons_gone_is(self):
        self.assertTrue(self.run_of(9))

    def test_a_frame_without_it_starts_again(self):
        self.run_of(5)
        self.run_of(1, t=10.2, countdown=False)
        self.assertFalse(self.run_of(5, t=10.25))


if __name__ == "__main__":
    unittest.main()
