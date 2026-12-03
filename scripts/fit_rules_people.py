#!/usr/bin/env python3
"""Fit the rulebook's settings to a strong player's decisions (task 42's "Fit", for our own player; the owner, 2026-12-03).

    nice python3 scripts/fit_rules_people.py --run owner-1 [--generations 40] [--population 16] [--workers 2]
    python3 scripts/fit_rules_people.py --run owner-1 --report        the start, the best and the held-out games

The owner's website games (runs/people/owner_games.jsonl: teams, dice and both sides' decisions, replayed exactly as in
scripts/exam_positions.py) are played again with a candidate `Planner` shadowing the owner's side: at each of the owner's
decisions the candidate says what it would do and the owner's move goes through. A candidate's score is how often its
pick is the owner's, as a mean over the kinds of decision (throw, switch and shield equally, replace at half weight), so
the many throws do not drown the switches. A decision counts when the owner threw, switched or shielded, when a charged
move was ready, or at a new matchup with the switch free; the candidate throwing or switching where the owner only
fast-moved counts too, as a decision it got wrong.

The settings are the evolution's genes (scripts/evolve_rules.py, GENES), searched with its CMA-ES, starting from today's
`Planner`. Fitted on the games not held back; HOLD games (fixed by --split-seed) are kept back whole and only reported.
The exam's positions (`held_out` in the file) are never counted, in either set. State saved after every generation in
runs/fit-people/<run>/; a run resumes. Agreement is all it measures: whether the fitted rules win more is a separate
test (scripts/rule_trial.py, head to head in simulation; then the owner's exams; then live).
"""
from __future__ import annotations

import argparse
import inspect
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
# The owner's website games were played under the 2026-10 season's moves: replayed on today's data, 3 of 35 diverge
# (and others are judged on changed moves); its data is kept for replays (tests/data/season_2026_10, POGO_DATA)
os.environ.setdefault("POGO_DATA", str(ROOT / "tests" / "data" / "season_2026_10")) if "os" in globals() else None
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from evolve_rules import CMAES, GENES, decode  # noqa: E402
from pogo.agents import Planner  # noqa: E402
from pogo.arena import low_priority  # noqa: E402
from pogo.battle import Battle  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402
from pogo.review import Logged, Replay  # noqa: E402

GAMES = ROOT / "runs" / "people" / "owner_games.jsonl"
WEIGHTS = {"throw": 1.0, "switch": 1.0, "shield": 1.0, "replace": 0.5}
HOLD = 6
_s: dict = {}


def today() -> dict:
    """Today's Planner settings for the genes (its constructor's defaults: the evolved ones), not GENES' old defaults."""
    sig = inspect.signature(Planner.__init__).parameters
    return {name: sig[name].default for name, *_ in GENES}


def encode_settings(settings: dict) -> np.ndarray:
    out = []
    for name, kind, low, high, _default in GENES:
        v = settings[name]
        if kind in ("num", "int"):
            out.append((v - low) / (high - low))
        elif kind == "bool":
            out.append(0.75 if v else 0.25)
        else:
            out.append((high.index(v) + 0.5) / len(high))
    return np.clip(np.array(out, float), 0.0, 1.0)


def key_of(action) -> str:
    kind, i = action if isinstance(action, tuple) else ("act", action)
    from pogo.battle import CHARGED, FAST, SWITCH
    if i == FAST:
        return "fast"
    if i in CHARGED:
        return f"c{CHARGED.index(i)}"
    if i in SWITCH:
        return f"s{SWITCH.index(i)}"
    return str(i)


def setup() -> None:
    low_priority()
    gd = GameData()
    games = [json.loads(line) for line in GAMES.read_text().splitlines() if line.strip()]
    for g in games:
        g["built"] = [[gd.build(sid, moves, level=level, ivs=tuple(ivs)) for sid, moves, level, ivs in team] for team in g["teams"]]
    _s.update(gd=gd, games=games)


class Shadow:
    """The owner's side from the record; the candidate says first what it would do (and hears what it would hear)."""

    def __init__(self, script, cand, exam: set):
        self.script, self.cand, self.exam, self.rows, self.matchup = script, cand, exam, [], None

    def saw_throw(self, view, move, energy, could_shield):
        if hasattr(self.cand, "saw_throw"):
            self.cand.saw_throw(view, move, energy, could_shield)

    def saw_shield(self, view, shielded):
        if hasattr(self.cand, "saw_shield"):
            self.cand.saw_shield(view, shielded)

    def _row(self, view, kind, pick, played):
        if (view.turn, kind) not in self.exam:
            self.rows.append((kind, pick == played))

    def act(self, view):
        pick = key_of(self.cand.act(view))
        action = self.script.act(view)
        played = key_of(action)
        keys = [key_of(a) for a in view.legal()]
        new = (view.me.active, id(view.foe)) != self.matchup
        self.matchup = (view.me.active, id(view.foe))
        ready = any(k[0] == "c" for k in keys)
        switching = any(k[0] == "s" for k in keys)
        core = played != "fast" or ready or (new and switching)
        if core or pick != "fast":
            kind = "switch" if "s" in (pick[0], played[0]) or (new and switching and not ready) else "throw"
            self._row(view, kind, pick, played)
        return action

    def shield(self, view, energy, *move):
        pick = bool(self.cand.shield(view, energy))
        choice = bool(self.script.shield(view, energy))
        if view.me.shields > 0:
            self._row(view, "shield", pick, choice)
        return choice

    def replace(self, view):
        pick = self.cand.replace(view)
        choice = self.script.replace(view)
        if len(view.me.bench()) > 1:
            self._row(view, "replace", pick, choice)
        return choice


