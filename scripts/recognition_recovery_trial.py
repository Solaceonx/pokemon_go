#!/usr/bin/env python3
"""Offline phantom-slot fault test using Player's actual header-recovery helper.
The camera exposes names/move text; no hidden team or energy is passed to recovery.
Both policies use the candidate shield setting. Baseline recovers only at move text.
"""
import argparse,json,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import uncertain_trial as trial
from play_android import Player

class FaultObserved(trial.Observed):
    fixed=False
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.delay_names=False
        self.injected=False;self.actors=set();self.names=SimpleNamespace(confirmed_headers=set())
        self.header=(None,0.)
        bridge=SimpleNamespace(tracker=self.tracker,names=self.names,foe_actors_confirmed=self.actors,log=lambda *a,**kw:None)
        original=self.tracker.update
        def update(obs):
            sid=obs.foe_species
            if sid!=self.header[0]:self.header=(sid,obs.t)
            elif obs.t-self.header[1]>=1:self.names.confirmed_headers.add(sid)
            if obs.foe_move:self.actors.add(sid)
            if not self.injected and len(self.tracker.foes)==2 and len(self.actors)>=2:
                active=self.tracker.foe.mon.build.species_id
                self.tracker.their_active_seen(obs.t,'magikarp')
                self.tracker.their_active_seen(obs.t,active)
                self.injected=True
            if self.fixed:
                Player.recover_header_slot(bridge,obs.t,sid)
            elif obs.foe_move:
                # Existing strong actor recovery, which happens AFTER the shield choice.
                headers=self.names.confirmed_headers
                was=sid in headers;headers.add(sid)
                Player.recover_header_slot(bridge,obs.t,sid)
                if not was:headers.discard(sid)
            original(obs)
        self.tracker.update=update

def main():
    p=argparse.ArgumentParser();p.add_argument('--battles',type=int,default=1000);p.add_argument('--seed',type=int,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    trial.Observed=FaultObserved;gd=trial.GameData();q=trial.QNet.load(trial.ROOT/'runs/general-decide/q.npz');a.out.mkdir(parents=True,exist_ok=True)
    assert 'magikarp' not in {b.species_id for b in gd.meta(50)}
    scores=[[],[]];wrong=[[],[]];injected=[0,0]
    for i in range(a.battles):
        for k in range(2):
            FaultObserved.fixed=bool(k)
            score,w=trial.game(gd,q,q,a.seed+i,'rough',shield_evidence=True,shield_uncertain=True,opponent_field=True)
            scores[k].append(score);injected[k]+=w.injected
            wrong[k].append(w.tally.wrong_active/max(1,w.tally.n+w.tally.wrong_active))
        if (i+1)%100==0:print(i+1,flush=True)
    report={'baseline':trial.stats(scores[0]),'candidate':trial.stats(scores[1]),'paired_gain':trial.stats(np.array(scores[1])-scores[0],True),'fault_injected':injected,'mean_wrong_active_fraction':[float(np.mean(x)) for x in wrong],'battles':a.battles,'seed':a.seed,'limits':'Injected phantom-slot camera fault; move names immediate, rough bars/misses, varied opponents. Not a live win-rate forecast.'}
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');np.savez(a.out/'pairs.npz',baseline=scores[0],candidate=scores[1]);print(json.dumps(report))
if __name__=='__main__':main()
