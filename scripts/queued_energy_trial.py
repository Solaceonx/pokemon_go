#!/usr/bin/env python3
"""Paired stale-own-energy shield stress test through Player.at_their_throw.
Latest noisy camera reading is saved, tracker is stale by three fast moves.
No true opponent state is passed to the policy. This is an injected-fault test.
"""
import argparse,json,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import uncertain_trial as trial
from play_android import Player

class Queued(trial.Observed):
    fixed=False
    def shield(self,truth,energy):
        self.refresh(True)
        mon=self.tracker.me.mon;latest=mon.energy
        mon.energy=max(0,latest-3*mon.build.fast.energy_gain)
        now=time.time()
        bridge=SimpleNamespace(tracker=self.tracker,energy_read=(latest,now-.5),last_reading_t=9.5,
            last_look=9.,fight_frame_t=9.,my_throw_at=0.,t0=now-10.,active=self.tracker.me.active)
        if not self.fixed:bridge.energy_read=None
        try:
            with Player.at_their_throw(bridge):
                return self.inner.shield(self.tracker.view(),self.tracker.foe.hi)
        finally:mon.energy=latest

def main():
    p=argparse.ArgumentParser();p.add_argument('--battles',type=int,default=2000);p.add_argument('--seed',type=int,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    trial.Observed=Queued;gd=trial.GameData();q=trial.QNet.load(trial.ROOT/'runs/general-decide/q.npz');scores=[[],[]];a.out.mkdir(parents=True,exist_ok=True)
    for i in range(a.battles):
        for k in range(2):
            Queued.fixed=bool(k)
            score,_=trial.game(gd,q,q,a.seed+i,'rough',shield_evidence=True,shield_uncertain=True,opponent_field=True)
            scores[k].append(score)
        if (i+1)%100==0:print(i+1,flush=True)
    report={'baseline':trial.stats(scores[0]),'candidate':trial.stats(scores[1]),'paired_gain':trial.stats(np.array(scores[1])-scores[0],True),'seed':a.seed,'battles':a.battles,'limits':__doc__}
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');np.savez(a.out/'pairs.npz',baseline=scores[0],candidate=scores[1]);print(json.dumps(report))
if __name__=='__main__':main()
