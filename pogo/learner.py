"""A player that learns its key decisions by playing.

The Learner is a Planner whose judgement calls come from small neural
networks instead of hand-written rules:

    shield   shield the incoming charged move, or not
    throw    with a charged move ready: hold, throw the first, or throw the second
    swap     at a new matchup with the switch ready: stay, or bring in a bench Pokémon
    mid_swap in an ongoing matchup, near their charged move: stay, or bring in either bench Pokémon
    replace  which Pokémon to send in after a faint

Everything mechanical (legal moves, finishing with a fast move, the sacrifice
rules) stays as in the Planner. The networks see the situation as numbers such
as health, energy, damage and matchup outlook, never Pokémon names, so one
policy serves any team. They also see what the Planner would do, so they begin
as a copy of it and learn where to depart from it.

Training is in two stages: imitate the Planner, then improve by self-play
(policy gradient). scripts/selfplay.py runs both unattended.
"""
from __future__ import annotations

from pathlib import Path
import math

import numpy as np

from .agents import Planner, _matchup_table, disguised, duel, fasts_to_wait
from .battle import CHARGED, ENERGY_CAP, FAST, MAX_TURNS, SWITCH, SWITCH_TURNS, View, damage
from .people_shield import cached as people

# Decisions judged option by option. For a throw: hold for one more fast move, throw the first
# charged move, throw the second, hold for four fast moves, hold for ten.
# A swap: stay, or bring in the first or second of the other two. A replacement: the first or second of them.
Q_HEADS = {"shield": 2, "throw": 5, "swap": 3, "replace": 2, "mid_swap": 3}
HOLDS = {0: 1, 3: 4, 4: 10}  # throw options that mean "only fast moves for this many turns"

HEADS = {"shield": 2, "throw": 3, "swap": 3, "replace": 2}
N_SITUATION = 42
N_FEATURES = N_SITUATION + 3  # plus which option the Planner would pick
N_KNOWN = 12  # optional extra inputs ("wide" models): their Pokémon seen off the field; see known_foes()
N_FORMS = 6  # optional extra inputs ("forms" models): the form-changing state of both Pokémon in play; see form_state()


def describe(agent: Learner, view: View, foe_energy: int | None = None) -> list[float]:
    """The situation as the player sees it, as a fixed list of numbers."""
    me, mon, foe = view.me, view.me.mon, view.foe
    fast, foe_fast = mon.build.fast, foe.build.fast
    hp, foe_hp = max(mon.hp, 1), max(foe.hp, 1)
    their_energy = foe.energy if foe_energy is None else foe_energy
    x = [
        max(mon.hp, 0) / mon.build.hp, mon.energy / ENERGY_CAP, mon.atk_stage / 4, mon.def_stage / 4,
        me.shields / 2, me.switch_wait / SWITCH_TURNS, me.left() / 3,
        max(foe.hp, 0) / foe.build.hp, their_energy / ENERGY_CAP, foe.atk_stage / 4, foe.def_stage / 4,
        view.foe_shields / 2, view.foe_switch_wait / SWITCH_TURNS, view.foe_left / 3,
        (view.foe_left - sum(m.hp > 0 for m in view.foe_shown)) / 2,
        view.turn / MAX_TURNS,
        # the pace of the fight: share of current health lost per ten turns, and energy per turn
        min(10 * damage(mon, fast, foe) / fast.turns / foe_hp, 3.0),
        min(10 * damage(foe, foe_fast, mon) / foe_fast.turns / hp, 3.0),
        fast.energy_gain / fast.turns / 10, foe_fast.energy_gain / foe_fast.turns / 10,
        fasts_to_wait(fast.turns, foe_fast.turns, view.foe_busy) / 4,
    ]
    for user, target, target_hp, energy in ((mon, foe, foe_hp, mon.energy), (foe, mon, hp, their_energy)):
        for k in range(2):
            if k < len(user.build.charged):
                move = user.build.charged[k]
                x += [min(damage(user, move, target) / target_hp, 2.0), move.energy / ENERGY_CAP, float(energy >= move.energy)]
            else:
                x += [0.0, 1.0, 0.0]
    x.append(agent.outlook(view, me.active))
    for j in range(3):
        if j == me.active:
            continue
        if j < len(me.team) and me.team[j].hp > 0:
            m = me.team[j]
            x += [1.0, m.hp / m.build.hp, m.energy / ENERGY_CAP, agent.outlook(view, j)]
        else:
            x += [0.0, 0.0, 0.0, 0.0]
    return x


