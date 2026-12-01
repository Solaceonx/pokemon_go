#!/usr/bin/env python3
"""Experimental decision-focused target: remove shared win/loss difficulty.
The resulting shield outputs are preference scores, not calibrated win chances.
Use fresh battle evaluation before adopting any such model.
"""
import argparse
from pathlib import Path
import numpy as np
from uncertain_trial import QNet,ROOT
p=argparse.ArgumentParser();p.add_argument('data',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--epochs',type=int,default=60);a=p.parse_args()
d=np.load(a.data);x,y=d['x'],d['y'];delta=y[:,1]-y[:,0]
target=np.column_stack((.5-.5*delta,.5+.5*delta))
q=QNet.load(ROOT/'runs/general-decide/q.npz');q.params['shield'][0]=np.vstack([q.params['shield'][0],np.zeros((8,q.params['shield'][0].shape[1]))])
q.fit('shield',x,target,epochs=a.epochs,rate=.0003,seed=310000)
q.save(a.out/'q.npz')
print({'examples':len(x),'epochs':a.epochs,'objective':'centered paired advantage; scores not calibrated probabilities'})
