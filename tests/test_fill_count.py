"""Task 57: our count between readings timed on the fill's own steps (Player.note_fill, Player.fill_count)."""
import importlib.util
import sys
import time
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


def player():
    p = object.__new__(pa.Player)
    p.team = [GD.build("melmetal", ["THUNDER_SHOCK", "SUPER_POWER", "DOUBLE_IRON_BASH"])]  # 9 energy a 1 s move
    p.active = 0
    p.fight_total = 0.0
    return p


class FillCount(unittest.TestCase):
    def setUp(self):
        self.saved = pa.FILL_COUNT
        pa.FILL_COUNT = True

    def tearDown(self):
        pa.FILL_COUNT = self.saved

    def test_moves_counted_from_the_step(self):
        p = player()
        now = time.time()
        p.fight_total = 10.0
        p.note_fill(20.0, now - 0.1)
        p.fight_total = 10.1
        p.note_fill(29.0, now)  # a step up: a Thunder Shock landed (at 10.0 by the clock, 0.1 s early)
        p.fight_total = 12.05  # 2.05 s on: two more ended (11.0, 12.0)
        self.assertEqual(p.fill_count(), 29.0 + 2 * 9)

    def test_without_a_step_from_the_reading(self):
        p = player()
        p.fight_total = 5.0
        p.note_fill(30.0, time.time())
        p.fight_total = 6.5  # 1.5 s: one whole move
        self.assertEqual(p.fill_count(), 39.0)

    def test_none_after_our_throw_or_when_old(self):
        p = player()
        p.note_fill(50.0, time.time() - 1.0)
        p.spent_at = time.time() - 0.5
        self.assertIsNone(p.fill_count())
        q = player()
        q.note_fill(50.0, time.time() - pa.FILL_MAX_AGE_S - 1)
        self.assertIsNone(q.fill_count())

    def test_off(self):
        p = player()
        p.note_fill(50.0, time.time())
        pa.FILL_COUNT = False
        self.assertIsNone(p.fill_count())


if __name__ == "__main__":
    unittest.main()
