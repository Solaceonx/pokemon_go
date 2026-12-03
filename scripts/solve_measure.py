#!/usr/bin/env python3
"""How often each version of the bot picks the exactly optimal move (the owner, 2026-12-03: "imagine playing out every
possible way you could between two teams").

    nice python3 scripts/solve_measure.py --records ../records/games/live --battles 150 --workers 2 --out runs/solve/measure-1

The line-ups are those of the live Great League battles (our team as played, exact stats; theirs as seen, standard
builds; battles with a Pokémon outside the league's data are skipped). Each line-up is played in the simulator, the
trained bot against the crowd. Before every turn where our side has a real choice (a charged move paid for, or the
switch free) and the position is in the exact solver's scope (pogo.endgame: at most two alive a side, all shown), the
position is solved exactly (`action_values`: each action's worth against the opponent's optimal mix of replies), and each
version is asked what it would do there: today's Planner, any fitted Planner (--settings files), the trained bot and the
live engine's search. Up to --per positions a battle, spread over its late game. Then: how often each picks an optimal
action (worth within 0.005 of the best), and the win chance it gives up on average, by kind (throw: fast-move or which
charged move; switch: stay or swap). Shields are not measured yet (the solver plans them inside a turn).

Exact within the simulator's rules (pogo/battle.py), with full information: what a perfect player would do if both
sides' teams, health and energy were known, as they are once two are left a side and all shown.
"""
from __future__ import annotations

import argparse
import glob
import json
import multiprocessing
import os
import random
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from pogo.agents import Planner, varied  # noqa: E402
from pogo.arena import low_priority  # noqa: E402
from pogo.battle import CHARGED, FAST, SWITCH, Battle  # noqa: E402
from pogo.endgame import Solver, SolveLimit, action_values  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402

_s: dict = {}
CONTESTED = 0.02  # positions where every action is worth the same (won or lost already) say nothing


def key_of(a) -> str:
    return "fast" if a == FAST else f"c{CHARGED.index(a)}" if a in CHARGED else f"s{SWITCH.index(a)}" if a in SWITCH else str(a)


def lineups(records: str) -> list:
    out = []
    for path in sorted(glob.glob(os.path.join(records, "*", "game.json"))):
        g = json.loads(Path(path).read_text())
        mine = g.get("teams", {}).get("mine") or []
        theirs = [t.get("species") for t in g.get("teams", {}).get("theirs") or []]
        if len(mine) != 3 or len(theirs) != 3 or any(not s for s in theirs) or any(m.get("cp", 0) > 1500 for m in mine):
            continue
        ours = [(m["species"], [m["fast_move"]["id"]] + [c["id"] for c in m["charged_moves"]], m.get("level"), m.get("ivs"))
                for m in mine]
        out.append({"stamp": Path(path).parent.name, "ours": ours, "theirs": theirs})
    return out


def setup(settings_files: list) -> None:
    low_priority()
    from pogo.evaluation import Evaluator
    from pogo.learner import QNet
    from pogo.realtime import WEBSITE
    gd = GameData()
    _s.update(gd=gd, pool=gd.meta(50), net=QNet.load(str(ROOT / "runs" / "general-decide" / "q.npz")),
              ev=Evaluator.load(ROOT / "runs" / "eval" / "eval.npz"), website=WEBSITE,
              fitted={Path(f).parent.name: eval(f"dict({Path(f).read_text().strip()})") for f in settings_files})  # noqa: S307


def build_team(entry) -> list:
    gd = _s["gd"]
    ours = [gd.build(sid, moves, level=level, ivs=tuple(ivs)) if level and ivs else gd.build(sid, moves)
            for sid, moves, level, ivs in entry["ours"]]
    theirs = [gd.default(sid, allow_forms=True) for sid in entry["theirs"]]
    return ours, theirs


def versions(seed: int) -> dict:
    from pogo.engine import Engine
    from pogo.evaluation import Evaluator
    from pogo.learner import Learner
    out = {"planner": Planner(seed=seed)}
    for name, settings in _s["fitted"].items():
        out[name] = Planner(seed=seed, **settings)
    out["trained"] = Learner(q=_s["net"], margin=0.02, seed=seed + 1)
    out["engine"] = Engine(Evaluator(_s["ev"].model), _s["pool"], q=_s["net"], seed=seed + 2,
                           **{**_s["website"], "judge": "turn", "horizon": 40})
    return out


