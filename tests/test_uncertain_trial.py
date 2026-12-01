import unittest
import numpy as np
from pogo.gamedata import GameData
from pogo.battle import Battle
from pogo.agents import Masher
from pogo.learner import Learner,QNet
from pogo.uncertain import UncertainLearner,uncertainty_features
from pathlib import Path

class UncertainInputs(unittest.TestCase):
    def test_initial_widening_keeps_shield_predictions(self):
        gd=GameData();team=[gd.default(s) for s in ('clodsire','araquanid','snorlax')]
        b=Battle(team,team,Masher(),Masher());v=b.views[0]
        q=QNet.load(Path(__file__).resolve().parents[1]/'runs/general-decide/q.npz')
        wide=QNet({h:[a.copy() for a in ps] for h,ps in q.params.items()})
        wide.params['shield'][0]=np.vstack([wide.params['shield'][0],np.zeros((8,wide.params['shield'][0].shape[1]))])
        for seed in range(10):
            self.assertEqual(Learner(q=q,seed=seed).shield(v,60),UncertainLearner(q=wide,seed=seed).shield(v,60))
        self.assertEqual(len(uncertainty_features(v)),8)
        for h in q.params:
            if h!='shield':
                for a,c in zip(q.params[h],wide.params[h]):self.assertTrue(np.array_equal(a,c))

    def test_search_continuation_learner_accepts_uncertain_model(self):
        gd=GameData();team=[gd.default(s) for s in ('clodsire','araquanid','snorlax')]
        b=Battle(team,team,Masher(),Masher())
        q=QNet.load(Path(__file__).resolve().parents[1]/'runs/general-decide/q.npz')
        q.params['shield'][0]=np.vstack([q.params['shield'][0],np.zeros((8,q.params['shield'][0].shape[1]))])
        a=Learner(q=q)
        self.assertEqual(len(a.decision_features(b.views[0],0,60)),53)
        self.assertIsInstance(a.shield(b.views[0],60),bool)
