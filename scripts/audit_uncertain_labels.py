#!/usr/bin/env python3
"""Compare omniscient vs tracked continuations on exactly the same training states."""
import json
from pathlib import Path
import numpy as np
import uncertain_trial as trial
from uncertain_tracked_trial import TrackedObserved,label
trial.Observed=TrackedObserved
gd=trial.GameData();q=trial.QNet.load(trial.ROOT/'runs/general-decide/q.npz')
wide=trial.QNet({h:[a.copy() for a in ps] for h,ps in q.params.items()})
wide.params['shield'][0]=np.vstack([wide.params['shield'][0],np.zeros((8,wide.params['shield'][0].shape[1]))])
a=[];b=[]
for i in range(200):
 _,w=trial.game(gd,q,wide,380000+i,'rough',True)
 for frozen,x,move in w.examples:
  exact=frozen.clone(trial.Learner(q=q,margin=.02,seed=17),trial.Learner(q=q,margin=.02,seed=18))
  a.append([sum(trial.label(exact,move,bool(k),38000000+i*10+d) for d in range(2))/2 for k in range(2)])
  b.append([sum(label(frozen,move,bool(k),38000000+i*10+d) for d in range(2))/2 for k in range(2)])
a=np.array(a);b=np.array(b);da=a[:,1]-a[:,0];db=b[:,1]-b[:,0]
r={'states':len(a),'exact_tie_fraction':float(np.mean(da==0)),'tracked_tie_fraction':float(np.mean(db==0)),'preference_sign_changed':float(np.mean(np.sign(da)!=np.sign(db))),'strict_preference_reversed':float(np.mean(da*db<0)),'mean_absolute_advantage_change':float(np.mean(abs(da-db))),'caution':'Two continuations per option; disagreement includes rollout noise. This diagnoses label mismatch, not its causal contribution to win rate.'}
p=Path('runs/uncertain-label-audit');p.mkdir(parents=True,exist_ok=True)
(p/'report.json').write_text(json.dumps(r,indent=2)+'\n');np.savez(p/'paired-labels.npz',exact=a,tracked=b)
print(json.dumps(r))
