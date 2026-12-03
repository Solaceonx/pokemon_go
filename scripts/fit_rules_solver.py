#!/usr/bin/env python3
"""The rulebook's shield, bait and switch settings moved toward exact play and the owner's decisions (solver step 3; the
owner's overnight goals, 2026-12-03).

    nice -n 19 python3 scripts/fit_rules_solver.py --gen 400 --workers 2          positions: battles played, solved
    nice -n 19 python3 scripts/fit_rules_solver.py --run mix-1 --workers 2         the fit (resumes)
    python3 scripts/fit_rules_solver.py --run mix-1 --report                        the best on the kept-back parts

--gen: battles between the live line-ups and drawn teams (as scripts/solve_corpus.py), the trained bot against the crowd;
before every turn in the exact solver's scope (two or fewer a side, all shown) where our side has a real choice, with
chance 0.5, the position is solved (`action_values`) and kept if the choice matters (best and worst action 2 points or
more apart). Saved: the battle's seed, its line-up, the turn and every action's worth (runs/solve/fitpos.jsonl).
Positions are rebuilt by playing the same battle again to the same turn (the players are seeded).

The fit: CMA-ES (scripts/evolve_rules.py) over the genes in SOLVER_GENES, from today's rulebook. A candidate's score is
half its agreement with the owner (scripts/fit_rules_people.py, the fitted games) and half the share of the solved
positions where its choice is optimal (within 0.005 of the best). Kept back for --report: the owner's held-back games
and a fifth of the solved positions. Then the guard: scripts/rule_trial.py on the best, against today's rulebook.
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
from evolve_rules import CMAES, GENES, decode  # noqa: E402
from pogo.agents import Planner, varied  # noqa: E402
from pogo.arena import low_priority  # noqa: E402
from pogo.battle import Battle  # noqa: E402
from pogo.endgame import Solver, SolveLimit, action_values  # noqa: E402

POSITIONS = ROOT / "runs" / "solve" / "fitpos.jsonl"
SOLVER_GENES = ["switch_margin", "win_switch", "switch_worth", "bad_matchup", "matchup_weight", "safe_weight",
                "good_matchup", "known_team", "punish", "sac", "sac_margin", "shield_share", "shield_worth", "shields",
                "shield_matchup_hp", "expect_shield", "expect_bait", "belief", "bait"]
_s: dict = {}


def key_of(a) -> str:
    from pogo.battle import CHARGED, FAST, SWITCH
    return "fast" if a == FAST else f"c{CHARGED.index(a)}" if a in CHARGED else f"s{SWITCH.index(a)}" if a in SWITCH else str(a)


def common_setup() -> None:
    low_priority()
    from pogo.gamedata import GameData
    from pogo.learner import QNet
    from pogo.teamlist import drawer
    gd = GameData()
    pool = gd.meta(50)
    _s.update(gd=gd, pool=pool, draw=drawer(gd, pool), net=QNet.load(str(ROOT / "runs" / "general-decide" / "q.npz")))


def start(task):
    """The battle of a task, from its seed: (battle, rng) as --gen played it."""
    from pogo.learner import Learner
    gd = _s["gd"]
    rng = random.Random(task["seed"])
    entry = task.get("lineup")
    if entry is None:
        ours, theirs = _s["draw"](rng), _s["draw"](rng)
    else:
        ours = [gd.build(sid, moves, level=level, ivs=tuple(ivs)) if level and ivs else gd.build(sid, moves)
                for sid, moves, level, ivs in entry["ours"]]
        theirs = [gd.default(sid, allow_forms=True) for sid in entry["theirs"]]
    battle = Battle(ours, theirs, Learner(q=_s["net"], margin=0.02, seed=task["seed"]), varied(rng, _s["pool"]),
                    seed=task["seed"])
    return battle, rng


def gen_job(task):
    try:
        battle, rng = start(task)
    except (KeyError, ValueError):
        return []
    solver, out = Solver(max_nodes=40000, seconds=6.0), []
    while battle.winner is None and len(out) < 6:
        if battle.sides[0].busy == 0 and Solver.qualifies(battle) and len(battle.views[0].legal()) > 1 \
                and rng.random() < 0.5:
            try:
                _, worth = action_values(solver, battle, 0)
            except SolveLimit:
                worth = None
            if worth and max(worth.values()) - min(worth.values()) >= 0.02:
                out.append({**{k: v for k, v in task.items()}, "turn": battle.turn,
                            "worth": {key_of(a): round(w, 4) for a, w in worth.items()}})
        battle.step()
    return out


def fit_setup(positions: list) -> None:
    """Every kept position rebuilt once (the same battle played to the same turn), and the owner's games."""
    common_setup()
    import fit_rules_people as F
    F.setup()
    _s["people"] = F
    built = []
    by_task = {}
    for i, p in enumerate(positions):
        by_task.setdefault(p["seed"], []).append((i, p))
    for seed, items in by_task.items():
        battle, _ = start(items[0][1])
        turns = {p["turn"]: i for i, p in items}
        while turns and battle.winner is None and battle.turn <= max(turns):
            if battle.turn in turns and battle.sides[0].busy == 0:
                built.append((turns.pop(battle.turn), battle.clone(*battle.agents)))
            battle.step()
    _s["built"] = dict(built)


