#!/usr/bin/env python3
"""Team Leader training battles back to back, hands-off (task 40): fixed taps through the menus, each battle played
by scripts/live/play_android.py with the repo's engine, every battle recorded.

    POGO_SCRCPY_DIR=... python3 scripts/live/train_loop.py --serial ZY22JPBNMW --battles 5 [--leaders spark candela blanche]

Start it from the Battle tab scrolled down to Training (where the game puts you after a training battle). Each
round: tap the leader, BATTLE, Great League, then USE THIS PARTY only when its green button is there; after the
battle, the check under the result. No text reading in the menus. It stops if the party button is not where it
should be, saving the screen.
"""
from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pogo.android import _tools  # noqa: E402

LEADERS = {"blanche": (280, 1956), "candela": (540, 1956), "spark": (800, 1956)}  # pixels of the 1080 x 2400 screen
LEADER_BATTLE, GREAT_LEAGUE, USE_PARTY, CHECK = (540, 1734), (540, 1080), (540, 2090), (540, 2256)


def is_white(c):
    return min(c) > 235


def is_green(c):
    return c[1] > 180 and c[0] < 150  # the USE THIS PARTY button


def is_teal(c):
    return c[0] < 80 and 105 < c[1] < 165 and 115 < c[2] < 175


def game_in_front(adb: str, serial: str) -> bool:
    """Whether Pokémon GO is the app in front (Android's own window focus): every tap and swipe here needs it. On
    the home screen the pixel tests below can pass by chance (2026-11-07: the game crashed to it)."""
    out = subprocess.run([adb, "-s", serial, "shell", "dumpsys window | grep mCurrentFocus"],
                         capture_output=True, text=True).stdout
    return "com.nianticlabs.pokemongo" in out


def leader_row(im):
    """The height of the Team Leaders' portraits on the Battle tab scrolled to the bottom, or None: their coloured
    backs side by side (Blanche's light blue, Candela's pink, Spark's yellow). It moves with the cards above them
    (2026-11-08: 1956 in the morning, 2046 by the afternoon, when the season card grew)."""
    p = lambda x, y: im.getpixel((x, y))[:3]
    for y in range(1850, 2200, 10):
        b, c, s = p(210, y), p(470, y), p(870, y)
        if b[2] > b[0] + 30 and c[0] > c[1] + 15 and c[0] > c[2] + 15 and s[2] < s[1] - 30 and s[0] > 200:
            return y + 5
    return None


def leaders_in_place(im) -> bool:
    """Whether the three Team Leaders are where LEADERS taps them: the coloured backs of their portraits, beside each
    tap point, as on the Battle tab scrolled to the bottom (measured 2026-11-08: Blanche's light blue, Candela's pink,
    Spark's yellow). The Training card can show higher up when the tab is not scrolled all the way; then the taps
    land elsewhere (2026-11-08: they opened the Nearby Battle QR code)."""
    y = leader_row(im)
    if y is not None:
        for name, (x, _) in LEADERS.items():
            LEADERS[name] = (x, y)  # where they are now
    return y is not None


def to_training(adb: str, serial: str, shot, steps: int = 16) -> bool:
    """From whatever the phone shows after a battle back to the Battle tab scrolled to Training, by a few pixels of
    each screen (measured 2026-11-07): Training has the white card at (100, 1780) under the teal tab bar; the top of
    the Battle tab is white there too but has no teal bar; the map has the red Poke Ball button; the main menu is
    pale green with the teal Battle icon; a result screen is dark with the teal check button."""
    away = 0
    for _ in range(steps):
        if not game_in_front(adb, serial):
            away += 1
            if away > 20:  # about 30 s with the game not in front: stop, touching nothing
                return False
            time.sleep(1.5)
            continue
        im = shot()
        p = lambda x, y: im.getpixel((x, y))
        if is_teal(p(540, 140)) and leaders_in_place(im):
            return True  # the Battle tab at the bottom, the leaders found wherever the cards above put them
        if is_white(p(100, 1780)) and is_teal(p(540, 140)):
            if leaders_in_place(im):
                return True
            # the Battle tab, the Training card not yet at the bottom: scroll on
            subprocess.run([adb, "-s", serial, "shell", "input", "swipe", "540", "1500", "540", "700", "600"]); time.sleep(1.3)
            continue
        if p(540, 2205)[0] > 200 and p(540, 2205)[1] < 100:  # the map: open the main menu
            subprocess.run([adb, "-s", serial, "shell", "input", "tap", "540", "2248"]); time.sleep(1.8)
        elif min(p(100, 600)) > 200 and p(100, 600)[1] > 245 and is_teal(p(840, 1484)):  # the main menu: Battle
            subprocess.run([adb, "-s", serial, "shell", "input", "tap", "840", "1484"]); time.sleep(2.5)
        elif is_white(p(100, 1780)):  # the Battle tab, not scrolled down to Training yet
            subprocess.run([adb, "-s", serial, "shell", "input", "swipe", "540", "1900", "540", "700", "600"]); time.sleep(1.3)
        elif max(p(100, 1780)) < 140 and is_teal(p(540, 2256)) and not is_white(p(300, 2150)):
            # a result screen: the check under it (by day the ground behind is grass, not dark: 69, 91, 56 at 13:50
            # on 2026-11-08; no white card just above, as the Battle tab's own teal close button has)
            subprocess.run([adb, "-s", serial, "shell", "input", "tap", "540", "2256"]); time.sleep(2.0)
        else:
            time.sleep(1.5)  # something is loading
    return False


