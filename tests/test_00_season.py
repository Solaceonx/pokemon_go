"""Season "Daydream Destinations" (2026-12-01): the thirteen changed attacks, and the Megas' third charged moves."""
import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.season import NEW, OLD  # noqa: E402  (first: it sets POGO_DATA)
from pogo.battle import Battle  # noqa: E402
from pogo.gamedata import GameData, data_folder  # noqa: E402
from pogo.learner import Learner, QNet  # noqa: E402

GD = GameData(NEW)
WAS = GameData(OLD)


class Season(unittest.TestCase):
    def test_the_suite_runs_on_the_old_season(self):
        self.assertEqual(data_folder(), OLD)

    def test_the_changed_attacks(self):
        for move, power, energy in (("ROCK_SLIDE", 70, 40), ("MUD_BOMB", 75, 50), ("HEAT_WAVE", 85, None), ("CROSS_CHOP", 60, None),
                                    ("BRUTAL_SWING", 60, None), ("SYNCHRONOISE", 65, 35), ("DIG", None, 45), ("PSYSTRIKE", None, 50),
                                    ("TRIPLE_AXEL", None, 40), ("SANDSEAR_STORM", 70, None), ("WILDBOLT_STORM", 70, None),
                                    ("BLEAKWIND_STORM", 70, None)):
            m = GD.moves[move]
            self.assertEqual((m.power if power else None, m.energy if energy else None), (power, energy), move)
            self.assertNotEqual((m.power, m.energy), (WAS.moves[move].power, WAS.moves[move].energy), move)
        self.assertEqual(GD.moves["ROCK_THROW"].energy_gain, 4)
        self.assertIn("MYSTICAL_FIRE", GD.species["clefable"]["chargedMoves"])

    def test_a_mega_has_its_own_charged_move_and_builds_with_two(self):
        self.assertIn("NIGHT_SHADE_PLUS", GD.species["sableye_mega"]["chargedMoves"])
        self.assertNotIn("GULP_MISSILE_PIKACHU", GD.species["cramorant"]["chargedMoves"])
        for league in (1500, 2500):
            for entry in GD.rankings(league)[:200]:
                if entry["speciesId"] in GD.species:
                    has = min(2, len(GD.species[entry["speciesId"]]["chargedMoves"]))  # Pyukumuku has Mirror Coat only
                    self.assertEqual(len(GD.default(entry["speciesId"], league).charged), has, entry["speciesId"])

    def test_the_trained_bot_plays_against_a_mega_and_a_one_move_species(self):
        net = QNet.load(str(NEW.parent / "runs" / "general-decide" / "q.npz"))
        mine = [GD.default(s) for s in ("vigoroth", "clefable", "melmetal")]
        theirs = [GD.default(s) for s in ("sableye_mega", "altaria", "pyukumuku")]
        for seed in range(6):
            self.assertIn(Battle(mine, theirs, Learner(q=net, seed=seed), Learner(q=net, seed=seed + 9), seed=seed).run(), (0, 1, 2, -1))


if __name__ == "__main__":
    unittest.main()