class Silent:
    """The bot's side from the log, no one shadowing."""

    def __init__(self, script):
        self.script = script

    def act(self, view):
        return self.script.act(view)

    def shield(self, view, energy, *move):
        return self.script.shield(view, energy)

    def replace(self, view):
        return self.script.replace(view)


def play_game(g: dict, settings: dict) -> list:
    """(kind, agreed) for each of the owner's decisions in one game, the candidate shadowing; [] if it did not replay."""
    exam = {(turn, kind) for side, turn, kind in g.get("held_out", []) if side == 0}
    seed = g["seed"] % 100_000
    me = Shadow(Replay(g["my_choices"]), Planner(seed=seed, **settings), exam)
    battle = Battle(g["built"][0], g["built"][1], me, Silent(Logged(g["log"])), seed=g["seed"], record=True)
    while battle.winner is None:
        battle.step()
    return me.rows if [list(e) for e in battle.log] == [list(e) for e in g["log"]] else []


def score_job(task):
    settings, which = task
    out = {}
    for i in which:
        rows = play_game(_s["games"][i], settings)
        for kind, agreed in rows:
            n, a = out.get(kind, (0, 0))
            out[kind] = (n + 1, a + int(agreed))
    return out


def merge(parts: list) -> dict:
    out = {}
    for part in parts:
        for kind, (n, a) in part.items():
            m, b = out.get(kind, (0, 0))
            out[kind] = (m + n, b + a)
    return out


def score(counts: dict) -> float:
    kinds = [k for k in WEIGHTS if counts.get(k, (0, 0))[0]]
    return sum(WEIGHTS[k] * counts[k][1] / counts[k][0] for k in kinds) / sum(WEIGHTS[k] for k in kinds)


def text(counts: dict) -> str:
    return ", ".join(f"{k} {counts[k][1] / counts[k][0]:.1%} of {counts[k][0]}" for k in WEIGHTS if k in counts)


def evaluate(pool, settings_list: list, which: list, chunks: int) -> list:
    parts = [which[i::chunks] for i in range(chunks)]
    jobs = [(s, p) for s in settings_list for p in parts if p]
    got = pool.map(score_job, jobs)
    per = len([p for p in parts if p])
    return [merge(got[i * per:(i + 1) * per]) for i in range(len(settings_list))]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", required=True)
    parser.add_argument("--generations", type=int, default=40)
    parser.add_argument("--population", type=int, default=16)
    parser.add_argument("--sigma", type=float, default=0.12)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=4201)
    parser.add_argument("--split-seed", type=int, default=42)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--genes", default="", help="only these genes (comma-separated), the rest at today's values")
    args = parser.parse_args()
    n = sum(1 for line in GAMES.read_text().splitlines() if line.strip())
    order = list(range(n))
    random.Random(args.split_seed).shuffle(order)
    held, fit = sorted(order[:HOLD]), sorted(order[HOLD:])
    folder = ROOT / "runs" / "fit-people" / args.run
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "state.json"
    saved = json.loads(path.read_text()) if path.exists() else {"history": [], "seen": []}
    start = today()
    only = [g for g in args.genes.split(",") if g]
    idx = [i for i, (name, *_) in enumerate(GENES) if not only or name in only]
    full0 = encode_settings(start)

    def expand(xs):  # a candidate on the chosen genes, the others at today's values
        out = np.tile(full0, (len(xs), 1))
        out[:, idx] = xs
        return out
    es = CMAES(full0[idx], args.sigma, args.population, saved.get("cma"))
    rng = np.random.default_rng(args.seed + es.gen)
    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=setup) as pool:
        if args.report or "start" not in saved:
            base_fit, base_held = evaluate(pool, [start], fit, args.workers)[0], evaluate(pool, [start], held, args.workers)[0]
            saved["start"] = {"fit": base_fit, "held": base_held}
            print(f"today's Planner: fitted games {score(base_fit):.1%} ({text(base_fit)}); held-back games {score(base_held):.1%} "
                  f"({text(base_held)})", flush=True)
        if args.report:
            best = saved["seen"][:3]
            got = evaluate(pool, [e["settings"] for e in best], held, args.workers) if best else []
            for e, h in zip(best, got):
                print(f"gen {e['gen']}: fitted {e['score']:.1%}; held-back {score(h):.1%} ({text(h)})")
                changed = {k: v for k, v in e["settings"].items() if v != start[k]}
                print("   changed:", json.dumps(changed))
            return
        print(f"fit '{args.run}': {len(GENES)} genes, population {args.population}, {len(fit)} games fitted, {len(held)} held back "
              f"({held}), generation {es.gen} of {args.generations}, {args.workers} workers", flush=True)
        while es.gen < args.generations:
            xs = es.ask(rng)
            cands = [decode(GENES, x) for x in expand(xs)]
            counts = evaluate(pool, cands, fit, args.workers)
            scores = np.array([score(c) for c in counts])
            for c, s, k in zip(cands, scores, counts):
                saved["seen"].append({"gen": es.gen, "score": float(s), "settings": c, "counts": k})
            saved["seen"] = sorted(saved["seen"], key=lambda e: -e["score"])[:100]
            es.tell(xs, scores)
            saved["history"].append({"gen": es.gen, "best": float(scores.max()), "median": float(np.median(scores)),
                                     "sigma": es.sigma})
            saved["cma"] = es.state()
            path.write_text(json.dumps(saved))
            top = saved["seen"][0]
            print(f"gen {es.gen}: best {scores.max():.1%}, median {np.median(scores):.1%}; best so far {top['score']:.1%} "
                  f"({text(top['counts'])})", flush=True)
    print(f"done; now: python3 scripts/fit_rules_people.py --run {args.run} --report")


if __name__ == "__main__":
    main()
