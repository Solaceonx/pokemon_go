"""Importing this puts the data of the season before 2026-12-01 in use (POGO_DATA): the reference battles, the game digests and
the recorded positions in these tests are of its moves. test_00_season.py, first in the alphabet, imports it, so a whole run has
one season; tests of the new season build GameData(NEW) themselves."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEW = ROOT / "data"
OLD = ROOT / "tests" / "data" / "season_2026_10"
os.environ["POGO_DATA"] = str(OLD)
