"""Task 59: the tracker's picture of health, replayed over the live logs, scored against the bar settled later.

    nice python3 scripts/live/health_audit.py [--logs DIR] [--since 20261122] [--held-out] [--old]

For every look of every battle the tracker is replayed on the observations the player logged (as
scripts/live/replay_tracker.py does) and its health share for each side is compared with the truth:
- just after our charged move (their side; ", controls back" where our controls came back at that look, the first
  moment an action can be taken): the first bar reading 2.5 to 6 s on, with the same Pokémon out and no other
  charged move between, put back by our fast moves seen landing between, or 0 if it fainted first;
- plain fighting (no charged move at that look or the four before, no Pokémon change): the median of the readings
  0.3 to 2.5 s on, with no charged move between, each put back by the fast moves seen landing since.
Prints, per situation and side, the share of looks off by 10 points or more (and 20), for the replayed tracker and, where
the player logged a view, for the picture it really had (to check the replay is faithful). --old: the rule before task 59.
"""
from __future__ import annotations

import argparse
import bisect
import glob
import importlib.util
import json
import os
import sys
import types
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "live")]
if importlib.util.find_spec("cv2") is None:
    sys.modules["cv2"] = types.ModuleType("cv2")
from engine_view import build_mon  # noqa: E402
from pogo.battle import damage  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402
from pogo.tracker import Observation, Tracker  # noqa: E402

FIELDS = set(Observation.__dataclass_fields__)
COUNTS = ("my_left", "foe_left", "my_shields", "foe_shields")


def held_out(stem: str) -> bool:
    return sum(int(c) for c in stem if c.isdigit()) % 5 == 0


def obs_of(raw: dict) -> dict:
    o = {x: v for x, v in raw.items() if x in FIELDS}
    for x in COUNTS:
        if isinstance(o.get(x), str):
            o[x] = int(o[x]) if o[x].isdigit() else None
    return o


def replay(gd: GameData, rows: list) -> list | None:
    """(t, obs, their share, our share, share one of our fast moves takes off them, share one of theirs takes off us)
    after each look, or None if the battle cannot be replayed."""
    first = next((r["view"] for r in rows if isinstance(r.get("view"), dict) and "me" in r["view"]), None)
    if first is None:
        return None
    try:
        team = [build_mon(gd, m).build for m in first["me"]["team"]]
    except Exception:
        return None
    tr = Tracker(gd, team)
    out, pending = [], None
    for e in rows:
        k = e.get("kind")
        if k == "replace":
            tr.my_fainted()
        elif k == "shield_prompt" and e.get("shield"):
            tr.my_shield_used()  # as the player tells it (Player: the header counts the shield seconds later)
        elif k == "tap" and str(e.get("note", "")).startswith("switch to"):
            tr.my_switch_tapped(e["t"])
        elif k == "active_corrected" and e.get("how") in ("faint", "unsure", "none"):
            tr.my_active_corrected(e["how"])
        elif k == "their_charged_named" and e.get("counted_already"):
            pending = e.get("move")
        elif k == "look" and isinstance(e.get("obs"), dict):
            try:
                tr.update(Observation(**obs_of(e["obs"])))
                if pending:
                    tr.their_move_named(e["t"], pending)
            except Exception:
                return out or None
            pending = None
            foe, me = tr.foe, tr.me.mon
            per = (damage(me, me.build.fast, foe.mon) / foe.mon.build.hp, damage(foe.mon, foe.mon.build.fast, me) / me.build.hp) \
                if foe and me else (0.0, 0.0)
            out.append((e["t"], e["obs"], foe.mon.hp / foe.mon.build.hp if foe else None,
                        me.hp / me.build.hp if me else None, *per))
    return out


def charged(o: dict) -> bool:
    return bool(o.get("foe_charged")) or o.get("my_charged") is not None


