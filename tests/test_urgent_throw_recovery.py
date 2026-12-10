"""A pending charge must not hold a low-health attacker across an opponent change."""
import unittest
from unittest.mock import Mock, patch

from tests.test_foe_between_looks import pa, player
from tests.test_ice_beam_review import GD


class UrgentThrowRecovery(unittest.TestCase):
    def pending_brick_break(self, target):
        bot = player(target, seen=target)
        bot.gd = GD
        bot.team = [GD.build("vigoroth", ["SCRATCH", "ROCK_SLIDE", "BRICK_BREAK"])]
        bot.fight_since = bot.energy_read = None
        bot.my_left_seen = 2
        bot.visibly_paid = Mock(return_value=[1])
        bot.touch = Mock()
        now = pa.time.time()
        bot.queued_checked = now
        bot.queue_throw(1, bot.team[0].charged[1], now, target, retap=True)
        bot.queued_after_attack = True
        return bot

    def test_raw_faint_count_discards_the_move_before_a_retry(self):
        bot = self.pending_brick_break("gastrodon")
        with patch.object(pa.screen, "header_visible", return_value=True), \
             patch.object(pa.screen, "left", return_value=1):
            bot.watch_queued(2.0, object(), pa.time.time(), True, controls_back=True)
        self.assertIsNone(bot.queued)
        bot.touch.assert_not_called()
        self.assertEqual(bot.logged[-1][1]["why"], "attacker fainted or left")

    def test_queued_charge_waits_for_their_reappearing_type_icons(self):
        bot = self.pending_brick_break("gastrodon")
        theirs = []
        with patch.object(pa.screen, "header_visible", return_value=True), \
             patch.object(pa.screen, "left", return_value=2), \
             patch.object(pa.screen, "header_types", side_effect=lambda _, side: ["normal"] if side == "mine" else theirs):
            bot.watch_queued(2.0, object(), pa.time.time(), True, controls_back=True)
            bot.touch.assert_not_called()
            theirs[:] = ["fairy"]
            bot.watch_queued(2.3, object(), pa.time.time(), True, controls_back=True)
            bot.touch.assert_not_called()
        self.assertEqual(bot.names.species, "gastrodon")  # OCR still has the outgoing target.

    def test_queued_charge_fires_when_the_original_target_is_visible(self):
        bot = self.pending_brick_break("gastrodon")
        with patch.object(pa.screen, "header_visible", return_value=True), \
             patch.object(pa.screen, "left", return_value=2), \
             patch.object(pa.screen, "header_types", side_effect=[["normal"], ["ground", "water"]]):
            bot.watch_queued(2.0, object(), pa.time.time(), True, controls_back=True)
        bot.touch.assert_called_once()

    def test_same_type_swap_blocks_a_retry_before_the_new_name_is_read(self):
        bot = self.pending_brick_break("gastrodon")
        bot.names.read_sig = object()
        bot.names.known = Mock(return_value=False)
        with patch.object(pa.screen, "header_visible", return_value=True), \
             patch.object(pa.screen, "left", return_value=2), \
             patch.object(pa.screen, "header_types", side_effect=[["normal"], ["ground", "water"]]):
            bot.watch_queued(2.0, object(), pa.time.time(), True, controls_back=True)
        bot.touch.assert_not_called()

    def test_bright_labeled_buttons_can_override_an_unreadable_fill(self):
        bot = player('marowak')
        bot.team = [GD.default('araquanid')]
        rgb = object()
        with patch.object(pa.screen, 'header_visible', return_value=True), \
             patch.object(pa.screen, 'button_labels', return_value=[True, True]), \
             patch.object(pa.screen, 'button_rim', side_effect=[159, 168]):
            self.assertEqual(bot.visibly_paid(rgb), [0, 1])
        with patch.object(pa.screen, 'header_visible', return_value=True), \
             patch.object(pa.screen, 'button_labels', return_value=[True, True]), \
             patch.object(pa.screen, 'button_rim', side_effect=[3, 168]):
            self.assertEqual(bot.visibly_paid(rgb), [])

    def test_old_pending_move_is_not_retapped_at_a_new_opponent(self):
        bot = player('tinkaton')
        move = bot.team[0].charged[0]
        bot.queue_throw(0, move, pa.time.time(), 'marowak', retap=True)
        bot.fight_since, bot.button_seen_t, bot.queued_checked = 0.5, 2.1, pa.time.time()
        bot.energy_read = (100, pa.time.time())
        self.assertFalse(bot.watch_queued(2.1, None, pa.time.time(), True))
        self.assertTrue(bot.queued_retapped)
        self.assertEqual(bot.touched, [])

    def test_prepared_earthquake_waits_for_controls_then_taps_once(self):
        bot = player("umbreon", seen="umbreon")
        bot.team = [GD.build("clodsire", ["POISON_STING", "STONE_EDGE", "EARTHQUAKE"])]
        bot.attack_controls_blocked_at = None
        bot.fight_since = None
        bot.energy = Mock(return_value=55)  # stale Stone Edge reading from before the animation
        bot.touch = Mock()
        bot.visibly_paid = Mock(return_value=[1])
        bot.charge_buttons_present = Mock(return_value=False)
        tapped = pa.time.time()
        bot.queue_throw(1, bot.team[0].charged[1], tapped, "umbreon", retap=True)
        bot.block_attack_controls(218.0)
        bot.queued_checked = pa.time.time()

        self.assertFalse(bot.attack_controls_returned(223.9, None, None))
        bot.watch_queued(223.9, None, pa.time.time(), False)
        self.assertFalse(bot.tapping)
        bot.touch.assert_not_called()
        bot.visibly_paid.assert_not_called()

        bot.charge_buttons_present.return_value = True
        self.assertFalse(bot.attack_controls_returned(218.1, None, None))
        self.assertTrue(bot.attack_controls_returned(226.5, None, None))
        bot.watch_queued(226.5, None, pa.time.time(), True, controls_back=True)
        bot.watch_queued(226.6, None, pa.time.time(), True, controls_back=True)
        bot.touch.assert_called_once_with(pa.controls.CHARGED_BUTTONS[1],
                                          "charged move 2 again (controls back): Earthquake")
        # not taken (20261201-091203): once more after 1.3 s, and no more; dropped 1.3 s after that
        bot.watch_queued(227.9, None, pa.time.time(), True, controls_back=True)
        bot.watch_queued(228.5, None, pa.time.time(), True, controls_back=True)
        self.assertEqual(bot.touch.call_count, 2)
        bot.touch.assert_called_with(pa.controls.CHARGED_BUTTONS[1],
                                     "charged move 2 again (controls back, twice): Earthquake")
        self.assertIsNotNone(bot.queued)
        bot.watch_queued(229.3, None, pa.time.time(), True, controls_back=True)
        self.assertIsNone(bot.queued)

    def test_an_old_cue_cannot_block_the_returning_button(self):
        bot = player("umbreon", seen="umbreon")
        move = bot.team[0].charged[1]
        bot.attack_controls_blocked_at = None
        bot.fight_since = bot.energy_read = None
        bot.visibly_paid = Mock(return_value=[1])
        bot.touch = Mock()
        now = pa.time.time()
        bot.queue_throw(1, move, now, "umbreon", retap=True)
        bot.block_attack_controls(0.0)
        bot.cue_found = (now - 3, now - 3)
        bot.watch_queued(1.0, None, now, True, controls_back=True)
        bot.touch.assert_called_once()

    def test_hidden_controls_keep_a_retried_move_until_its_cue(self):
        bot = player("umbreon", seen="umbreon")
        move = bot.team[0].charged[1]
        bot.attack_controls_blocked_at = bot.fight_since = bot.energy_read = None
        bot.button_seen_t = 2.0
        bot.cue_busy = True
        bot.minigame = Mock()
        with patch.object(pa.time, "time", return_value=100.) as clock:
            bot.queue_throw(1, move, clock.return_value, "umbreon", retap=True)
            bot.queued_after_attack = bot.queued_retapped = True
            bot.queued_controls_at = 2.0
            bot.queued_checked = 0.
            clock.return_value = 103.
            self.assertFalse(bot.watch_queued(5., None, 103., False))
            self.assertIsNotNone(bot.queued)
            bot.cue_found = (103.1, 103.2)
            clock.return_value = 103.3
            self.assertTrue(bot.watch_queued(5.3, None, 103.3, False))
        bot.minigame.assert_called_once_with(1, move, 103.1)

    def test_only_a_sent_retry_keeps_priority_over_fast_taps(self):
        bot = player("swalot", seen="swalot")
        move = bot.team[0].charged[0]
        bot.attack_controls_blocked_at = bot.fight_since = bot.energy_read = None
        bot.visibly_paid = Mock(return_value=[])
        bot.touch = Mock()
        now = pa.time.time()
        bot.queue_throw(0, move, now, "swalot", retap=True)
        bot.block_attack_controls(10.0)
        bot.queued_checked = now

        bot.watch_queued(19.0, None, now, True, controls_back=True)

        bot.touch.assert_not_called()
        self.assertIsNone(bot.queued_retry_at)

    def test_opponent_switch_preserves_confirmation_of_a_retry_already_sent(self):
        bot = player("swalot", seen="swalot")
        move = bot.team[0].charged[0]
        bot.attack_controls_blocked_at = bot.energy_read = None
        bot.button_seen_t, bot.fight_since = 19.0, 10.0
        bot.visibly_paid = Mock(return_value=[0])
        bot.touch = Mock()
        now = pa.time.time()
        bot.queue_throw(0, move, now, "swalot", retap=True)
        bot.block_attack_controls(10.0)
        bot.queued_checked = now
        bot.watch_queued(19.0, None, now, True, controls_back=True)

        bot.names.species = "wigglytuff"
        bot.watch_queued(19.05, None, now, True, controls_back=True)

        self.assertTrue(bot.queued_after_attack)
        self.assertEqual(bot.queued_retry_at, 19.0)
        self.assertIsNotNone(bot.queued)
        bot.touch.assert_called_once()

    def test_queued_minigame_restarts_the_animation_watchdog(self):
        bot = player("quagsire", seen="quagsire")
        bot._minigame = Mock()
        bot.now = Mock(return_value=55.578)
        bot.queued = None  # watch_queued clears this once Get Ready confirms the throw
        bot.attack_controls_blocked_at = 38.9
        bot.charge_buttons_present = Mock(return_value=False)
        bot.minigame(1, GD.moves["WATER_PULSE"], 49.231)

        self.assertEqual(bot.attack_controls_blocked_at, 55.578)
        self.assertFalse(bot.attack_controls_returned(55.741, None, None))
        self.assertFalse(bot.attack_controls_returned(57.622, None, None))
        self.assertFalse(bot.tapping)

        bot.charge_buttons_present.return_value = True
        self.assertTrue(bot.attack_controls_returned(57.768, None, None))
        self.assertIsNone(bot.attack_controls_blocked_at)

    def test_recovery_requires_new_target_and_fresh_paid_button(self):
        bot = player('marowak', seen='marowak')
        bot.switching = None
        build = GD.build('araquanid', ['INFESTATION', 'MIRROR_COAT', 'WATER_PULSE'])
        bot.team = [build]
        bot.tracker.me.team[0].build = build
        bot.tracker.me.mon.hp = 6
        bot.urgent_throw_recovery = (0, 'marowak', 55.)
        bot.throw = Mock()
        bot.visibly_paid = Mock(return_value=[0, 1])
        self.assertFalse(bot.recover_urgent_throw(49., None))
        bot.names.species, bot.names.read_at = 'tinkaton', 50.6
        bot.visibly_paid.return_value = []
        self.assertFalse(bot.recover_urgent_throw(51.0, None))
        bot.visibly_paid.return_value = [0, 1]
        self.assertTrue(bot.recover_urgent_throw(51.45, None))
        bot.throw.assert_called_once_with(51.45, 1, build.charged[1], stick=True, verify_paid=True)

    def test_an_unconfirmed_transition_cannot_displace_prepared_throw_with_switch(self):
        bot = player('tinkaton', seen='tinkaton')
        bot.urgent_throw_recovery = (0, 'marowak', 55.)
        bot.decision = pa.SWITCH[0] + 1
        bot.act(51., None)
        self.assertEqual(bot.decision, pa.FAST)
        self.assertEqual(bot.touched, [])

    def test_an_accepted_queued_move_still_gets_its_minigame(self):
        bot = player('tinkaton', seen='tinkaton')
        bot.switching = None
        bot.urgent_throw_recovery = (0, 'marowak', 55.)
        bot.tracker.me.mon.hp = 6
        bot.queued, bot.cue_found = object(), (pa.time.time(), pa.time.time())
        bot.throw = Mock()
        self.assertFalse(bot.recover_urgent_throw(51.45, None))
        bot.throw.assert_not_called()
