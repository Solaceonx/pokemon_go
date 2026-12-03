#!/usr/bin/env python3
"""Solved positions to learn from (the owner, 2026-12-03: teach the networks from exact play, not from games against
copies of themselves).

    nice -n 19 python3 scripts/solve_corpus.py --battles 400 --workers 1 --out runs/solve/corpus-1 [--seed 6101]

Line-ups: half from the live Great League battles (scripts/solve_measure.py's), half drawn as the evaluation's training
draws them (pogo.teamlist.drawer: listed teams and random threes from the top 50). Each is played in the simulator, the
trained bot against the crowd; at turns in the exact solver's scope (at most two alive a side, all shown), with chance
--sample, the position is solved exactly (pogo.endgame.action_values for side 0). Saved per position: both sides'
evaluation inputs (pogo.evaluation.Evaluator.features, the 42 of describe()), the exact win share for side 0 (side 1's is
one minus it), each action's worth, today's evaluation of the position for both sides, and the turn. Saved every 20
battles (corpus.npz and positions.jsonl); a run resumes from what it saved.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import random
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from pogo.agents import varied  # noqa: E402
from pogo.arena import low_priority  # noqa: E402
from pogo.battle import Battle  # noqa: E402
from pogo.endgame import Solver, SolveLimit, action_values  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402
from solve_measure import key_of, lineups  # noqa: E402

_s: dict = {}


def setup() -> None:
    low_priority()
    from pogo.evaluation import Evaluator
    from pogo.learner import QNet
    from pogo.teamlist import drawer
    gd = GameData()
    pool = gd.meta(50)
    _s.update(gd=gd, pool=pool, draw=drawer(gd, pool), net=QNet.load(str(ROOT / "runs" / "general-decide" / "q.npz")),
              ev=Evaluator.load(ROOT / "runs" / "eval" / "eval.npz"))


def teams(task, rng):
    gd = _s["gd"]
    entry = task.get("lineup")
    if entry is None:
        return _s["draw"](rng), _s["draw"](rng)
    ours = [gd.build(sid, moves, level=level, ivs=tuple(ivs)) if level and ivs else gd.build(sid, moves)
            for sid, moves, level, ivs in entry["ours"]]
    return ours, [gd.default(sid, allow_forms=True) for sid in entry["theirs"]]


def job(task):
    from pogo.learner import Learner
    rng = random.Random(task["seed"])
    try:
        ours, theirs = teams(task, rng)
    except (KeyError, ValueError):
        return []
    battle = Battle(ours, theirs, Learner(q=_s["net"], margin=0.02, seed=task["seed"]), varied(rng, _s["pool"]),
                    seed=task["seed"])
    solver = Solver(max_nodes=40000, seconds=6.0)
    ev, out = _s["ev"], []
    while battle.winner is None and len(out) < task["per"]:
        if Solver.qualifies(battle) and rng.random() < task["sample"]:
            try:
                value, worth = action_values(solver, battle, 0)
            except SolveLimit:
                value = None
            if value is not None:
                v0, v1 = battle.views[0], battle.views[1]
                out.append({"x0": ev.features(v0), "x1": ev.features(v1), "value": value, "turn": battle.turn,
                            "worth": {key_of(a): w for a, w in worth.items()}, "eval0": ev(v0), "eval1": ev(v1),
                            "source": "live" if task.get("lineup") else "drawn"})
        battle.step()
    return out


def save(folder: Path, rows: list) -> None:
    np.savez_compressed(folder / "corpus.npz",
                        x=np.array([r["x0"] for r in rows] + [r["x1"] for r in rows], dtype=np.float32),
                        y=np.array([r["value"] for r in rows] + [1 - r["value"] for r in rows]),
                        today=np.array([r["eval0"] for r in rows] + [r["eval1"] for r in rows]),
                        group=np.array(list(range(len(rows))) * 2))
    with open(folder / "positions.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({k: v for k, v in r.items() if k not in ("x0", "x1")}) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--battles", type=int, default=400)
    parser.add_argument("--per", type=int, default=8)
    parser.add_argument("--sample", type=float, default=0.25)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--seed", type=int, default=6101)
    parser.add_argument("--records", default=str(ROOT.parent / "rec1202" / "games" / "live"))
    parser.add_argument("--out", default="runs/solve/corpus-1")
    args = parser.parse_args()
    folder = ROOT / args.out
    folder.mkdir(parents=True, exist_ok=True)
    live = lineups(args.records)
    rng = random.Random(args.seed)
    tasks = []
    for i in range(args.battles):
        task = {"seed": args.seed * 10_000 + i, "per": args.per, "sample": args.sample}
        if i % 2 == 0 and live:
            task["lineup"] = rng.choice(live)
        tasks.append(task)
    done_file = folder / "done.json"
    done = set(json.loads(done_file.read_text())) if done_file.exists() else set()
    rows = [json.loads(l) for l in open(folder / "rows.jsonl")] if (folder / "rows.jsonl").exists() else []
    todo = [t for t in tasks if t["seed"] not in done]
    print(f"{len(tasks)} battles ({len(todo)} to do), {len(rows)} positions so far", flush=True)
    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=setup) as pool, \
            open(folder / "rows.jsonl", "a") as f:
        for n, (task, got) in enumerate(zip(todo, pool.imap(job, todo)), 1):
            rows += got
            for r in got:
                f.write(json.dumps(r) + "\n")
            f.flush()
            done.add(task["seed"])
            if n % 20 == 0 or n == len(todo):
                done_file.write_text(json.dumps(sorted(done)))
                save(folder, rows)
                print(f"{len(done)}/{len(tasks)} battles, {len(rows)} positions", flush=True)


if __name__ == "__main__":
    main()
