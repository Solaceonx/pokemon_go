"""After a charged move the fast taps go on as soon as the fight is on screen (Player.fight_seen_again). 20261201-015042: on a
dark arena the empty buttons' outlines did not show, and the taps came back 11 s after our throw."""
import unittest
from tests.test_throw_commit import NS, player  # noqa: F401  (loads play_android with the cv2 stub)


def look(header=True, bars=2, buttons=()):
    return NS(header=header, bars={k: 1.0 for k in ("mine", "theirs")[:bars]},
              buttons={k: {"present": k in buttons} for k in ("left", "right")})


class FightSeenAgain(unittest.TestCase):
    def setUp(self):
        self.p = player()
        self.p.attack_controls_blocked_at, self.p.attack_controls_not_before = 28.0, 28.0

    def seen(self, n, t=30.5, **kw):
        return [self.p.fight_seen_again(t + 0.03 * i, look(**kw)) for i in range(n)][-1]

    def test_both_bars_three_frames_running(self):
        self.assertFalse(self.seen(2))
        self.assertTrue(self.seen(1))
        self.assertIsNone(self.p.attack_controls_blocked_at)
        self.assertIn("attack_controls_back", self.p.logged)

    def test_a_button_drawn_with_one_bar(self):
        self.assertTrue(self.seen(3, bars=1, buttons=("right",)))

    def test_a_close_up_shows_a_lone_bar_and_no_button(self):
        self.assertFalse(self.seen(10, bars=1))

    def test_not_without_the_header(self):
        self.assertFalse(self.seen(10, header=False))

    def test_a_frame_without_it_starts_again(self):
        self.seen(2)
        self.seen(1, bars=0)
        self.assertFalse(self.seen(2))

    def test_not_before_the_zoom(self):
        self.p.attack_controls_not_before = 40.0
        self.assertFalse(self.seen(10))


if __name__ == "__main__":
    unittest.main()
