#!/usr/bin/env python3
"""Paired offline stress test for the six phantom animation seconds seen in 143454.
This camera fault test is separate from ordinary held-out training evaluation.
No decisions happen during the inserted charge frames. No hidden foe energy is read.
"""
import copy,json,argparse
from pathlib import Path
import numpy as np
import uncertain_trial as trial

class StreamObserved(trial.Observed):
    fixed=False
    seconds=6.
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        original=self.tracker.update
        def update(obs):
            if not obs.foe_charged or obs.t-self.tracker.t<self.seconds:
                return original(obs)
            first=copy.copy(obs); first.t-=self.seconds
            first.paused=(first.paused or 0)-self.seconds
            original(first)
            for j in range(1,round(2*self.seconds)+1):
                frame=copy.copy(obs);frame.t=first.t+.5*j
                frame.foe_charged=False;frame.foe_move=None;frame.my_charged=None
                frame.paused=.5 if self.fixed else 0.
                original(frame)
        self.tracker.update=update

def game(gd,q,seed,camera,engine=False,field=False,shield_evidence=False):
    rng=trial.random.Random(seed);pool=gd.meta(50)
    teams=[rng.sample(pool,3),rng.sample(pool,3)]
    if camera=='rough' and seed%4==0:
        old=teams[1][0];entry=gd.species[old.species_id]
        teams[1][0]=gd.build(old.species_id,[rng.choice(entry['fastMoves']),*rng.sample(entry['chargedMoves'],2)])
    if engine:
        inner=trial.RealTime(trial.Evaluator.load(trial.ROOT/'runs/eval/eval.npz'),pool,
            **trial.WEBSITE,q=q,seed=seed+1,judge='turn',horizon=40,cap_ms=300,
            clock=trial.time.perf_counter,shield_evidence=True)
    else:inner=trial.Learner(q=q,margin=.02,seed=seed+1,shield_evidence=shield_evidence)
    watched=StreamObserved(inner,gd,teams[0],seed+2,trial.CAMERAS[camera],q)
    if field:
        from pogo.engine import varied_settings
        opponent=trial.Learner(q=q,margin=.02,**varied_settings(trial.random.Random(seed+3),pool))
    else:opponent=trial.Learner(q=q,margin=.02,seed=seed+3)
    b=trial.Battle(*teams,watched,opponent,seed=seed,record=True);watched.bind(b)
    while b.winner is None:
        b.step();watched.refresh()
        if b.winner is None:watched.tally.add(b,0,watched.tracker)
    return (1 if b.winner==0 else .5 if b.winner==trial.DRAW else 0),watched


def main():
    p=argparse.ArgumentParser();p.add_argument('--battles',type=int,default=1000);p.add_argument('--seed',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phantom-seconds',type=float,choices=[3.,4.5,6.],default=6.);p.add_argument('--shield-evidence',action='store_true');p.add_argument('--engine',action='store_true');p.add_argument('--field',action='store_true');p.add_argument('--camera',choices=['perfect','rough','both'],default='both');a=p.parse_args()
    StreamObserved.seconds=a.phantom_seconds
    trial.Observed=StreamObserved
    gd=trial.GameData();q=trial.QNet.load(trial.ROOT/'runs/general-decide/q.npz')
    a.out.mkdir(parents=True,exist_ok=True);report={}
    for cam in (('perfect','rough') if a.camera=='both' else (a.camera,)):
        scores=[[],[]];energy=[[],[]]
        for i in range(a.battles):
            for k in range(2):
                StreamObserved.fixed=bool(k)
                win,w=game(gd,q,a.seed+i,cam,a.engine,a.field,a.shield_evidence)
                scores[k].append(win);energy[k].append(w.tally.energy/max(1,w.tally.n))
            if (i+1)%(10 if a.engine else 100)==0:print(cam,i+1,flush=True)
        report[cam]={'buggy_clock':trial.stats(scores[0]),'fixed_clock':trial.stats(scores[1]),'paired_gain':trial.stats(np.array(scores[1])-scores[0],True),'energy_mae':[float(np.mean(e)) for e in energy]}
        np.savez(a.out/f'{cam}.npz',baseline=scores[0],candidate=scores[1])
        (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({cam:report[cam]}),flush=True)
if __name__=='__main__':main()
