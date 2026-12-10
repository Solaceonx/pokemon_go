"""Opt-in ManGo strategy for the Android reader's tracked battle state."""
from dataclasses import replace
from copy import copy
import math
import os
from pathlib import Path
import sys
import time

from pogo.battle import CHARGED, FAST, SWITCH


class UnsupportedPosition(ValueError):
    """ManGo's data does not cover a species or move on this screen."""


def _mon_id(mon):
    return mon.build.home or mon.build.species_id


def _timing(side, turn, busy):
    side.busy_until = turn + busy
    side.fast_due = side.busy_until - 1 if busy else -1


def _odds(values, limit):
    return [(int(value), float(weight)) for value, weight in values.items()
            if 0 <= value <= limit and math.isfinite(weight) and weight > 0]


def _planner_type(base):
    from mango_pomdp.gamedata import damage
    from mango_pomdp.realtime import _Store

    class LivePlanner(base):
        def start(self, side):
            super().start(side)
            self._ponder_seeds = {}
            self.warm_used = False

        def _asked(self, kind, decide, view, *args):
            self.warm_used = False
            self.charge_comparison = None
            return super()._asked(kind, decide, view, *args)

        def _warm_key(self, view, cands):
            me, foe = view.me, view.foe_species
            return (
                me.active, me.shields, me.remaining(), view.foe_shields, view.foe_remaining,
                tuple((m.species.id, m.form, m.hp > 0, m.atk_stage, m.def_stage) for m in me.mons),
                foe.id, view.foe_form_of(foe.id), view.foe_stages,
                view.pause, view.queued_after, view.can_switch, tuple(cands),
                tuple(sorted((sid, moves["fast"].id if moves["fast"] else None,
                              tuple(sorted(moves["charged"]))) for sid, moves in view.foe_seen().items())),
            )

        @staticmethod
        def _seed_tree(target, source):
            # Nearby positions share continuation choices, but their root win
            # estimates and sample counts must be recomputed on the new read.
            for key, old in source.children.items():
                if old.n < 2:
                    continue
                node = copy(old)
                node.n, node.total, node.actions = 1, old.total / old.n, {}
                for action, previous in old.actions.items():
                    if previous.n:
                        seed = copy(previous)
                        seed.n, seed.total, seed.children = 1, previous.q, {}
                        node.actions[action] = seed
                target.children[key] = node

        def _values(self, view, cands, apply, first, incoming):
            if self._kind != "act":
                return super()._values(view, cands, apply, first, incoming)
            key = (self._kind, self._screen(view), tuple(cands))
            context = self._warm_key(view, cands)
            previous = self._ponder_seeds.get(context)
            state = (view.mon.hp, view.mon.energy, view.foe_hp,
                     self.belief.counter.energy[view.foe_species.id])
            if (self._until is None and key not in self._stores and previous is not None
                    and 0 <= view.turn - previous[0] <= 2
                    and all(abs(a - b) <= limit for a, b, limit in zip(state, previous[1], (12, 20, 12, 20)))):
                source = previous[2]
                seeded = _Store(len(cands))
                for dest, root in zip([*seeded.roots, seeded.foe], [*source.roots, source.foe]):
                    self._seed_tree(dest, root)
                self.warm_used = any(root.children for root in (*seeded.roots, seeded.foe))
                if self.warm_used:
                    self._stores[key] = seeded
            values = super()._values(view, cands, apply, first, incoming)
            if self._until is not None and self._store is not None and self._store.rounds >= 2:
                self._ponder_seeds = {k: v for k, v in self._ponder_seeds.items() if v[0] >= view.turn - 2}
                self._ponder_seeds[context] = (view.turn, state, self._store)
            return values

        def _best(self, view, cands, apply, default, first=False, incoming=None, zs=None):
            voluntary = self._kind == "act" and first
            if voluntary and cands[default][0] == "switch":
                stay = ("wait", 0) if view.pause else ("fast", 0)
                if stay in cands:
                    default = cands.index(stay)
            if self._kind == "shield" and view.me.bench() and not cands[default]:
                zs = [self.z, max(self.z, 1.5)]
            best = super()._best(view, cands, apply, default, first, incoming, zs)
            if voluntary and best[0] == "charged" and self._store is not None:
                self.note_paid_charge_comparison(view, cands, best)
            if voluntary and best[0] == "switch" and not view.pause and self._store is not None:
                # A normal switch commits the cooldown. Require a larger
                # gain when the bench in the rollout is mostly a hypothesis.
                unseen = max(0, 3 - len(view.foe_seen()))
                trial = self._store.values[cands.index(best)]
                baseline = self._store.values[default]
                if trial and sum(a - b for a, b in zip(trial, baseline)) / len(trial) < 0.10 * unseen:
                    return cands[default]
            return best

        def note_paid_charge_comparison(self, view, cands, best):
            moves = view.mon.charged
            expensive = moves[best[1]]
            alternative = next((a for a in cands if a[0] == "charged" and moves[a[1]].energy < expensive.energy), None)
            if alternative is None:
                return
            cheaper = moves[alternative[1]]
            paired = [a - b for a, b in zip(self._store.values[cands.index(best)],
                                            self._store.values[cands.index(alternative)])]
            if len(paired) < 2:
                return
            gain = sum(paired) / len(paired)
            error = (sum((d - gain) ** 2 for d in paired) / ((len(paired) - 1) * len(paired))) ** 0.5
            self.charge_comparison = {"expensive": expensive.id, "cheaper": cheaper.id,
                                      "gain": round(gain, 3), "se": round(error, 3), "n": len(paired)}

        def _blind_default(self, view):
            if not view.me.bench():
                return super()._blind_default(view)
            likely = [view.foe_in_form(self.gd.moves[m]) for m, weight
                      in self.belief.moves_posterior(view.foe_species.id) if weight > 0 and m in self.gd.moves]
            if not likely:
                return super()._blind_default(view)
            hit = damage(self._worst(view, likely), view.foe_species, view.mon.species,
                         view.foe_stages[0], view.mon.def_stage)
            return hit >= view.mon.hp

        def _their_throw(self, view, particle):
            predicted = super()._their_throw(view, particle)
            history = getattr(view, "move_counts", {})
            if not history:
                return predicted
            moves = [self.gd.moves[m] for m in particle.moves.get(view.foe_species.id, (None, ()))[1]
                     if m in self.gd.moves]
            observed = [(move, history[move.id]) for move in self._affordable(view, moves)
                        if history.get(move.id, 0) > 0]
            count = sum(n for _, n in observed)
            if count and self.rng.random() < count / (3 + count):
                options, weights = zip(*observed)
                return self.rng.choices(options, weights)[0]
            return predicted

        def _start_clock(self):
            super()._start_clock()
            if self._deadline is None and self._kind != "act":
                self._deadline = time.perf_counter() + 0.23

        def _screen(self, view):
            return (*super()._screen(view), tuple(getattr(view, "energy_odds", ())),
                    tuple(getattr(view, "phase_odds", ())),
                    tuple(sorted(getattr(view, "move_counts", {}).items())))

        def _playouts(self, view, cands, apply, first, incoming, n, roots, score):
            values = [[] for _ in cands]
            longest = getattr(self, "_round_estimate", 0.0)
            sid = view.foe_species.id
            energy = self.belief.counter.energy
            counted = energy[sid]
            energy_odds = getattr(view, "energy_odds", ())
            phase_odds = getattr(view, "phase_odds", ())
            original_busy = getattr(view, "busy", None)
            try:
                for i in range(n):
                    start = time.perf_counter()
                    estimate = longest if i or self._until is None else min(longest, 0.008)
                    if self._deadline is not None and start + estimate >= self._deadline:
                        break
                    if energy_odds:
                        readings, weights = zip(*energy_odds)
                        energy[sid] = self.rng.choices(readings, weights)[0]
                    if phase_odds:
                        phases, weights = zip(*phase_odds)
                        view.busy = self.rng.choices(phases, weights)[0]
                    batch = super()._playouts(view, cands, apply, first, incoming, 1, roots, score)
                    if not batch[0]:
                        break
                    for result, draws in zip(values, batch):
                        result.extend(draws)
                    duration = time.perf_counter() - start
                    longest = max(longest, duration)
                    self._round_estimate = max(duration, getattr(self, "_round_estimate", 0.0) * 0.92)
            finally:
                energy[sid] = counted
                if phase_odds:
                    view.busy = original_busy
            return values

    return LivePlanner


