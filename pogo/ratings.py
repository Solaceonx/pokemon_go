"""Conservative simulation-regret intervals, not calibrated human skill ratings."""
import math


def regret_summary(outcomes, chosen, alpha=.05):
    """Simultaneous paired Hoeffding bounds across the considered alternatives.

    Outcomes are independent seeded continuations in [0,1], paired by seed.
    The bound covers Monte Carlo sampling, not model or reconstructed-state error.
    Selecting the best alternative on these samples does not invalidate the bound.
    """
    if not 0 < alpha < 1 or chosen not in outcomes:
        raise ValueError('invalid confidence or chosen option')
    n = len(outcomes[chosen])
    if not n or any(len(v) != n for v in outcomes.values()):
        raise ValueError('nonempty equally sized paired outcomes required')
    if any(not math.isfinite(x) or not 0 <= x <= 1 for v in outcomes.values() for x in v):
        raise ValueError('outcomes must be finite scores in [0,1]')
    alternatives = [k for k in outcomes if k != chosen]
    if not alternatives:
        return dict(point=0., low=0., high=0., confidence=1-alpha, samples=n)
    diffs = [sum(a-b for a,b in zip(outcomes[k],outcomes[chosen]))/n for k in alternatives]
    radius = math.sqrt(2 * math.log(2*len(alternatives)/alpha)/n)
    return dict(point=100*max(0., max(diffs)), low=100*max(0.,max(diffs)-radius),
                high=100*min(1.,max(0.,max(diffs)+radius)), confidence=1-alpha, samples=n)
