#!/usr/bin/env python3
"""Compare engine charge plans to a turn-level port of the live charge rules."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np

from uncertain_trial import CAMERAS, GameData, Learner, Observed, QNet, ROOT, stats
from pogo.agents import varied_settings
from pogo.battle import Battle, CHARGED, DRAW, FAST, SWITCH, damage
from pogo.engine import Engine
from pogo.evaluation import Evaluator
from play_android import Player, LIVE_ENGINE, engine_settings, load_team


class LiveChargeReference(Observed):
    """Run the current live move preference, banking and dispatch timing offline.

    The observed input is the camera's tracked view. The phone's button OCR
    and retry heuristics are outside this comparison.
    """

    def __init__(self, inner, gd, team, seed, camera, base):
        super().__init__(inner, gd, team, seed, camera, base)
        self.pilot = object.__new__(Player)
        self.pilot.team, self.pilot.tracker = team, self.tracker
        self.pilot.log = lambda *args, **kwargs: None
        self.pilot.paid_bounds = lambda: None
        self.pilot.energy = lambda: self.tracker.me.mon.energy
        self.pilot.hp_now = lambda t, view: view.me.mon.hp / view.me.mon.build.hp
        self.previous = None
        self.plan = None

    def act(self, truth):
        view, pilot = self.tracker.view(), self.pilot
        mon, foe = view.me.mon, view.foe
        t = view.turn * .5
        matchup = (view.me.active, foe.build.uid)
        if self.previous is None or self.previous[0] != matchup:
            pilot.their_hits = []
            self.plan = None
        elif 0 < self.previous[1] - mon.hp <= 2 * damage(foe, foe.build.fast, mon):
            pilot.their_hits = [t]
        self.previous = (matchup, mon.hp)
        pilot.active, pilot.decision = view.me.active, self.inner.act(view)
        if pilot.decision in SWITCH:
            return pilot.decision if pilot.decision in truth.legal() else FAST
        pilot.no_weaker_move(t, view)
        pilot.hold_for_better(t, view)
        paid = [k for k, move in enumerate(mon.build.charged) if move.energy <= mon.energy]
        hp = mon.hp / mon.build.hp
        if self.plan is not None and self.plan in paid:
            pilot.decision = CHARGED[self.plan]
        elif paid:
            stronger = pilot.better_soon(t, view, mon.build, mon.energy, paid, hp) if hp < .35 else None
            if stronger is not None:
                self.plan, pilot.decision = stronger, FAST
            elif pilot.decision == FAST and hp < .35:
                pilot.decision = CHARGED[max(paid, key=lambda k: damage(mon, mon.build.charged[k], foe))]
        action = pilot.decision
        if action in CHARGED:
            move = mon.build.charged[CHARGED.index(action)]
            if pilot.wait_for_charge_timing(t, view, move, mon.energy):
                action = FAST
            if action in truth.legal() and action != FAST:
                self.plan = None
        return action if action in truth.legal() else FAST


def paired_battle(gd, q, evaluator, pool, ours, theirs, seed, settings, camera, progress):
    difference = []
    for candidate in (False, True):
        pilot = Engine(evaluator, pool, q=q, seed=seed + 1, charge_plans=candidate, **settings)
        tracked = (Observed if candidate else LiveChargeReference)(pilot, gd, ours, seed + 2, CAMERAS[camera], q)
        opponent = Learner(q=q, margin=.02, **varied_settings(random.Random(seed + 3), pool))
        battle = Battle(ours, theirs, tracked, opponent, seed=seed, record=True)
        tracked.bind(battle)
        while battle.winner is None:
            battle.step()
            if battle.winner is None:
                tracked.refresh()
        difference.append(1. if battle.winner == 0 else .5 if battle.winner == DRAW else 0.)
        progress[candidate] += pilot.looks
    return difference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--battles", type=int, default=200)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--horizon", type=int, default=32)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--camera", choices=("rough", "perfect"), default="rough")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.battles < 1 or args.samples < 1 or args.horizon < 1:
        parser.error("battle, sample and horizon counts must be positive")
    gd = GameData()
    q = QNet.load(str(ROOT / "runs/general-decide/q.npz"))
    evaluator = Evaluator.load(ROOT / "runs/eval/eval.npz")
    cup_team = load_team(gd, ROOT / "data/team_third_araquanid.json")
    pool = gd.meta(50)
    settings = {**engine_settings(LIVE_ENGINE), "samples": args.samples, "horizon": args.horizon,
                "rollout": "bot", "edge": .03, "margin": .02}
    scores, searches = [], [0, 0]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as output:
        output.write(json.dumps({"config": vars(args)}, default=str) + "\n")
        for i in range(args.battles):
            seed = args.seed + i
            rng = random.Random(seed)
            ours = cup_team if i % 2 == 0 else rng.sample(pool, 3)
            theirs = rng.sample(pool, 3)
            if i % 4 == 0:
                entry = gd.species[theirs[0].species_id]
                theirs[0] = gd.build(theirs[0].species_id, [rng.choice(entry["fastMoves"]),
                                                           *rng.sample(entry["chargedMoves"], 2)])
            scores.append(paired_battle(gd, q, evaluator, pool, ours, theirs, seed, settings, args.camera, searches))
            output.write(json.dumps({"seed": seed, "score": scores[-1]}) + "\n")
            output.flush()
            if (i + 1) % 20 == 0 or i + 1 == args.battles:
                a, b = np.array(scores).T
                print(json.dumps({"n": len(a), "reference": a.mean(), "candidate": b.mean(),
                                  "gain": stats(b - a, True), "searches": searches}), flush=True)


if __name__ == "__main__":
    main()
