#!/usr/bin/env python3
"""Rebuild data/matchups.json (one-on-ones averaged over 0, 1 and 2 shields, scripts/teams.py) on the season's data.

    python3 scripts/matchup_table.py [--top 60] [--workers 2] [--also SPECIES ...]

The species: the table's own, the league's top ones (form-changing ones left out, as in GameData.meta) and --also."""
import argparse
import json
import os
import sys
import time
from multiprocessing import get_context
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from pogo.gamedata import GameData, data_folder  # noqa: E402

_w: dict = {}


def init(ids: list) -> None:
    os.nice(15)
    from teams import one_on_one
    gd = GameData()
    _w.update(one=one_on_one, b={s: gd.default(s) for s in ids})


def row(a: str) -> tuple:
    b = _w["b"]
    return a, {o: round(sum(_w["one"](b[a], b[o], s) for s in (0, 1, 2)) / 3, 4) for o in b}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--top", type=int, default=60)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--also", nargs="*", default=[])
    a = ap.parse_args()
    gd, path = GameData(), data_folder() / "matchups.json"
    ids = list(json.loads(path.read_text())) if path.exists() else []
    ids += [b.species_id for b in gd.meta(a.top)] + a.also
    ranked = {e["speciesId"] for e in gd.rankings()}
    ids = [s for s in dict.fromkeys(ids) if s in gd.species and s in ranked]
    t, out = time.time(), {}
    with get_context("spawn").Pool(a.workers, initializer=init, initargs=(ids,)) as pool:
        for k, (s, r) in enumerate(pool.imap(row, ids), 1):
            out[s] = r
    path.write_text(json.dumps(out))
    print(f"{len(ids)} species, {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
