import unittest
from pogo.ratings import regret_summary

class RatingUncertainty(unittest.TestCase):
    def test_identical_losses_are_not_proof_of_perfection(self):
        r=regret_summary({0:[0]*24,1:[0]*24},0)
        self.assertEqual(r['point'],0)
        self.assertEqual(r['low'],0)
        self.assertGreater(r['high'],50)

    def test_strong_evidence_confirms_a_mistake(self):
        r=regret_summary({0:[0]*1000,1:[1]*1000},0)
        self.assertGreater(r['low'],90)
        self.assertEqual(r['high'],100)

    def test_more_alternatives_widen_simultaneous_interval(self):
        a=regret_summary({0:[0]*100,1:[0]*100},0)
        b=regret_summary({0:[0]*100,1:[0]*100,2:[0]*100},0)
        self.assertGreater(b['high'],a['high'])

    def test_invalid_samples_rejected(self):
        for d in ({0:[],1:[]},{0:[0],1:[0,1]},{0:[0],1:[float('nan')]},{0:[2],1:[0]}):
            with self.assertRaises(ValueError):regret_summary(d,0)
