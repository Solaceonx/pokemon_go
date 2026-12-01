"""Experimental uncertainty inputs. Models stay separate from shipped weights."""
from .learner import Learner
from .realtime import RealTime

N_UNCERTAIN = 8

def uncertainty_features(view):
    odds = getattr(view, 'foe_energy_odds', None)
    if odds:
        total = sum(odds.values()) or 1
        low, high = min(odds), max(odds)
        mean = sum(e*p for e,p in odds.items())/total
    else:
        low = high = mean = view.foe.energy
    moves = dict((m.id,p) for m,p in getattr(view, 'foe_move_odds', []))
    confirmed = [float(moves.get(m.id, 0) >= 1) for m in view.foe.build.charged[:2]]
    confirmed += [0] * (2-len(confirmed))
    return [low/100, high/100, mean/100, (high-low)/100,
            *confirmed, float(bool(odds)), float(bool(moves))]

class UncertainLearner(Learner):
    pass

class UncertainEngine(RealTime, UncertainLearner):
    pass
