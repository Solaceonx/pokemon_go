import unittest
from tests.test_seen_moves import battle, look

class EnergyCost(unittest.TestCase):
    def test_delayed_name_corrects_interval_and_keeps_later_gains(self):
        tr = battle()
        cheap, dear = sorted(tr.foe.mon.build.charged, key=lambda m: m.energy)
        tr.foe.lo = tr.foe.hi = tr.foe.mon.energy = 100
        look(tr, 10, my_hp=1, foe_charged=True)
        tr.foe.gain(7)
        tr.their_move_named(10.3, dear.id)
        self.assertEqual((tr.foe.lo,tr.foe.hi), (107-dear.energy,107-dear.energy))
        before = tr.foe.mon.energy
        tr.their_move_named(10.4,dear.id)
        self.assertEqual(tr.foe.mon.energy,before)

    def test_unaffordable_named_move_does_not_create_negative_energy(self):
        tr=battle(); cheap,dear=sorted(tr.foe.mon.build.charged,key=lambda m:m.energy)
        tr.foe.lo=tr.foe.hi=tr.foe.mon.energy=dear.energy-1
        look(tr,10,my_hp=1,foe_charged=True)
        tr.their_move_named(10.3,dear.id)
        self.assertEqual(tr.foe.lo,0)
        self.assertGreaterEqual(tr.foe.hi,0)

    def test_expired_name_does_not_rewrite_current_energy(self):
        tr=battle(); move=tr.foe.mon.build.charged[-1]
        look(tr,10,my_hp=1,foe_charged=True)
        tr.foe.gain(20); before=(tr.foe.lo,tr.foe.hi)
        tr.their_move_named(23,move.id)
        self.assertEqual((tr.foe.lo,tr.foe.hi),before)
        self.assertIsNone(tr.foe.pending_spend)

    def test_reconstruction_caps_energy(self):
        tr=battle(); move=tr.foe.mon.build.charged[-1]
        tr.foe.lo=tr.foe.hi=tr.foe.mon.energy=100
        look(tr,10,my_hp=1,foe_charged=True)
        tr.foe.gain(100)
        tr.their_move_named(11,move.id)
        self.assertEqual((tr.foe.lo,tr.foe.hi),(100,100))
