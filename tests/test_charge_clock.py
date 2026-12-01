import unittest
from types import SimpleNamespace
from tests.test_ice_beam_review import pa

class ChargeClock(unittest.TestCase):
    def test_prompt_frames_account_for_entire_pause_once(self):
        p=SimpleNamespace(frame_t=10.,off_time=0.)
        for t in (10.5,11.,11.,15.): pa.Player.pause_clock(p,t)
        self.assertEqual(p.off_time,5.)
        self.assertEqual(p.frame_t,15.)

    def test_split_bubble_bar_is_not_two_fast_moves(self):
        from tests.test_foe_between_looks import player
        p=player('azumarill','azumarill')
        p.their_steps=SimpleNamespace(add=lambda *a: 3.,at=None)
        p.their_hits=[10.];p.hits_since_look=0;p.hit_gaps={}
        events=[];p.log=lambda kind,*a,**kw:events.append(kind)
        pa.Player._their_side(p,10.75,{'mine':.5},p.tracker.foe,(0,'azumarill'))
        self.assertEqual(p.hits_since_look,0)
        self.assertIn('their_hit_ignored',events)
        pa.Player._their_side(p,11.5,{'mine':.5},p.tracker.foe,(0,'azumarill'))
        self.assertEqual(p.hits_since_look,1)

    def test_pending_hits_do_not_transfer_to_new_matchup(self):
        from tests.test_foe_between_looks import player
        p=player('azumarill','azumarill')
        p.hits_key=(0,'raichu');p.last_fight_frame=9.
        p.their_steps=p.my_steps=SimpleNamespace(reset=lambda:None)
        p.hits_since_look=3;p.my_hits_since_look=2;p.their_hits=[9.]
        p._their_side=lambda *args:None
        pa.Player.watch_hits(p,10.,{})
        self.assertEqual((p.hits_since_look,p.my_hits_since_look),(0,0))
