"""Task 57: score the screen readers against what the game itself proves, over every recorded live battle.

    python3 scripts/live/screen_audit.py [--logs DIR] [--reader today|data/screen/countdown.npz] [--test-only]
    python3 scripts/live/screen_audit.py fit-countdown [--logs DIR] [--out data/screen/countdown.npz]

Needs the frame samples of screen_frames.py (runs/screen/frames/STAMP.npz) and the live logs.

The proofs (no hand labels):
- every charged move of theirs is shown by its banner, "X used Y" (`their_charged_named`), and is always preceded by its
  countdown (with or without our shield prompt): a reader must find the countdown in the 12 s before the banner;
- a countdown always belongs to a charged move, theirs (its banner follows) or ours (our minigame just before, while
  they choose to shield): one found more than 12 s from any of these is a false alarm, and each stops the fast taps;
- a fast move landing (`my_hit`, `their_hit`) means the fight was on: a countdown found within 0.3 s of one is false.
Battles whose stamp's digits sum to a multiple of 5 are held out from fitting (`--test-only` scores those alone).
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
sys.path.insert(0, str(ROOT))
import pogo.screen_readers as sr  # noqa: E402

FRAMES = ROOT / "runs" / "screen" / "frames"
LAG = 0.0  # recount_ours: seconds the fill shows a fast move after it ends
SNAP_HITS = False  # recount_ours: our hits on their bar mark the end of a fast move
KEEP_PHASE = False  # recount_ours: keep the move under way across a reading
PER_CLASS = 40  # fight reader: frames kept per battle and label when fitting
HOLD = 0.25  # a countdown is believed once it has stayed this long (play_android.countdown_up)
BEFORE = 12.0  # a banner's countdown comes within this long before it


def held_out(stem: str) -> bool:
    return sum(int(c) for c in stem if c.isdigit()) % 5 == 0


def events(log: Path) -> dict:
    ev = {"banner": [], "prompt": [], "ours": [], "hit": [], "countdown_log": []}
    for line in open(log, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        k, t = r.get("kind"), r.get("t")
        if not isinstance(t, (int, float)):
            continue
        if k == "their_charged_named":
            ev["banner"].append((t, r.get("move"), bool(r.get("prompted")), bool(r.get("counted_already"))))
        elif k == "shield_prompt":
            ev["prompt"].append(t)
        elif k in ("throw_started", "minigame"):
            ev["ours"].append(t)
        elif k in ("my_hit", "their_hit"):
            ev["hit"].append(t)
        elif k == "their_charged_countdown":
            ev["countdown_log"].append(t)
    return ev


def buttons_up(d) -> np.ndarray:
    rims = d["rims"].astype(np.float32)
    return d["flags"][:, 2] & (rims[:, 0] >= 10) & (rims[:, 1] >= 10)


def sustained(t: np.ndarray, on: np.ndarray, hold: float = HOLD) -> list:
    """Start times of runs of `on` lasting at least `hold` (gaps over 0.25 s between kept frames break a run)."""
    starts, run0, prev, fired = [], None, None, False
    for ti, o in zip(t, on):
        if not o:
            run0, fired = None, False
        elif run0 is None or (prev is not None and ti - prev > 0.25):
            run0, fired = ti, False
        if run0 is not None and not fired and ti - run0 >= hold:
            starts.append(float(ti))
            fired = True
        prev = ti
    return starts


top_features = thumb_features = sr.features


class Reader:
    """The countdown reader scored: "today" (the pixel test's answers kept with the frames), a fitted .npz, or
    "either" (today's or data/screen/countdown.npz)."""

    def __init__(self, path: str | None):
        self.how, self.lin = path or "today", None
        if self.how.startswith("ring"):
            self.cut = float(self.how.split(":")[1]) if ":" in self.how else sr.RING_CUT
        elif self.how not in ("today",):
            self.lin = sr.Linear(Path(path) if path != "either" else sr.DATA / "countdown.npz")

    def countdown(self, d) -> np.ndarray:
        if self.how.startswith("ring"):
            return sr.ring_score(d["top"]) > self.cut
        if self.lin is None:
            return d["flags"][:, 0]
        got = self.lin(d["top"])
        return got | d["flags"][:, 0] if self.how == "either" else got


def audit(stems, logs: Path, reader: Reader) -> dict:
    s = {"battles": 0, "banners": 0, "found": 0, "unwarned": 0, "unwarned_found": 0, "false": 0, "false_hit": 0,
         "detections": 0, "minutes": 0.0, "missed": []}
    for stem in stems:
        d = np.load(FRAMES / f"{stem}.npz")
        ev = events(logs / f"{stem}.jsonl")
        t = d["t"]
        on = reader.countdown(d) & ~buttons_up(d)
        starts = sustained(t, on)
        s["battles"] += 1
        s["minutes"] += float(t[-1] - t[0]) / 60
        s["detections"] += len(starts)
        prompts = ev["prompt"]
        for tb, move, prompted, counted in ev["banner"]:
            s["banners"] += 1
            hit = any(tb - BEFORE <= x <= tb + 0.5 for x in starts)
            s["found"] += hit
            if hit:
                s.setdefault("lead", []).append(tb - min(x for x in starts if tb - BEFORE <= x <= tb + 0.5))
            warned = any(tb - BEFORE <= p <= tb for p in prompts)
            if not warned:
                s["unwarned"] += 1
                s["unwarned_found"] += hit
                if not hit:
                    s["missed"].append((stem, round(tb, 1), move))
        anchors = [b[0] for b in ev["banner"]] + ev["ours"] + prompts
        for x in starts:
            if not any(-3.0 <= a - x <= BEFORE for a in anchors) and not any(0 <= x - o <= BEFORE for o in ev["ours"]):
                s["false"] += 1
            if any(abs(x - h) <= 0.3 for h in ev["hit"]):
                s["false_hit"] += 1
    return s


def fight_labels(d, ev: dict, rows: list) -> np.ndarray:
    """Per thumbnail: 1 the fight is on (a fast move landed within 0.4 s), 0 it is off (our shield prompt, the replace
    prompt, our charged move from its start to the controls coming back, theirs from its banner to the controls
    coming back), -1 not known."""
    tt = d["thumb_t"]
    t = d["t"]
    lab = np.full(len(tt), -1, np.int8)
    idx = np.clip(np.searchsorted(t, tt), 0, len(t) - 1)
    flags = d["flags"][idx]
    back = sorted(r["t"] for r in rows if r.get("kind") == "attack_controls_back")
    for h in ev["hit"]:
        lab[np.abs(tt - h) <= 0.4] = 1
    off = flags[:, 1] | flags[:, 3]
    for a in ev["ours"] + [b[0] for b in ev["banner"]]:
        nxt = next((x for x in back if x > a + 0.5), a + 8.0)
        off |= (tt >= a) & (tt < min(nxt, a + 14.0) - 0.3)
    lab[off & (lab != 1)] = 0
    lab[off & (lab == 1)] = -1  # both said: not used
    return lab


def read_rows(log: Path) -> list:
    rows = []
    for line in open(log, encoding="utf-8"):
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def fit_linear(x: np.ndarray, y: np.ndarray, iters: int = 400, lam: float = 1e-3):
    mu, sd = x.mean(0), x.std(0) + 1e-3
    x = (x - mu) / sd
    w, b = np.zeros(x.shape[1], np.float32), 0.0
    sw = np.where(y > 0, 0.5 / max(y.mean(), 1e-9), 0.5 / max(1 - y.mean(), 1e-9))
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(x @ w + b, -30, 30)))
        g = sw * (p - y)
        w -= 0.5 * (x.T @ g / len(y) + lam * w)
        b -= 0.5 * float(g.mean())
    return w.astype(np.float32), np.float32(b), mu.astype(np.float32), sd.astype(np.float32)


