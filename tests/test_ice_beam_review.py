import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/live'))
import play_android as pa
import battle_review as br
from engine_view import LoggedView
from pogo.agents import Masher
from pogo.battle import Battle, CHARGED, CHARGED_TURNS, DRAW
from pogo.engine import imagine
from pogo.gamedata import GameData
from pogo.learner import Learner, QNet

GD = GameData()
RECORD = json.loads((ROOT / 'tests/data/ice_beam_shield.json').read_text())
Q = QNet.load(ROOT / 'runs/general-decide/q.npz')

class IceBeam(unittest.TestCase):
    def test_live_default_uses_probability_evidence_and_shields(self):
        before = copy.deepcopy(RECORD)
        settings = pa.engine_settings(pa.LIVE_ENGINE)
        self.assertTrue(settings['shield_evidence'])
        for seed in range(12):
            v = LoggedView(GD, RECORD['view'])
            self.assertFalse(Learner(q=Q, margin=.02, seed=seed).shield(v, RECORD['foe_hi']))
            self.assertTrue(Learner(q=Q, margin=.02, seed=seed, shield_evidence=settings['shield_evidence']).shield(v, RECORD['foe_hi']))
        self.assertEqual(RECORD, before)

    def test_speculative_or_nonlethal_move_does_not_trigger_reconsideration(self):
        for confirmed, hp in ((False, 73), (True, 202)):
            rec = copy.deepcopy(RECORD['view'])
            rec['me']['team'][rec['me']['active']]['hp'] = hp
            if not confirmed:
                rec['foe_move_odds'] = [(m, min(p, .99)) for m, p in rec['foe_move_odds']]
            v = LoggedView(GD, rec)
            old = Learner(q=Q, margin=.02, seed=17).shield(v, 100)
            new = Learner(q=Q, margin=.02, seed=17, shield_evidence=True)
            self.assertEqual(new.shield(v, 100), old)
            self.assertFalse(new.last_shield_evidence)

    def test_forced_training_choice_is_not_overridden(self):
        a = Learner(q=Q, shield_evidence=True)
        a.force('shield', 0)
        self.assertFalse(a.shield(LoggedView(GD, RECORD['view']), 100))
        self.assertFalse(a.last_shield_evidence)

    def test_existing_shield_is_preserved(self):
        a = Learner(q=Q, shield_evidence=True)
        with patch.object(a, '_decide', return_value=1), patch.object(a, 'clone', side_effect=AssertionError('unneeded retry')):
            self.assertTrue(a.shield(LoggedView(GD, RECORD['view']), 100))

    def test_exact_simulator_positions_keep_the_old_policy(self):
        team = [GD.default(s) for s in ('clodsire', 'araquanid', 'snorlax')]
        battle = Battle(team, team, Masher(), Masher())
        for hp in (1, 30, 73, 150):
            for energy in (35, 55, 100):
                battle.sides[0].mon.hp = hp
                v = battle.views[0]
                for seed in range(4):
                    old = Learner(q=Q, seed=seed).shield(v, energy)
                    new = Learner(q=Q, seed=seed, shield_evidence=True).shield(v, energy)
                    self.assertEqual(old, new)

class Reviews(unittest.TestCase):
    def test_replacement_and_elapsed_charge_use_battle_rules(self):
        class Last(Masher):
            def replace(self, view): return view.me.bench()[-1]
        team = [GD.default(s) for s in ('clodsire', 'araquanid', 'snorlax')]
        b = Battle(team, team, Last(), Last(), switch_wait=(40, 40))
        b.sides[0].mon.hp = 0
        br.settle_shield(b)
        self.assertEqual(b.sides[0].active, 2)
        self.assertEqual(b.turn, 1 + CHARGED_TURNS)
        self.assertEqual(b.sides[0].switch_wait, max(0, 40 - 1 - CHARGED_TURNS))

    def test_double_knockout_is_draw(self):
        b = Battle([GD.default('clodsire')], [GD.default('azumarill')], Masher(), Masher())
        for side in b.sides: side.mon.hp = 0
        br.settle_shield(b)
        self.assertEqual(b.winner, DRAW)

    def test_later_moveset_reordering_preserves_chosen_move(self):
        br._w.update(gd=GD, LoggedView=LoggedView, pool=GD.meta(50), q=Q)
        v = LoggedView(GD, RECORD['view']); f = v.foe.build
        changed = GD.build('azumarill', [f.fast.id, 'PLAY_ROUGH', 'ICE_BEAM'], level=f.level, ivs=f.ivs)
        observed = []
        def capture(*args, **kw):
            b = imagine(*args, **kw)
            observed.append(b.agents[1].action)
            b.winner = 1
            return b
        with patch('pogo.engine.imagine', side_effect=capture):
            br._playout((RECORD['view'], 'theirs', 'throw', CHARGED[0], {}, 1, None, {'azumarill': changed}))
        self.assertEqual(observed, [CHARGED[1]])