def form_state(view: View) -> list[float]:
    """For our Pokémon in play, then theirs: in a form other than its starting one (Aegislash Blade, Busted Mimikyu,
    Hangry Morpeko, a Gulping or Gorging Cramorant); a disguise still up (Mimikyu: the next charged move does 1
    damage); a catch in its mouth (Cramorant: a charged move hitting it spits Gulp Missile back). Zeros for every
    Pokémon that does not change form, so examples from before these inputs existed are exact with zeros added."""
    x = []
    for mon in (view.me.mon, view.foe):
        build = mon.build
        rule = build.rule or {}
        x += [float(build.forms is not None and build.species_id != build.home),
              float(rule.get("effect") == "protect"),
              float(build.gulp is not None)]
    return x


def known_foes(view: View) -> list[float]:
    """Their Pokémon seen but not in play, up to two in the order they were seen: whether it is still up, its
    health and energy, and the saved one-on-one (data/matchups.json) of each of ours against it: the one in play
    first, then the other two in team order (as describe() orders them). Zeros where there is none."""
    me, table = view.me, _matchup_table()
    ours = [me.active] + [j for j in range(3) if j != me.active]
    others = [m for m in view.foe_shown if m is not view.foe][:2]
    x = []
    for k in range(2):
        if k >= len(others):
            x += [0.0] * 6
            continue
        foe = others[k]
        up = foe.hp > 0
        x += [float(up), max(foe.hp, 0) / foe.build.hp, foe.energy / ENERGY_CAP]
        for j in ours:
            mine = me.team[j] if j < len(me.team) else None
            fits = up and mine is not None and mine.hp > 0
            x.append(table.get(mine.build.species_id, {}).get(foe.build.species_id, 0.0) if fits else 0.0)
    return x


