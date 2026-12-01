"""swap_check (pogo.engine): before a voluntary switch, stay when staying wins clearly more of the battles played to the
end. 20261128-090226 at 175 s: Clodsire on 112 of 213 HP left Tinkaton, their last, for Araquanid (90% to 5%)."""
import json
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "live"))
from engine_view import LoggedView  # noqa: E402
from pogo.battle import FAST, SWITCH  # noqa: E402
from pogo.engine import Engine  # noqa: E402
from pogo.evaluation import Evaluator  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402
from pogo.learner import QNet  # noqa: E402
from pogo.realtime import WEBSITE, RealTime  # noqa: E402

GD = GameData()
Q = QNet.load(str(ROOT / "runs" / "general-decide" / "q.npz"))
EV = Evaluator.load(ROOT / "runs" / "eval" / "eval.npz")
REC = json.loads((ROOT / "tests" / "data" / "switch_out_of_tinkaton.json").read_text())


def engine(**kw):
    return Engine(Evaluator(EV.model), GD.meta(50), q=Q, seed=3, **{**WEBSITE, "samples": 8, "judge": "turn", "horizon": 40, **kw})


class SwapCheck(unittest.TestCase):
    def test_stays_where_the_switch_loses(self):
        off = engine()
        self.assertIn(off.act(LoggedView(GD, REC["view"])), SWITCH)
        self.assertEqual((off.swap_checks, off.swap_vetoes), (0, 0))
        on = engine(swap_check=0.10, swap_check_n=16)
        self.assertNotIn(on.act(LoggedView(GD, REC["view"])), SWITCH)
        self.assertGreaterEqual(on.swap_vetoes, 1)

    def test_a_margin_no_lead_reaches_keeps_the_switch(self):
        e = engine(swap_check=1.0, swap_check_n=8)
        v = LoggedView(GD, REC["view"])
        self.assertIn(e.act(v), SWITCH)
        self.assertEqual(e.swap_vetoes, 0)
        self.assertGreaterEqual(e.swap_checks, 1)

    def test_too_few_battles_in_the_time_keeps_the_switch(self):
        e = RealTime(Evaluator(EV.model), GD.meta(50), q=Q, seed=3, cap_ms=300,
                     **{**WEBSITE, "samples": 8, "judge": "turn", "horizon": 40, "swap_check": 0.1, "swap_check_ms": 0})
        self.assertIn(e.act(LoggedView(GD, REC["view"])), SWITCH)

    def test_margin_must_be_a_share(self):
        with self.assertRaises(ValueError):
            engine(swap_check=10)


if __name__ == "__main__":
    unittest.main()