def fit_fight(logs: Path, out: Path) -> None:
    """A linear reader of "the fight is on" from the whole screen, fitted on the battles not held out."""
    xs, ys = [], []
    for stem in stems_with(logs, False):
        if held_out(stem):
            continue
        d = np.load(FRAMES / f"{stem}.npz")
        rows = read_rows(logs / f"{stem}.jsonl")
        lab = fight_labels(d, events(logs / f"{stem}.jsonl"), rows)
        rng = np.random.default_rng(int(stem.replace("-", "")) % (2 ** 32))
        if not (lab >= 0).any():
            continue
        k = np.concatenate([rng.choice(np.flatnonzero(lab == c), min(PER_CLASS, int((lab == c).sum())), replace=False)
                            for c in (0, 1) if (lab == c).any()])  # a sample per battle and class (memory)
        xs.append(thumb_features(d["thumb"][k]))
        ys.append(lab[k].astype(np.float32))
    x, y = np.concatenate(xs), np.concatenate(ys)
    w, b, mu, sd = fit_linear(x, y)
    z = ((x - mu) / sd) @ w + b
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, w=w, b=b, mu=mu, sd=sd, cut=np.float32(0.0))
    print(f"fight reader fitted on {int(y.sum())} on and {int((1 - y).sum())} off frames; in-sample "
          f"{100 * float(((z > 0) == (y > 0)).mean()):.1f}% right; saved {out}")