class Policy:
    """One small network per decision: inputs -> 32 hidden units -> a probability for each option."""

    def __init__(self, params: dict[str, list[np.ndarray]] | None = None, hidden: int = 32, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.params = params or {
            head: [rng.normal(0, np.sqrt(2 / N_FEATURES), (N_FEATURES, hidden)), np.zeros(hidden),
                   rng.normal(0, 0.01, (hidden, n)), np.zeros(n)]
            for head, n in HEADS.items()
        }
        self._adam = {head: [[np.zeros_like(p) for p in ps], [np.zeros_like(p) for p in ps], 0]
                      for head, ps in self.params.items()}

    def probabilities(self, head: str, x: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Option probabilities for each row (illegal options get zero), and the hidden layer for training."""
        w1, b1, w2, b2 = self.params[head]
        h = np.maximum(x @ w1 + b1, 0.0)
        z = np.where(mask, h @ w2 + b2, -1e9)
        z = z - z.max(axis=-1, keepdims=True)
        p = np.exp(z)
        return p / p.sum(axis=-1, keepdims=True), h

    def choose(self, head: str, x: list[float], mask: tuple, rng, greedy: bool = False) -> int:
        p, _ = self.probabilities(head, np.asarray(x)[None, :], np.asarray(mask)[None, :])
        if greedy:
            return int(p[0].argmax())
        return min(int(np.searchsorted(np.cumsum(p[0]), rng.random())), len(p[0]) - 1)

    def step(self, head: str, x: np.ndarray, mask: np.ndarray, action: np.ndarray, weight: np.ndarray,
             rate: float, entropy_bonus: float = 0.0) -> float:
        """One Adam step that raises the log-probability of each chosen action in proportion to its weight.

        With all weights 1 this is imitation. With weight = result minus what was
        expected, it is the policy-gradient update. Returns the mean entropy.
        """
        p, h = self.probabilities(head, x, mask)
        n = len(x)
        onehot = np.zeros_like(p)
        onehot[np.arange(n), action] = 1.0
        logp = np.log(np.clip(p, 1e-12, 1.0))
        entropy = -(p * logp).sum(axis=1)
        dz = weight[:, None] * (p - onehot) + entropy_bonus * p * (logp + entropy[:, None])
        dz = np.where(mask, dz, 0.0) / n
        w1, b1, w2, b2 = self.params[head]
        dh = (dz @ w2.T) * (h > 0)
        grads = [x.T @ dh, dh.sum(axis=0), h.T @ dz, dz.sum(axis=0)]
        m, v, t = self._adam[head]
        t += 1
        self._adam[head][2] = t
        for k, g in enumerate(grads):
            m[k] = 0.9 * m[k] + 0.1 * g
            v[k] = 0.999 * v[k] + 0.001 * g * g
            self.params[head][k] = self.params[head][k] - rate * (m[k] / (1 - 0.9 ** t)) / (np.sqrt(v[k] / (1 - 0.999 ** t)) + 1e-8)
        return float(entropy.mean())

    def copy(self) -> Policy:
        return Policy({head: [p.copy() for p in ps] for head, ps in self.params.items()})

    def save(self, path: Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, **{f"{head}.{k}": p for head, ps in self.params.items() for k, p in enumerate(ps)})

    @classmethod
    def load(cls, path: Path) -> Policy:
        data = np.load(path)
        return cls({head: [data[f"{head}.{k}"] for k in range(4)] for head in HEADS})


class QNet:
    """For each option at a decision, the estimated chance of winning the battle after choosing it.

    Trained on played-out examples: the same position continued once for each option.
    """

    def __init__(self, params: dict[str, list[np.ndarray]] | None = None, hidden: int = 48, seed: int = 0,
                 inputs: int = N_FEATURES):
        rng = np.random.default_rng(seed)
        self.params = params or {
            head: [rng.normal(0, np.sqrt(2 / inputs), (inputs, hidden)), np.zeros(hidden),
                   rng.normal(0, 0.01, (hidden, n)), np.zeros(n)]
            for head, n in Q_HEADS.items()
        }

    @property
    def _extra(self) -> int:
        return max(ps[0].shape[0] for ps in self.params.values()) - N_FEATURES

    @property
    def wide(self) -> bool:
        """Whether the networks also take known_foes() as input (after the usual inputs)."""
        return self._extra in (N_KNOWN, N_KNOWN + N_FORMS)

    @property
    def forms(self) -> bool:
        """Whether the networks also take form_state() as input (last)."""
        return self._extra in (N_FORMS, N_KNOWN + N_FORMS)

    def widened(self, inputs: int) -> QNet:
        """A copy reading `inputs` inputs, the new ones (added at the end) with zero weight: it plays exactly as this
        one, as a starting pilot for a run with more inputs."""
        out = {}
        for head, (w1, b1, w2, b2) in self.params.items():
            out[head] = [np.vstack([w1, np.zeros((inputs - w1.shape[0], w1.shape[1]))]), b1, w2, b2]
        return QNet(out)

    def values(self, head: str, x) -> np.ndarray:
        w1, b1, w2, b2 = self.params[head]
        h = np.maximum(np.asarray(x) @ w1 + b1, 0.0)
        return 1.0 / (1.0 + np.exp(-(h @ w2 + b2)))

    def fit(self, head: str, x: np.ndarray, y: np.ndarray, epochs: int = 40, batch: int = 256,
            rate: float = 2e-3, decay: float = 1e-4, seed: int = 0) -> None:
        """y holds the result of each played-out option (1 win, 0 loss, 0.5 draw), NaN where an option was not tried."""
        rng = np.random.default_rng(seed)
        known = ~np.isnan(y)
        target = np.where(known, y, 0.0)
        params = self.params[head]
        m, v, t = [np.zeros_like(p) for p in params], [np.zeros_like(p) for p in params], 0
        for _ in range(epochs):
            order = rng.permutation(len(x))
            for start in range(0, len(x), batch):
                rows = order[start:start + batch]
                w1, b1, w2, b2 = params
                h = np.maximum(x[rows] @ w1 + b1, 0.0)
                out = 1.0 / (1.0 + np.exp(-(h @ w2 + b2)))
                dz = (out - target[rows]) * known[rows] / max(known[rows].sum(), 1)
                dh = (dz @ w2.T) * (h > 0)
                grads = [x[rows].T @ dh + decay * w1, dh.sum(axis=0), h.T @ dz + decay * w2, dz.sum(axis=0)]
                t += 1
                for k, g in enumerate(grads):
                    m[k] = 0.9 * m[k] + 0.1 * g
                    v[k] = 0.999 * v[k] + 0.001 * g * g
                    params[k] = params[k] - rate * (m[k] / (1 - 0.9 ** t)) / (np.sqrt(v[k] / (1 - 0.999 ** t)) + 1e-8)

    def save(self, path: Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, **{f"{head}.{k}": p for head, ps in self.params.items() for k, p in enumerate(ps)})

    @classmethod
    def load(cls, path: Path) -> QNet:
        data = np.load(path)
        return cls({head: [data[f"{head}.{k}"] for k in range(4)] for head in Q_HEADS if f"{head}.0" in data})


class Learner(Planner):
    """A Planner whose shield, charged-move, swap and replacement choices come from a Policy.

    With no policy it plays exactly as the Planner; give it a log list and it
    records every such decision as (head, features, legal options, choice),
    which is the data for imitation and for learning from results.
    """

    def __init__(self, policy: Policy | None = None, log: list | None = None, greedy: bool = False,
                 q: QNet | None = None, margin: float = 0.03, mid_swap: bool = True, wide: bool | None = None,
                 forms: bool | None = None, respect_hold: bool = False, respect_timing: bool = False,
                 shield_margin: float | None = None, shield_toward: bool = False, shield_evidence: bool = False, shield_uncertain: bool = False,
                 shield_nonlethal_odds: bool = False,
                 people_shield: str | None = None, people_add: float | None = None, ko_wait: bool = False,
                 finish_safe: bool = False, bait_mix: float | None = None,
                 shield_two: float | None = None, shield_one: float | None = None,
                 **settings):
        super().__init__(**settings)
        for name, value in (("shield_two", shield_two), ("shield_one", shield_one), ("bait_mix", bait_mix)):
            if value is not None and (not math.isfinite(value) or value < 0 or (name == "bait_mix" and value > 1)):
                raise ValueError(f"invalid {name}: {value}")
        self.finish_safe, self.bait_mix = finish_safe, bait_mix
        self.shield_two, self.shield_one = shield_two, shield_one
        self.bait_opportunities = self.baits_thrown = 0
        if bait_mix is not None:
            from .lab.mixed import private_rng
            self._mix_rng = private_rng(self.rng)
        # Shield calls copied from good players (pogo.people_shield, task 46's creator records): the path to its
        # fitted network; None keeps the shield head. With people_add, the shield head still decides and a shield is
        # added where players shield at least this often
        self.people = people(people_shield) if people_shield else None
        self.people_add = people_add
        # With their shields down: a charged move that does not knock out is not thrown when another knocks out
        # sooner, counting the fast moves to pay for it against those needed to finish after the throw (2026-11-22,
        # the live views of 2026-11-09: Night Slash into Morpeko with Play Rough one fast move from a knock-out)
        self.ko_wait = ko_wait
        # The owner: farm right up until they have a move. True: when the rulebook is still farming towards that
        # moment (Planner._hold_plan), the networks may not throw early.
        self.respect_hold = respect_hold
        # The owner: time throws to the end of their fast move, and throw before their last hit lands. True: the
        # networks may not throw on a turn that gives free turns when waiting is safe, nor hold when about to faint.
        self.respect_timing = respect_timing
        self.forms = (q is not None and q.forms) if forms is None else forms  # form_state() inputs (decide.py --forms)
        # Also describe their Pokémon seen off the field (known_foes): on for models trained that way, or when
        # logging examples for one (decide.py --wide).
        self.wide = (q is not None and q.wide) if wide is None else wide
        self.policy = policy
        self.log = log
        self.greedy = greedy
        self.q = q  # with a QNet, shields and throws go to the option it rates best
        self.margin = margin  # ... but only when that beats the Planner's pick by this much
        self.shield_margin = margin if shield_margin is None else shield_margin
        self.shield_evidence = shield_evidence
        self.shield_uncertain = shield_uncertain
        self.shield_nonlethal_odds = shield_nonlethal_odds
        self.last_shield_evidence = False
        self.shield_toward = shield_toward  # the shield head may add a shield, but never overrule one
        self.mid_swap = mid_swap
        self.departed = 0  # how often it overruled the Planner
        self.departures: dict = {}  # (decision, Planner's pick, its pick) -> count
        self.forced: dict = {}  # decision -> the choice it must make next time, for trying options out
        self._hold = 0  # turns for which it must only use fast moves
        self._outlooks: dict = {}

    def clone(self) -> Learner:
        twin = super().clone()
        twin.log, twin.forced = None, dict(self.forced)
        if self.bait_mix is not None:
            from .lab.mixed import private_rng
            twin._mix_rng = private_rng(self.rng)
            twin._mix_rng.setstate(self._mix_rng.getstate())
        return twin

    def _head_margin(self, head: str, view: View) -> float:
        if head != "shield":
            return self.margin
        margin = self.shield_two if view.me.shields == 2 else self.shield_one if view.me.shields == 1 else None
        return self.shield_margin if margin is None else margin

    def force(self, head: str, option: int) -> None:
        """Make its next decision of this kind come out as the given option (numbered as in Q_HEADS)."""
        if head == "throw" and option in HOLDS:
            self.forced[head], self._hold = 0, HOLDS[option] - 1
        else:
            self.forced[head] = option

    def outlook(self, view: View, slot: int) -> float:
        """The one-on-one outlook for a team slot, refreshed when health or shields change noticeably."""
        me, mon, foe = view.me, view.me.team[slot], view.foe
        key = (slot, foe.build.uid, me.shields, view.foe_shields, 4 * mon.hp // mon.build.hp, 4 * foe.hp // foe.build.hp)
        if key not in self._outlooks:
            self._outlooks[key] = duel(mon, foe, me.shields, view.foe_shields, coming_in=slot != me.active)
        return self._outlooks[key]

    def decision_features(self, view, advice, foe_energy=None):
        x = describe(self, view, foe_energy) + [float(advice == k) for k in range(3)]
        if self.wide:
            x += known_foes(view)
        if self.forms:
            x += form_state(view)
        # Experimental tracked-state models also appear in search continuation pilots.
        if self.q is not None and self.q._extra == 8:
            from .uncertain import uncertainty_features
            x += uncertainty_features(view)
        return x

    def _decide(self, head: str, view: View, mask: tuple, planner_choice, foe_energy: int | None = None) -> int:
        # The Planner's own pick is one of the inputs, so the networks start out able to copy
        # it exactly and training only has to learn when to do something else.
        if head in self.forced:
            return self.forced.pop(head)
        advice = planner_choice()
        if self.policy is None and self.q is None and self.log is None:
            return advice
        x = self.decision_features(view, advice, foe_energy)
        if self.q is not None and head in self.q.params:
            v = self.q.values(head, x[:self.q.params[head][0].shape[0]])  # an older, narrower model reads the first part
            if head == "throw":  # holding is worth whatever the best length of hold is worth
                v = [max(v[0], v[3], v[4]), v[1], v[2]]
            best = max((k for k in range(len(mask)) if mask[k]), key=lambda k: v[k])
            margin = self._head_margin(head, view)
            choice = best if v[best] - v[advice] > margin else advice
            if head == "shield" and self.shield_toward and advice:
                choice = advice
            if choice != advice:
                self.departed += 1
                self.departures[head, advice, choice] = self.departures.get((head, advice, choice), 0) + 1
        elif self.policy is None or head not in self.policy.params:
            choice = advice
        else:
            choice = self.policy.choose(head, x, mask, self.rng, self.greedy)
        if self.log is not None:
            self.log.append((head, x, mask, choice))
        return choice

    def shield(self, view: View, foe_energy: int) -> bool:
        self.last_shield_evidence = False
        if view.me.left() == 1:  # never part of the networks' training: the rulebook decides (Planner.last_always)
            return True if self.last_always else bool(Planner.shield(self, view, foe_energy))
        if self.people is not None and self.people_add is None:
            return self.people(view)
        if self.people is not None and self.people.probability(view) >= self.people_add:
            return True
        forced = "shield" in self.forced
        choice = bool(self._decide("shield", view, (True, True),
                                  lambda: int(Planner.shield(self, view, foe_energy)), foe_energy))
        if (not forced and self.shield_evidence and self.shield_uncertain and not self.odds
                and self.shields == "lookahead" and self._shield_last_active(view, foe_energy)):
            self.last_shield_evidence = True
            return True
        if (choice and not forced and self.shield_nonlethal_odds and not self.odds
                and self.shields == "lookahead" and view.me.shields == 2
                and getattr(view, "foe_energy_odds", None)):
            energy_odds = view.foe_energy_odds
            ceiling = max(foe_energy, max(energy_odds))
            threats = [move for move, probability in getattr(view, "foe_move_odds", ())
                       if probability > 0 and move.energy <= ceiling]
            if threats and all(damage(view.foe, move, view.me.mon) < view.me.mon.hp for move in threats):
                evidence = self.clone()
                evidence.odds = True
                if not evidence.shield(view, foe_energy) or not evidence._shield_at_lower_energy(
                        view, foe_energy, threats, energy_odds):
                    self.last_shield_evidence = True
                    return False
        if (not choice and not forced and self.shield_evidence and not self.odds
                and self.shields == "lookahead" and view.me.shields > 0
                and getattr(view, "foe_energy_odds", None)
                and any(move.energy <= foe_energy and self._shield_risk(view, move, p)
                        for move, p in getattr(view, "foe_move_odds", []))):
            # Reconsider a refusal with evidence the narrow network does not see.
            # Retain existing shields. The opt-in uncertain path lets the weighted policy
            # evaluate lethal moves outside the guessed pair, rather than treating guesses as fact.
            # A private clone keeps this second opinion out of concurrent searches.
            evidence = self.clone()
            evidence.shield_evidence, evidence.odds = False, True
            self.last_shield_evidence = bool(evidence.shield(view, foe_energy))
            if not self.last_shield_evidence and self.shield_uncertain:
                self.last_shield_evidence = (evidence._shield_energy_average(view) > 0
                                             or evidence._shield_confirmed_ko_risk(view, foe_energy))
            return self.last_shield_evidence
        return choice

    def _shield_last_active(self, view: View, foe_energy: int) -> bool:
        """Value the two shields on the last active Pokémon that can fight."""
        me, foe = view.me, view.foe
        if me.shields != 2 or me.mon.hp <= 1 or view.foe_left != 1 or sum(m.hp > 0 for m in view.foe_shown) != 1:
            return False
        if not getattr(view, "foe_energy_odds", None):
            return False
        for slot in me.bench():
            mon = me.team[slot]
            if (mon.hp > 2 * damage(foe, foe.build.fast, mon)
                    or any(mon.energy >= move.energy for move in mon.build.charged)):
                return False

        weighted_gain = total = 0.
        for move, weight in self._shield_move_weights(view):
            if weight <= 0 or move.energy > foe_energy:
                continue
            hit, opponent = self._hit_state(view, move, False)
            shielded, shielded_opponent = self._hit_state(view, move, True)
            opponent.energy = shielded_opponent.energy = max(0, opponent.energy)
            take = (duel(hit, opponent, me.shields, view.foe_shields) if hit.hp > 0
                    else -opponent.hp / opponent.build.hp)
            protect = duel(shielded, shielded_opponent, me.shields - 1, view.foe_shields)
            weighted_gain += weight * (protect - take)
            total += weight
        # Require a clear increase in remaining health share in the one-on-one.
        # The duel is a tactical second opinion, so small gains leave the team policy in charge.
        return total > 0 and weighted_gain > .10 * total

    def _shield_move_weights(self, view: View) -> list:
        energy = view.foe_energy_odds
        return [(move, p * sum(q for e, q in energy.items() if e >= move.energy))
                for move, p in getattr(view, "foe_move_odds", ())]

    def _shield_risk(self, view: View, move, probability: float) -> bool:
        mon, foe = view.me.mon, view.foe
        hit = damage(foe, move, mon)
        if not self.shield_uncertain:
            return probability >= 1.0 and hit >= mon.hp
        follow_up = damage(foe, foe.build.fast, mon)
        # A one-hit survivor may already be lost to bar error or the first fast move.
        # With two shields, also check a confirmed move that would leave a deep red bar.
        return probability > 0 and (hit + follow_up >= mon.hp or
                                     (probability >= 1.0 and view.me.shields == 2 and 3 * hit >= 2 * mon.hp))

    def _shield_confirmed_ko_risk(self, view: View, foe_energy: int) -> bool:
        """With both shields, protect against a seen near-KO when shielding that hit pays off."""
        if view.me.shields != 2:
            return False
        mon, foe = view.me.mon, view.foe
        # The live bar is rounded, and the opponent can land a fast move on resumption.
        remaining = mon.hp - damage(foe, foe.build.fast, mon) - 1
        for move, probability in view.foe_move_odds:
            if probability < 1 or move.energy > foe_energy or damage(foe, move, mon) < remaining:
                continue
            payable = sum(p for energy, p in view.foe_energy_odds.items() if energy >= move.energy)
            if payable >= .5 and self._after_hit(view, move, True, 2) > self._after_hit(view, move, False, 2):
                return True
        return False

    def _shield_at_lower_energy(self, view, foe_energy, threats, energy_odds) -> bool:
        """Spend a shield on a survivable hit only if the advice survives a nearby count."""
        current = view.foe.energy
        first_cost = max(move.energy for move in threats)
        lower = max((e for e, p in energy_odds.items()
                     if p > 0 and first_cost <= e < current and current - e <= view.foe.build.fast.energy_gain),
                    default=None)
        if lower is None:
            return True

        class LowerEnergyView:
            def __init__(self, original):
                self.original = original
                self.foe = original.foe.copy()
                self.foe.energy = lower
                self.foe_shown = [self.foe if mon is original.foe else mon for mon in original.foe_shown]

            def __getattr__(self, key):
                return getattr(self.original, key)

        return bool(self.shield(LowerEnergyView(view), foe_energy))

    def _shield_energy_average(self, view) -> float:
        """Average the existing weighted rollout over one fast move of own-energy error.

        Button fills and a landing fast move can differ by that much. A single
        exact energy creates discrete rollout jumps; compare expected scores,
        not a vote of actions. Copy our side so concurrent searches see no edits.
        """
        class EnergyView:
            def __init__(self, original):
                self.original, self.me = original, original.me.copy()
            def __getattr__(self, key):
                return getattr(self.original, key)
        sample = EnergyView(view)
        weights = self._shield_move_weights(view)
        total = sum(w for _, w in weights)
        if total <= 0:
            return 0.
        energy, step = view.me.mon.energy, view.me.mon.build.fast.energy_gain
        values = []
        for e in sorted({max(0, min(100, energy + d)) for d in (-step, 0, step)}):
            sample.me.mon.energy = e
            values.append(sum(w * (self._after_hit(sample, move, True, sample.me.shields)
                                   - self._after_hit(sample, move, False, sample.me.shields))
                              for move, w in weights if w > .02 * total) / total)
        return sum(values) / len(values)

    def _pick_move(self, view: View) -> int:
        return self._bait_action(view, self._choose_move(view))

    def _bait_action(self, view: View, action: int) -> int:
        # The fallback of a simultaneous engine search is advice, not its final action.
        if self.bait_mix is None or action not in CHARGED or getattr(self, "_mix_fallback", False):
            return action
        from .lab.mixed import bait_pair
        pair = bait_pair(view)
        if pair is None:
            return action
        bait = self._mix_rng.random() < self.bait_mix
        self.bait_opportunities += 1
        self.baits_thrown += bait
        # A preceding search's P(chosen) no longer describes the final charged move.
        self.last_throw_probability = None
        return CHARGED[pair[0 if bait else 1]]

    def _choose_move(self, view: View) -> int:
        if self._hold > 0:
            self._hold -= 1
            return FAST
        mon, foe = view.me.mon, view.foe
        moves = mon.build.charged
        ready = [mon.energy >= move.energy for move in moves]
        if not any(ready):
            return FAST
        if foe.hp <= damage(mon, mon.build.fast, foe) and not (
                self.finish_safe and self._doomed(view, mon.build.fast.turns)):
            return FAST
        if self.disguise and disguised(foe):  # the owner's rule, not the head's: the Disguise takes any hit
            return CHARGED[min((k for k in range(len(moves)) if ready[k]), key=lambda k: moves[k].energy)]

        def planner_choice() -> int:
            action = Planner._pick_move(self, view)
            return 0 if action == FAST else action - CHARGED[0] + 1

        choice = self._decide("throw", view, (True, ready[0], len(moves) > 1 and ready[1]), planner_choice)
        if self.respect_timing:
            fast = mon.build.fast
            if choice == 0 and self.last_gasp and self._doomed(view, fast.turns):
                hit = [damage(mon, m, foe) if r else -1 for m, r in zip(moves, ready)]
                self.timing_fixes = getattr(self, "timing_fixes", 0) + 1
                return CHARGED[max(range(len(moves)), key=lambda k: hit[k])]  # throw before their last hit lands
            if choice and self.timing and damage(mon, moves[choice - 1], foe) < foe.hp:
                wait = fasts_to_wait(fast.turns, foe.build.fast.turns, view.foe_busy)
                if wait and mon.energy + wait * fast.energy_gain <= ENERGY_CAP and not self._may_faint(view, wait * fast.turns):
                    self.timing_fixes = getattr(self, "timing_fixes", 0) + 1
                    return FAST  # a turn later gives their fast move in progress no free turns
        if choice and self.respect_hold and self.hold and mon.energy + mon.build.fast.energy_gain <= 100 \
                and damage(mon, moves[choice - 1], foe) < foe.hp and self._hold_plan(view):
            self.overruled_hold = getattr(self, "overruled_hold", 0) + 1
            return FAST  # the rulebook is still farming until they are about to have a move
        if choice and self.ko_wait and view.foe_shields == 0:
            sooner = self._ko_sooner(view, choice - 1)
            if sooner is not None:
                self.ko_waits = getattr(self, "ko_waits", 0) + 1
                return sooner
        return FAST if choice == 0 else CHARGED[choice - 1]

    def _ko_sooner(self, view: View, k: int) -> int | None:
        """A knock-out sooner than throwing charged move k and finishing with fast moves: that move (paid for) or a
        fast move towards it, when we cannot faint meanwhile. None when move k is as good."""
        mon, foe = view.me.mon, view.foe
        moves, fast = mon.build.charged, mon.build.fast
        hit = damage(mon, moves[k], foe)
        if hit >= foe.hp:
            return None
        per = damage(mon, fast, foe)
        after = -(-(foe.hp - hit) // per) * fast.turns if per > 0 else 10 ** 6  # turns to finish after the throw
        best = None
        for j, move in enumerate(moves):
            if j == k or damage(mon, move, foe) < foe.hp:
                continue
            need = max(0, -(-(move.energy - mon.energy) // fast.energy_gain)) if fast.energy_gain > 0 else 10 ** 6
            wait = need * fast.turns
            if wait + fast.turns > after or mon.energy + need * fast.energy_gain > ENERGY_CAP:
                continue  # not at least a fast move sooner
            if need and self._may_faint(view, wait):
                continue
            if best is None or wait < best[0]:
                best = (wait, j, need)
        if best is None:
            return None
        return FAST if best[2] else CHARGED[best[1]]

    def _swap_choice(self, view: View) -> int | None:
        me = view.me
        others = [j for j in range(3) if j != me.active]
        bench = me.bench()

        def planner_choice() -> int:
            slot = Planner._swap_choice(self, view)
            return 0 if slot is None else others.index(slot) + 1

        choice = self._decide("swap", view, (True, others[0] in bench, others[1] in bench), planner_choice)
        return None if choice == 0 else others[choice - 1]

    def _mid_swap_ready(self, view: View) -> bool:
        # Task 20's energy window, including an already affordable move.
        foe = view.foe
        return (foe.energy + 2 * foe.build.fast.energy_gain
                >= min((move.energy for move in foe.build.charged), default=float("inf")))

    def _mid_swap_gate(self, view: View) -> bool:
        # Old models keep their original path, without describing extra positions. Logging
        # and forced choices also enable the head before it has been fitted for the first time.
        enabled = self.mid_swap and (self.log is not None or "mid_swap" in self.forced
                                    or (self.q is not None and "mid_swap" in self.q.params))
        return enabled and self._mid_swap_ready(view)

    def _pick_switch(self, view: View) -> int | None:
        me, foe = view.me, view.foe
        if (not self._mid_swap_gate(view) or me.busy or me.mon.hp <= 0 or me.switch_wait or not me.bench()
                or self._judged != (me.active, foe.build.uid)):
            return Planner._pick_switch(self, view)

        others = [j for j in range(3) if j != me.active]
        bench = me.bench()

        def planner_choice() -> int:
            # Preserve the Planner's sacrifice/rescue advice as the default option.
            action = Planner._pick_switch(self, view)
            return 0 if action is None else others.index(action - SWITCH[0]) + 1

        choice = self._decide("mid_swap", view, (True, others[0] in bench, others[1] in bench), planner_choice)
        if choice == 0:
            return None
        self._hold = 0
        return SWITCH[others[choice - 1]]

    def replace(self, view: View) -> int:
        me = view.me
        bench = me.bench()
        self._hold = 0
        if len(bench) == 1 or not self.switches:
            return bench[0]
        others = [j for j in range(3) if j != me.active]
        choice = self._decide("replace", view, (others[0] in bench, others[1] in bench),
                              lambda: others.index(Planner.replace(self, view)))
        return others[choice]


def batches(log: list) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Group logged decisions by head as arrays: features, legal options, choices, and each one's weight."""
    out = {}
    for head, n in HEADS.items():
        rows = [r for r in log if r[0] == head]
        if rows:
            mask = np.array([list(r[2]) + [False] * (n - len(r[2])) for r in rows], dtype=bool)
            out[head] = (np.array([r[1] for r in rows]), mask, np.array([r[3] for r in rows]),
                         np.array([r[4] if len(r) > 4 else 1.0 for r in rows]))
    return out