_ocr = None


def party_words(im) -> str:
    """The text of the middle party card (its CPs), letters and digits only, upper case."""
    global _ocr
    import re
    import numpy as np
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr = RapidOCR()
    a = np.asarray(im)
    h, w = a.shape[:2]
    res, _ = _ocr(a[int(0.55 * h):int(0.80 * h), int(0.08 * w):int(0.92 * w)])  # the card in the middle only
    return re.sub("[^A-Z0-9]", "", " ".join(r[1] for r in (res or [])).upper())


def league_card(im, word: str):
    """Where to tap the league chooser's card whose title holds `word` (ULTRA), by reading the screen's text: the
    middle of the words' box, in the screen's pixels; None if no such words."""
    global _ocr
    import numpy as np
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr = RapidOCR()
    res, _ = _ocr(np.asarray(im))
    for box, text, _score in res or []:
        if word in text.upper().replace(" ", "") and "LEAGUE" in text.upper().replace(" ", "") or text.upper().strip() == word:
            xs, ys = [q[0] for q in box], [q[1] for q in box]
            return int(sum(xs) / 4), int(sum(ys) / 4)
    return None


def digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


def mark_form(text: str) -> str:
    sys.path.insert(0, str(ROOT / "scripts" / "live"))
    import accounts
    return accounts.mark_form(text)