def audit_fight(stems, logs: Path, path: str) -> dict:
    lin = sr.Linear(Path(path))
    s = {"on": 0, "on_right": 0, "off": 0, "off_right": 0}
    for stem in stems:
        d = np.load(FRAMES / f"{stem}.npz")
        lab = fight_labels(d, events(logs / f"{stem}.jsonl"), read_rows(logs / f"{stem}.jsonl"))
        p = lin(d["thumb"])
        s["on"] += int((lab == 1).sum())
        s["on_right"] += int(((lab == 1) & p).sum())
        s["off"] += int((lab == 0).sum())
        s["off_right"] += int(((lab == 0) & ~p).sum())
    return s


def fight_on(d, logs: Path, stem: str, how: str, fight_path: str | None) -> np.ndarray:
    """Per kept frame, is the fight on: "reader" the fight reader, "proofs" everything but the proven-off stretches,
    "buttons" both buttons drawn in the last second (close to today's clock)."""
    t = d["t"]
    if how == "reader":
        p = sr.Linear(Path(fight_path))(d["thumb"])
        return p[np.clip(np.searchsorted(d["thumb_t"], t), 0, len(p) - 1)]
    if how == "buttons":
        up = buttons_up(d)
        last, out = -9.0, np.zeros(len(t), bool)
        for i, (ti, u) in enumerate(zip(t, up)):
            last = ti if u else last
            out[i] = ti - last < 1.0
        return out
    ev, rows = events(logs / f"{stem}.jsonl"), read_rows(logs / f"{stem}.jsonl")
    fake = {"thumb_t": t, "t": t, "flags": d["flags"]}
    return fight_labels(fake, {**ev, "hit": []}, rows) != 0


