#!/usr/bin/env python3
"""The evaluation taught from exact play (solver step 2; the owner, 2026-12-03): fitted to the solver's win shares of
positions with two or fewer a side (scripts/solve_corpus.py), and compared there with today's evaluation.

    python3 scripts/train_eval_exact.py runs/solve/corpus-1 [--out runs/eval-exact/eval.npz] [--seed 1]

A fifth of the positions (both sides of each together) is kept back. Reported on them, for today's evaluation
(runs/eval/eval.npz, which is trained on how self-play battles ended, scored by decisiveness) and the new one: mean
distance from the exact value, log loss, how often each points the right way where the solver says won or lost, and
calibration (of positions rated 0.6 to 0.8, how many does the solver win). Today's evaluation predicts decisiveness, not
win share; both are judged by how they order positions as well (rank correlation), which is what a search uses.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pogo.value import ValueModel, log_loss  # noqa: E402


def rank_corr(a: np.ndarray, b: np.ndarray) -> float:
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def report(name: str, p: np.ndarray, y: np.ndarray) -> str:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    decided = (y <= 0.02) | (y >= 0.98)
    right = float(np.mean((p[decided] > 0.5) == (y[decided] > 0.5))) if decided.any() else float("nan")
    band = (p >= 0.6) & (p <= 0.8)
    cal = f"{y[band].mean():.2f} of {band.sum()}" if band.any() else "-"
    return (f"{name:10} distance {np.mean(np.abs(p - y)):.3f}  log loss {log_loss(p, y):.3f}  right way on decided "
            f"{100 * right:.0f}%  rank corr {rank_corr(p, y):.3f}  rated 0.6-0.8 won {cal}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("corpus")
    parser.add_argument("--out", default="runs/eval-exact/eval.npz")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    d = np.load(Path(args.corpus) / "corpus.npz")
    x, y, today, group = d["x"].astype(np.float64), d["y"].astype(np.float64), d["today"], d["group"]
    rng = np.random.default_rng(args.seed)
    groups = np.unique(group)
    held = set(rng.choice(groups, size=max(1, len(groups) // 5), replace=False).tolist())
    test = np.array([g in held for g in group])
    model = ValueModel.train(x[~test], y[~test], hidden=(64, 32), epochs=30, seed=args.seed)
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    model.save(out)
    print(f"{len(groups)} positions ({len(y)} rows, both sides), {len(held)} kept back; inputs {x.shape[1]}")
    print(report("today", today[test], y[test]))
    print(report("exact-fit", model.predict(x[test]), y[test]))
    print(f"saved {out}")


if __name__ == "__main__":
    main()
