#!/usr/bin/env python3
"""The decision network's late-game calls taught from exact play (solver step 2's second half; the owner's overnight
goals, 2026-12-03).

    python3 scripts/late_decision.py train runs/solve/corpus-1 [--out runs/late-decision/model.npz]
    python3 scripts/late_decision.py test  [--model runs/late-decision/model.npz]       on runs/solve/fitpos.jsonl
    nice -n 19 python3 scripts/late_decision.py versus --pairings 300 [--workers 2]     in simulation

train: every action's exact worth in the corpus's solved positions (scripts/solve_corpus.py; inputs: the 54 of the wide
evaluation, `Evaluator.features`) learned by one network over (inputs, which action: fast, first or second charged
move, a switch). test: on the positions of scripts/fit_rules_solver.py --gen (other battles; rebuilt from their seeds),
how often the trained bot's own pick and the network's best action are optimal. versus: the trained bot with its late
calls (positions in the solver's scope) made by the network, against the trained bot, head to head (each pair of teams
both ways), and the win share.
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
from pogo.value import ValueModel  # noqa: E402

ACTIONS = ["fast", "c0", "c1", "s0", "s1", "s2"]


def onehot(key: str) -> list:
    return [1.0 if key == a else 0.0 for a in ACTIONS]


def train(corpus: str, out: str, seed: int) -> None:
    rows = [json.loads(l) for l in open(Path(corpus) / "rows.jsonl")]
    x, y, g = [], [], []
    for i, r in enumerate(rows):
        for k, w in r["worth"].items():
            if k in ACTIONS:
                x.append(list(r["x0"]) + onehot(k))
                y.append(w)
                g.append(i)
    x, y, g = np.array(x), np.array(y), np.array(g)
    rng = np.random.default_rng(seed)
    held = set(rng.choice(len(rows), size=len(rows) // 5, replace=False).tolist())
    test = np.array([i in held for i in g])
    model = ValueModel.train(x[~test], y[~test], hidden=(64, 32), epochs=40, seed=seed)
    Path(ROOT / out).parent.mkdir(parents=True, exist_ok=True)
    model.save(ROOT / out)
    # held-back: is the network's best action optimal where the choice matters
    pred = model.predict(x[test])
    ok = n = 0
    for i in held:
        idx = np.where(g == i)[0]
        if len(idx) < 2:
            continue
        ys = y[idx]
        if ys.max() - ys.min() < 0.02:
            continue
        n += 1
        best = idx[int(np.argmax(pred[np.searchsorted(np.where(test)[0], idx)]))]
        ok += y[best] >= ys.max() - 0.005
    print(f"{len(rows)} positions, {len(y)} actions; held back {len(held)}, contested {n}: the network's best is optimal "
          f"{ok}/{n} ({100 * ok / max(n, 1):.0f}%); saved {out}")


_s: dict = {}


def setup(model_path: str) -> None:
    import fit_rules_solver as R
    R.common_setup()
    from pogo.evaluation import Evaluator
    _s.update(R=R, model=ValueModel.load(ROOT / model_path), ev=Evaluator.load(ROOT / "runs" / "eval" / "eval.npz"))


def best_action(view):
    from pogo.battle import CHARGED, FAST, SWITCH
    keys = {}
    for a in view.legal():
        k = "fast" if a == FAST else f"c{CHARGED.index(a)}" if a in CHARGED else f"s{SWITCH.index(a)}" if a in SWITCH else None
        if k in ACTIONS:
            keys[k] = a
    x = np.array([_s["ev"].features(view) + onehot(k) for k in keys])
    return list(keys.values())[int(np.argmax(_s["model"].predict(x)))]


def test_job(p):
    from pogo.learner import Learner
    R = _s["R"]
    battle, _ = R.start(p)
    while battle.winner is None and battle.turn < p["turn"]:
        battle.step()
    if battle.turn != p["turn"]:
        return None
    view = battle.clone(*battle.agents).views[0]
    bot = R.key_of(Learner(q=_s["net"] if "net" in _s else R._s["net"], margin=0.02, seed=1).act(view))
    net = R.key_of(best_action(view))
    best = max(p["worth"].values())
    return (p["worth"].get(bot, -1) >= best - 0.005, p["worth"].get(net, -1) >= best - 0.005)


class LateLearner:
    """The trained bot, its calls in the solver's scope made by the network."""

    def __init__(self, inner):
        self.inner = inner

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def act(self, view):
        from pogo.evaluation import in_exact_scope
        return best_action(view) if in_exact_scope(view) and len(view.legal()) > 1 else self.inner.act(view)


def versus_job(task):
    from pogo.battle import Battle
    from pogo.learner import Learner
    R = _s["R"]
    seed, flip = task
    rng = random.Random(seed)
    a, b = R._s["draw"](rng), R._s["draw"](rng)
    if flip:
        a, b = b, a
    net = R._s["net"]
    late = LateLearner(Learner(q=net, margin=0.02, seed=seed))
    plain = Learner(q=net, margin=0.02, seed=seed + 1)
    w = Battle(a, b, late, plain, seed=seed).run()
    return 1.0 if w == 0 else 0.5 if w not in (0, 1) else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("train", "test", "versus"))
    parser.add_argument("corpus", nargs="?", default="runs/solve/corpus-1")
    parser.add_argument("--out", default="runs/late-decision/model.npz")
    parser.add_argument("--model", default="runs/late-decision/model.npz")
    parser.add_argument("--pairings", type=int, default=300)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=9101)
    args = parser.parse_args()
    if args.what == "train":
        train(args.corpus, args.out, 1)
        return
    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=setup, initargs=(args.model,)) as pool:
        if args.what == "test":
            import fit_rules_solver as R
            ps = [json.loads(l) for l in R.POSITIONS.read_text().splitlines() if l.strip()]
            got = [g for g in pool.map(test_job, ps) if g is not None]
            print(f"{len(got)} contested positions rebuilt of {len(ps)}: the trained bot optimal {sum(a for a, _ in got)}, "
                  f"the late network {sum(b for _, b in got)}")
        else:
            tasks = [(args.seed * 1000 + i, f) for i in range(args.pairings) for f in (False, True)]
            res = pool.map(versus_job, tasks)
            m = float(np.mean(res))
            half = 1.96 * float(np.std([(res[2 * i] + res[2 * i + 1]) / 2 for i in range(args.pairings)])) / np.sqrt(args.pairings)
            print(f"the trained bot with late calls by the network, against the trained bot: {100 * m:.1f}% ± {100 * half:.1f} "
                  f"({args.pairings} pairings both ways)")


if __name__ == "__main__":
    main()
