"""Task 57: their count in a Pokemon's first seconds out (Player.foe_extra): our bar's steps miss about half their hits
then, so for EARLY_S their energy is at least EARLY_RATE of its fight time in fast moves; after that, FOE_MARGIN alone."""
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
from pogo.tracker import Foe  # noqa: E402

GD = GameData()


def player(now, foe):
    p = object.__new__(pa.Player)
    p.now = lambda: now
    p.tracker = types.SimpleNamespace(foe=foe)
    return p


class EarlyFloor(unittest.TestCase):
    def setUp(self):  # off by default until the owner turns it on; tested at the rate chosen on the recordings
        self.saved, pa.EARLY_RATE = pa.EARLY_RATE, 0.8

    def tearDown(self):
        pa.EARLY_RATE = self.saved

    def test_off_by_default_is_the_margin(self):
        pa.EARLY_RATE = 0.0
        f = self.foe(clock=20, hi=9)
        p = player(12.0, f)
        p.note_foe_entry(5.0)
        self.assertEqual(p.foe_extra(f), pa.foe_margin(f.mon.build.fast))

    def foe(self, clock, lo=0, hi=0):
        f = Foe(GD.build("crobat", ["AIR_SLASH", "CROSS_POISON", "AIR_CUTTER"]))  # Air Slash: 9 energy, 3 turns
        f.clock, f.lo, f.hi = clock, lo, hi
        return f

    def test_early_floor_over_the_margin(self):
        f = self.foe(clock=20, hi=9)  # 20 turns out: 0.8 x 20 / 3 = 5 Air Slashes, 45; counted 9
        p = player(12.0, f)
        p.note_foe_entry(5.0)
        self.assertEqual(p.foe_extra(f), 45 - 9)

    def test_margin_alone_after_early_s(self):
        f = self.foe(clock=60, hi=9)
        p = player(5.0 + pa.EARLY_S + 1, f)
        p._foe_entry = ("crobat", 5.0)
        self.assertEqual(p.foe_extra(f), pa.foe_margin(f.mon.build.fast))

    def test_margin_when_the_count_is_ahead(self):
        f = self.foe(clock=6, hi=40)  # floor 9, count 40
        p = player(8.0, f)
        p.note_foe_entry(5.0)
        self.assertEqual(p.foe_extra(f), pa.foe_margin(f.mon.build.fast))


if __name__ == "__main__":
    unittest.main()