def truths(looks: list, hits: dict | None = None) -> list:
    """Per look: (situation, side, species, truth) for each side scored there. The later reading is put back by the fast
    moves seen landing on that side between the look and the reading (hits: side -> times; the share each takes off is
    the tracker's), so the truth is the health at the look."""
    hits = hits or {}

    def back(side: str, i: int, t: float, t2: float, reading: float) -> float:
        n = sum(t < h <= t2 for h in hits.get(side, ()))
        return min(1.0, reading + n * looks[i][4 if side == "theirs" else 5])

    out = []
    for i, (t, o, *_) in enumerate(looks):
        here = []
        if o.get("my_charged") is not None and o.get("foe_species"):
            truth = None
            for t2, o2, *_ in looks[i + 1:]:
                if t2 - t > 6 or charged(o2):
                    break
                if o2.get("foe_species") != o["foe_species"]:
                    a, b = o.get("foe_left"), o2.get("foe_left")
                    if a is not None and b is not None and str(b) < str(a):
                        truth = 0.0
                    break
                if t2 - t >= 2.5 and o2.get("foe_hp") is not None:
                    truth = back("theirs", i, t, t2, o2["foe_hp"])
                    break
            if truth is not None:
                here.append(("after our charged move", "theirs", o["foe_species"], truth))
        elif not charged(o) and not any(charged(x[1]) for x in looks[max(0, i - 4):i]):
            for side, sp, hp in (("theirs", "foe_species", "foe_hp"), ("mine", "my_species", "my_hp")):
                if not o.get(sp) or any(x[1].get(sp) != o[sp] for x in looks[max(0, i - 4):i]):
                    continue
                later = []
                for t2, o2, *_ in looks[i + 1:]:
                    if t2 - t > 2.5 or charged(o2) or o2.get(sp) != o[sp]:
                        break
                    if t2 - t >= 0.3 and o2.get(hp) is not None:
                        later.append(back(side, i, t, t2, o2[hp]))
                if later:
                    here.append(("plain fighting" + (", bar unread" if o.get(hp) is None else ""), side, o[sp],
                                 sorted(later)[len(later) // 2]))
        out.append(here)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--logs", default=str(ROOT / "runs" / "live"))
    ap.add_argument("--since", default="20261122")
    ap.add_argument("--held-out", action="store_true")
    ap.add_argument("--old", action="store_true", help="the rule before task 59")
    args = ap.parse_args()
    Tracker.TRUST_BAR_AFTER_THROW = not args.old
    gd = GameData()
    n = Counter()
    off = defaultdict(Counter)
    battles = 0
    for f in sorted(glob.glob(os.path.join(args.logs, "*.jsonl"))):
        stem = Path(f).stem
        if stem < args.since or (args.held_out and not held_out(stem)):
            continue
        rows = [json.loads(line) for line in open(f, encoding="utf-8") if line.strip()]
        looks = replay(gd, rows)
        if not looks:
            continue
        battles += 1
        logged = {}  # look time -> the logged view's shares (the decision right after a look)
        lt = [x[0] for x in looks]
        for r in rows:
            v = r.get("view")
            if r.get("kind") == "decision" and isinstance(v, dict) and "foe" in v:
                i = bisect.bisect_right(lt, r["t"]) - 1
                if i >= 0 and r["t"] - lt[i] < 0.3 and i not in logged:
                    try:
                        me = v["me"]["team"][v["me"]["active"]]
                        logged[i] = (v["foe"]["hp"] / build_mon(gd, v["foe"]).build.hp, me["hp"] / build_mon(gd, me).build.hp,
                                     v["foe"]["species"], me["species"])
                    except Exception:
                        pass
        hits = {"theirs": [r["t"] for r in rows if r.get("kind") == "my_hit"],
                "mine": [r["t"] for r in rows if r.get("kind") == "their_hit"]}
        backs = [r["t"] for r in rows if r.get("kind") == "attack_controls_back"]
        for i, here in enumerate(truths(looks, hits)):
            extra = []
            for sit, side, sp, truth in here:  # the look at which our controls came back: the first we can act on
                if sit == "after our charged move" and any(-0.05 <= looks[i][0] - b <= 0.3 for b in backs):
                    extra.append((sit + ", controls back", side, sp, truth))
            for sit, side, sp, truth in here + extra:
                pic = looks[i][2] if side == "theirs" else looks[i][3]
                if pic is None:
                    continue
                key = (sit, side)
                n[key] += 1
                d = abs(pic - truth)
                off[key]["replay >=10"] += d >= 0.10
                off[key]["replay >=20"] += d >= 0.20
                lg = logged.get(i)
                if lg and lg[2 if side == "theirs" else 3] == sp:
                    off[key]["logged n"] += 1
                    off[key]["logged >=10"] += abs(lg[0 if side == "theirs" else 1] - truth) >= 0.10
                    off[key]["replay at logged >=10"] += d >= 0.10
    print(f"{battles} battles since {args.since}{' (held out)' if args.held_out else ''}, rule: {'old' if args.old else 'task 59'}")
    for key in sorted(n):
        c = off[key]
        ln = c["logged n"]
        print(f"  {key[0]:46s} {key[1]:6s} looks {n[key]:6d}: off >=10 pts {100 * c['replay >=10'] / n[key]:5.1f}%, >=20 "
              f"{100 * c['replay >=20'] / n[key]:5.1f}%   | logged views {ln:5d}: off >=10 {100 * c['logged >=10'] / max(ln, 1):5.1f}% "
              f"(replay there {100 * c['replay at logged >=10'] / max(ln, 1):5.1f}%)")


if __name__ == "__main__":
    main()
