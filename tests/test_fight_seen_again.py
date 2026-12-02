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


class TheirMoveOverEarly(unittest.TestCase):
    """20261201-170913: Regirock's move, with no shield of ours to prompt for, had no close-up; the whole fight was back
    0.7 s after the countdown's last frame and the taps waited out the 3 s minimum. Now the whole fight (header, both
    bars, a button) six frames running from 0.6 s after the countdown, or the fight back after a close-up, will do."""

    def setUp(self):
        self.p = player()
        self.p.attack_controls_blocked_at, self.p.queued = None, None
        self.p.block_attack_controls(100.0)  # the countdown's last frame: the minimum runs to 103.0

    def frames(self, n, t, **kw):
        return [self.p.fight_seen_again(t + 0.03 * i, look(**kw)) for i in range(n)]

    def test_the_whole_fight_six_frames_running(self):
        out = self.frames(6, 100.7, buttons=("left",))
        self.assertEqual(out, [False] * 5 + [True])
        self.assertIsNone(self.p.attack_controls_blocked_at)

    def test_not_within_0_6_s_of_the_countdown(self):
        self.assertFalse(any(self.frames(12, 100.1, buttons=("left", "right"))))

    def test_not_without_a_button(self):
        self.assertFalse(any(self.frames(12, 100.7)))

    def test_after_a_close_up_three_frames(self):
        self.frames(2, 100.3, header=False, bars=0)
        self.assertEqual(self.frames(3, 100.5), [False, False, True])

    def test_a_new_countdown_frame_starts_it_again(self):
        self.frames(5, 100.7, buttons=("left",))
        self.p.block_attack_controls(100.9)
        self.assertFalse(any(self.frames(6, 101.0, buttons=("left",))))


if __name__ == "__main__":
    unittest.main()