def find_party(adb: str, serial: str, shot, expect: str, swipes: int = 6, save: Path | None = None, marks=()) -> bool:
    """On the party screen, swipe left until the middle card shows the party's CPs in order (the cards show
    nicknames, not species; 2026-11-08: each account keeps several Great League parties). False if none does."""
    for k in range(swipes + 1):
        im = shot()
        words = party_words(im)
        if save is not None:  # --survey: every card kept and its words printed, none chosen
            im.save(save / f"party-{k}.png")
            print(json.dumps({"party_card": k, "words": words}), flush=True)
        elif (expect in words or digits(expect) in digits(words)) and all(mark_form(m) in mark_form(words) for m in marks):
            # the reader drops some of the C and P letters; nicknames (marks) are read strictly
            return True
        if k < swipes:
            if not game_in_front(adb, serial):
                return False
            subprocess.run([adb, "-s", serial, "shell", "input", "swipe", "900", "1700", "180", "1700", "400"])
            time.sleep(1.5)
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", required=True)
    ap.add_argument("--battles", type=int, default=5)
    ap.add_argument("--leaders", nargs="+", default=["spark", "candela", "blanche"])
    ap.add_argument("--media", default=r"C:\pogo-media\live")
    ap.add_argument("--team", help="the party's team file (play_android); default: the account's party's")
    ap.add_argument("--party", type=int, help="which saved party by swipes left on the party screen; default: the "
                                              "account's party, found by its CPs")
    ap.add_argument("--account", help="data/accounts/<NAME>.json (default: data/accounts/current.txt)")
    ap.add_argument("--party-key", help="the account's party to train with (default: its league party)")
    ap.add_argument("--practise", nargs="*", default=[], help="move ids thrown in place of the engine's (play_android)")
    ap.add_argument("--open-with", help="species switched in at the start (play_android)")
    ap.add_argument("--stay", action="store_true", help="no switches but the opening one (play_android)")
    ap.add_argument("--survey", action="store_true", help="stop on the party screen after saving each party card")
    ap.add_argument("--cp", type=int, default=1500, choices=(1500, 2500), help="Great (1500) or Ultra (2500) League")
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "scripts" / "live"))
    import accounts
    chosen = accounts.party(a.account, a.party_key)
    if a.team is None:
        a.team = chosen["team"]
    expect = chosen["expect"] if a.party is None else None  # an explicit --party N: by swipes, as before
    print(json.dumps({"account": a.account or accounts.current(), "party": chosen["key"], "team": a.team,
                      "expect": expect}), flush=True)
    adb, _ = _tools(None)
    media = Path(a.media) / (time.strftime("%Y%m%d") + "-training")
    media.mkdir(parents=True, exist_ok=True)
    def tap(p):
        if not game_in_front(adb, a.serial):  # never a tap outside the game
            print(json.dumps({"stopped": "Pokémon GO is not the app in front"}), flush=True)
            raise SystemExit(1)
        subprocess.run([adb, "-s", a.serial, "shell", "input", "tap", str(p[0]), str(p[1])])

    def pixel(x, y):
        from PIL import Image
        png = subprocess.run([adb, "-s", a.serial, "exec-out", "screencap", "-p"], capture_output=True).stdout
        im = Image.open(io.BytesIO(png)).convert("RGB")
        return im, im.getpixel((x, y))

    def shot():
        return pixel(0, 0)[0]

    results = []
    for k in range(a.battles):
        if not to_training(adb, a.serial, shot):
            path = media / f"stopped-{time.strftime('%H%M%S')}.png"
            shot().save(path)
            print(json.dumps({"stopped": "could not find the way back to Training", "frame": str(path)}), flush=True)
            break
        leader = a.leaders[k % len(a.leaders)]
        tap(LEADERS[leader]); time.sleep(2.2)
        tap(LEADER_BATTLE); time.sleep(2.2)
        if a.cp == 2500:
            card = league_card(shot(), "ULTRA")
            if card is None:
                path = media / f"stopped-{time.strftime('%H%M%S')}.png"
                shot().save(path)
                print(json.dumps({"stopped": "no Ultra League card on the league chooser", "frame": str(path)}), flush=True)
                break
            tap(card); time.sleep(2.6)
        else:
            tap(GREAT_LEAGUE); time.sleep(2.6)
        for _ in range(2 if a.cp == 1500 else 0):
            # the league cards can come up after the tap (2026-11-09, a new account's first round: the tap was lost
            # and the round stopped on Choose Your League): tap again while the Great League card is still there
            im, c = pixel(*GREAT_LEAGUE)
            if not is_white(c) or is_green(pixel(*USE_PARTY)[1]):
                break
            tap(GREAT_LEAGUE); time.sleep(2.6)
        for _ in range(a.party or 0):  # the parties are side by side on the party screen: the next one is to the right
            if not game_in_front(adb, a.serial):
                raise SystemExit(1)
            subprocess.run([adb, "-s", a.serial, "shell", "input", "swipe", "900", "1700", "180", "1700", "400"])
            time.sleep(1.5)
        if a.survey:
            find_party(adb, a.serial, shot, "", save=media)
            print(json.dumps({"stopped": "survey: the party cards are saved, none chosen"}), flush=True)
            break
        if expect is not None and not find_party(adb, a.serial, shot, expect, marks=chosen["marks"]):
            path = media / f"stopped-{time.strftime('%H%M%S')}.png"
            shot().save(path)
            print(json.dumps({"stopped": f"no party showing {expect}", "frame": str(path)}), flush=True)
            break
        im, (r, g, b) = pixel(*USE_PARTY)
        if not is_green((r, g, b)):  # not the party screen: stop rather than tap blind
            path = media / f"stopped-{time.strftime('%H%M%S')}.png"
            im.save(path)
            print(json.dumps({"stopped": "the party screen was not where expected", "frame": str(path)}), flush=True)
            break
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / "live" / "play_android.py"), "--serial", a.serial,
                               "--live", "--start-tap", "0.5", "0.871", "--frames", str(media), "--team", a.team,
                               "--account", a.account or accounts.current(), "--team-key",
                               f"{a.account or accounts.current()}/{chosen['key']}", "--cp", str(a.cp)]
                              + (["--practise", *a.practise] if a.practise else [])
                              + (["--open-with", a.open_with] if a.open_with else [])
                              + (["--stay"] if a.stay else []),
                              capture_output=True, text=True, cwd=ROOT)
        line = next((l for l in reversed(done.stdout.splitlines()) if l.startswith("{")), "{}")
        out = json.loads(line)
        results.append({"leader": leader, "result": out.get("result"), "log": out.get("log")})
        print(json.dumps(results[-1]), flush=True)
        time.sleep(2.0)  # the way back to Training is found at the top of the next round
    for rec in sorted(media.glob("battle-*.h264")):
        if not rec.with_suffix(".mp4").exists():
            subprocess.run([sys.executable, str(ROOT / "scripts" / "live" / "to_mp4.py"), str(rec)], cwd=ROOT)
    print(json.dumps({"done": len(results), "wins": sum(r["result"] == "win" for r in results),
                      "losses": sum(r["result"] == "loss" for r in results)}), flush=True)


if __name__ == "__main__":
    main()
