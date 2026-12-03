"""minigame_on: other types' minigames are recognised by their icons only in the wait after our own paid tap (any_type)
and with two icons or more; Normal's as before (scripts/live/play_android.py; 2026-12-03, an unswiped Double Iron Bash)."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "live"))
_stub = "cv2" not in sys.modules and importlib.util.find_spec("cv2") is None
if _stub:
    sys.modules["cv2"] = types.ModuleType("cv2")
try:
    import play_android as pa  # noqa: E402
finally:
    if _stub:
        del sys.modules["cv2"]

STEEL = types.SimpleNamespace(type="steel", id="DOUBLE_IRON_BASH")
NORMAL = types.SimpleNamespace(type="normal", id="BODY_SLAM")
HIDDEN = {"left": {"present": False}, "right": {"present": False}}
SHOWN = {"left": {"present": True}, "right": {"present": False}}


class MinigameAnyType(unittest.TestCase):
    def on(self, move, icons, buttons=HIDDEN, **kw):
        with patch.object(pa.screen, "buttons", return_value=buttons), \
                patch.object(pa, "find_icons", return_value=[(0.5, 0.5)] * icons), \
                patch.object(pa, "icon_colour", return_value=None), patch.object(pa, "icon_zone", return_value=None):
            return pa.minigame_on(None, move, **kw)

    def test_other_types_only_after_our_paid_tap(self):
        self.assertFalse(self.on(STEEL, 4))
        self.assertTrue(self.on(STEEL, 4, any_type=True))

    def test_other_types_need_two_icons(self):
        self.assertFalse(self.on(STEEL, 1, any_type=True))
        self.assertTrue(self.on(STEEL, 2, any_type=True))

    def test_normal_as_before(self):
        self.assertTrue(self.on(NORMAL, 1))

    def test_never_with_the_buttons_up(self):
        self.assertFalse(self.on(STEEL, 4, buttons=SHOWN, any_type=True))
        self.assertFalse(self.on(NORMAL, 4, buttons=SHOWN))


if __name__ == "__main__":
    unittest.main()
