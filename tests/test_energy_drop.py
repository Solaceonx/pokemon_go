"""A reading of our energy well under the last one, with no throw of ours since, is not taken (Player.read_energy).
2026-12-05, 104541 (Bryan's account): Melmetal read 72 at 125.6 s and 40.8 at 130.0, was believed on 41, threw one
Double Iron Bash and fast-moved 11 s with about 74 in hand until Clodsire's Earthquake knocked it out."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "live"))
_stub = "cv2" not in sys.modules and importlib.util.find_spec("cv2") is None
if _stub:
    sys.modules["cv2"] = types.ModuleType("cv2")
try:
    import play_android as pa  # noqa: E402
finally:
    if _stub:
        del sys.modules["cv2"]
from pogo.gamedata import GameData  # noqa: E402

GD = GameData()
MELMETAL = GD.build("melmetal", ["THUNDER_SHOCK", "SUPER_POWER", "DOUBLE_IRON_BASH"])


def player():
    p = object.__new__(pa.Player)
    p.logged = []
    p.log = lambda kind, t, **kw: p.logged.append((kind, kw))
    p.team, p.active = [MELMETAL, GD.default("clefable"), GD.default("vigoroth")], 0
    p.energy_read = p._energy_raw = None
    p.reading_base, p.reading_new_at, p.last_reading_t = 0.0, 0.0, 0.0
    p.t0 = 1000.0
    p.names_blocked_until = 0.0
    p._names_raw = p.names_seen = None
    p.switching = None
    p.active_changed_at = -10.0
    p.now = lambda: 0.0
    return p


class EnergyDrop(unittest.TestCase):
    def setUp(self):
        self.saved = {n: getattr(pa.screen, n) for n in ("my_energy", "my_energy_one", "button_labels", "button_rim")}
        self.value = None
        pa.screen.my_energy = lambda rgb, costs: self.value
        pa.screen.my_energy_one = lambda rgb, costs: None
        pa.screen.button_labels = lambda rgb: [None, None]
        pa.screen.button_rim = lambda rgb, k: 20

    def tearDown(self):
        for n, f in self.saved.items():
            setattr(pa.screen, n, f)

    def read(self, p, e, when):
        """Two frames 0.1 s apart reading e (a reading is taken when two frames agree)."""
        self.value = e
        p.read_energy(None, when - 0.1)
        p.read_energy(None, when)

    def test_drop_with_no_throw_is_not_taken(self):
        p = player()
        self.read(p, 72.1, 1125.6)
        self.read(p, 40.8, 1130.0)
        self.assertEqual(p.energy_read[0], 72.1)
        self.assertIn("energy_drop_ignored", [k for k, _ in p.logged])

    def test_drop_after_our_throw_is_taken(self):
        p = player()
        self.read(p, 72.1, 1125.6)
        p.spent_at = 1126.0  # Double Iron Bash thrown
        self.read(p, 40.8, 1130.0)
        self.assertEqual(p.energy_read[0], 40.8)

    def test_drop_still_read_later_is_taken(self):
        p = player()
        self.read(p, 72.1, 1125.6)
        self.read(p, 40.8, 1125.6 + pa.ENERGY_DROP_S + 0.5)  # the earlier reading may have been the wrong one
        self.assertEqual(p.energy_read[0], 40.8)

    def test_small_drop_and_rises_are_taken(self):
        p = player()
        self.read(p, 72.1, 1125.6)
        self.read(p, 66.0, 1126.2)  # within the tolerance of a reading
        self.assertEqual(p.energy_read[0], 66.0)
        self.read(p, 81.0, 1127.0)
        self.assertEqual(p.energy_read[0], 81.0)

    def test_rise_faster_than_fast_moves_is_not_taken(self):
        p = player()  # Melmetal: Thunder Shock, 9 energy in 1 s
        self.read(p, 20.0, 1125.6)
        self.read(p, 70.0, 1126.6)  # 50 in a second: at most two moves (18) and a reading's few points
        self.assertEqual(p.energy_read[0], 20.0)
        self.assertIn("energy_rise_ignored", [k for k, _ in p.logged])

    def test_rise_at_fast_move_pace_is_taken(self):
        p = player()
        self.read(p, 20.0, 1125.6)
        self.read(p, 38.0, 1127.6)  # two Thunder Shocks in 2 s
        self.assertEqual(p.energy_read[0], 38.0)

    def test_off_takes_every_reading(self):
        p = player()
        saved, pa.ENERGY_DROP_S = pa.ENERGY_DROP_S, 0.0
        try:
            self.read(p, 72.1, 1125.6)
            self.read(p, 40.8, 1130.0)
            self.assertEqual(p.energy_read[0], 40.8)
        finally:
            pa.ENERGY_DROP_S = saved


if __name__ == "__main__":
    unittest.main()
