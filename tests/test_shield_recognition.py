import json,threading,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from tests.test_ice_beam_review import GD,Q,LoggedView,Learner
import tests.season  # noqa: F401  (recorded on the season before 2026-12-01)
from pogo import android_screen as screen

class ShieldRecognition(unittest.TestCase):
    def test_machamp_unknown_lethal_move_is_considered(self):
        r=json.loads((Path(__file__).parent/'data/machamp_shield.json').read_text())
        v=LoggedView(GD,r['view'])
        self.assertNotIn('CLOSE_COMBAT',[m.id for m in v.foe.build.charged])
        for seed in range(12):
            self.assertFalse(Learner(q=Q,margin=.02,seed=seed,shield_evidence=True).shield(v,r['foe_hi']))
            new=Learner(q=Q,margin=.02,seed=seed,shield_evidence=True,shield_uncertain=True)
            self.assertTrue(new.shield(v,r['foe_hi']))
            self.assertTrue(new.last_shield_evidence)

    def test_uncertain_path_keeps_existing_shields_and_forced_choices(self):
        r=json.loads((Path(__file__).parent/'data/machamp_shield.json').read_text())
        v=LoggedView(GD,r['view']);a=Learner(q=Q,shield_evidence=True,shield_uncertain=True)
        with patch.object(a,'_decide',return_value=1),patch.object(a,'clone',side_effect=AssertionError('unneeded')):
            self.assertTrue(a.shield(v,63))
        a.force('shield',0)
        self.assertFalse(a.shield(v,63))

    def test_stale_header_cannot_replace_newer_actor_identity(self):
        n=object.__new__(screen.NameReader)
        n._lock=threading.Lock();n._busy=True;n.resolved={}
        n.species='azumarill';n.read_at=12.
        n.ocr=lambda crop:([[None,'Raichu',.99]],None)
        n.match=lambda text:'raichu'
        n._read(np.zeros((20,100,3),dtype=np.uint8),10.)
        self.assertEqual((n.species,n.read_at),('azumarill',12.))
        self.assertFalse(n._busy)

    def test_same_unread_own_header_and_labels_are_retried(self):
        frame=np.zeros((1200,540,3),dtype=np.uint8)
        for method,busy in (('offer_mine','_mine_busy'),('offer_labels','_busy')):
            n=object.__new__(screen.NameReader);n._lock=threading.Lock();n._busy=False
            with patch.object(screen.threading,'Thread') as thread:
                getattr(n,method)(frame,0);setattr(n,busy,False)
                getattr(n,method)(frame,.5)
                self.assertEqual(thread.call_count,1)
                getattr(n,method)(frame,1.1)
                self.assertEqual(thread.call_count,2)

    def test_stale_form_icons_are_not_applied(self):
        n=object.__new__(screen.NameReader);n._lock=threading.Lock();n._busy=True
        n.species='azumarill';n.read_at=12.;n.ocr=lambda crop:([[None,'Raichu',.99]],None)
        n.match=lambda text:'raichu'
        with patch.object(screen,'form_by_types',side_effect=AssertionError('stale form')):
            n._read(np.zeros((20,100,3),dtype=np.uint8),10.,['electric'])

    def test_header_confirmation_requires_distinct_exact_reads(self):
        n=object.__new__(screen.NameReader);n._lock=threading.Lock();n._busy=True
        n.read_at=None;n.resolved={};n.names=screen.species_lookup(GD);n.confirmed_headers=set()
        n.ocr=lambda crop:([[None,'Azumarill',.8]],None)
        frame=np.zeros((20,100,3),dtype=np.uint8)
        n._read(frame,1);n._read(frame,1);n._read(frame,1.2)
        self.assertNotIn('azumarill',n.confirmed_headers)
        n._read(frame,2)
        self.assertIn('azumarill',n.confirmed_headers)
        n.confirmed_headers.clear();n.ocr=lambda crop:([[None,'Azumari',.8]],None)
        n._read(frame,3);n._read(frame,4)
        self.assertFalse(n.confirmed_headers)

    def phantom_player(self):
        from tests.test_foe_between_looks import player
        p=player('azumarill','raichu')
        for t,s in ((1,'victreebel'),(2,'pichu'),(3,'raichu')):p.tracker.their_active_seen(t,s)
        p.names.confirmed_headers={'azumarill'};p.names.read_at=4.
        p.foe_actors_confirmed={'raichu','victreebel'}
        return p

    def test_repeated_header_recovers_phantom_slot_before_charge_name(self):
        p=self.phantom_player()
        self.assertTrue(p.foe_now(4.,'test'))
        self.assertEqual(p.tracker.foe.mon.build.species_id,'azumarill')
        self.assertEqual(set(p.tracker.foes),{'raichu','victreebel','azumarill'})

    def test_header_recovery_preserves_confirmed_or_active_entries(self):
        for protect in ('header','actor','active'):
            p=self.phantom_player()
            if protect=='header':p.names.confirmed_headers.add('pichu')
            if protect=='actor':p.foe_actors_confirmed.add('pichu')
            if protect=='active':p.tracker.their_active_seen(3.5,'pichu')
            p.recover_header_slot(4.,'azumarill')
            self.assertIn('pichu',p.tracker.foes)

    def test_prompt_uses_newer_queued_energy_and_restores_tracker(self):
        import time
        p=self.phantom_player();now=time.time()
        p.t0=now-108.;p.last_look=106.;p.fight_frame_t=107.
        p.my_throw_at=0.;p.energy_read=(52.,now-1.3);p.last_reading_t=106.7
        p.active=p.tracker.me.active;p.tracker.me.mon.energy=43
        with p.at_their_throw():self.assertEqual(p.tracker.me.mon.energy,52)
        self.assertEqual(p.tracker.me.mon.energy,43)
        p.my_throw_at=now-.8
        with p.at_their_throw():self.assertEqual(p.tracker.me.mon.energy,43)
        p.my_throw_at=0.;p.last_look=107. # newer look had no usable buttons
        with p.at_their_throw():self.assertEqual(p.tracker.me.mon.energy,52)
        p.active_changed_at=now-1.
        with p.at_their_throw():self.assertEqual(p.tracker.me.mon.energy,43)
        p.active_changed_at=0.;p.energy_read=(52.,now-4.)
        with p.at_their_throw():self.assertEqual(p.tracker.me.mon.energy,43)

    def test_captured_prompt_receives_latest_energy(self):
        import time
        from types import SimpleNamespace
        from play_android import Player
        r=json.loads((Path(__file__).parent/'data/machamp_stale_energy.json').read_text())
        v=LoggedView(GD,r['view']);a=Learner(q=Q,shield_evidence=True,shield_uncertain=True)
        self.assertFalse(a.shield(v,r['foe_hi']))
        now=time.time()
        bridge=SimpleNamespace(tracker=SimpleNamespace(me=v.me,foe=None),energy_read=(52.,now-1.9),
            last_reading_t=106.7,last_look=107.2,fight_frame_t=107.2,my_throw_at=0.,t0=now-108.6,active=v.me.active)
        with Player.at_their_throw(bridge):
            self.assertEqual(v.me.mon.energy,52)
            self.assertTrue(a.shield(v,r['foe_hi']))
        self.assertEqual(v.me.mon.energy,43)

    def test_energy_average_is_private_and_handles_button_rounding(self):
        r=json.loads((Path(__file__).parent/'data/machamp_stale_energy.json').read_text())
        for e in (48,49,50,51,52,53,54,55,56):
            v=LoggedView(GD,r['view']);v.me.mon.energy=e
            a=Learner(q=Q,shield_evidence=True,shield_uncertain=True)
            self.assertTrue(a.shield(v,r['foe_hi']),e)
            self.assertEqual(v.me.mon.energy,e)

    def test_header_alias_does_not_evict_a_teammate(self):
        p=self.phantom_player();p.tracker.form_of['azumarill']='raichu'
        p.recover_header_slot(4.,'azumarill')
        self.assertIn('pichu',p.tracker.foes)

    def test_old_actor_cannot_assign_shared_move_to_new_species(self):
        from tests.test_set5_recovery import Recovery
        p=Recovery().actor_player()
        p.tracker.their_active_seen(12.,'vigoroth')
        p.names.species='vigoroth';p.names.read_at=12.
        p.used_names={'BODYSLAM':['BODY_SLAM']};p.my_move_names=set();p.foe_move_seen=None
        p._used_text(10.,[(None,'SNORLAX USED BODY SLAM',.99)])
        self.assertIsNone(p.foe_move_seen)
        self.assertEqual(p.tracker.foe.mon.build.species_id,'vigoroth')

    def test_live_default_enables_uncertain_move_evidence(self):
        from tests.test_ice_beam_review import pa
        self.assertTrue(pa.engine_settings(pa.LIVE_ENGINE)['shield_uncertain'])

    def test_exact_loss_bound_matches_zero_loss_solution(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
        from shield_uncertainty_trial import loss_rate_upper
        self.assertAlmostEqual(loss_rate_upper(100,0),1-.025**.01,places=12)
        self.assertEqual(loss_rate_upper(100,100),1.)
        self.assertLess(loss_rate_upper(3000,5),.005)
