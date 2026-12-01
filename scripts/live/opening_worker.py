#!/usr/bin/env python3
"""The opening switch played out against staying, in processes of their own (Player.check_opening; docs/status.md, 2026-12-01).

As a script it is one worker: after "ready" it answers each line of {"view": view_record(view), "slot": 2, "seconds": 1.0} with
{"gap": the sum over pairs of battles of our points staying (a fast move now) less switching, "n": pairs}. Both sides are the
trained bot with habits varied in each, their bench imagined, the same dice for both choices (Engine._stay_is_better).
Openings asks the workers and adds up their answers."""
import json
import random
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "live")]


def pairs(view, switch, q, pool, teams, builds, rng, seconds: float, most: int = 400) -> tuple[float, int]:
    from pogo.agents import varied_settings
    from pogo.battle import FAST
    from pogo.engine import _First, decisive, imagine
    from pogo.learner import Learner
    if FAST not in view.legal() or switch not in view.legal():
        return 0.0, 0
    begun, gap, n = time.perf_counter(), 0.0, 0
    while n < most:
        spent = time.perf_counter() - begun
        if spent + (spent / n if n else 0.0) > seconds:
            break
        seed, points = rng.getrandbits(32), []
        for first in (FAST, switch):
            draw = random.Random(seed)
            sides = [Learner(q=q, margin=draw.choice((0.02, 0.05)), **varied_settings(draw, pool)) for _ in range(2)]
            battle = imagine(view, draw, pool, _First(sides[0], first), sides[1], teams=teams, team_builds=builds)
            foes = battle.sides[1]
            if foes.mon.hp <= 0:
                if not foes.bench():
                    return 0.0, 0
                foes.active = foes.bench()[0]
                foes.shown.append(foes.active)
            battle.run()
            points.append(decisive(battle, 0))
        gap += points[0] - points[1]
        n += 1
    return gap, n


def worker(seed: int) -> None:
    import os

    import play_android as pa
    from engine_view import LoggedView
    from pogo.battle import SWITCH
    from pogo.gamedata import GameData
    from pogo.learner import QNet
    gd = GameData()
    pool, teams, builds = pa.cup_field(gd)
    q = QNet.load(str(ROOT / os.environ.get("POGO_Q", "runs/general-decide/q.npz")))
    rng = random.Random(seed)
    print("ready", flush=True)
    for line in sys.stdin:
        try:
            ask = json.loads(line)
            gap, n = pairs(LoggedView(gd, ask["view"]), SWITCH[0] + ask["slot"], q, pool, teams or None, builds or {}, rng,
                           ask["seconds"])
            out = {"gap": gap, "n": n}
        except Exception as error:  # noqa: BLE001
            out = {"gap": 0.0, "n": 0, "error": repr(error)}
        print(json.dumps(out), flush=True)


class Openings:
    """Workers started ahead of the battle; ask() answers (gap a pair, pairs) when they are done, or None."""

    def __init__(self, workers: int = 2):
        self.procs = [subprocess.Popen([sys.executable, str(Path(__file__)), str(time.time_ns() % 100000 + k)], text=True,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                      for k in range(workers)]
        self.ready = [False] * workers

        def wait(k):
            for line in self.procs[k].stdout:
                if line.strip() == "ready":
                    self.ready[k] = True
                    return
        for k in range(workers):
            threading.Thread(target=wait, args=(k,), daemon=True).start()

    def ask(self, view: dict, slot: int, seconds: float) -> dict:
        line = json.dumps({"view": view, "slot": slot, "seconds": seconds}, default=int) + "\n"
        up = [p for k, p in enumerate(self.procs) if self.ready[k] and p.poll() is None]
        for p in up:
            p.stdin.write(line)
            p.stdin.flush()
        answers = [json.loads(p.stdout.readline()) for p in up]
        n = sum(a["n"] for a in answers)
        return {"n": n, "gap": sum(a["gap"] for a in answers) / n if n else 0.0,
                "error": next((a["error"] for a in answers if "error" in a), None)}

    def close(self) -> None:
        for p in self.procs:
            p.kill()


if __name__ == "__main__":
    worker(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
