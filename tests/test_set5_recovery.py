"""Regressions from the two November 27 set-five recordings."""
import threading
import types
import unittest
from unittest.mock import patch
import numpy as np
from tests.test_foe_between_looks import player, GD
from tests.test_slow_holds import player as hold_player, asking
from pogo import android_screen as screen
import play_android as pa
import time


class Recovery(unittest.TestCase):
    def test_unchanged_header_is_retried_but_not_every_frame(self):
        n = object.__new__(screen.NameReader)
        n._lock, n._busy, n._sig = threading.Lock(), False, None
        frame = np.zeros((1200, 540, 3), dtype=np.uint8)
        with patch.object(screen, 'header_types', return_value=[]), patch.object(screen.threading, 'Thread') as thread:
            n.offer(frame, 0)
            n._busy = False
            n.offer(frame, .5)
            self.assertEqual(thread.call_count, 1)
            n.offer(frame, 1.1)
            self.assertEqual(thread.call_count, 2)

    def actor_player(self):
        p = player('raichu', 'raichu')
        p.gd = GD
        p.names.names = screen.species_lookup(GD)
        p.names._lock = threading.Lock()
        p.names.resolved = {}
        p.my_move_names = {'BOD YSLAM'.replace(' ', '')}
        p.my_throw_at = 0
        p.used_names = {'ICEBEAM': ['ICE_BEAM']}
        p.used_last = ('', 0)
        p.pending_lock = threading.Lock()
        p.pending_theirs = False
        p.prompt_seen = p.their_throw_at = time.time()
        p.pause_switch = lambda seconds: None
        return p

    def test_actor_corrects_missed_switch_before_assigning_move(self):
        p = self.actor_player()
        p._used_text(10, [(None, 'AZUMARILL USED ICE BEAM', 1)])
        self.assertEqual(p.tracker.foe.mon.build.species_id, 'azumarill')
        self.assertEqual(p.late_move, 'ICE_BEAM')

    def test_confirmed_actor_recovers_from_false_third_slot(self):
        p = self.actor_player()
        for sid in ('victreebel', 'pichu', 'raichu'):
            p.tracker.their_active_seen(.5, sid)
        p.foe_actors_confirmed = {'raichu', 'victreebel'}
        p._used_text(10, [(None, 'AZUMARILL USED ICE BEAM', 1)])
        self.assertEqual(set(p.tracker.foes), {'raichu', 'victreebel', 'azumarill'})
        self.assertEqual(p.tracker.foe.mon.build.species_id, 'azumarill')

    def test_ambiguous_history_does_not_evict_a_real_opponent(self):
        p = self.actor_player()
        for sid in ('victreebel', 'pichu', 'raichu'):
            p.tracker.their_active_seen(.5, sid)
        p._used_text(10, [(None, 'AZUMARILL USED ICE BEAM', 1)])
        self.assertEqual(set(p.tracker.foes), {'raichu', 'victreebel', 'pichu'})

    def test_unknown_actor_does_not_fuzzy_replace_opponent(self):
        p = self.actor_player()
        p._used_text(10, [(None, 'AZUMARILX USED ICE BEAM', 1)])
        self.assertEqual(p.tracker.foe.mon.build.species_id, 'raichu')

    def test_infestation_does_not_stop_taps_at_new_energy_reading(self):
        p = hold_player()
        p.team = [GD.build('araquanid', ['INFESTATION', 'MIRROR_COAT', 'WATER_PULSE'])]
        now = time.time()
        p.energy_read, p.reading_new_at, p.last_fast_tap = (38.7, now), now - .17, now - .03
        calls = asking(p, pa.CHARGED[0])
        p.look_ahead(150.986, None)
        self.assertEqual(calls, [])
        self.assertIsNone(p.armed)