def job(task):
    entry, seed, per = task
    from pogo.learner import Learner
    try:
        ours, theirs = build_team(entry)
    except (KeyError, ValueError):
        return entry["stamp"], [], "no build"
    rng = random.Random(seed)
    me = Learner(q=_s["net"], margin=0.02, seed=seed)
    battle = Battle(ours, theirs, me, varied(rng, _s["pool"]), seed=seed)
    solver = Solver(max_nodes=40000, seconds=8.0)
    rows, skipped = [], 0
    while battle.winner is None and len(rows) < per:
        s0 = battle.sides[0]
        view = battle.views[0]
        if s0.busy == 0 and Solver.qualifies(battle):
            legal = view.legal()
            if len(legal) > 1:
                try:
                    value, worth = action_values(solver, battle, 0)
                except SolveLimit:
                    skipped += 1
                    worth = None
                if worth:
                    best = max(worth.values())
                    picks = {}
                    for name, agent in versions(rng.randrange(1 << 30)).items():
                        try:
                            picks[name] = key_of(agent.act(view))
                        except Exception as error:  # noqa: BLE001
                            picks[name] = f"error {type(error).__name__}"
                    kind = "switch" if any(a in SWITCH for a in legal) else "throw"
                    rows.append({"stamp": entry["stamp"], "turn": battle.turn, "kind": kind, "value": round(value, 4),
                                 "worth": {key_of(a): round(w, 4) for a, w in worth.items()}, "best": round(best, 4),
                                 "picks": picks})
        battle.step()
    return entry["stamp"], rows, f"skipped {skipped}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--records", default=str(ROOT.parent / "rec1202" / "games" / "live"))
    parser.add_argument("--battles", type=int, default=150)
    parser.add_argument("--per", type=int, default=4)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=5101)
    parser.add_argument("--settings", nargs="*", default=[])
    parser.add_argument("--out", default="runs/solve/measure-1")
    args = parser.parse_args()
    found = lineups(args.records)
    random.Random(args.seed).shuffle(found)
    found = found[:args.battles]
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    tasks = [(e, args.seed + i, args.per) for i, e in enumerate(found)]
    print(f"{len(found)} line-ups from {args.records}", flush=True)
    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=setup, initargs=(args.settings,)) as pool, \
            open(out / "positions.jsonl", "w") as f:
        for n, (stamp, got, note) in enumerate(pool.imap_unordered(job, tasks), 1):
            rows += got
            for r in got:
                f.write(json.dumps(r) + "\n")
            f.flush()
            if n % 10 == 0:
                print(f"{n}/{len(tasks)} battles, {len(rows)} positions", flush=True)
    summary(rows)


def summary(rows: list) -> None:
    names = list(rows[0]["picks"]) if rows else []
    contested = [r for r in rows if r["best"] - min(r["worth"].values()) >= CONTESTED]
    print(f"\n{len(rows)} positions solved exactly; {len(contested)} where the choice matters (the best and worst action "
          f"{100 * CONTESTED:.0f} points or more apart: {sum(r['kind'] == 'throw' for r in contested)} throw, "
          f"{sum(r['kind'] == 'switch' for r in contested)} switch)")
    for kind in ("throw", "switch", "all"):
        sel = [r for r in rows if (kind == "all" or r["kind"] == kind) and r["best"] - min(r["worth"].values()) >= CONTESTED]
        if not sel:
            continue
        print(f"  {kind}:")
        for name in names:
            ok = lost = n = 0
            for r in sel:
                p = r["picks"].get(name)
                if p not in r["worth"]:
                    continue
                n += 1
                ok += r["worth"][p] >= r["best"] - 0.005
                lost += r["best"] - r["worth"][p]
            if n:
                print(f"    {name:10} optimal {ok}/{n} ({100 * ok / n:.0f}%), gives up {100 * lost / n:.1f} points of win chance a decision")


if __name__ == "__main__":
    main()
