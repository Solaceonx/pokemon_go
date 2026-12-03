#!/usr/bin/env python3
"""Rulebook settings on the owner's exam (task 42's fit, checked where it was not fitted).

    python3 scripts/exam_fit_check.py KEY ANSWERS [ANSWERS ...] [--settings FILE ...]

KEY is the exam's key (runs/exam/exam-1-key.json: game, side, turn and kind of each position); each ANSWERS file is a
person's answers ({id: answer}, or the website's record with `answers`). The games (runs/people/owner_games.jsonl) are
replayed exactly with a `Planner` on the position's side, today's and each --settings file's (a line of
key=value,... as scripts/rule_trial.py takes), and its pick at each exam position is compared with each person's answer.
The exam's positions were never fitted on (scripts/fit_rules_people.py leaves them out).
"""
from __future__ import annotations

import argparse
import json
import os
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# The owner's website games were played under the 2026-10 season's moves: replayed on today's data, 3 of 35 diverge
# (and others are judged on changed moves); its data is kept for replays (tests/data/season_2026_10, POGO_DATA)
os.environ.setdefault("POGO_DATA", str(ROOT / "tests" / "data" / "season_2026_10")) if "os" in globals() else None
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from fit_rules_people import GAMES, Silent, key_of  # noqa: E402
from pogo.agents import Planner  # noqa: E402
from pogo.battle import Battle  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402
from pogo.review import Logged, Replay  # noqa: E402


class Asker:
    """One side as recorded; a Planner says first what it would do, every call logged by (turn, call)."""

    def __init__(self, script, cand):
        self.script, self.cand, self.picks = script, cand, {}

    def saw_throw(self, view, move, energy, could_shield):
        if hasattr(self.cand, "saw_throw"):
            self.cand.saw_throw(view, move, energy, could_shield)

    def saw_shield(self, view, shielded):
        if hasattr(self.cand, "saw_shield"):
            self.cand.saw_shield(view, shielded)

    def act(self, view):
        self.picks.setdefault((view.turn, "act"), key_of(self.cand.act(view)))
        return self.script.act(view)

    def shield(self, view, energy, *move):
        self.picks.setdefault((view.turn, "shield"), "yes" if self.cand.shield(view, energy) else "no")
        return self.script.shield(view, energy)

    def replace(self, view):
        self.picks.setdefault((view.turn, "replace"), f"r{self.cand.replace(view)}")
        return self.script.replace(view)


def picks_in(game: dict, gd, side: int, settings: dict) -> dict:
    teams = [[gd.build(sid, moves, level=level, ivs=tuple(ivs)) for sid, moves, level, ivs in team] for team in game["teams"]]
    seed = game["seed"] % 100_000
    scripts = [Replay(game["my_choices"]), Logged(game["log"])]
    players = [Silent(s) for s in scripts]
    asker = Asker(scripts[side], Planner(seed=seed + 10 * side, **settings))
    players[side] = asker
    battle = Battle(teams[0], teams[1], players[0], players[1], seed=game["seed"], record=True)
    while battle.winner is None:
        battle.step()
    if [list(e) for e in battle.log] != [list(e) for e in game["log"]]:
        raise ValueError(f"{game['game']} did not replay")
    return asker.picks


def share(hits: list) -> str:
    n = len(hits)
    p = sum(hits) / n if n else 0.0
    return f"{sum(hits)}/{n} ({100 * p:.0f}% ± {196 * math.sqrt(max(p * (1 - p), 0.25 / max(n, 1)) / max(n, 1)):.0f})"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("key")
    parser.add_argument("answers", nargs="+")
    parser.add_argument("--settings", nargs="*", default=[])
    args = parser.parse_args()
    gd = GameData()
    games = {json.loads(l)["game"]: json.loads(l) for l in GAMES.read_text().splitlines() if l.strip()}
    key = [p for p in json.loads(Path(args.key).read_text()) if p.get("group") != "repeat"]  # repeats: consistency only
    people = {}
    for path in args.answers:
        a = json.loads(Path(path).read_text())
        raw = a.get("answers", a) if isinstance(a, dict) else a
        people[Path(path).stem] = {pid: (v["choice"] if isinstance(v, dict) else v) for pid, v in raw.items()
                                   if (v.get("choice") if isinstance(v, dict) else v)}
    versions = {"today's rulebook": {}}
    for path in args.settings:
        versions[Path(path).parent.name] = eval(f"dict({Path(path).read_text().strip()})")  # noqa: S307 - our own file
    picks = {name: {} for name in versions}
    for p in key:
        game = games[p["game"].removesuffix("-web")]
        call = "act" if p["kind"] in ("throw", "switch") else p["kind"]
        for name, settings in versions.items():
            got = picks_in(game, gd, p["side"], settings)
            picks[name][p["id"]] = got.get((p["turn"], call))
    for who, ans in people.items():
        print(f"{who}: {len(ans)} answers")
        for name in versions:
            hits = [picks[name][pid] == a for pid, a in ans.items() if picks[name].get(pid) is not None]
            by_kind = {}
            for p in key:
                if p["id"] in ans and picks[name].get(p["id"]) is not None:
                    by_kind.setdefault(p["kind"], []).append(picks[name][p["id"]] == ans[p["id"]])
            old = [p["picks"]["rulebook"] == ans[p["id"]] for p in key if p["id"] in ans]
            print(f"  {name:18} {share(hits)}   " + ", ".join(f"{k} {share(v)}" for k, v in sorted(by_kind.items())))
        print(f"  {'rulebook of 11-02':18} {share(old)}  (the key's picks)")
        for v in ("trained", "engine"):
            print(f"  {v + ' of 11-02':18} {share([p['picks'][v] == ans[p['id']] for p in key if p['id'] in ans])}")


if __name__ == "__main__":
    main()
