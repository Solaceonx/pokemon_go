#!/usr/bin/env python3
"""Task 58: the owner's flagged positions, an exam every engine, setting and cloned model must pass.

    nice python3 scripts/lab/flagged_exam.py [--asks 8] [--playouts 24] [--only f01 f02] [--engine SETTINGS]

data/exam/flagged.json holds each play the owner called wrong in a live battle: the state (a logged view of the live
player, patched to that moment where the view was older), the options, the owner's answer (one or more acceptable
options), what was played and the owner's words. For each position this prints:
- the live engine's choice, asked --asks times as fresh engines and as engines that had already judged the matchup
  (scripts/live/engine_view.py does the same on any logged view; --engine overrides POGO_ENGINE's settings);
- the play-out judge (scripts/live/battle_review.py): every option played to the end --playouts times, both sides the
  trained bot with varied habits, their team as the battle's end showed it; does the judge agree with the owner?
and a total: positions where the engine picks an option the owner accepts. Positions with "data" (an older season's
move data) run in a child process with POGO_DATA set. Standard library and numpy.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "live"))
EXAM = ROOT / "data" / "exam" / "flagged.json"


def actions(view, names):
    from pogo.battle import CHARGED, FAST, SWITCH
    out = {}
    for n in names:
        if n == "fast":
            out[n] = FAST
        elif n.startswith("charged:"):
            ids = [m.id for m in view.me.mon.build.charged]
            if n[8:] in ids:
                out[n] = CHARGED[ids.index(n[8:])]
        elif n.startswith("switch:"):
            slot = next((j for j, m in enumerate(view.me.team) if m.build.species_id == n[7:] and j != view.me.active), None)
            if slot is not None:
                out[n] = SWITCH[slot]
    return out


def run(positions, asks: int, playouts: int, engine_spec: str | None, logs: Path) -> list:
    if engine_spec:
        os.environ["POGO_ENGINE"] = engine_spec
    import battle_review as br
    import engine_view as ev
    from pogo.gamedata import GameData
    br.setup()
    gd = br._w["gd"]
    results = []
    for p in positions:
        view = ev.LoggedView(gd, p["view"])
        acts = actions(view, p["options"])
        name = {a: n for n, a in acts.items()}
        fresh = collections.Counter()
        judged = collections.Counter()
        for s in range(asks):
            a = ev.engine(gd, s).act(view)
            fresh[name.get(a, ev.name(view, a))] += 1
            e = ev.engine(gd, 1000 + s)
            e._judged = (view.me.active, view.foe.build.uid)
            a = e.act(view)
            judged[name.get(a, ev.name(view, a))] += 1
        log = logs / f"{p['battle']}.jsonl"
        teams, builds = None, {}
        if log.exists():
            rows = [json.loads(l) for l in open(log, encoding="utf-8") if l.strip()]
            if any(r.get("kind") == "end" for r in rows):
                order, builds = br.foe_builds(rows)
                teams = [(1.0, tuple(order))] if len(order) == 3 else None
        values = {}
        for n, a in acts.items():
            kind = "switch" if n.startswith("switch:") or p["kind"] == "switch" else "throw"
            pts = [br.playout((p["view"], "mine", kind, a, {}, 7_000_000 + s, teams, builds)) for s in range(playouts)]
            pts = [x for x in pts if x == x]
            values[n] = sum(pts) / len(pts) if pts else None
        results.append({"id": p["id"], "battle": p["battle"], "owner": p["owner"], "played": p["played"],
                        "fresh": dict(fresh), "judged": dict(judged), "values": values})
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--asks", type=int, default=8)
    ap.add_argument("--playouts", type=int, default=24)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--engine", default=None, help="engine settings for the live engine (as POGO_ENGINE)")
    ap.add_argument("--logs", default=str(ROOT / "runs" / "live"), help="the live logs (their team as it ended)")
    ap.add_argument("--json", action="store_true", help="print the results as JSON (used for the child processes)")
    args = ap.parse_args()
    positions = [p for p in json.loads(EXAM.read_text(encoding="utf-8")) if args.only is None or p["id"] in args.only]
    here = os.environ.get("POGO_DATA") or None
    mine = [p for p in positions if (str(ROOT / p["data"]) if p.get("data") else None) == here]
    results = run(mine, args.asks, args.playouts, args.engine, Path(args.logs))
    if not args.json:
        for data in sorted({p["data"] for p in positions if p.get("data") and str(ROOT / p["data"]) != here}):
            ids = [p["id"] for p in positions if p.get("data") == data]
            cmd = [sys.executable, __file__, "--json", "--asks", str(args.asks), "--playouts", str(args.playouts),
                   "--logs", args.logs, "--only", *ids] + (["--engine", args.engine] if args.engine else [])
            out = subprocess.run(cmd, env={**os.environ, "POGO_DATA": str(ROOT / data)}, capture_output=True, text=True)
            results += json.loads(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 else []
            if out.returncode:
                print(f"positions {ids} on {data} failed:\n{out.stderr[-800:]}")
    if args.json:
        print(json.dumps(results))
        return
    by_id = {p["id"]: p for p in positions}
    agree_f = agree_j = judge_agree = n = 0
    for r in sorted(results, key=lambda r: r["id"]):
        p = by_id[r["id"]]
        n += 1
        ok = set(r["owner"])
        f_ok = sum(v for k, v in r["fresh"].items() if k in ok) / max(1, sum(r["fresh"].values()))
        j_ok = sum(v for k, v in r["judged"].items() if k in ok) / max(1, sum(r["judged"].values()))
        vals = {k: v for k, v in r["values"].items() if v is not None}
        top = max(vals.values()) if vals else None
        decided = bool(vals) and (top < 0.08 or min(vals.values()) > 0.92)  # every option loses, or every one wins
        agrees = bool(vals) and max(v for k, v in vals.items() if k in ok) >= top - 0.02 if any(k in ok for k in vals) else False
        best = "agrees" if agrees and not decided else "cannot tell (decided)" if decided else "disagrees"
        agree_f += f_ok
        agree_j += j_ok
        judge_agree += best == "agrees"
        print(f"{r['id']} {r['battle']} {p['kind']}: owner {'/'.join(r['owner'])}, played {r['played']}")
        print(f"   engine fresh {r['fresh']}  as judged {r['judged']}")
        print("   play-outs (win share): " + ", ".join(f"{k} {v:.2f}" for k, v in vals.items())
              + f"; the judge {best}" + (" with the owner" if best != "cannot tell (decided)" else ""))
    if n:
        print(f"{n} positions: the live engine picks an option the owner accepts {100 * agree_f / n:.0f}% of the time "
              f"fresh, {100 * agree_j / n:.0f}% having judged the matchup; the play-out judge agrees with the owner on "
              f"{judge_agree} of {n}")


if __name__ == "__main__":
    main()
