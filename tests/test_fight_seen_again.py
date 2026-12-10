"""After a charged move the fast taps go on as soon as the fight is on screen (Player.fight_seen_again). 20261201-015042: on a
dark arena the empty buttons' outlines did not show, and the taps came back 11 s after our throw."""
import unittest
from unittest.mock import patch
from tests.test_throw_commit import NS, player  # noqa: F401  (loads play_android with the cv2 stub)
import play_android as pa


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

    def test_minigame_rings_without_battle_bars_do_not_unlock_taps(self):
        rings = look(bars=0, buttons=("left", "right"))
        self.assertFalse(self.p.attack_controls_returned(30.5, rings, None))
        self.assertFalse(self.seen(6, bars=0, buttons=("left", "right")))
        self.assertEqual(self.p.attack_controls_blocked_at, 28.0)

    def test_not_without_the_header(self):
        self.assertFalse(self.seen(10, header=False))

    def test_a_frame_without_it_starts_again(self):
        self.seen(2)
        self.seen(1, bars=0)
        self.assertFalse(self.seen(2))

    def test_not_before_the_zoom(self):
        self.p.attack_controls_not_before = 40.0
        self.assertFalse(self.seen(10))

    def test_long_animation_does_not_unlock_taps_without_screen_evidence(self):
        self.p.charge_buttons_present = lambda *_: False
        self.assertFalse(self.p.attack_controls_returned(40.5, look(header=False, bars=1), None))
        self.assertFalse(self.p.attack_controls_returned(41.0, look(header=False, bars=1), None))
        self.assertEqual(self.p.logged.count("attack_controls_still_hidden"), 1)
        self.assertEqual(self.p.attack_controls_blocked_at, 28.0)
        self.assertTrue(self.seen(3, t=41.1, buttons=("left",)))

    def test_new_button_fill_dates_combat_without_releasing_taps(self):
        self.p.block_attack_controls(28.0)
        self.p.frame_t, self.p.off_time = 31.09, 3.00
        frame = look(header=False, bars=2, buttons=("left", "right"))
        for b in frame.buttons.values():
            b.update(fill=0.35, step=0.24, lopsided=0.01)
        with patch.object(pa.screen, "button_rim", side_effect=[2, 2, 12, 13]):
            self.p.watch_charge_button_fade(30.99, frame, None)
            self.p.watch_charge_button_fade(31.05, frame, None)
        self.assertEqual(self.p.attack_controls_blocked_at, 28.0)
        self.assertFalse(self.p.tapping)
        self.p.note_attack_controls_return(31.10)
        self.assertEqual(self.p.controls_resumed_at, 31.10)
        self.assertAlmostEqual(self.p.combat_resumed_at, 30.90)
        self.assertAlmostEqual(self.p.off_time, 2.81)

    def test_stable_unlit_outlines_release_with_one_hp_bar(self):
        self.p.charge_buttons_hidden_at = 29.8
        frame = look(bars=1)
        with patch.object(pa.screen, "button_rim", return_value=12):
            self.assertFalse(self.p.attack_controls_returned(30.0, frame, object()))
            self.assertFalse(self.p.attack_controls_returned(30.06, frame, object()))
            self.assertTrue(self.p.attack_controls_returned(30.12, frame, object()))
        self.assertTrue(self.p.unlit_controls)
        self.assertIsNone(self.p.attack_controls_blocked_at)

    def test_rims_during_a_countdown_do_not_release_unlit_controls(self):
        self.p.charge_buttons_hidden_at = 29.8
        frame = look(bars=1)
        frame.countdown = True
        with patch.object(pa.screen, "button_rim", return_value=12):
            self.assertFalse(self.p.attack_controls_returned(30.0, frame, object()))
            self.assertFalse(self.p.attack_controls_returned(30.12, frame, object()))
        self.assertEqual(self.p.attack_controls_blocked_at, 28.0)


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


class PromptAgainAfterTheirMove(unittest.TestCase):
    """20261202-002536: the shield prompt seen again 1.4 s after "Altaria used Flamethrower" was its close-up, and taken
    for a new move it held a paid Drum Beating for 4 s. Real second prompts came 4.4 s or more after the move named."""

    def setUp(self):
        import time
        self.time = time
        self.p = player()
        self.p.prompt_answered, self.p.prompt_shield = True, True
        self.p.prompt_seen = self.p.prompt_tapped = self.p.prompt_first = time.time() - 6.0

    def test_within_three_seconds_of_the_name_is_the_same_move(self):
        self.p.their_named_at = self.time.time() - 1.4
        self.p.on_shield_prompt(32.0, None)
        self.assertTrue(self.p.prompt_answered)
        self.assertIn("prompt_again_ignored", self.p.logged)
        self.assertNotIn("prompt_again", self.p.logged)

    def test_later_it_is_their_next_move(self):
        self.p.their_named_at = self.time.time() - 4.4
        self.p._prompt_call = lambda *a: self.p.logged.append("call")
        self.p.foe_now = lambda *a: None
        self.p.tracker = NS(foe=None)
        self.p.at_their_throw = lambda margin: __import__("contextlib").nullcontext()
        try:
            self.p.on_shield_prompt(32.0, None)
        except AttributeError:
            pass  # the stub lacks the rest of the prompt's handling; the decision is made before it
        self.assertIn("prompt_again", self.p.logged)

    def test_prompt_without_a_shield_is_only_valid_while_the_last_tap_settles(self):
        self.p.tracker = NS(me=NS(shields=0))
        no_shields = NS(my_shields=0)
        self.assertFalse(self.p.shields_available_for_prompt(no_shields))
        self.p.prompt_first = self.time.time() - 1.0
        self.assertTrue(self.p.shields_available_for_prompt(no_shields))
        self.assertTrue(self.p.shields_available_for_prompt(NS(my_shields=1)))
