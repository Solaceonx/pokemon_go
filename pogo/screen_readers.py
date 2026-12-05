"""Task 57: screen readers fitted on the recordings, checked against the game's own proofs (scripts/live/screen_audit.py).

The same code makes the samples kept from the recordings (scripts/live/screen_frames.py), the readers' numbers and the
live player's reading, so what the audit scores is what plays. Each reader is a linear model saved in data/screen/
(fitted by `screen_audit.py fit-countdown` and `fit-fight`); without its file a reader answers None and the player
keeps today's pixel tests.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data" / "screen"
TOP = (210, 35, 330, 155)  # x0, y0, x1, y1 on the 540 x 1200 frame: the countdown disc, centred near (270, 95)
TOP_F = 5  # 120 x 120 -> 24 x 24
THUMB_F = 30  # 540 x 1200 -> 18 x 40


def shrink(a: np.ndarray, f: int) -> np.ndarray:
    """Mean of each f x f block, as whole numbers (the samples are kept as bytes)."""
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    s = a[:h, :w].reshape(h // f, f, w // f, f, 3).sum((1, 3), dtype=np.uint32)
    return ((s + (f * f) // 2) // (f * f)).astype(np.uint8)


def top_crop(a: np.ndarray) -> np.ndarray:
    """The countdown corner of a 540 x 1200 RGB frame, 24 x 24."""
    x0, y0, x1, y1 = TOP
    return shrink(a[y0:y1, x0:x1], TOP_F)


def thumb(a: np.ndarray) -> np.ndarray:
    """The whole 540 x 1200 RGB frame, 40 x 18."""
    return shrink(a, THUMB_F)


def features(pics: np.ndarray) -> np.ndarray:
    """Pictures (n, h, w, 3) as numbers for a linear reader: pixels 0-1 and the same less each picture's own mean (so
    the sky's colour weighs less than shapes)."""
    x = pics.reshape(len(pics), -1).astype(np.float32) / 255.0
    return np.concatenate([x, x - x.mean(1, keepdims=True)], 1)


class Linear:
    """w . ((x - mu) / sd) + b > cut, from an .npz of those five."""

    def __init__(self, path: Path):
        z = np.load(path)
        self.w, self.b, self.mu, self.sd, self.cut = z["w"], float(z["b"]), z["mu"], z["sd"], float(z["cut"])

    def score(self, pics: np.ndarray) -> np.ndarray:
        return ((features(pics) - self.mu) / self.sd) @ self.w + self.b

    def __call__(self, pics: np.ndarray) -> np.ndarray:
        return self.score(pics) > self.cut


_loaded: dict = {}


def reader(name: str):
    """The fitted reader data/screen/NAME.npz, or None when there is none."""
    if name not in _loaded:
        p = DATA / f"{name}.npz"
        _loaded[name] = Linear(p) if p.exists() else None
    return _loaded[name]


# The countdown disc is see-through (dark over blue sky, near black at night, grey under the shield prompt), so its
# colour is no use; its shape is: a near-white ring about 7 px of the 24 x 24 corner from (12, 11.5), brighter than
# the disc just inside it. Clouds are white on both sides of the ring and fail. RING_CUT is the median step, over 32
# points of the ring, from 2 px inside to the ring (the best of four radii).
RING_C = (12.0, 11.5)
RING_R = (6.5, 7.0, 7.5, 8.0)
RING_CUT = 30.0  # real discs 80-95 at the start; 16-20 seen over the fight (095958, 212-214 s)
_ANG = np.linspace(0, 2 * np.pi, 32, endpoint=False)


def ring_score(tops: np.ndarray) -> np.ndarray:
    """(n,) the ring's step over the disc for countdown corners (n, 24, 24, 3)."""
    g = tops.astype(np.float32).mean(3)
    cx, cy = RING_C

    def at(r):
        xs = np.clip(np.round(cx + r * np.cos(_ANG)).astype(int), 0, tops.shape[2] - 1)
        ys = np.clip(np.round(cy + r * np.sin(_ANG)).astype(int), 0, tops.shape[1] - 1)
        return g[:, ys, xs]
    return np.max([np.median(at(r) - at(r - 2.0), 1) for r in RING_R], 0)


def countdown(a: np.ndarray):
    """Their (or our) charged move's countdown is up: a fitted reader if data/screen/countdown.npz is there, else the
    ring test."""
    r = reader("countdown")
    crop = top_crop(a)[None]
    return bool(r(crop)[0]) if r is not None else bool(ring_score(crop)[0] > RING_CUT)


def fight(a: np.ndarray):
    """The fight is on (not a charged move, prompt or animation), by the fitted reader; None without one."""
    r = reader("fight")
    return None if r is None else bool(r(thumb(a)[None])[0])
