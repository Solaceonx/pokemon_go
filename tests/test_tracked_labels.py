import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import uncertain_trial as trial
from uncertain_tracked_trial import TrackedObserved,snapshot,label

class TrackedLabels(unittest.TestCase):
    def test_counterfactual_snapshot_has_private_tracker_camera_and_rng(self):
        gd=trial.GameData();q=trial.QNet.load(trial.ROOT/'runs/general-decide/q.npz')
        team=gd.meta(3)
        watched=TrackedObserved(trial.Learner(q=q),gd,team,3,trial.CAMERAS['rough'],q)
        b=trial.Battle(team,team,watched,trial.Learner(q=q),record=True);watched.bind(b)
        c=snapshot(b);w=c.agents[0]
        self.assertIs(w.cam.battle,c)
        self.assertIs(w.b,c)
        self.assertIsNot(w.tracker,watched.tracker)
        self.assertIsNot(w.rng,watched.rng)
        self.assertEqual(w.rng.getstate(),watched.rng.getstate())
        hp=watched.tracker.me.mon.hp;w.tracker.me.mon.hp=1
        self.assertEqual(watched.tracker.me.mon.hp,hp)
        self.assertFalse(w.collect)

    def test_paired_labels_repeat_and_leave_snapshot_unchanged(self):
        gd=trial.GameData();q=trial.QNet.load(trial.ROOT/'runs/general-decide/q.npz')
        team=gd.meta(3)
        watched=TrackedObserved(trial.Learner(q=q),gd,team,3,trial.CAMERAS['rough'],q)
        b=trial.Battle(team,team,watched,trial.Learner(q=q),record=True);watched.bind(b)
        b.sides[1].mon.energy=100
        c=snapshot(b);hp=c.sides[0].mon.hp;move=c.sides[1].mon.build.charged[0].id
        self.assertEqual(label(c,move,True,12),label(c,move,True,12))
        self.assertEqual(c.sides[0].mon.hp,hp)
        self.assertEqual(c.sides[1].mon.energy,100)