class MangoEngine:
    """Run Henry's POMCP with the phone tracker as the source of observations."""

    cap_ms = 125

    def __init__(self, live_data, checkout, fallback, log, seed):
        checkout = Path(checkout).expanduser().resolve()
        if not (checkout / "mango_pomdp" / "pomcp.py").is_file():
            raise ValueError(f"POGO_MANGO must point to a ManGo checkout: {checkout}")
        if live_data.league != 1500:
            raise ValueError("The ManGo adapter currently supports Great League only")
        sys.path.insert(0, str(checkout))
        from mango_pomdp import battle, gamedata
        from mango_pomdp.realtime import RealTime
        from mango_pomdp.team_prior import TeamListPrior, TeamPrior

        class ScreenView(battle.View):
            def __init__(self, state, remaining, energy_odds, phase_odds, move_counts):
                super().__init__(state, 0)
                self.remaining = remaining
                self.busy = super().foe_timer[0]
                self.energy_odds = energy_odds
                self.phase_odds = phase_odds
                self.move_counts = move_counts

            @property
            def foe_remaining(self):
                return self.remaining

            @property
            def foe_timer(self):
                return self.busy, self.busy - 1

        self.battle = battle
        self.using_data = gamedata.using_data
        self.view_type = ScreenView
        self.live_data = live_data
        self.species_type = gamedata.Species
        league = (getattr(live_data, "league_name", "") or "").lower()
        self.format = os.environ.get("POGO_MANGO_FORMAT") or ("mega_great_league" if "mega" in league else "great_league")
        self.data = gamedata.GameData(checkout / "data" / f"{self.format}.json")
        forms = gamedata.GameData(checkout / "data" / "mega_great_league.json")
        for sid, form in forms.species.items():
            if form.ability and sid in self.data.species:
                self.data.species[sid] = replace(self.data.species[sid], ability=form.ability,
                                                 form_moves=form.form_moves)
        unsupported_forms = {
            sid for sid, species in self.data.species.items()
            if not species.ability and sid in live_data.species and not live_data.supported(sid)
        }
        self.data.ranked = [self.data.species[s.id] for s in self.data.ranked if s.id not in unsupported_forms]
        # Use the same fast durations and costs as the screen reader and tapper.
        self.data.moves.update({
            k: gamedata.Move(m.id, m.name, m.type, m.power, m.energy, m.energy_gain,
                             m.turns, m.buff_chance, m.self_buffs, m.foe_buffs)
            for k, m in live_data.moves.items() if not m.percent_hp
        })
        prior = TeamPrior(self.data, structured=False)
        teams = [team for team in self.data.teams
                 if team.source == "pvpoke" and unsupported_forms.isdisjoint(team.species)]
        if teams:
            fallback_prior = TeamPrior(self.data, top_n=len(self.data.ranked))
            prior = TeamListPrior(self.data, teams, fallback=fallback_prior, listed_share=0.15)
        self.planner = _planner_type(RealTime)(
            self.data, prior, particles=48, rollouts=96, depth=4, z_switch=2, styles=("mirror",),
            mirror_eps=0.2, all_decisions=True, switch_at="zero-turn", seed=seed,
        )
        self.planner.start(0)
        self.fallback, self.log = fallback, log
        self.entered = [0, 0]
        self.active_ids = [None, None]
        self.ponder_disabled = False

    def _form(self, mon):
        species_id = mon.build.species_id
        if self.data.species[_mon_id(mon)].ability == "disguise":
            return "busted" if species_id.endswith("_busted") else "disguised"
        return next((form for form in ("hangry", "gulping", "gorging") if species_id.endswith("_" + form)), "")

    def _mon(self, mon, observed_foe=False):
        build = mon.build
        sid = _mon_id(mon)
        if sid not in self.data.species and not build.forms:
            raw = self.live_data.species[sid]
            odds = self.live_data.move_odds(sid)
            usage = {
                kind: tuple((move, max(1, round(weight * 1000))) for move, weight in moves.items()
                            if move in self.data.moves)
                for kind, moves in odds.items()
            }
            moveset = (build.fast.id, *(m.id for m in build.charged))
            self.data.species[sid] = self.species_type(
                sid, build.name, raw["dex"], 999, build.types, build.atk, build.defense, build.hp,
                usage["fast"], usage["charged"], moveset,
            )
        base = self.data.species[sid]
        if build.forms and not base.ability:
            raise UnsupportedPosition(f"ManGo does not simulate {sid}'s form changes")
        model = self.battle.Mon.build(self.data, base.id, build.fast.id, tuple(m.id for m in build.charged))
        # Preserve the live build's IVs and HP, including shadow stat modifiers.
        model.species = replace(base, atk=build.atk, def_=build.defense, hp=build.hp)
        if observed_foe:
            # The same estimates must apply when ManGo fills in the unseen moves for this foe.
            self.data.species[sid] = model.species
        model.set_form(self._form(mon))
        model.charged = tuple(self.data.moves[m.id] for m in build.charged)
        model.hp, model.energy = max(0, int(mon.hp)), int(mon.energy)
        model.atk_stage, model.def_stage = int(mon.atk_stage), int(mon.def_stage)
        return model

    def _snapshot(self, view, foe_energy=None):
        turn = max(0, int(view.turn))
        shown = {_mon_id(mon): mon for mon in [*view.foe_shown, view.foe]}
        if len(shown) > 3:
            raise UnsupportedPosition("tracker reported more than three opponent identities")
        try:
            yours = self.battle.Side([self._mon(mon) for mon in view.me.team], int(view.me.shields))
            theirs = self.battle.Side([self._mon(mon, observed_foe=True) for mon in shown.values()],
                                      int(view.foe_shields))
        except KeyError as error:
            raise UnsupportedPosition(f"ManGo data is missing {error}") from error
        yours.active = int(view.me.active)
        theirs.active = list(shown).index(_mon_id(view.foe))
        yours.switch_timer = int(view.me.switch_wait)
        theirs.switch_timer = int(view.foe_switch_wait or 0)
        _timing(yours, turn, int(view.me.busy or 0))
        _timing(theirs, turn, 0 if foe_energy is not None else int(view.foe_busy or 0))

        for i, side in enumerate((yours, theirs)):
            identity = side.mon.species.id
            if self.active_ids[i] != identity:
                self.entered[i], self.active_ids[i] = turn, identity
            side.entered = self.entered[i]

        models = dict(zip(shown, theirs.mons))
        visible = {sid: {"fast": None, "charged": set()} for sid in shown}
        for sid, (fast, charged) in getattr(view, "foe_observed_moves", {}).items():
            if sid in shown:
                visible[sid] = {
                    "fast": self.data.moves.get(fast),
                    "charged": {models[sid].base_move(self.data.moves[m]).id
                                for m in charged if m in self.data.moves},
                }

        if set(self.planner.belief.revealed) - shown.keys():
            # The reader corrected a species identity. Discard the old particles.
            self.planner.start(0)
        belief = self.planner.belief
        for sid, moves in visible.items():
            known = {"fast": moves["fast"].id if moves["fast"] else None, "charged": moves["charged"]}
            if sid not in belief.revealed:
                belief.revealed[sid] = known
                belief.seen_order.append(sid)
                if not belief.particles:
                    belief._init_particles()
                else:
                    belief._repair_species(sid)
            elif known != belief.revealed[sid]:
                belief.revealed[sid] = known
                belief._repair_moves(sid)
            belief.counter.energy[sid] = max(0, min(100, int(shown[sid].energy)))
        if foe_energy is not None:
            floor = getattr(view, "foe_charge_floor", 0)
            foe_energy = max(floor, min(100, int(foe_energy)))
            belief.counter.energy[theirs.mon.species.id] = foe_energy
        belief.counter.switch_ready = turn + theirs.switch_timer

        ours = {mon.species.id: {"fast": None, "charged": set()} for mon in yours.mons}
        state = self.battle.Battle.from_sides([yours, theirs], turn, turn, [ours, visible])
        energy_odds = _odds(getattr(view, "foe_energy_odds", {}), 100)
        if foe_energy is not None and energy_odds:
            conditioned = {}
            for energy, weight in energy_odds:
                feasible = max(floor, min(foe_energy, energy))
                conditioned[feasible] = conditioned.get(feasible, 0.0) + weight
            energy_odds = list(conditioned.items())
        phase_odds = [] if foe_energy is not None else _odds(
            getattr(view, "foe_phase_odds", {}), theirs.mon.fast.turns - 1,
        )
        history = getattr(view, "foe_move_counts", {})
        return self.view_type(state, int(view.foe_left if view.foe_left is not None else theirs.remaining()),
                              energy_odds, phase_odds, history)

    def _ask(self, method, view, foe_energy=None):
        start = time.perf_counter()
        self.planner.react = self.cap_ms / 1000
        try:
            with self.using_data(self.data):
                decision = self._decide(method, view, foe_energy)
            _, ready, rounds, elapsed = self.planner.asked[-1]
            if rounds:
                self.log("mango_search", view.turn * 0.5, call=method, ready=ready, rounds=rounds,
                         warm=self.planner.warm_used, ms=round(elapsed * 1000))
            if self.planner.charge_comparison is not None:
                self.log("mango_charge_comparison", view.turn * 0.5, **self.planner.charge_comparison)
            return decision
        except Exception as error:
            reason = f"{type(error).__name__}: {error}"
            self.log("mango_fallback", view.turn * 0.5, call=method, reason=reason)
            self.planner.start(0)
            fallback = getattr(self.fallback, method)
            cap = self.fallback.cap_ms
            try:
                self.fallback.cap_ms = max(1, min(cap, 300 - 1000 * (time.perf_counter() - start)))
                return fallback(view, foe_energy) if foe_energy is not None else fallback(view)
            finally:
                self.fallback.cap_ms = cap

    def ponder(self, view):
        if self.ponder_disabled:
            return
        try:
            with self.using_data(self.data):
                self.planner.ponder(self._snapshot(view), 0.012)
        except UnsupportedPosition:
            return
        except Exception as error:
            self.ponder_disabled = True
            self.log("mango_ponder_error", view.turn * 0.5, error=f"{type(error).__name__}: {error}")

    def _decide(self, method, view, foe_energy):
        translated = self._snapshot(view, foe_energy)
        if method == "shield":
            # Henry's blind shield API needs a non-None move to turn on sampling.
            # Pass a moveset guess, never the identity of the incoming attack.
            guess = translated._b.sides[1].mon.charged[0]
            return self.planner.shield(translated, guess)
        if method == "replace":
            slot = self.planner.replace(translated)
            if slot not in view.me.bench():
                raise UnsupportedPosition(f"unavailable replacement slot {slot}")
            return slot
        kind, slot = self.planner.act(translated)
        action = {"charged": CHARGED, "switch": SWITCH}.get(kind)
        result = action[slot] if action is not None else FAST
        return result if result in view.legal() else FAST

    def act(self, view):
        return self._ask("act", view)

    def shield(self, view, foe_energy):
        return self._ask("shield", view, foe_energy)

    def replace(self, view):
        return self._ask("replace", view)
