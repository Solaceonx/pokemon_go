#!/usr/bin/env python3
"""Offline tracked-state shield training. No phone imports or output.
Examples use noisy observations; counterfactual labels use a true-state snapshot.
Continuation pilots are frozen shipped Learners. Training affects only the shield
head; all other heads remain byte-identical. Whole battles/seeds are disjoint.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'): os.environ[k]='1'
import argparse, copy, json, random, sys, time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts'),str(ROOT/'scripts/live')]
from check_tracker import Camera, CAMERAS, Tally
from pogo.tracker import Tracker
from pogo.gamedata import GameData
from pogo.battle import Battle, DRAW, FAST
from pogo.learner import Learner,QNet
from pogo.uncertain import UncertainLearner, UncertainEngine, N_UNCERTAIN
from pogo.engine import _FirstShield
from pogo.realtime import RealTime,WEBSITE
from pogo.evaluation import Evaluator
from battle_review import settle_shield

class Observed:
    def __init__(self,inner,gd,team,seed,camera,base,collect=False):
        self.inner,self.gd,self.team,self.base=inner,gd,team,base
        self.rng=random.Random(seed);self.camera_config=camera;self.collect=collect
        self.tracker=Tracker(gd,team);self.examples=[];self.pending=None;self.tally=Tally();self.delayed=[]
        self.delay_names = camera["miss"] > 0
        self.camera_config = {**camera, "names": True}
    def bind(self,b):
        self.b=b;self.cam=Camera(b,0,self.rng,**self.camera_config)
        self.refresh(True)
    def refresh(self,certain=False):
        obs=self.cam.look(certain=certain)
        now=self.b.turn*.5
        ready=[item for item in self.delayed if item[0]<=now]
        self.delayed=[item for item in self.delayed if item[0]>now]
        for due,species,move in ready:
            if self.tracker.foe and self.tracker.foe.mon.build.species_id==species:
                self.tracker.their_move_named(now,move)
        if obs is not None:
            if self.delay_names and obs.foe_move:
                self.delayed.append((now+1.,obs.foe_species,obs.foe_move))
                obs.foe_move=None
            self.tracker.update(obs)
        else:self.tracker.tick(now)
    def act(self,truth):
        a=self.inner.act(self.tracker.view())
        return a if a in truth.legal() else FAST
    def shield(self,truth,energy):
        self.refresh(True) # shield prompt is visible; never pass true opponent energy
        start=len(self.inner.log or [])
        choice=self.inner.shield(self.tracker.view(),self.tracker.foe.hi)
        if self.collect and len(self.examples)<2 and self.rng.random()<.4:
            logs=(self.inner.log or [])[start:]
            x=next((x for head,x,mask,action in logs if head=='shield'),None)
            if x is not None:
                agents=[Learner(q=self.base,margin=.02,seed=17+j) for j in range(2)]
                self.pending=(self.b.clone(*agents),x)
        return choice
    def saw_throw(self,truth,move,energy,could_shield):
        if self.pending:
            frozen,x=self.pending;self.pending=None
            self.examples.append((frozen,x,move.id))
        # The move is revealed after the shield choice, as it is in the real game.
        self.inner.saw_throw(self.tracker.view(),move,self.tracker.foe.hi,could_shield)
    def saw_shield(self,truth,shielded):self.inner.saw_shield(self.tracker.view(),shielded)
    def replace(self,truth):
        self.refresh(True)
        # The replacement panel exposes our legal bench slots, not their hidden state.
        legal=truth.me.bench()
        self.tracker.me.active=truth.me.active
        self.tracker.me.mon.hp=0
        for j in legal:
            self.tracker.me.team[j].hp=max(1,self.tracker.me.team[j].hp)
        for j in self.tracker.me.bench():
            if j not in legal:self.tracker.me.team[j].hp=0
        slot=self.inner.replace(self.tracker.view())
        return slot if slot in legal else legal[0]

def label(frozen,move,shield,seed):
    agents=[a.clone() for a in frozen.agents]
    b=frozen.clone(*agents);b.rng.seed(seed)
    for j,a in enumerate(agents):a.rng.seed(seed*3+j)
    b.agents[0]=_FirstShield(agents[0],shield,b.turn)
    ids=[m.id for m in b.sides[1].mon.build.charged]
    b._throw(1,ids.index(move));b.agents[0]=agents[0]
    settle_shield(b)
    if b.winner is None:b.run()
    return 1. if b.winner==0 else .5 if b.winner==DRAW else 0.

def game(gd,base,q,seed,camera,collect=False,engine=False,margin=.02,shield_evidence=False,shield_uncertain=False,opponent_field=False):
    rng=random.Random(seed);pool=gd.meta(50)
    teams=[rng.sample(pool,3),rng.sample(pool,3)]
    if camera=='rough' and seed%4==0:
        old=teams[1][0];entry=gd.species[old.species_id]
        fast=rng.choice(entry['fastMoves']);charged=rng.sample(entry['chargedMoves'],2)
        teams[1][0]=gd.build(old.species_id,[fast,*charged])
    kw=dict(q=q,margin=margin,seed=seed+1,shield_evidence=shield_evidence,shield_uncertain=shield_uncertain)
    uncertain=max(p[0].shape[0] for p in q.params.values())>45
    cls=UncertainLearner if uncertain else Learner
    if engine:
        cls=UncertainEngine if uncertain else RealTime
        kw={**WEBSITE,**kw,'judge':'turn','horizon':40,'cap_ms':300,'clock':time.perf_counter}
        inner=cls(Evaluator.load(ROOT/'runs/eval/eval.npz'),pool,**kw)
    else:inner=cls(**kw,log=[] if collect else None)
    watched=Observed(inner,gd,teams[0],seed+2,CAMERAS[camera],base,collect)
    if opponent_field:
        from pogo.engine import varied_settings
        opponent=Learner(q=base,margin=.02,**varied_settings(random.Random(seed+3),pool))
    else:
        opponent=Learner(q=base,margin=.02,seed=seed+3)
    b=Battle(*teams,watched,opponent,seed=seed,record=True);watched.bind(b)
    while b.winner is None:
        b.step();watched.refresh()
        if b.winner is None:watched.tally.add(b,0,watched.tracker)
    return (1 if b.winner==0 else .5 if b.winner==DRAW else 0),watched

def stats(x, paired=False):
    a=np.array(x,float)
    if not len(a): raise ValueError('empty evaluation')
    mean=float(a.mean()); sd=float(a.std(ddof=1)) if len(a)>1 else 0.
    # Normal margins are uninformative with tiny samples or no observed variation.
    margin=1.96*sd/len(a)**.5 if len(a)>=30 and sd>0 else None
    width=2 if paired else 1
    radius=width*(np.log(40)/(2*len(a)))**.5
    return {'mean':mean,'margin95':margin,'n':len(a),
            'bounded_interval95':[max(-1. if paired else 0.,mean-radius),min(1.,mean+radius)]}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['train','eval','energy']);ap.add_argument('--battles',type=int,default=500)
    ap.add_argument('--seed',type=int,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--model',type=Path)
    ap.add_argument('--shield-evidence',action='store_true');ap.add_argument('--engine',action='store_true');ap.add_argument('--margin',type=float,default=.02);ap.add_argument('--legacy-tracker',type=Path);args=ap.parse_args()
    try:os.nice(10)
    except OSError:pass
    global Tracker
    if args.legacy_tracker:
        import importlib.util
        spec=importlib.util.spec_from_file_location('pogo._legacy_trial',args.legacy_tracker)
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
        Tracker=module.Tracker
    gd=GameData();base=QNet.load(ROOT/'runs/general-decide/q.npz');args.out.mkdir(parents=True,exist_ok=True)
    if args.mode=='train':
        q=QNet({h:[a.copy() for a in ps] for h,ps in base.params.items()})
        q.params['shield'][0]=np.vstack([q.params['shield'][0],np.zeros((N_UNCERTAIN,q.params['shield'][0].shape[1]))])
        xs=[];ys=[]
        for i in range(args.battles):
            _,w=game(gd,base,q,args.seed+i,'rough',True)
            for frozen,x,move in w.examples:
                if len(x)!=53:raise ValueError(f'bad features {len(x)}')
                xs.append(x);ys.append([sum(label(frozen,move,bool(k),args.seed*1000+i*10+d) for d in range(2))/2 for k in range(2)])
            if (i+1)%50==0:print(json.dumps({'battles':i+1,'examples':len(xs)}),flush=True)
        np.savez(args.out/'examples.npz',x=xs,y=ys)
        q.fit('shield',np.array(xs),np.array(ys),epochs=30,rate=.0003,seed=args.seed)
        q.save(args.out/'q.npz');print(json.dumps({'trained':len(xs),'battles':args.battles,'seed':args.seed}),flush=True)
    else:
        q=base if args.mode=='energy' else QNet.load(args.model);report={}
        for cam in ('perfect','rough'):
            scores=[[],[]];errors=[[],[]];coverage=[[],[]]
            for i in range(args.battles):
                for k,model in enumerate((base,q)):
                    score,w=game(gd,base,model,args.seed+i,cam,engine=args.engine,margin=args.margin,shield_evidence=args.shield_evidence)
                    scores[k].append(score);errors[k].append(w.tally.energy/max(1,w.tally.n));coverage[k].append(w.tally.inside/max(1,w.tally.n))
                if (i+1)%50==0:print(json.dumps({'camera':cam,'battles':i+1}),flush=True)
            report[cam]={'baseline':stats(scores[0]),'candidate':stats(scores[1]),'paired_gain':stats(np.array(scores[1])-scores[0],paired=True),'energy_mae':[float(np.mean(e)) for e in errors],'interval_coverage':[float(np.mean(c)) for c in coverage]}
            (args.out/'report.json').write_text(json.dumps(report,indent=2));np.savez(args.out/f'{cam}.npz',baseline=scores[0],candidate=scores[1]);print(json.dumps({cam:report[cam]}),flush=True)
if __name__=='__main__':main()
