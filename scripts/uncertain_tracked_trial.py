#!/usr/bin/env python3
"""Uncertainty experiment with tracked (not omniscient) counterfactual continuations.
CLI matches uncertain_trial.py. Keeps each continuation's tracker/camera history.
"""
import copy
import random
import uncertain_trial as trial
from pogo.battle import DRAW
from pogo.engine import _FirstShield
from battle_review import settle_shield


def snapshot(b):
    original=b.agents[0]
    watched=copy.copy(original)
    watched.inner=original.inner.clone()
    watched.collect=False; watched.examples=[]; watched.pending=None
    watched.tracker=copy.deepcopy(original.tracker,{id(original.gd):original.gd})
    watched.rng=random.Random();watched.rng.setstate(original.rng.getstate())
    watched.delayed=list(original.delayed)
    watched.cam=copy.copy(original.cam)
    twin=b.clone(watched,b.agents[1].clone())
    twin.hits=[];twin.log=[]
    watched.b=twin;watched.cam.battle=twin;watched.cam.rng=watched.rng;watched.cam.seen=0
    return twin


class TrackedObserved(trial.Observed):
    def shield(self,truth,energy):
        self.refresh(True)
        start=len(self.inner.log or [])
        choice=self.inner.shield(self.tracker.view(),self.tracker.foe.hi)
        if self.collect and len(self.examples)<4 and self.rng.random()<.6:
            logs=(self.inner.log or [])[start:]
            x=next((x for head,x,mask,action in logs if head=='shield'),None)
            if x is not None:self.pending=(snapshot(self.b),x)
        return choice


def label(frozen,move,shield,seed):
    b=snapshot(frozen); watched=b.agents[0]
    b.rng.seed(seed)
    watched.inner.rng.seed(seed*3)
    b.agents[1].rng.seed(seed*3+1)
    watched.rng.seed(seed*3+2)
    b.agents[0]=_FirstShield(watched,shield,b.turn)
    ids=[m.id for m in b.sides[1].mon.build.charged]
    b._throw(1,ids.index(move));b.agents[0]=watched
    settle_shield(b);watched.refresh(True)
    while b.winner is None:
        b.step();watched.refresh()
    return 1. if b.winner==0 else .5 if b.winner==DRAW else 0.


if __name__=='__main__':
    trial.Observed=TrackedObserved
    trial.label=label
    trial.main()