def recount(stems, logs: Path, how: str, fight_path: str | None, reader: Reader, rate: float = 1.0) -> dict:
    """Their energy counted by fight time alone (they tap fast moves whenever the fight is on), against the proof of
    each charged move of theirs: at its start (our shield prompt, else the countdown found, else 4 s before its
    banner) their energy was at least its cost. Short: counted under it; spare: counted over it, in their fast moves."""
    sys.path.insert(0, str(ROOT))
    from pogo.gamedata import GameData
    gd = GameData()
    names = ("time", "tracker_lo", "tracker_hi", "tracker_lo+margin", "max(lo,time)", "tracker_lo+under_way", "max(lo+under_way,time)",
             "early_time")
    s = {n: {"throws": 0, "short": 0, "spare": [], "faints": 0, "over": 0} for n in names}

    def cheapest(species):
        try:
            return min(m.energy for m in gd.default(species).charged)
        except Exception:
            return None

    for stem in stems:
        d = np.load(FRAMES / f"{stem}.npz")
        rows = read_rows(logs / f"{stem}.jsonl")
        ev = events(logs / f"{stem}.jsonl")
        t = d["t"]
        on = fight_on(d, logs, stem, how, fight_path)
        cd = sustained(t, reader.countdown(d) & ~buttons_up(d))
        looks = [(r["t"], r["foe"][0], r["foe"][3], r["foe"][1], r["foe"][2], r.get("obs", {}).get("foe_left"))
                 for r in rows if r.get("kind") == "look" and r.get("foe")]
        checks = []  # (time, "throw", move) and (time, "faint", species)
        for tb, move, _, _ in ev["banner"]:
            if move not in gd.moves:
                continue
            pr = [p for p in ev["prompt"] if tb - BEFORE <= p <= tb]
            c = [x for x in cd if tb - BEFORE <= x <= tb]
            checks.append((pr[-1] if pr else (c[-1] - HOLD if c else tb - 4.0), "throw", move))
        throws_at = [c[0] for c in checks]
        left_prev = None
        for lt, sp, _, _, _, left in looks:
            try:
                left = int(left)
            except (TypeError, ValueError):
                continue
            if (left_prev is not None and left < left_prev[1] and not any(lt - 10.0 <= x <= lt for x in throws_at)
                    and not any(0 <= lt - o <= 14.0 for o in ev["ours"])):
                # their Pokémon fainted to fast moves (no charged move of ours in the 14 s before) with no charged move
                # of theirs in its last 10 s: it had under its cheapest (people throw before fainting when they can)
                checks.append((left_prev[0], "faint", left_prev[2]))
            left_prev = (lt, left, sp)
        checks.sort(key=lambda c: c[0])
        energy, who, fast, li, ci, last_look, entered = {}, None, None, 0, 0, None, {}
        for i in range(1, len(t)):
            while li < len(looks) and looks[li][0] <= t[i]:
                if looks[li][1] != who:
                    entered[looks[li][1]] = looks[li][0]
                who, fast, last_look = looks[li][1], looks[li][2], looks[li]
                li += 1
            while ci < len(checks) and checks[ci][0] <= t[i]:
                at, kind, what = checks[ci]
                ci += 1
                if who is None or last_look is None:
                    continue
                gain = gd.moves[fast].energy_gain if fast in gd.moves else 4
                turns = gd.moves[fast].turns if fast in gd.moves else 2
                margin = max(1, -(-2 // turns)) * gain  # play_android.foe_margin: one fast move or 2 turns
                est = {"time": energy.get(who, 0.0), "tracker_lo": last_look[3], "tracker_hi": last_look[4],
                       "tracker_lo+margin": last_look[3] + margin,
                       "max(lo,time)": max(last_look[3], energy.get(who, 0.0)),
                       # a charged move goes at the end of the fast move under way: that move's energy is theirs too
                       "tracker_lo+under_way": last_look[3] + gain,
                       "max(lo+under_way,time)": max(last_look[3] + gain, energy.get(who, 0.0)),
                       # the time count only in a Pokemon's first 20 s out, where our bar's steps miss half their hits
                       "early_time": (max(last_look[3] + gain, energy.get(who, 0.0))
                                      if at - entered.get(who, -99) < 20.0 else last_look[3] + gain)}
                if kind == "throw":
                    cost = gd.moves[what].energy
                    for n in names:
                        s[n]["throws"] += 1
                        s[n]["short"] += est[n] < cost
                        s[n]["spare"].append((est[n] - cost) / gain)
                    energy[who] = max(0.0, energy.get(who, 0.0) - cost)
                else:
                    low = cheapest(what)
                    if low is None:
                        continue
                    for n in names:
                        s[n]["faints"] += 1
                        s[n]["over"] += est[n] >= low
            if who is not None and fast in gd.moves and on[i]:
                m = gd.moves[fast]
                energy[who] = min(100.0, energy.get(who, 0.0)
                                  + rate * m.energy_gain * (t[i] - t[i - 1]) / (m.turns * 0.5))
    return s


def calibrate(logs: Path, how: str, fight_path: str | None, reader: Reader, rates=(0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0)):
    """Their energy: the rate of fast moves over fight time chosen on the battles not held out, by the share of their
    charged moves counted short plus the share of their no-throw faints counted with a move paid for; every estimate then
    scored on the held-out battles."""
    stems = stems_with(logs, False)
    train = [x for x in stems if not held_out(x)]
    test = [x for x in stems if held_out(x)]

    def err(s):
        return s["short"] / max(s["throws"], 1) + s["over"] / max(s["faints"], 1)
    scored = []
    for r in rates:
        res = recount(train, logs, how, fight_path, reader, r)
        scored.append((err(res["time"]), err(res["max(lo,time)"]), r))
        print(f"  train rate {r}: time {err(res['time']):.3f}, max(lo,time) {err(res['max(lo,time)']):.3f}", flush=True)
    best_t = min(scored)[2]
    best_m = min(scored, key=lambda x: x[1])[2]
    out = {}
    for r, names in ((best_t, ("time", "tracker_lo", "tracker_hi", "tracker_lo+margin", "tracker_lo+under_way")),
                     (best_m, ("max(lo,time)",))):
        res = recount(test, logs, how, fight_path, reader, r)
        for n in names:
            out[n if n not in ("time", "max(lo,time)") else f"{n} at rate {r}"] = res[n]
    return len(train), len(test), out


def recount_ours(stems, logs: Path, how: str, fight_path: str | None, reader: Reader, rate: float = 1.0,
                 rules: bool = True) -> dict:
    """Our energy counted by fight time (we tap fast moves whenever the fight is on), the countdown taking the fight
    off, against the buttons' fill at each look with a reading: off by more than one fast move? The count restarts from
    each reading, as the player's does, and falls by the cost when our throw starts."""
    sys.path.insert(0, str(ROOT))
    from pogo.gamedata import GameData
    gd = GameData()
    s = {"readings": 0, "off": 0, "over": 0, "under": 0, "rejected": 0}
    for stem in stems:
        d = np.load(FRAMES / f"{stem}.npz")
        rows = read_rows(logs / f"{stem}.jsonl")
        t = d["t"]
        on = fight_on(d, logs, stem, how, fight_path)
        cdon = np.zeros(len(t), bool)
        for x in sustained(t, reader.countdown(d) & ~buttons_up(d)):
            j = np.flatnonzero((t >= x - HOLD) & (t <= x + 8.0))
            for k in j:  # the countdown and what follows it until the buttons are back
                if buttons_up(d)[k] and t[k] > x:
                    break
                cdon[k] = True
        on = on & ~cdon
        fast = {}
        for r in rows:
            if r.get("kind") == "team":
                fast = {m[0]: m[1] for m in r.get("team", [])}
                break
        marks = sorted([(r["t"], "look", r) for r in rows if r.get("kind") == "look"]
                       + [(r["t"], "throw", r) for r in rows if r.get("kind") == "throw_started"]
                       + ([(r["t"], "hit", r) for r in rows if r.get("kind") == "my_hit"] if SNAP_HITS else []),
                       key=lambda x: x[0])
        base, ft, sp, mi = None, 0.0, None, 0

        def now():  # completed fast moves only, as the fill shows them (LAG: the fill a moment behind the move)
            m = gd.moves[fast[sp]]
            return min(100.0, base + int(max(0.0, rate * ft - LAG) / (m.turns * 0.5)) * m.energy_gain)
        for i in range(1, len(t)):
            while mi < len(marks) and marks[mi][0] <= t[i]:
                _, kind, r = marks[mi]
                mi += 1
                ok = base is not None and sp in fast and fast[sp] in gd.moves
                if kind == "hit":
                    if ok:  # our move landed: the count's moves end here (snap the move under way to its end)
                        dur = gd.moves[fast[sp]].turns * 0.5
                        ft = max(ft, (int(rate * ft / dur) + (1 if (rate * ft) % dur > dur / 2 else 0)) * dur / rate)
                    continue
                if kind == "throw":
                    if ok and r.get("move") in gd.moves:
                        base, ft = max(0.0, now() - gd.moves[r["move"]].energy), 0.0
                    continue
                o = r.get("obs", {})
                if o.get("my_species") != sp:
                    sp, base, ft = o.get("my_species"), None, 0.0
                    ok = False
                read = o.get("my_energy")
                if read is not None and ok and rules:
                    # the game's rules on the reading itself: no fall without a throw of ours, no rise faster than
                    # our fast moves (plus one, and a reading's own few points)
                    m = gd.moves[fast[sp]]
                    most = base + (int(ft / (m.turns * 0.5)) + 1) * m.energy_gain + 5
                    if read < base - 10 or read > most:
                        s["rejected"] += 1
                        read = None
                if read is not None and ok:
                    gain = gd.moves[fast[sp]].energy_gain
                    e = now()
                    s["readings"] += 1
                    s["off"] += abs(e - read) > gain
                    s["over"] += e - read > gain
                    s["under"] += read - e > gain
                if read is not None:
                    keep = 0.0
                    if KEEP_PHASE and base is not None and sp in fast and fast[sp] in gd.moves:
                        keep = ft % (gd.moves[fast[sp]].turns * 0.5)  # the move under way goes on
                    base, ft = float(read), keep
            if base is not None and on[i]:
                ft += t[i] - t[i - 1]
    return s


FILL = ROOT / "runs" / "screen" / "fill"
TARGET_FRAME = False  # recount_fill: compare with the fill on the frame at the look, not the look's reading
RATE_1TURN = 0.0  # recount_fill: its own rate for 1-turn fast moves (0: the common one)
STEP_SHIFT = 0.0  # recount_fill: seconds the fill's step is seen after our fast move ends


def recount_fill(stems, logs: Path, fight_path: str | None, reader: Reader, rate: float = 1.0, gap: float = 0.45,
                 by_speed: bool = False, clock_kind: str | None = None) -> dict:
    """Our count timed on the fill's own steps (screen_fill.py: the fill read ten times a second). At each look with a
    reading, the count from the last reading at least `gap` older (as the live count runs from one look to the next)
    plus the fast moves completed since, their timing taken from the fill's last step up (one of ours landed) and the
    fight clock (the fight reader, the countdown off); compared with the look's reading."""
    sys.path.insert(0, str(ROOT))
    from pogo.gamedata import GameData
    gd = GameData()
    s = {"readings": 0, "off": 0, "over": 0, "under": 0, "by": {}}
    for stem in stems:
        if not (FILL / f"{stem}.npz").exists() or not (FRAMES / f"{stem}.npz").exists():
            continue
        z = np.load(FILL / f"{stem}.npz")
        d = np.load(FRAMES / f"{stem}.npz")
        rows = read_rows(logs / f"{stem}.jsonl")
        team = next((r["team"] for r in rows if r.get("kind") == "team"), None)
        if team is None:
            continue
        fast = {m[0]: m[1] for m in team}
        species = [str(x) for x in z["species"]]
        tf, ff, of = z["t"], z["fill"], z["out"]
        kind = clock_kind or ("reader" if fight_path else "buttons")
        if kind == "either":
            on = fight_on(d, logs, stem, "reader", fight_path) | fight_on(d, logs, stem, "buttons", None)
        else:
            on = fight_on(d, logs, stem, kind, fight_path)
        cdon = np.zeros(len(d["t"]), bool)
        up = buttons_up(d)
        for x in sustained(d["t"], reader.countdown(d) & ~up):
            for k in np.flatnonzero((d["t"] >= x - HOLD) & (d["t"] <= x + 8.0)):
                if up[k] and d["t"][k] > x:
                    break
                cdon[k] = True
        on = on & ~cdon
        # fight time, cumulative, on the frames' clock
        dt = np.diff(d["t"], prepend=d["t"][0])
        clock = np.cumsum(np.where(on, np.minimum(dt, 0.2), 0.0))
        fight_at = lambda x: float(np.interp(x, d["t"], clock))  # noqa: E731
        throws = sorted(r["t"] for r in rows if r.get("kind") == "throw_started")
        raw = ~np.isnan(ff)
        # a reading is taken when the frame before (0.1 s) read the same within 5, as the live player takes them
        valid = raw & np.concatenate([[False], raw[:-1] & (np.abs(np.diff(np.nan_to_num(ff))) <= 5)
                                      & (np.diff(tf) <= 0.25) & (of[1:] == of[:-1])])
        for r in rows:
            if r.get("kind") != "look":
                continue
            o = r.get("obs", {})
            read, sp = o.get("my_energy"), o.get("my_species")
            if read is None or sp not in fast or fast[sp] not in gd.moves or sp not in species:
                continue
            m = gd.moves[fast[sp]]
            dur, gain = m.turns * 0.5, m.energy_gain
            rate_here = RATE_1TURN if (m.turns == 1 and RATE_1TURN) else rate
            t = r["t"]
            idx = species.index(sp)
            # the base: the last reading of this one, at least `gap` before, with no throw of ours since
            k = np.flatnonzero(valid & (of == idx) & (tf <= t - gap))
            if not len(k):
                continue
            b = int(k[-1])
            tb = float(tf[b])
            if t - tb > 6.0 or any(tb < x <= t for x in throws):
                continue
            if TARGET_FRAME:  # the fill on the frame at the look (the look's own reading can be 0.35 s old)
                kk = np.flatnonzero(valid & (of == idx) & (np.abs(tf - t) <= 0.06))
                if not len(kk):
                    continue
                read = float(ff[kk[0]])
            base = float(ff[b])
            # the last step up of the fill before the base: one of our fast moves ended there
            j = np.flatnonzero(valid & (of == idx) & (tf <= tb) & (tf >= tb - 4.0))
            step = None
            for a, c in zip(j[:-1][::-1], j[1:][::-1]):
                if 0.5 * gain <= ff[c] - ff[a] <= 1.6 * gain and tf[c] - tf[a] <= 0.35:
                    step = float(tf[c]) - STEP_SHIFT  # the fill is read rising a moment after the move ended
                    break
            if step is not None:
                moves = (int(rate_here * (fight_at(t) - fight_at(step)) / dur)
                         - int(rate_here * (fight_at(tb) - fight_at(step)) / dur))
            else:
                moves = int(rate_here * (fight_at(t) - fight_at(tb)) / dur)
            e = min(100.0, base + moves * gain)
            s["readings"] += 1
            off = abs(e - read) > gain
            s["off"] += off
            s["over"] += e - read > gain
            s["under"] += read - e > gain
            key = m.turns
            s["by"].setdefault(key, [0, 0])
            s["by"][key][0] += 1
            s["by"][key][1] += off
    return s


def energy_audit(stems, logs: Path) -> dict:
    """The two energy counts against the game's word, from the logs alone.
    Ours: at every look with a reading of the buttons' fill, the count it replaced was off by more than one fast move's
    energy (logged as `energy_read` when off by more than 4).
    Theirs: at each charged move of theirs, the plain count (lo of the tracker's `foe`) under its cost when it began:
    at our shield prompt (its `foe_energy`), else at the last look 8 s or more before its banner."""
    sys.path.insert(0, str(ROOT))
    from pogo.gamedata import GameData
    gd = GameData()
    s = {"readings": 0, "off": 0, "theirs": 0, "short": 0, "theirs_prompted": 0, "short_prompted": 0}
    for stem in stems:
        rows = []
        for line in open(logs / f"{stem}.jsonl", encoding="utf-8"):
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
        fast = {}
        for r in rows:
            if r.get("kind") == "team":
                fast = {m[0]: m[1] for m in r.get("team", [])}
                break
        reads = {round(r["t"], 3): r for r in rows if r.get("kind") == "energy_read"}
        looks = [r for r in rows if r.get("kind") == "look"]
        for r in looks:
            e = r.get("obs", {}).get("my_energy")
            if e is None or r.get("counted") is None:
                continue
            s["readings"] += 1
            sp = r["obs"].get("my_species")
            gain = gd.moves[fast[sp]].energy_gain if sp in fast and fast[sp] in gd.moves else 4
            er = reads.get(round(r["t"], 3))
            if er is not None and abs(er["counted"] - er["read"]) > max(gain, 4):
                s["off"] += 1
        prompts = [r for r in rows if r.get("kind") == "shield_prompt"]
        for r in rows:
            if r.get("kind") != "their_charged_named" or r.get("move") not in gd.moves:
                continue
            tb, cost = r["t"], gd.moves[r["move"]].energy
            pr = [p for p in prompts if tb - BEFORE <= p["t"] <= tb and p.get("foe_energy")]
            if pr:
                lo = pr[-1]["foe_energy"][0]
                s["theirs_prompted"] += 1
                s["short_prompted"] += lo < cost
            else:
                lk = [x for x in looks if x["t"] <= tb - 8.0 and x.get("foe")]
                if not lk:
                    continue
                lo = lk[-1]["foe"][1]
            s["theirs"] += 1
            s["short"] += lo < cost
    return s


def report_energy(s: dict) -> str:
    pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "-"
    return (f"energy: our count off by more than a fast move at {pct(s['off'], s['readings'])} of {s['readings']} "
            f"readings; their plain count short of the cost at {pct(s['short'], s['theirs'])} of {s['theirs']} charged "
            f"moves ({pct(s['short_prompted'], s['theirs_prompted'])} of the {s['theirs_prompted']} at a shield prompt)")


def report(name: str, s: dict) -> str:
    pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "-"
    return (f"{name}: {s['battles']} battles, {s['banners']} banners of theirs; countdown found before "
            f"{pct(s['found'], s['banners'])} of them, before {pct(s['unwarned_found'], s['unwarned'])} of the "
            f"{s['unwarned']} with no shield prompt; false alarms {s['false']} ({s['false'] / max(s['minutes'], 1e-9):.2f} "
            f"a minute of battle), {s['false_hit']} within 0.3 s of a fast move landing; found a median "
            f"{np.median(s.get('lead', [0])):.1f} s before the banner, {100 * np.mean(np.array(s.get('lead', [0])) >= 2.0):.0f}% "
            f"2 s or more before")


def stems_with(logs: Path, test_only: bool) -> list:
    out = []
    for p in sorted(FRAMES.glob("*.npz")):
        stem = p.stem
        if (logs / f"{stem}.jsonl").exists() and (held_out(stem) or not test_only):
            out.append(stem)
    return out


def fit_countdown(logs: Path, out: Path) -> None:
    """A linear reader of the countdown corner. Shown: frames with the shield prompt up (the countdown runs under it)
    and frames today's test held 0.25 s with the buttons down; not shown: frames with both buttons up and the header,
    and frames within 0.3 s of a fast move landing. Fitted on the battles not held out; the cut keeps 1 in 2,000 of
    the "not shown" frames above it."""
    xs, ys = [], []
    rng = np.random.default_rng(57)
    for stem in stems_with(logs, False):
        if held_out(stem):
            continue
        d = np.load(FRAMES / f"{stem}.npz")
        ev = events(logs / f"{stem}.jsonl")
        t, flags = d["t"], d["flags"]
        up = buttons_up(d)
        today = np.zeros(len(t), bool)
        for x in sustained(t, flags[:, 0] & ~up):
            today |= (t >= x - HOLD) & (t <= x + 3.0) & flags[:, 0]
        pos = flags[:, 1] | today
        near_hit = np.zeros(len(t), bool)
        for h in ev["hit"]:
            near_hit |= np.abs(t - h) <= 0.3
        neg = (up & ~pos) | (near_hit & ~pos)
        pi, ni = np.flatnonzero(pos), np.flatnonzero(neg)
        if len(ni) > 4 * max(len(pi), 50):
            ni = rng.choice(ni, 4 * max(len(pi), 50), replace=False)
        f = top_features(d["top"])
        xs += [f[pi], f[ni]]
        ys += [np.ones(len(pi)), np.zeros(len(ni))]
    x, y = np.concatenate(xs), np.concatenate(ys)
    mu, sd = x.mean(0), x.std(0) + 1e-3
    x = (x - mu) / sd
    w, b = np.zeros(x.shape[1], np.float32), 0.0
    lr, lam = 0.5, 1e-3
    wpos = 0.5 / max(y.mean(), 1e-9)
    wneg = 0.5 / max(1 - y.mean(), 1e-9)
    sw = np.where(y > 0, wpos, wneg)
    for it in range(400):
        z = x @ w + b
        p = 1 / (1 + np.exp(-np.clip(z, -30, 30)))
        g = sw * (p - y)
        w -= lr * (x.T @ g / len(y) + lam * w)
        b -= lr * float(g.mean())
    z = x @ w + b
    cut = float(np.quantile(z[y == 0], 1 - 1 / 2000))
    acc_pos = float((z[y > 0] > cut).mean())
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, w=w.astype(np.float32), b=np.float32(b), mu=mu.astype(np.float32), sd=sd.astype(np.float32),
             cut=np.float32(cut))
    print(f"fitted on {int(y.sum())} shown and {int((1 - y).sum())} not shown frames; at the cut {100 * acc_pos:.1f}% "
          f"of the shown frames are read as shown; saved {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", nargs="?", default="audit",
                    choices=["audit", "fit-countdown", "energy", "fit-fight", "fight", "recount", "recount-ours",
                             "calibrate"])
    ap.add_argument("--clock", default="proofs", choices=["proofs", "buttons", "reader"])
    ap.add_argument("--rate", type=float, default=1.0, help="share of the fight time they are taken to fast-move")
    ap.add_argument("--fight", default=str(ROOT / "data" / "screen" / "fight.npz"))
    ap.add_argument("--logs", default=str(ROOT / "runs" / "live"))
    ap.add_argument("--reader", default="today")
    ap.add_argument("--out", default=str(ROOT / "data" / "screen" / "countdown.npz"))
    ap.add_argument("--test-only", action="store_true")
    ap.add_argument("--missed", type=int, default=0, help="list this many missed banners")
    args = ap.parse_args()
    logs = Path(args.logs)
    if args.what == "fit-countdown":
        fit_countdown(logs, Path(args.out))
        return
    if args.what == "fit-fight":
        fit_fight(logs, Path(args.out))
        return
    if args.what == "calibrate":
        ntr, nte, out = calibrate(logs, args.clock, args.fight, Reader(args.reader))
        print(f"their energy, chosen on {ntr} battles, scored on {nte} held out:")
        for n, s in out.items():
            sp = sorted(s["spare"])
            med = round(float(sp[len(sp) // 2]), 1) if sp else None
            print(f"  {n}: short at {100 * s['short'] / max(s['throws'], 1):.1f}% of {s['throws']} charged moves "
                  f"(median spare {med} fast moves); a move paid for at {100 * s['over'] / max(s['faints'], 1):.1f}% "
                  f"of {s['faints']} no-throw faints")
        return
    if args.what == "recount-ours":
        s = recount_ours(stems_with(logs, args.test_only), logs, args.clock, args.fight, Reader(args.reader), args.rate)
        n = max(s["readings"], 1)
        print(f"our energy by fight time (clock {args.clock}, rate {args.rate}): off by more than a fast move at "
              f"{100 * s['off'] / n:.1f}% of {s['readings']} readings (over {100 * s['over'] / n:.1f}%, under "
              f"{100 * s['under'] / n:.1f}%); readings refused by the rules {s['rejected']}")
        return
    if args.what == "recount":
        res = recount(stems_with(logs, args.test_only), logs, args.clock, args.fight, Reader(args.reader), args.rate)
        for n, s in res.items():
            sp = sorted(s["spare"])
            q = lambda p: round(float(sp[min(len(sp) - 1, int(p * len(sp)))]), 1) if sp else None
            print(f"their energy, {n}{' (clock ' + args.clock + ')' if n == 'time' else ''}: short at "
                  f"{100 * s['short'] / max(s['throws'], 1):.1f}% of {s['throws']} charged moves (spare in fast moves: "
                  f"median {q(0.5)}, 90% {q(0.9)}); a move paid for at {100 * s['over'] / max(s['faints'], 1):.1f}% of "
                  f"{s['faints']} faints with no throw in their last 10 s")
        return
    if args.what == "fight":
        s = audit_fight(stems_with(logs, args.test_only), logs, args.reader)
        print(f"fight reader ({args.reader}{', held out' if args.test_only else ''}): on frames read on "
              f"{100 * s['on_right'] / max(s['on'], 1):.1f}% of {s['on']}, off frames read off "
              f"{100 * s['off_right'] / max(s['off'], 1):.1f}% of {s['off']}")
        return
    if args.what == "energy":
        stems = sorted(p.stem for p in logs.glob("2026*.jsonl") if "replay" not in p.stem
                       and (held_out(p.stem) or not args.test_only))
        print(report_energy(energy_audit(stems, logs)))
        return
    stems = stems_with(logs, args.test_only)
    s = audit(stems, logs, Reader(args.reader))
    print(report(f"countdown ({args.reader}{', held out' if args.test_only else ''})", s))
    for m in s["missed"][:args.missed]:
        print("  missed", *m)


if __name__ == "__main__":
    main()
