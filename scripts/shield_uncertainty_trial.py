#!/usr/bin/env python3
"""Paired current-vs-uncertain-lethal shield tests; unchanged shipped weights."""
import argparse,json,math
from pathlib import Path
import numpy as np
import uncertain_trial as trial

class Counted(trial.Observed):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.shield_calls=0;self.shields_used=0
    def shield(self,*a):
        choice=super().shield(*a);self.shield_calls+=1;self.shields_used+=bool(choice)
        return choice

def loss_rate_upper(n, losses, alpha=.025):
    """Exact one-sided binomial upper bound; treating every lost pair as -1 is conservative.
    With alpha=.025 in each of two cameras, both bounds hold jointly at 95%.
    """
    if n <= 0 or not 0 <= losses <= n or not 0 < alpha < 1:
        raise ValueError('invalid binomial bound')
    if losses == n:return 1.
    coefficients=[math.lgamma(n+1)-math.lgamma(j+1)-math.lgamma(n-j+1) for j in range(losses+1)]
    lo,hi=0.,1.
    for _ in range(60):
        p=(lo+hi)/2
        terms=[c+j*math.log(p)+(n-j)*math.log1p(-p) for j,c in enumerate(coefficients)]
        peak=max(terms);cdf_log=peak+math.log(sum(math.exp(x-peak) for x in terms))
        if cdf_log > math.log(alpha):lo=p
        else:hi=p
    return (lo+hi)/2

def main():
    p=argparse.ArgumentParser();p.add_argument('--battles',type=int,default=2000);p.add_argument('--seed',type=int,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--engine',action='store_true');p.add_argument('--field',action='store_true');p.add_argument('--camera',choices=['perfect','rough','both'],default='both');a=p.parse_args()
    trial.Observed=Counted;gd=trial.GameData();q=trial.QNet.load(trial.ROOT/'runs/general-decide/q.npz');a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'config.json').write_text(json.dumps({**vars(a),'out':str(a.out)},indent=2)+'\n');report={}
    for cam in (('perfect','rough') if a.camera=='both' else (a.camera,)):
        scores=[[],[]];shields=[[],[]]
        for i in range(a.battles):
            for k in range(2):
                win,w=trial.game(gd,q,q,a.seed+i,cam,engine=a.engine,shield_evidence=True,shield_uncertain=bool(k),opponent_field=a.field)
                scores[k].append(win);shields[k].append(w.shields_used)
            if (i+1)%(10 if a.engine else 100)==0:print(cam,i+1,flush=True)
        report[cam]={'baseline':trial.stats(scores[0]),'candidate':trial.stats(scores[1]),'paired_gain':trial.stats(np.array(scores[1])-scores[0],True),'shields_per_battle':[float(np.mean(s)) for s in shields]}
        losses=int(np.sum(np.array(scores[1])<scores[0]))
        report[cam]['lost_pairs']=losses
        report[cam]['loss_probability_upper97_5']=loss_rate_upper(a.battles,losses)
        np.savez(a.out/f'{cam}.npz',baseline=scores[0],candidate=scores[1])
        (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({cam:report[cam]}),flush=True)
if __name__=='__main__':main()
