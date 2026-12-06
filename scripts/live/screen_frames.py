"""Task 57, step 1: decode each live battle's recording once and keep, about ten times a second, what the screen
readers need later: the battle time (the log's), today's quick detectors' answers, the countdown corner and a small
picture of the whole screen. One file a battle, runs/screen/frames/STAMP.npz (not in git: the recordings remake it).

    python3 scripts/live/screen_frames.py [--root DIR] [--logs DIR] [--since STAMP] [--until STAMP] [--limit N]

One thread (about 10 s a battle); a battle already done is skipped, so it resumes. Needs PyAV (the live venv).
A recording is MEDIA/battle-STAMP.h264 with .times (one epoch a frame); its log runs/live/STAMP.jsonl gives the
"start" epoch, and the log's time t of a frame is its epoch minus that (the recording starts about 20 s earlier).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pogo.android_screen as screen  # noqa: E402
import pogo.screen_readers as sr  # noqa: E402

OUT = ROOT / "runs" / "screen" / "frames"
STEP = 0.1  # seconds between kept frames
def recordings(root: Path) -> dict:
    found = {}
    for p in root.rglob("battle-*.h264"):
        stem = p.name[len("battle-"):-len(".h264")]
        if p.stat().st_size > 1_000_000 and p.with_suffix(".times").exists():
            found.setdefault(stem, p)
    return found


def log_span(log: Path):
    """(start epoch, last t) of a live log, or None."""
    epoch, last = None, None
    for line in open(log, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("kind") == "start" and "epoch" in r:
            epoch = r["epoch"]
        if isinstance(r.get("t"), (int, float)):
            last = r["t"] if last is None else max(last, r["t"])
    return (epoch, last) if epoch is not None and last is not None else None


def look(a: np.ndarray) -> tuple:
    def safe(f, *args, default=None):
        try:
            return f(a, *args)
        except Exception:  # a detector failing on an odd frame is an answer of "not seen"
            return default
    return (bool(safe(screen.countdown, default=False)), bool(safe(screen.shield_prompt, default=False)),
            bool(safe(screen.header_visible, default=False)), bool(safe(screen.replace_prompt, default=False)),
            float(safe(screen.button_rim, 0, default=0.0)), float(safe(screen.button_rim, 1, default=0.0)),
            -1)  # the bars are not kept (10 ms a frame, and no reader uses them yet)


def one(stem: str, rec: Path, log: Path, out: Path) -> int:
    import av
    span = log_span(log)
    if span is None:
        return 0
    epoch, last = span
    times = [float(x) for x in open(rec.with_suffix(".times")) if x.strip()]
    if not times:
        return 0  # a recording with no frame times
    codec = av.CodecContext.create("h264", "r")
    codec.thread_count = 1
    ts, flags, rims, nbars, tops, thumbs, thumb_t = [], [], [], [], [], [], []
    i, nxt, k = 0, -2.0, 0
    with open(rec, "rb") as fh:
        data = fh.read()
    for packet in codec.parse(data):
        for fr in codec.decode(packet):
            t = times[min(i, len(times) - 1)] - epoch
            i += 1
            if t < nxt:
                continue
            if t > last + 2:
                break
            nxt = t + STEP
            a = fr.to_ndarray(format="rgb24")
            if a.shape[:2] != (screen.H, screen.W):
                return 0  # positions are measured on 540 x 1200; another size is not this phone's recording
            cd, sp, hv, rp, r0, r1, nb = look(a)
            ts.append(t)
            flags.append((cd, sp, hv, rp))
            rims.append((r0, r1))
            nbars.append(nb)
            tops.append(sr.top_crop(a))
            if k % 2 == 0:  # the whole screen every other kept frame
                thumbs.append(sr.thumb(a))
                thumb_t.append(t)
            k += 1
        else:
            continue
        break
    if not ts:
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, t=np.array(ts, np.float32), flags=np.array(flags, bool),
                        rims=np.array(rims, np.float16), nbars=np.array(nbars, np.int8),
                        top=np.array(tops, np.uint8), thumb=np.array(thumbs, np.uint8),
                        thumb_t=np.array(thumb_t, np.float32), epoch=np.float64(epoch))
    return len(ts)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT.parents[1] / ".session_scratch") if (ROOT.parents[1] / ".session_scratch").exists()
                    else str(ROOT / ".session_scratch"), help="folder searched for battle-*.h264")
    ap.add_argument("--logs", default=str(ROOT / "runs" / "live"))
    ap.add_argument("--since", default="")
    ap.add_argument("--until", default="99999999")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", nargs="*", default=None, help="these stamps only")
    args = ap.parse_args()
    recs = recordings(Path(args.root))
    stems = sorted(s for s in recs if args.since <= s < args.until and (Path(args.logs) / f"{s}.jsonl").exists()
                   and (args.only is None or s in args.only))
    done = 0
    for s in stems:
        out = OUT / f"{s}.npz"
        if out.exists() or out.with_suffix(".none").exists():
            continue
        t0 = time.time()
        n = one(s, recs[s], Path(args.logs) / f"{s}.jsonl", out)
        if n == 0:
            out.with_suffix(".none").parent.mkdir(parents=True, exist_ok=True)
            out.with_suffix(".none").write_text("no frames kept (no start in the log, or not this phone's frame size)\n")
        done += 1
        print(f"{s} {n} frames {time.time() - t0:.1f} s", flush=True)
        if args.limit and done >= args.limit:
            break
    print(f"done: {done} decoded, {sum(1 for s in stems if (OUT / f'{s}.npz').exists())} of {len(stems)} on disk")


if __name__ == "__main__":
    main()
