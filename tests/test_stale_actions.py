"""A switch chosen against one of their Pokémon is not carried out against another (scripts/live/play_android.py): not
tapped or retapped while the buttons are gone or their new name is unread, and dropped once their Pokémon has changed
(2026-12-02, 232926: Clefable sent in as Clodsire came)."""
import importlib.util
import sys
import time
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "live"))
_stub = "cv2" not in sys.modules and importlib.util.find_spec("cv2") is None
if _stub:
    sys.modules["cv2"] = types.ModuleType("cv2")
try:
    import play_android as pa  # noqa: E402
finally:
    if _stub:
        del sys.modules["cv2"]
from pogo import android_screen as screen  # noqa: E402


def frame(name_level: int, rims: int = 40):
    """A frame whose name area is one flat level; the button rims are patched separately."""
    a = np.full((1200, 540, 3), 30, np.uint8)
    x0, y0, x1, y1 = screen.FOE_NAME
    sx, sy = screen._scale(a)
    a[int(y0 * sy):int(y1 * sy), int(x0 * sx):int(x1 * sx)] = name_level
    return a


def reader(species, sig_frame):
    r = object.__new__(screen.NameReader)
    r.species, r.read_at, r.read_sig = species, 0.0, screen.foe_name_sig(sig_frame)
    return r


class SwitchGuards(unittest.TestCase):
    def player(self, names):
        p = object.__new__(pa.Player)
        mon = types.SimpleNamespace(name="Clefable", charged=[types.SimpleNamespace(energy=50)])
        other = types.SimpleNamespace(name="Vigoroth", charged=[types.SimpleNamespace(energy=40)])
        p.team, p.active, p.t0 = [other, mon], 0, None
        p.names = names
        p.switching = (1, time.time(), np.zeros((4, 4, 3), np.int16), None, 0)
        p.switch_point, p.switch_last_tap = pa.BENCH[0], time.time() - 1.0
        p.switch_fight_s, p.switch_fight_last = 0.0, time.time()
        p._switch_fits, p.switch_retried, p.switch_wanted = [], False, None
        p.hold_taps_until = 0.0
        p.labels_say = lambda: None
        p.header_says = lambda: None
        p.taps, p.logged = [], []
        p.touch = lambda point, note: p.taps.append(note)
        p.log = lambda kind, t, **kw: p.logged.append(kind)
        return p

    def check(self, p, f, rims):
        with patch.object(pa.screen, "my_energy", return_value=None), \
                patch.object(pa.screen, "bench_strip", return_value=np.zeros((4, 4, 3), np.int16) + 20), \
                patch.object(pa.screen, "button_rim", return_value=rims):
            p.check_switch(1.0, f)

    def test_no_retap_while_the_buttons_are_gone(self):
        f = frame(200)
        names = reader("corviknight", f)
        names.labels_at = names.my_name_at = None
        p = self.player(names)
        p.switch_foe = "corviknight"
        self.check(p, f, 2.0)  # their choice of the next: both rims about 2
        self.assertEqual(p.taps, [])
        self.assertIsNotNone(p.switching)
        self.check(p, f, 40.0)  # the fight back, same one: tapped again as before
        self.assertEqual(len(p.taps), 1)

    def test_dropped_when_their_pokemon_changed(self):
        f = frame(120)
        names = reader("clodsire", f)
        names.labels_at = names.my_name_at = None
        p = self.player(names)
        p.switch_foe = "corviknight"
        self.check(p, f, 40.0)
        self.assertIsNone(p.switching)
        self.assertIn("switch_dropped", p.logged)
        self.assertEqual(p.taps, [])

    def test_tap_safe(self):
        f = frame(200)
        p = object.__new__(pa.Player)
        p.names = reader("corviknight", f)
        with patch.object(pa.screen, "button_rim", return_value=2.0):
            self.assertFalse(p.switch_tap_safe(f))  # buttons gone
        with patch.object(pa.screen, "button_rim", return_value=40.0):
            self.assertTrue(p.switch_tap_safe(f))  # up, name as read
            self.assertFalse(p.switch_tap_safe(frame(120)))  # a new name not read yet
            p._name_unknown_since = time.time() - 2.0
            self.assertTrue(p.switch_tap_safe(frame(120)))  # unreadable for 1.5 s: as before


if __name__ == "__main__":
    unittest.main()
