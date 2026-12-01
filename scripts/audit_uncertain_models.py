#!/usr/bin/env python3
"""Training-set diagnostics only: never evidence of held-out playing strength."""
import json
from pathlib import Path
import numpy as np
from uncertain_trial import QNet,ROOT
r=ROOT/'runs';d=np.load(r/'uncertain-tracked-trained/examples.npz');x,y=d['x'],d['y']
advice=x[:,42:45].argmax(1)
def choose(v):
 best=v.argmax(1);rows=np.arange(len(v))
 return np.where(v[rows,best]-v[rows,advice]>.02,best,advice)
base=QNet.load(r/'general-decide/q.npz');old=choose(base.values('shield',x[:,:45]));out={}
for name in ('uncertain-tracked-trained','uncertain-tracked-advantage'):
 q=QNet.load(r/name/'q.npz');v=q.values('shield',x);new=choose(v)
 z=x.copy();z[:,45:]=0;ablated=choose(q.values('shield',z))
 delta=y[:,1]-y[:,0];important=delta!=0
 out[name]={'training_examples':len(x),'tie_fraction':float(np.mean(~important)),
  'choices_changed_from_baseline':float(np.mean(new!=old)),
  'choices_changed_when_uncertainty_inputs_zeroed':float(np.mean(new!=ablated)),
  'non_tie_label_agreement':float(np.mean(new[important]==y[important].argmax(1))),
  'baseline_non_tie_label_agreement':float(np.mean(old[important]==y[important].argmax(1))),
  'advantage_mse':float(np.mean(((v[:,1]-v[:,0])-delta)**2)),
  'baseline_advantage_mse':float(np.mean(((base.values('shield',x[:,:45])[:,1]-base.values('shield',x[:,:45])[:,0])-delta)**2))}
p=r/'uncertain-model-diagnostics';p.mkdir(exist_ok=True)
(p/'report.json').write_text(json.dumps({'in_sample_only':True,'models':out},indent=2)+'\n')
print(json.dumps(out))
