#!/usr/bin/env python3
"""A second, larger exam: positions from simulated battles between common teams (the owner, 2026-12-03: "a larger exam
too, with different teams and scenarios ... try to include less weird opponent teams").

    nice -n 19 python3 scripts/exam2_positions.py --battles 200 --workers 1 [--tag exam-2] [--seed 7101]

Opponents are only the listed teams (data/teams.json: the team search's strongest, weighted by how often they are met
in real games); our side is the owner's accounts' real teams (the live Great League line-ups, half the time) or a
listed team. Each battle is played by the trained bot (our side) against the crowd. At our side's real decisions —
the lead's first turns, a new matchup with the switch free, a charged move paid for, a shield prompt, a replacement —
the rulebook, the trained bot and the live engine's search each say what they would do, and where the position is in
the exact solver's scope (pogo.endgame: two or fewer alive a side, all shown) its exact worth of each action is kept.

Chosen: about --size positions by kind (QUOTA), first where the versions or the solver disagree, a few where all
agree (controls), plus REPEATS shown again later for consistency; positions where every action is worth the same
(won or lost already) are left out. Written: data/exam/<tag>.json (what the page shows: scripts/exam_page/build.py
--tag <tag>) and runs/exam/<tag>-key.json (the versions' picks and the solver's worths; kept out of the page). The
positions are split in two halves by id (`half`: fit or check) so one half can tune and the other test.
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

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import exam_positions as E  # noqa: E402
from pogo.agents import varied  # noqa: E402
from pogo.battle import SWITCH, Battle  # noqa: E402
from pogo.endgame import Solver, SolveLimit, action_values  # noqa: E402
from solve_measure import lineups  # noqa: E402

QUOTA = {"lead": 12, "switch": 22, "throw": 34, "shield": 24, "replace": 8}
CONTROLS = {"lead": 1, "switch": 2, "throw": 3, "shield": 2, "replace": 1}
REPEATS = 6
_s: dict = {}


def setup(records: str) -> None:
    E.setup()
    from pogo.teamlist import drawer
    gd = E.L._state["gd"]
    ours = {}
    for entry in lineups(records):
        ours.setdefault(tuple(sorted(s for s, *_ in entry["ours"])), entry["ours"])
    _s.update(draw=drawer(gd, E.L._state["pool"], share=1.0), ours=list(ours.values()))


class Asker:
    """Our side: the trained bot plays; at real decisions every version is asked first and the position kept."""

    def __init__(self, bot, seed: int):
        self.bot, self.versions, self.rows, self.matchup, self.battle = bot, E.versions(seed), [], None, None
        self.solver = Solver(max_nodes=40000, seconds=6.0)

    def _solve(self):
        if self.battle is None or not Solver.qualifies(self.battle):
            return None
        try:
            return action_values(self.solver, self.battle, 0)[1]
        except SolveLimit:
            return None

    def saw_throw(self, view, move, energy, could_shield):
        for b in [self.bot, *self.versions.values()]:
            if hasattr(b, "saw_throw"):
                b.saw_throw(view, move, energy, could_shield)

    def saw_shield(self, view, shielded):
        for b in [self.bot, *self.versions.values()]:
            if hasattr(b, "saw_shield"):
                b.saw_shield(view, shielded)

    def _row(self, kind, view, picks, options, energy=None, worth=None):
        self.rows.append({"kind": kind, "turn": view.turn, "picks": picks, "worth": worth,
                          "position": E.position(view, kind, options, energy)})

    def act(self, view):
        keys = [E.key_of(a) for a in view.legal()]
        new = (view.me.active, id(view.foe)) != self.matchup
        self.matchup = (view.me.active, id(view.foe))
        ready = any(k[0] == "c" for k in keys)
        switching = any(k[0] == "s" for k in keys)
        kind = "lead" if view.turn <= 4 and switching else "switch" if new and switching else "throw" if ready else None
        if kind:
            picks = {n: E.key_of(b.act(view)) for n, b in self.versions.items() if n != "matching"}
            worth = self._solve()
            self._row(kind, view, picks, [{"key": k, "label": E.label(view, k)} for k in keys],
                      worth={E.key_of(a): round(w, 4) for a, w in worth.items()} if worth else None)
        return self.bot.act(view)

    def shield(self, view, energy, *move):
        if view.me.shields > 0:
            picks = {n: "yes" if b.shield(view, energy) else "no" for n, b in self.versions.items() if n != "matching"}
            self._row("shield", view, picks, [{"key": "yes", "label": "Shield"}, {"key": "no", "label": "Don't shield"}], energy)
        return self.bot.shield(view, energy)

    def replace(self, view):
        bench = view.me.bench()
        if len(bench) > 1:
            picks = {n: f"r{b.replace(view)}" for n, b in self.versions.items() if n != "matching"}
            self._row("replace", view, picks, [{"key": f"r{j}", "label": f"Send in {view.me.team[j].build.name}"} for j in bench])
        return self.bot.replace(view)


def job(task):
    from pogo.learner import Learner
    seed = task["seed"]
    rng = random.Random(seed)
    gd = E.L._state["gd"]
    if rng.random() < 0.5 and _s["ours"]:
        entry = rng.choice(_s["ours"])
        ours = [gd.build(sid, moves, level=level, ivs=tuple(ivs)) if level and ivs else gd.build(sid, moves)
                for sid, moves, level, ivs in entry]
    else:
        ours = _s["draw"](rng)
    theirs = _s["draw"](rng)
    asker = Asker(Learner(q=E.L._state["net"], margin=0.02, seed=seed), seed + 7)
    battle = Battle(ours, theirs, asker, varied(rng, E.L._state["pool"]), seed=seed)
    asker.battle = battle
    while battle.winner is None:
        battle.step()
    for r in asker.rows:
        r["battle"] = seed
    return asker.rows


def contested(r) -> bool:
    if r["worth"]:
        return max(r["worth"].values()) - min(r["worth"].values()) >= 0.02
    return True  # out of the solver's scope: kept, judged by people


def disagree(r) -> bool:
    picks = set(r["picks"].values())
    if r["worth"]:
        best = max(r["worth"].values())
        if any(r["worth"].get(p, best) < best - 0.005 for p in picks):
            return True
    return len(picks) > 1


def choose(rows: list, size: int, seed: int) -> list:
    rng = random.Random(seed)
    rng.shuffle(rows)
    chosen, per_battle = [], {}
    scale = size / sum(QUOTA.values())
    for kind, quota in QUOTA.items():
        mine = [r for r in rows if r["kind"] == kind and contested(r)]
        want, ctrl = round(quota * scale), CONTROLS[kind]
        hot = [r for r in mine if disagree(r)]
        cold = [r for r in mine if not disagree(r)]
        picked = []
        for pool, n in ((hot, want - ctrl), (cold, ctrl)):
            for r in pool:
                if len([p for p in picked if p in pool]) >= n:
                    break
                if per_battle.get(r["battle"], 0) < 2:  # spread over battles
                    picked.append(r)
                    per_battle[r["battle"]] = per_battle.get(r["battle"], 0) + 1
        for r in picked:
            r["group"] = "control" if r in cold else "disagree"
        chosen += picked
    rng.shuffle(chosen)
    for i, r in enumerate(chosen, 1):
        r["id"] = f"q{i:03d}"
        r["half"] = "fit" if i % 2 else "check"
    repeats = []
    for i, r in enumerate(rng.sample(chosen, min(REPEATS, len(chosen))), 1):
        repeats.append({**r, "id": f"r{i:02d}", "group": "repeat", "repeat_of": r["id"]})
    out = chosen[:]
    for rep in repeats:  # shown well after the first time
        out.insert(min(len(out), rng.randrange(len(out) // 2, len(out) + 1)), rep)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--battles", type=int, default=200)
    parser.add_argument("--size", type=int, default=100)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--seed", type=int, default=7101)
    parser.add_argument("--tag", default="exam-2")
    parser.add_argument("--records", default=str(ROOT.parent / "rec1202" / "games" / "live"))
    args = parser.parse_args()
    folder = ROOT / "runs" / "exam"
    folder.mkdir(parents=True, exist_ok=True)
    raw = folder / f"{args.tag}-candidates.jsonl"
    rows = [json.loads(l) for l in open(raw)] if raw.exists() else []
    done = {r["battle"] for r in rows}
    tasks = [{"seed": args.seed * 10_000 + i} for i in range(args.battles) if args.seed * 10_000 + i not in done]
    print(f"{args.battles} battles, {len(tasks)} to play; {len(rows)} candidate positions so far", flush=True)
    with multiprocessing.get_context("spawn").Pool(args.workers, initializer=setup, initargs=(args.records,)) as pool, \
            open(raw, "a") as f:
        for n, got in enumerate(pool.imap_unordered(job, tasks), 1):
            rows += got
            for r in got:
                f.write(json.dumps(r) + "\n")
            f.flush()
            if n % 10 == 0:
                print(f"{n}/{len(tasks)} battles, {len(rows)} candidates", flush=True)
    chosen = choose(rows, args.size, args.seed)
    page = [{"id": r["id"], **r["position"], "kind": r["position"].get("kind", r["kind"]), "half": r["half"]} for r in chosen]
    key = [{"id": r["id"], "kind": r["kind"], "group": r["group"], "half": r["half"], "battle": r["battle"], "turn": r["turn"],
            "picks": r["picks"], "worth": r["worth"], **({"repeat_of": r["repeat_of"]} if "repeat_of" in r else {})}
           for r in chosen]
    (ROOT / "data" / "exam").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "exam" / f"{args.tag}.json").write_text(json.dumps(page, indent=1) + "\n")
    (folder / f"{args.tag}-key.json").write_text(json.dumps(key, indent=1) + "\n")
    from collections import Counter
    print(f"chosen {len(chosen)}: {dict(Counter(r['kind'] for r in chosen))}; "
          f"{sum(1 for r in chosen if r['worth'])} with the solver's answer; groups {dict(Counter(r['group'] for r in chosen))}")


if __name__ == "__main__":
    main()