def init_fit(positions: list) -> None:
    os.environ.pop("POGO_DATA", None)  # the solved positions are this season's; the owner's games set their own
    fit_setup(positions)
    _s["positions"] = positions


def score_job(task):
    settings, which, games = task
    hits = n = 0
    for i in which:
        twin = _s["built"].get(i)
        if twin is None:
            continue
        p = _s["positions"][i]
        pick = key_of(Planner(seed=1, **settings).act(twin.clone(*twin.agents).views[0]))
        best = max(p["worth"].values())
        n += 1
        hits += p["worth"].get(pick, -1) >= best - 0.005
    F = _s["people"]
    counts = F.merge([F.score_job((settings, games))]) if games else {}
    return hits, n, counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gen", type=int, default=0)
    parser.add_argument("--run", default="")
    parser.add_argument("--generations", type=int, default=30)
    parser.add_argument("--population", type=int, default=16)
    parser.add_argument("--sigma", type=float, default=0.12)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=8101)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--records", default=str(ROOT.parent / "rec1202" / "games" / "live"))
    args = parser.parse_args()
    if args.gen:
        from solve_measure import lineups
        live = lineups(args.records)
        rng = random.Random(args.seed)
        tasks = []
        for i in range(args.gen):
            t = {"seed": args.seed * 10_000 + i}
            if i % 2 == 0 and live:
                t["lineup"] = rng.choice(live)
            tasks.append(t)
        POSITIONS.parent.mkdir(parents=True, exist_ok=True)
        n = 0
        with multiprocessing.get_context("spawn").Pool(args.workers, initializer=common_setup) as pool, open(POSITIONS, "w") as f:
            for k, got in enumerate(pool.imap_unordered(gen_job, tasks), 1):
                for p in got:
                    f.write(json.dumps(p) + "\n")
                n += len(got)
                f.flush()
                if k % 20 == 0:
                    print(f"{k}/{len(tasks)} battles, {n} contested positions", flush=True)
        print(f"{n} contested positions in {POSITIONS}")
        return
    import fit_rules_people as F
    from fit_rules_people import encode_settings, today
    os.environ.pop("POGO_DATA", None)  # set by that import for the owner's games; the workers rebuild this season's positions
    positions = [json.loads(l) for l in POSITIONS.read_text().splitlines() if l.strip()]
    order = list(range(len(positions)))
    random.Random(42).shuffle(order)
    held_pos, fit_pos = sorted(order[:len(order) // 5]), sorted(order[len(order) // 5:])
    n_games = sum(1 for l in F.GAMES.read_text().splitlines() if l.strip())
    gorder = list(range(n_games))
    random.Random(42).shuffle(gorder)  # the same split as fit_rules_people.py's default
    held_games, fit_games = sorted(gorder[:F.HOLD]), sorted(gorder[F.HOLD:])
    folder = ROOT / "runs" / "fit-solver" / args.run
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "state.json"
    saved = json.loads(path.read_text()) if path.exists() else {"history": [], "seen": []}
    start_settings = today()
    idx = [i for i, (name, *_) in enumerate(GENES) if name in SOLVER_GENES]
    full0 = encode_settings(start_settings)

    def evaluate(pool, cands, which, games):
        parts = [which[i::args.workers] for i in range(args.workers)]
        gparts = [games[i::args.workers] for i in range(args.workers)]
        jobs = [(c, parts[w], gparts[w]) for c in cands for w in range(args.workers)]
        got = pool.map(score_job, jobs)
        out = []
        for c in range(len(cands)):
            chunk = got[c * args.workers:(c + 1) * args.workers]
            hits, n = sum(h for h, _, _ in chunk), sum(m for _, m, _ in chunk)
            counts = F.merge([k for _, _, k in chunk])
            out.append((hits / max(n, 1), F.score(counts) if counts else 0.0, n, counts))
        return out

    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=init_fit, initargs=(positions,)) as pool:
        base_fit = evaluate(pool, [start_settings], fit_pos, fit_games)[0]
        base_held = evaluate(pool, [start_settings], held_pos, held_games)[0]
        print(f"today's rulebook: optimal on {100 * base_fit[0]:.1f}% of {base_fit[2]} fitted positions "
              f"({100 * base_held[0]:.1f}% of {base_held[2]} kept back); agreement with the owner {100 * base_fit[1]:.1f}% "
              f"({100 * base_held[1]:.1f}% held back)", flush=True)
        if args.report:
            for e in saved["seen"][:3]:
                h = evaluate(pool, [e["settings"]], held_pos, held_games)[0]
                ch = {k: v for k, v in e["settings"].items() if v != start_settings[k]}
                print(f"gen {e['gen']}: fitted {100 * e['score']:.1f}; kept back: optimal {100 * h[0]:.1f}%, owner "
                      f"{100 * h[1]:.1f}% ({F.text(h[3])})\n   changed: {json.dumps(ch)}")
            return
        es = CMAES(full0[idx], args.sigma, args.population, saved.get("cma"))
        rng = np.random.default_rng(args.seed + es.gen)
        while es.gen < args.generations:
            xs = es.ask(rng)
            full = np.tile(full0, (len(xs), 1))
            full[:, idx] = xs
            cands = [decode(GENES, x) for x in full]
            res = evaluate(pool, cands, fit_pos, fit_games)
            scores = np.array([0.5 * opt + 0.5 * agree for opt, agree, _, _ in res])
            for c, s, r in zip(cands, scores, res):
                saved["seen"].append({"gen": es.gen, "score": float(s), "optimal": r[0], "owner": r[1], "settings": c})
            saved["seen"] = sorted(saved["seen"], key=lambda e: -e["score"])[:100]
            es.tell(xs, scores)
            saved["history"].append({"gen": es.gen, "best": float(scores.max()), "median": float(np.median(scores))})
            saved["cma"] = es.state()
            path.write_text(json.dumps(saved))
            top = saved["seen"][0]
            print(f"gen {es.gen}: best {100 * scores.max():.1f} (today {100 * (0.5 * base_fit[0] + 0.5 * base_fit[1]):.1f}); "
                  f"best so far optimal {100 * top['optimal']:.1f}%, owner {100 * top['owner']:.1f}%", flush=True)
    print(f"done; now: python3 scripts/fit_rules_solver.py --run {args.run} --report, then the guard (rule_trial.py)")


if __name__ == "__main__":
    main()
