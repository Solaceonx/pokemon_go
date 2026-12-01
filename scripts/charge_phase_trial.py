#!/usr/bin/env python3
"""Paired tracked battles for the experimental fast-move phase estimate."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import random
import time

import numpy as np

from uncertain_trial import CAMERAS, GameData, Learner, Observed, QNet, ROOT, stats
from play_android import LIVE_ENGINE, engine_settings, load_team
from pogo.agents import varied_settings
from pogo.battle import Battle, CHARGED, DRAW, FAST, damage
from pogo.evaluation import Evaluator
from pogo.realtime import RealTime, WEBSITE


class PhaseTrialPilot(Observed):
    def __init__(self, *args):
        super().__init__(*args)
        self.metrics = Counter()
        self.last_action = None

    def act(self, truth):
        view = self.tracker.view()
        odds = view.foe_phase_odds
        if (odds and view.foe.build.species_id == truth.foe.build.species_id
                and view.foe.build.fast.id == truth.foe.build.fast.id):
            actual = truth.foe_busy
            self.metrics["observed"] += 1
            self.metrics["legacy_correct"] += view.foe_busy == actual
            self.metrics["phase_correct"] += max(odds, key=odds.get) == actual
        self.last_action = super().act(truth)
        if self.inner.last_charge_plan is not None:
            rounds = self.inner.last_charge_plan["rounds"]
            self.metrics["charge_searches"] += 1
            self.metrics["charge_rounds"] += rounds
            self.metrics["full_charge_searches"] += rounds == self.inner.samples
        return self.last_action


def charge_timing_opportunity(ours, theirs):
    """Free turns a shorter donation could save, with a conservative safety proxy.

    Compare the current phase to whole fast-move waits of at most eight turns.
    The safety subset requires both Pokémon to survive uninterrupted fast damage
    and the opponent to stay below any charged move and unable to switch through
    the window. It measures modeled opportunities, independent of policy scores.
    """
    attacker, foe = ours.mon, theirs.mon
    fast, opposing = attacker.build.fast, foe.build.fast
    first_hit = theirs.busy or opposing.turns
    donated_now = first_hit - 1
    saved = safe_saved = 0
    if donated_now <= 0:
        return saved, safe_saved
    our_fast_damage = damage(attacker, fast, foe)
    their_fast_damage = damage(foe, opposing, attacker)
    their_charge_cost = min(move.energy for move in foe.build.charged)
    for elapsed in range(fast.turns, 9, fast.turns):
        donated = (theirs.busy - elapsed - 1) % opposing.turns
        improvement = donated_now - donated
        if improvement <= 0:
            continue
        saved = max(saved, improvement)
        foe_hits = max(0, 1 + (elapsed - first_hit) // opposing.turns)
        if (foe.hp > elapsed // fast.turns * our_fast_damage
                and attacker.hp > foe_hits * their_fast_damage
                and foe.energy + foe_hits * opposing.energy_gain < their_charge_cost
                and (theirs.switch_wait > elapsed or not theirs.bench())):
            safe_saved = max(safe_saved, improvement)
    return saved, safe_saved


def play(ours, theirs, seed, gd, q, evaluator, pool, samples, phase_tracking, gap_recovery=False,
         window_search=False):
    settings = {**WEBSITE, **engine_settings(LIVE_ENGINE), "samples": samples}
    if window_search:
        settings["charge_window_search"] = True
    engine = RealTime(evaluator, pool, q=q, seed=seed + 1, cap_ms=300, clock=time.perf_counter,
                      charge_plans=True, charge_phase_tracking=phase_tracking,
                      charge_gap_recovery=gap_recovery, **settings)
    tracked = PhaseTrialPilot(engine, gd, ours, seed + 2, CAMERAS["rough"], q)
    opponent = Learner(q=q, margin=.02, **varied_settings(random.Random(seed + 3), pool))
    battle = Battle(ours, theirs, tracked, opponent, seed=seed, record=True)
    tracked.bind(battle)
    waiting_attacker = None
    while battle.winner is None:
        start = len(battle.hits)
        ours_before, foe_before = battle.sides
        attacker = ours_before.mon
        our_charged = {move.id for move in attacker.build.charged}
        paid = any(move.energy <= attacker.energy for move in attacker.build.charged)
        foe_charged = {move.id for move in foe_before.mon.build.charged}
        opposing = foe_before.mon.build.fast
        busy = foe_before.busy
        saved, safe_saved = (charge_timing_opportunity(ours_before, foe_before)
                             if not ours_before.busy and paid else (0, 0))
        tracked.last_action = None
        battle.step()
        hits = battle.hits[start:]
        strike_order = [side for side, move_id, _ in hits
                        if move_id in (our_charged if side == 0 else foe_charged)]
        if tracked.last_action is not None:
            waiting_attacker = attacker if tracked.last_action == FAST and paid else None
        if waiting_attacker is attacker and attacker.hp <= 0:
            tracked.metrics["paid_faints_while_waiting"] += 1
            waiting_attacker = None
        if tracked.last_action == FAST and paid and attacker.hp <= 0:
            tracked.metrics["paid_faints_after_fast"] += 1
        if tracked.last_action in CHARGED and strike_order == [1] and attacker.hp <= 0:
            tracked.metrics["charge_lost_to_priority"] += 1
        if strike_order == [0, 1]:
            tracked.metrics["charged_first"] += 1
        if 0 in strike_order:
            tracked.metrics["throws"] += 1
            if any(side == 1 and move_id == opposing.id for side, move_id, _ in hits):
                free = (busy or opposing.turns) - 1
                tracked.metrics["free_turns"] += free
                tracked.metrics["early_throws"] += free > 0
                tracked.metrics["throws_with_better_phase"] += saved > 0
                tracked.metrics["free_turns_with_better_phase"] += saved
                tracked.metrics["throws_with_safer_phase"] += safe_saved > 0
                tracked.metrics["free_turns_with_safer_phase"] += safe_saved
                if busy == 0 and opposing.turns > 1:
                    tracked.metrics["alignment_throws"] += 1
                    if attacker.build.fast.turns % opposing.turns:
                        tracked.metrics["reachable_alignment_throws"] += 1
        if battle.winner is None:
            tracked.refresh()
    tracked.metrics["timed"] = len(engine.rows)
    tracked.metrics["over_cap"] = sum(row[3] > 300 for row in engine.rows)
    score = 1. if battle.winner == 0 else .5 if battle.winner == DRAW else 0.
    return score, dict(tracked.metrics)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", required=True, type=int)
    ap.add_argument("--battles", default=60, type=int)
    ap.add_argument("--samples", default=32, type=int)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--gap-recovery", action="store_true",
                      help="compare phase recovery after a missed animation to the previous phase search")
    mode.add_argument("--window-search", action="store_true",
                      help="compare explicit charge windows to the previous phase search with gap recovery")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    if args.battles < 1 or args.samples < 1:
        ap.error("battle and sample counts must be positive")
    gd = GameData()
    q = QNet.load(ROOT / "runs/general-decide/q.npz")
    evaluator = Evaluator.load(ROOT / "runs/eval/eval.npz")
    pool = gd.meta(50)
    squad = load_team(gd, ROOT / "data/team_third_araquanid.json")
    scores, totals = [], [Counter(), Counter()]
    with args.out.open("w") as out:
        for i in range(args.battles):
            seed = args.seed + i
            rng = random.Random(seed)
            ours = squad if i % 2 == 0 else rng.sample(pool, 3)
            theirs = rng.sample(pool, 3)
            if i % 4 == 0:
                entry = gd.species[theirs[0].species_id]
                theirs[0] = gd.build(theirs[0].species_id, [rng.choice(entry["fastMoves"]),
                                                           *rng.sample(entry["chargedMoves"], 2)])
            results = [play(ours, theirs, seed, gd, q, evaluator, pool, args.samples,
                            args.window_search or args.gap_recovery or variant,
                            args.window_search or (args.gap_recovery and variant),
                            args.window_search and variant)
                       for variant in (False, True)]
            scores.append([score for score, _ in results])
            counts = [m for _, m in results]
            for total, observed in zip(totals, counts):
                total.update(observed)
            out.write(json.dumps({"seed": seed, "score": scores[-1], "counts": counts}) + "\n")
            out.flush()
            if (i + 1) % 10 == 0 or i + 1 == args.battles:
                control, candidate = np.array(scores).T
                print(json.dumps({"n": i + 1, "control": control.mean(), "candidate": candidate.mean(),
                                  "gain": stats(candidate - control, paired=True), "counts": totals}), flush=True)


if __name__ == "__main__":
    main()
