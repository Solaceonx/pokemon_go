"""Task 57: our energy fill read ten times a second (not only at the live player's looks), for the battles named, so
the count can be timed on the fill's own steps (a step up: one of our fast moves landed). runs/screen/fill/STAMP.npz
(not in git): t (the log's time), fill (the buttons' reading for the Pokémon out then, NaN when unread), out (its
index in `species`).

    python3 scripts/live/screen_fill.py --logs DIR [--held-out] [--train-every N] [--root DIR]

One thread, about 9 s a battle; a battle already done is skipped.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "live"))
import pogo.android_screen as screen  # noqa: E402
import screen_audit as sa  # noqa: E402
import screen_frames as sf  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402

OUT = ROOT / "runs" / "screen" / "fill"


def one(stem: str, rec: Path, log: Path, gd: GameData) -> int:
    import av
    rows = sa.read_rows(log)
    span = sf.log_span(log)
    team = next((r["team"] for r in rows if r.get("kind") == "team"), None)
    if span is None or team is None:
        return 0
    epoch, last = span
    costs = {}
    for m in team:
        try:
            costs[m[0]] = [gd.moves[c].energy for c in m[2]]
        except KeyError:
            pass
    species = sorted(costs)
    looks = [(r["t"], r["obs"].get("my_species")) for r in rows if r.get("kind") == "look" and r.get("obs", {}).get("my_species")]
    times = [float(x) for x in open(rec.with_suffix(".times")) if x.strip()]
    if not times or not looks:
        return 0
    codec = av.CodecContext.create("h264", "r")
    codec.thread_count = 1
    ts, fill, out = [], [], []
    i, nxt, li, who = 0, -2.0, 0, None
    with open(rec, "rb") as fh:
        data = fh.read()
    done = False
    for packet in codec.parse(data):
        for fr in codec.decode(packet):
            t = times[min(i, len(times) - 1)] - epoch
            i += 1
            if t < nxt:
                continue
            if t > last + 2:
                done = True
                break
            nxt = t + 0.1
            while li < len(looks) and looks[li][0] <= t:
                who = looks[li][1]
                li += 1
            if who not in costs:
                continue
            a = fr.to_ndarray(format="rgb24")
            if a.shape[:2] != (screen.H, screen.W):
                return 0
            try:
                e = screen.my_energy(a, costs[who])
            except Exception:
                e = None
            ts.append(t)
            fill.append(np.nan if e is None else e)
            out.append(species.index(who))
        if done:
            break
    if not ts:
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f"{stem}.npz", t=np.array(ts, np.float32), fill=np.array(fill, np.float32),
                        out=np.array(out, np.int8), species=np.array(species))
    return len(ts)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--logs", default=str(ROOT / "runs" / "live"))
    ap.add_argument("--root", default=str(ROOT.parents[1] / ".session_scratch"))
    ap.add_argument("--held-out", action="store_true", help="the held-out battles")
    ap.add_argument("--train-every", type=int, default=0, help="also every Nth training battle")
    args = ap.parse_args()
    logs = Path(args.logs)
    recs = sf.recordings(Path(args.root))
    stems = sa.stems_with(logs, False)
    train = [s for s in stems if not sa.held_out(s)]
    want = ([s for s in stems if sa.held_out(s)] if args.held_out else []) + (train[::args.train_every] if args.train_every else [])
    gd = GameData()
    n = 0
    for s in want:
        if (OUT / f"{s}.npz").exists() or s not in recs:
            continue
        k = one(s, recs[s], logs / f"{s}.jsonl", gd)
        n += 1
        print(f"{s} {k} frames", flush=True)
    print(f"done: {n} read, {len(list(OUT.glob('*.npz')))} on disk")


if __name__ == "__main__":
    main()
