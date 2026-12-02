"""Which stored minigame pattern a move gets (play_android.choreography): its type's, unless its own file is marked
over_type (2026-12-01: Moonblast's own, learnt on its 14 minigames, over Play Rough's fairy pattern)."""
import json
import unittest
from pathlib import Path

from tests.test_throw_commit import NS, player  # noqa: F401  (loads play_android with the cv2 stub)
import play_android as pa  # noqa: E402

FOLDER = Path(__file__).resolve().parent.parent / "data" / "minigame" / "android"


def icons(name):
    return [tuple(x) for x in json.loads((FOLDER / name).read_text(encoding="utf-8"))["icons"]]


class ChoreographyOrder(unittest.TestCase):
    def test_moonblast_marked_off_keeps_the_types(self):
        # its own was tried and did worse in training (3 of 10 Excellent): over_type false
        self.assertEqual(pa.choreography("MOONBLAST", "fairy"), icons("type_fairy.json"))

    def test_play_rough_keeps_the_types(self):
        self.assertEqual(pa.choreography("PLAY_ROUGH", "fairy"), icons("type_fairy.json"))

    def test_an_own_file_not_marked_comes_after_the_type(self):
        self.assertEqual(pa.choreography("DOUBLE_IRON_BASH", "steel"), icons("type_steel.json"))


if __name__ == "__main__":
    unittest.main()
