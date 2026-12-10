"""A running picture of one battle, built from what the screen shows.

The Tracker starts each game from scratch, knowing only our own team. Every look
at the screen is passed in as an Observation; the Tracker works out what must
have happened since the last look (their fast moves landing, which charged move
they threw, switches, faints) and updates its picture: health, energy, shields,
switch timers and where the opponent is in their fast move. Things the screen
never shows are counted: the opponent's energy is kept as a range, because a
shielded charged move does not say which move it was.

The picture is offered to a player through view(), which looks like the View the
simulator gives, so the same strategy runs on either. With a path, every event
is also written to a file for that game, one line each.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from .battle import CHARGED, CHARGED_TURNS, ENERGY_CAP, FAST, SWITCH, Mon, Side, apply_buffs, damage
from .gamedata import Build, GameData, effectiveness, spread

# How far the true energy is from the count, in fast moves, and how often. Measured against our own energy on
# the charged-move buttons at the end of 24 stretches of fighting in four recorded battles (buttons minus count):
# two fewer 2 times, one fewer 3, exact 8, one more 8, two more 2, four more once (counted here as two).
COUNT_ERROR = {-2: 2 / 24, -1: 3 / 24, 0: 8 / 24, 1: 8 / 24, 2: 3 / 24}

TURN = 0.5  # seconds
SWITCH_SECONDS = 45.0


@dataclass
class Observation:
    """One look at the screen. Leave a field as None when it could not be read this time."""

    t: float  # seconds since the battle started
    my_species: str | None = None
    my_hp: float | None = None  # filled share of my health bar
    foe_species: str | None = None
    foe_hp: float | None = None
    my_shields: int | None = None
    foe_shields: int | None = None
    my_left: int | None = None  # Pokémon not yet fainted
    foe_left: int | None = None
    my_energy: float | None = None  # from how full my charged-move buttons are
    my_switch: float | None = None  # seconds left on my switch countdown
    my_cp: int | None = None
    foe_cp: int | None = None
    my_charged: int | None = None  # I threw this charged move (0 or 1) since the last look
    foe_charged: bool = False  # they threw a charged move since the last look
    foe_move: str | None = None  # its id or name, if the screen showed it
    # Which of "super" (SUPER EFFECTIVE!) and "weak" (NOT VERY EFFECTIVE...) were on screen in this look.
    # An empty list means the text was read and showed neither; None means it was not read.
    effects: list | None = None
    # Seconds since the last look in which the fight stood still for a reason other than a charged move:
    # a side choosing its next Pokémon after a faint.
    paused: float | None = None
    # Live, a change of their Pokémon can be learnt a second or two after it happened (the header is read now and
    # then). On the first look to show the new one: how many seconds it has been out. Its fast moves are counted
    # from then, not from this look.
    foe_out_for: float | None = None
    # Their fast moves seen landing on my health bar since the last look, counted frame by frame (live: each one a
    # clean step in the bar). When given, it is the count of their hits; the drop still says which move it is.
    foe_hits: int | None = None
    my_hits: int | None = None  # the same for mine on their bar
    foe_form_confirmed: bool = False  # the header type icons identified this form
    foe_hit_at: float | None = None  # timestamp of the latest accepted fast-move HP step
    controls_resumed_at: float | None = None  # first frame with controls back after an animation


class Foe:
    """What we believe about one opposing Pokémon."""

    def __init__(self, build: Build):
        self.mon = Mon(build)
        self.lo = self.hi = 0  # range their energy must lie in
        self.used: dict[str, int] = {}  # charged moves we have seen them throw, and how often
        # their last throw: the move it was put down to by the energy count (None: both were paid for, not yet known);
        # the name on screen, when it comes, is the truth and moves it (their_move_named)
        self.unattributed = False
        self.attributed: str | None = None
        self.pending_spend = None  # pre-charge interval and subsequent gains until its name arrives
        self.cp: int | None = None
        self.form_named = False  # an exclusive charged move identified this form
        self.fast_from = "guessed"  # "inferred" once the steps in our health bar have shown which fast move it is
        # Quiet looks, for working out the fast move: my Pokémon hit, fighting turns covered, health lost,
        # and whether this look starts a new unbroken stretch.
        self.steps: list[tuple[Mon, int, int, bool]] = []
        self.base = (0, 0)  # their energy range when the count last restarted (at their last charged move)
        self.lost: list[tuple[Mon | None, int]] = []  # since then: my Pokémon and the health it lost, or (None, hits)
        self.clock = 0  # fighting turns it has spent on the field since the count last restarted
        self.ruled_out: set[str] = set()  # fast moves it cannot have: too little energy, or the wrong words on screen
        self.words: dict[int, dict[str, int]] = {}  # per Pokémon of mine it faced: quiet looks, and looks with each word
        self.misfit: dict[str, float] = {}  # how badly each fast move it could have fits those steps; lower is better
        # Live, with their hits counted frame by frame: the energy it would have now with each fast move it could
        # have, from those hits and its charged moves. A move that could not have paid for a charged move it threw
        # is not its fast move.
        self.by_move: dict[str, int] = {}
        # Their charged hits on ours with our bar read just before and after: health lost over the rules' damage. A
        # shadow shows about 1.2 (Tracker._maybe_shadow).
        self.hit_ratios: list[float] = []

    def gain(self, amount: int) -> None:
        if self.pending_spend is not None:
            self.pending_spend[3] += amount
        self.lo, self.hi = min(ENERGY_CAP, self.lo + amount), min(ENERGY_CAP, self.hi + amount)
        self.mon.energy = (self.lo + self.hi) // 2

    def by_clock(self) -> int:
        """The most energy they could have: never pausing between fast moves, plus one hit because the moment
        a Pokémon comes out is only known to within a turn or two."""
        fast = self.mon.build.fast
        return min(ENERGY_CAP, self.base[1] + (self.clock // fast.turns + 1) * fast.energy_gain)

    def spend(self, costs: list[int]) -> None:
        """They threw a charged move with one of these costs."""
        costs = [c for c in costs if c <= self.hi] or [min(costs)]
        self.lo = min(max(self.lo, c) - c for c in costs)
        self.hi = max(self.hi, min(costs)) - min(costs)
        self.mon.energy = (self.lo + self.hi) // 2


class TrackedView:
    """The Tracker's picture, in the shape the players expect."""

    def __init__(self, tracker: Tracker):
        self._t = tracker

    @property
    def me(self) -> Side:
        return self._t.me

    @property
    def foe(self) -> Mon:
        return self._t.foe.mon

    @property
    def foe_shields(self) -> int:
        return self._t.foe_shields

    @property
    def foe_switch_wait(self) -> int:
        return max(0, round((self._t.foe_switch_at - self._t.t) / TURN))

    @property
    def foe_move_odds(self) -> list:
        """(charged move, chance they have it) for every charged move their active Pokémon may have."""
        odds = self._t.move_odds(self._t.foe)["charged"]
        return [(self._t.gd.moves[m], p) for m, p in odds.items() if p > 0]

    @property
    def foe_energy_odds(self) -> dict:
        return self._t.energy_odds(self._t.foe)

    @property
    def foe_charge_floor(self) -> int:
        return self._t.their_charge_floor()

    @property
    def foe_busy(self) -> int:
        """Turns left on the fast move they have in progress, assuming they attack without pause."""
        length = self._t.foe.mon.build.fast.turns
        k = (self._t.turn - self._t.beat) % length
        return 0 if k == 0 else length - k

    @property
    def foe_phase_odds(self) -> dict[int, float]:
        """Probability by turns remaining on their current fast move."""
        return self._t.foe_phase_odds(self.foe_busy)

    @property
    def foe_phase_after_gap(self) -> dict[int, float]:
        """Phase evidence when a charge-length interruption ended between reads."""
        if not self._t._charge_length_gap:
            return {}
        busy = self.foe_busy
        return {0: .875, busy: .125} if busy else {0: 1.}

    @property
    def foe_left(self) -> int:
        return self._t.foe_left

    @property
    def foe_shown(self) -> list[Mon]:
        return [self._t.foes[s].mon for s in self._t.order]

    @property
    def foe_move_counts(self) -> dict[str, int]:
        return {move: count for move, count in self._t.foe.used.items() if count > 0}

    @property
    def foe_observed_moves(self) -> dict[str, tuple[str | None, set[str]]]:
        evidence = {}
        for species in self._t.order:
            foe = self._t.foes[species]
            build = foe.mon.build
            fast = build.fast.id if foe.fast_from == "inferred" else None
            evidence[build.home or build.species_id] = (fast, {m for m, n in foe.used.items() if n > 0})
        return evidence

    @property
    def turn(self) -> int:
        return round(self._t.t / TURN)

    def legal(self) -> list[int]:
        me, mon = self._t.me, self._t.me.mon
        out = [FAST] + [CHARGED[k] for k, move in enumerate(mon.build.charged) if mon.energy >= move.energy]
        if me.switch_wait == 0:
            out += [SWITCH[j] for j in me.bench()]
        return out


class Tracker:
    # Turns by which a look comes after what it shows (experiment knobs, 0 = as before): SEEN_LAG for a hit of
    # theirs seen landing, RESTART_LAG for their rhythm restarting after a charged move or a change of their Pokémon.
    SEEN_LAG = 0
    RESTART_LAG = 0
    RESYNC = True
    LEAST_HIT = True  # their unnamed charged move: the least it could be taken off at once
    FOE_BAR_DOUBT = True  # their bar's big drops held back for a second reading, as ours
    # Task 59 (2026-12-08): at the look that brings our charged move, their bar read there is taken as it is. Before, a
    # bar that had not fallen by 0.6 of the hit was taken for one that had not caught up and the hit was taken off by the
    # rules; but a shielded hit never shows (their counter falls 0.5 to 5 s later): of 67 such looks in 511 recorded
    # battles settled by the bar 2.5-6 s on, the bar was right at 61 ("BLOCKED!" over a bar that did not move), the
    # rules at 6 (a hit that knocked them out). False: the old rule.
    TRUST_BAR_AFTER_THROW = True
    def __init__(self, gd: GameData, my_team: list[Build], path: Path | None = None,
                 moves_known: list[bool] | None = None, energy: str = "rhythm", trust_my_energy: bool = True,
                 foe_fast: dict | None = None):
        """my_team may be incomplete (footage of someone else's game): Pokémon are added as they appear.
        moves_known says, per Pokémon, whether its moves come from a team sheet or are the usual ones assumed."""
        self.gd = gd
        # How energy is counted. "rhythm": a fast move every so many turns for as long as its user is on the
        # field, which needs no health bar but assumes nobody pauses. "hits": from the steps in the health bars.
        self.by_rhythm = energy == "rhythm"
        # Fast moves we have been told for opposing species ({species id: move id}), e.g. from the other
        # player's own screen in a broadcast that shows both. They are taken as known from first sight.
        self.foe_fast = foe_fast or {}
        self.trust_my_energy = trust_my_energy  # False: compare my count with the buttons but do not correct it
        self.me = Side([Mon(b) for b in my_team])
        self.my_moves_known = list(moves_known) if moves_known else [True] * len(my_team)
        self.my_seen_first = [False] * len(my_team)  # True for Pokémon we only learnt of from the screen
        self.my_used: dict[tuple[int, int], int] = {}
        self.my_cp: dict[int, int] = {}
        self.my_left = 3
        self.warnings = 0
        self.energy_checks = self.energy_fixed = 0  # looks where my energy was read, and where it overruled the count
        self.energy_off = 0.0
        self.energy_streak, self.energy_last = 0, 0.0  # looks in a row on which the buttons disagreed the same way
        self.foes: dict[str, Foe] = {}
        # The screen names a regional form like the regular one ("Stunfisk" for Galarian Stunfisk too). Once a move
        # shows which form it is: {species read from the screen: the form's species id}.
        self.form_of: dict[str, str] = {}
        self.order: list[str] = []  # opposing species in the order they appeared
        self.foe: Foe | None = None  # their active Pokémon
        self.foe_shields = 2
        self.foe_left = 3
        # A faint counter often arrives before the replacement header. Keep
        # its outgoing identity until that header changes; consuming the count
        # immediately used to turn the later replacement into a timed switch.
        self._my_counter_seen = self._foe_counter_seen = False
        self._my_pending_faint = self._foe_pending_faint = None
        # the last change of ours taken for a switch: (time, the Pokémon that left, the switch time before it, whether
        # a fall of the counter however late says it fainted: a change the player found that was no switch of ours)
        self._last_switch = None
        self._last_foe_switch = None  # the same for theirs: (time, the one that left, their switch time before it)
        self._my_correction = None  # see my_active_corrected
        self._my_switch_tap = -99.0  # when the player last tapped a switch (my_switch_tapped)
        self._my_shielding = False  # the player shielded their charged move: the look that brings it is told (my_shield_used)
        self._my_shields_settle = -1.0  # until then a reading of more shields of ours than counted is the header lagging
        self._my_throw_open = None  # a throw of ours whose shield is not yet known: (time, target, their shields, its HP before)
        self._their_hit_unapplied = None  # their unnamed charged move on ours: (time, ours, shielded, its HP before)
        self._my_bar_doubt = self._foe_bar_doubt = None  # a reading held back: (whose, HP read)
        self._my_bar = None  # the last reading of our bar given to the count: (turn, ours, HP)
        self._hit_ahead = None  # their charged hit taken off by the rules before our bar showed it: (time, ours, HP, hit)
        self._hit_check = None  # their charged move whose damage our bar will measure: see _measure_hit
        self.t = 0.0
        self.turn = 0  # fighting turns so far; charged moves stop this clock
        self.beat = 0  # fighting turn on which their fast-move rhythm last restarted
        self.my_beat = 0  # the same for mine
        self._foe_hit_clock = None  # (opponent, fast move id)
        self._foe_hit_times: list[float] = []
        self._foe_resume_at: float | None = None
        self._charge_length_gap = False
        self.ahead = 0  # their fast moves counted by rhythm, less those seen landing, since the rhythm restarted
        self.taken = 0.0  # health I have lost that is not yet matched to a whole fast move of theirs
        self.dealt = 0.0  # the same for the health they have lost to my fast moves
        self.hp_turn = 0  # fighting turn at which my health was last read
        self.quiet = False  # the last look had no charged move and no change of Pokémon
        self.stretch = False  # an unbroken run of quiet looks is under way
        self.quiet_looks = 0  # how many quiet looks in a row; the words from a charged move linger for a moment
        self.my_switch_at = 0.0  # time at which my switch is ready again
        self.foe_switch_at = 0.0
        self._turns = [(0.0, 0)]  # (time, fighting turns so far) after each look, to place a change learnt late
        self._file = open(path, "w") if path else None
        self._note(0.0, "start", my_team=[b.species_id for b in my_team])

    def view(self) -> TrackedView:
        return TrackedView(self)

    def close(self, result: str | None = None) -> None:
        if self._file:
            self._note(self.t, "end", result=result)
            self._file.close()
            self._file = None

    def _note(self, t: float, event: str, **details) -> None:
        if self._file:
            self._file.write(json.dumps({"t": round(t, 2), "event": event, **details}) + "\n")

    # each look

    def tick(self, t: float) -> None:
        """No usable look this time: just let the clocks run."""
        elapsed = t - self.t
        self._charge_length_gap = elapsed >= CHARGED_TURNS * TURN
        turns = round(elapsed / TURN)
        if 0 < turns <= 3:  # a longer gap means a charged move is playing, which stops the turn clock
            self.turn += turns
            if self.foe:
                self.foe.clock += turns
                if self.by_rhythm:
                    self._their_rhythm(self.foe)
        self.t = t
        self.me.switch_wait = max(0, round((self.my_switch_at - t) / TURN))

    def update(self, obs: Observation) -> None:
        self._charge_length_gap = False
        me = self.me
        thrown = int(obs.foe_charged) + int(obs.my_charged is not None)
        turns = max(0, round((obs.t - self.t - (obs.paused or 0.0)) / TURN) - CHARGED_TURNS * thrown)
        self.turn += turns
        if self.foe:
            self.foe.clock += turns
        my_shields_before, foe_shields_before = me.shields, self.foe_shields
        if obs.my_shields is not None and not (obs.my_shields > me.shields and obs.t < self._my_shields_settle):
            me.shields = obs.my_shields
        if obs.foe_charged and self._my_shielding:
            # Shielded by the player: the header counts it a look to 5 s later (2026-11-22: 341 of 342 shields of ours
            # were not yet counted at the look that brought their move, so its whole damage came off our health)
            me.shields = max(0, min(me.shields, my_shields_before - 1))
            self._my_shields_settle = obs.t + 8.0
            self._my_shielding = False
        if obs.foe_shields is not None:
            self.foe_shields = obs.foe_shields
        thrown_open = self._my_throw_open
        if thrown_open is not None and obs.my_charged is None:
            when, target, shields, hp_before = thrown_open
            if target is not self.foe or obs.foe_charged or obs.t - when > 8.0:
                self._my_throw_open = None
            elif self.foe_shields < shields:
                # Their counter shows the throw of ours was shielded. It is handed over as our minigame ends, before
                # they choose, and their counter falls 0.5 to 5 s after that (215 of 222 shields in November): the
                # hit was taken off in full. Their bar, if read since, has it right; if not, it goes back.
                if obs.foe_hp is None and target.mon.hp < hp_before - 1:
                    target.mon.hp = max(1, hp_before - 1)
                self._note(obs.t, "my_charged_shielded", late=round(obs.t - when, 2))
                self._my_throw_open = None
            elif obs.foe_hp is not None:
                self._my_throw_open = None  # their bar is the witness now

        # A Pokémon that just fainted to a fast move still paid out energy for that last hit.
        was_mine, was_theirs = me.mon, self.foe
        i_changed = self._my_active(obs)
        they_changed = self._their_active(obs)
        self._my_correction = None  # for the change at this look only
        if obs.my_left is not None:
            recent = self._last_switch
            # A fall the faints already taken account for is the counter catching up, not a faint to come (it lags the
            # change by a look to 10 s: 2026-11-22, 163241, Snorlax's faint at the prompt was counted 2 s later, and
            # Feraligatr, just in, was taken for fainting at our next switch and put at 0 with 80 HP left; 12 of ours
            # alive at 0 that day). The one out is left out: its bar can read empty before the faint shows.
            down = sum(1 for m in me.team if m is not me.mon and m.hp <= 0)
            unexplained = self._my_counter_seen and obs.my_left < self.my_left and obs.my_left < len(me.team) - down
            # (2026-11-23, 214336: Skeledirge, switched in by us, fainted 2.6 s later, and Melmetal, switched out on
            # 67 HP, was put down as the faint: left off the bench, the game sent it into Charizard)
            if (unexplained and not i_changed and recent is not None and not recent[4]
                    and (obs.t - recent[0] < 3.0 or recent[3]) and recent[1] is not me.mon):
                # The counter of Pokémon left lagged the header (2026-11-08: Vigoroth fainted, Stunfisk showed at
                # 103.0 s, the counter fell at 104.1 s): the change taken for a switch was a faint. The one that
                # left is out, and the switch timer it started is undone.
                recent[1].hp = 0
                self.my_switch_at = recent[2]
                self._last_switch = None
                self._note(obs.t, "my_faint", next=me.mon.build.species_id, counter_late=True)
            elif unexplained and not i_changed:
                self._my_pending_faint = was_mine
            self.my_left = obs.my_left
            self._my_counter_seen = True
        if obs.foe_left is not None:
            recent = self._last_foe_switch
            down = sum(1 for f in self.foes.values() if f is not self.foe and f.mon.hp <= 0)
            unexplained = self._foe_counter_seen and obs.foe_left < self.foe_left and obs.foe_left < 3 - down
            if (unexplained and not they_changed and recent is not None and obs.t - recent[0] < 3.0
                    and recent[1] is not self.foe):
                # Their counter lagged the name (141 of 283 faints of theirs in November's logs, most by a look or
                # two): the change taken for a switch was a faint. The one that left is out, its switch timer undone.
                recent[1].mon.hp = 0
                self.foe_switch_at = recent[2]
                self._last_foe_switch = None
                self._note(obs.t, "foe_faint", next=self.foe.mon.build.species_id, counter_late=True)
            elif unexplained and not they_changed and was_theirs:
                self._foe_pending_faint = was_theirs
            self.foe_left = obs.foe_left
            self._foe_counter_seen = True
        if obs.my_cp is not None:
            self.my_cp[me.active] = obs.my_cp
        if obs.foe_cp is not None and self.foe is not None:
            self.foe.cp = obs.foe_cp
        if self.foe is None:
            self.t = obs.t
            return
        if self.by_rhythm:
            # Mine, the same way. In play the bot knows its own taps; this is for footage of a person.
            fast = was_mine.build.fast
            done = self.turn - self.my_beat - int(obs.my_charged is not None or i_changed == "switch")
            in_air = obs.foe_charged and obs.my_charged is None
            hits = -(-done // fast.turns) if in_air else done // fast.turns
            if hits > 0:
                self.my_beat += hits * fast.turns
                was_mine.energy = min(ENERGY_CAP, was_mine.energy + hits * fast.energy_gain)
        came_out = None  # the fighting turn on which their new Pokémon really came out, when told it was a while ago
        if self.by_rhythm and was_theirs and they_changed in ("switch", "faint") and obs.foe_out_for:
            came_out = min(self.turn, self._turn_when(obs.t - obs.foe_out_for))
            if came_out < self.beat:
                # Looks given since then credited the old one with fast moves that were the new one's.
                over = (self.beat - came_out) // was_theirs.mon.build.fast.turns
                was_theirs.lo = max(0, was_theirs.lo - over * was_theirs.mon.build.fast.energy_gain)
                was_theirs.hi = max(0, was_theirs.hi - over * was_theirs.mon.build.fast.energy_gain)
                was_theirs.mon.energy = (was_theirs.lo + was_theirs.hi) // 2
            now, self.turn = self.turn, max(came_out, self.beat)
            self._their_rhythm(was_theirs)
            self.turn = now
        elif self.by_rhythm and was_theirs:
            # A fast move of theirs still in the air when I throw a charged move lands after it.
            # The turn they spent throwing a charged move or switching had no fast move in it.
            self._their_rhythm(was_theirs, in_air=obs.my_charged is not None and not obs.foe_charged,
                               idle=int(obs.foe_charged or they_changed == "switch"))
        elif i_changed == "faint" and was_theirs and not obs.foe_charged and they_changed != "faint":
            was_theirs.gain(was_theirs.mon.build.fast.energy_gain)
            was_theirs.lost.append((None, 1))
        if they_changed == "faint" and obs.my_charged is None and i_changed != "faint":
            was_mine.energy = min(ENERGY_CAP, was_mine.energy + was_mine.build.fast.energy_gain)
        mon, foe = me.mon, self.foe
        # A bar read far below what their fast moves could have done since the last look is doubted until a second
        # reading agrees: the bar of one coming in fills from empty (2026-11-22, 174620: Skeledirge, sent in at full
        # health, read at 7% half a second later, was taken for nearly gone for 11 s; it was at 86%).
        if obs.my_hp is not None and foe is not None:
            hp = round(obs.my_hp * mon.build.hp)
            # at the look that brings their charged move, room for that move as well: 1 if ours shielded it (the
            # player said so), else the hardest they could afford (2026-11-22, 191415: Blastoise, shielded, read at 4%
            # in the move's close-up and taken for nearly gone, at 90%)
            extra = 0
            if obs.foe_charged:
                shielded = self._my_shielding or me.shields < my_shields_before
                extra = 1 if shielded else max((damage(foe.mon, m, mon) for m in foe.mon.build.charged
                                                if m.energy <= max(foe.hi, min(c.energy for c in foe.mon.build.charged))),
                                               default=mon.build.hp)
            if self._doubted(mon, hp + extra, turns, foe.mon, mon, "_my_bar_doubt"):
                self._note(obs.t, "my_bar_doubted", read=hp, counted=mon.hp)
                obs = Observation(**{**asdict(obs), "my_hp": None})
        if self.FOE_BAR_DOUBT and obs.foe_hp is not None and obs.my_charged is None and foe is not None:
            hp = round(obs.foe_hp * foe.mon.build.hp)
            if self._doubted(foe.mon, hp, turns, mon, foe.mon, "_foe_bar_doubt"):
                self._note(obs.t, "foe_bar_doubted", read=hp, counted=foe.mon.hp)
                obs = Observation(**{**asdict(obs), "foe_hp": None})

        ahead = self._hit_ahead
        if ahead is not None and obs.my_hp is not None and not obs.foe_charged:
            if ahead[1] is not mon or obs.t - ahead[0] > 3.0:
                self._hit_ahead = None
            elif round(obs.my_hp * mon.build.hp) > ahead[2] + 0.6 * ahead[3]:
                # Our bar still from before their move: it lands a second or so after the look that brings it, the
                # banner still up (2026-11-22, 192148: Crunch taken off Skeledirge, 160 to 55, put back to 160 by the bar
                # at 0.889 under "Arcanine used Crunch!"; 1.6 s later it read 0.397)
                self._note(obs.t, "my_bar_before_hit", read=round(obs.my_hp, 3), counted=mon.hp)
                obs = Observation(**{**asdict(obs), "my_hp": None})
            else:
                self._hit_ahead = None  # the bar shows it now
        hit = self._their_hit_unapplied
        if hit is not None and len(hit) == 4 and obs.my_hp is not None and not obs.foe_charged and hit[1] is mon:
            self._their_hit_unapplied = (*hit, True)  # our bar read since (it may not have caught up yet)

        # What they did to me, from my health bar. After a switch the drop is measured on the Pokémon now in.
        quiet = not thrown and not i_changed and not they_changed
        bar_before = self._my_bar
        if not quiet or (obs.paused or 0.) > TURN:
            self._foe_hit_times.clear()
            self._foe_resume_at = None
            resumed = obs.controls_resumed_at
            if (thrown and foe is not None and resumed is not None
                    and 0 <= obs.t - resumed <= TURN):
                self._foe_hit_clock = (foe, foe.mon.build.fast.id)
                self._foe_resume_at = resumed
        elif foe is not None:
            self._observe_fast_phase(obs, turns, bar_before)
        if obs.my_hp is not None:
            hp = round(obs.my_hp * mon.build.hp)
            drop = mon.hp - hp
            mon.hp = hp
            self._my_bar = (self.turn, mon, hp)
            if they_changed != "faint" and i_changed != "faint":
                if quiet and self.quiet and self.turn > self.hp_turn:
                    foe.steps.append((mon, self.turn - self.hp_turn, drop, not self.stretch))
                    self.stretch = True
                self._their_attacks(obs, drop, my_shields_before)
            elif obs.foe_charged and they_changed != "faint":
                self._their_attacks(obs, None, my_shields_before)
            self.hp_turn = self.turn
        elif obs.foe_charged and they_changed != "faint":
            # My bar was not read this look. If the Pokémon they hit is still the one out, their move's damage
            # is taken off by the rules.
            self._their_attacks(obs, None, my_shields_before,
                                unread=not i_changed and (obs.my_shields is not None or my_shields_before == 0))

        if obs.foe_charged and they_changed != "faint" and foe is not None:
            named = next((m.id for m in foe.mon.build.charged if obs.foe_move in (m.id, m.name)), None)
            fresh = bar_before is not None and bar_before[1] is mon and self.turn - bar_before[0] <= 3
            self._hit_check = dict(turn=self.turn, mon=mon, foe=foe, before=bar_before[2] if fresh else None,
                                   move=named, shielded=me.shields < my_shields_before)
        elif obs.my_hp is not None:
            self._measure_hit(obs.t, mon, foe)

        # What I did to them, from their health bar and my own energy.
        if obs.my_charged is not None and i_changed != "faint" and obs.my_charged < len(mon.build.charged):
            move = mon.build.charged[obs.my_charged]
            mon.energy = max(0, mon.energy - move.energy)
            if move.buff_chance >= 1:
                apply_buffs(mon, foe.mon, move)
            self.my_used[me.active, obs.my_charged] = self.my_used.get((me.active, obs.my_charged), 0) + 1
            blocked = self.foe_shields < foe_shields_before
            self._note(obs.t, "my_charged", move=move.id, shielded=blocked)
            expected = 1 if blocked else damage(mon, move, foe.mon)
            self._my_throw_open = None if blocked or foe_shields_before == 0 else (obs.t, foe, foe_shields_before, foe.mon.hp)
            if obs.foe_hp is not None and they_changed != "faint":
                seen = round(obs.foe_hp * foe.mon.build.hp)
                if not self.TRUST_BAR_AFTER_THROW and foe.mon.hp - seen < 0.6 * expected:  # bar not caught up (old rule)
                    foe.mon.hp = max(1, foe.mon.hp - expected)  # 1 at least, as for ours (_their_attacks)
                    obs = Observation(**{**asdict(obs), "foe_hp": None})
            elif obs.foe_hp is None and not they_changed and (obs.foe_shields is not None or foe_shields_before == 0) \
                    and not _disguised(foe.mon):
                # Their bar was not read this look (it is often still hidden as fighting resumes): take the hit
                # off by the rules, as when the bar lags, instead of leaving their health as it was before the move.
                # Only when the shield counter was read, so that whether it was blocked is known.
                # 1 at least: an estimate (2026-11-22: 21 of theirs put at 0 this way came back with health, a shield
                # counted late or Darmanitan on 48% after a Hydro Cannon); only the game says they fainted
                foe.mon.hp = max(1, foe.mon.hp - expected)
        if obs.foe_hp is not None:
            hp = round(obs.foe_hp * foe.mon.build.hp)
            if obs.my_charged is None and not i_changed and they_changed != "faint":
                landed, self.dealt = _whole_hits(self.dealt + foe.mon.hp - hp, damage(mon, mon.build.fast, foe.mon))
                if obs.my_hits is not None:
                    landed = obs.my_hits
                if not self.by_rhythm:
                    mon.energy = min(ENERGY_CAP, mon.energy + landed * mon.build.fast.energy_gain)
            foe.mon.hp = hp
        if obs.my_energy is not None:
            self.energy_checks += 1  # how well the count holds up where the buttons can be read
            self.energy_off += abs(obs.my_energy - mon.energy)
            # The buttons lag a hit by a look or two, so only a difference that lasts overrules the count.
            off = obs.my_energy - mon.energy
            self.energy_streak = self.energy_streak + 1 if abs(off) > 4 and (off > 0) == (self.energy_last > 0) else int(abs(off) > 4)
            self.energy_last = off
            if self.energy_streak >= 3 and self.trust_my_energy:
                self.energy_streak = 0
                self.energy_fixed += 1
                self._note(obs.t, "my_energy_read", counted=mon.energy, read=round(obs.my_energy, 1))
                mon.energy = int(round(obs.my_energy))  # the buttons are the better witness

        if thrown or i_changed or they_changed:
            if thrown or they_changed or not self.by_rhythm:
                self.beat = self.turn - self.RESTART_LAG  # they start afresh after a charged move or a change of theirs
            if came_out is not None and not thrown:
                self.beat = came_out + (they_changed == "switch")  # a switch costs its turn
                self._their_rhythm(self.foe)
            if thrown or i_changed:
                self.my_beat = self.turn
            self.ahead = 0
            self.taken = self.dealt = 0.0
            self.hp_turn = self.turn
        self.quiet = quiet
        self.quiet_looks = self.quiet_looks + 1 if quiet else 0
        if not quiet:
            self.stretch = False
        elif obs.effects is not None and self.quiet_looks >= 4:
            self._effect_words(obs)
        if obs.my_switch is not None:
            self.my_switch_at = obs.t + obs.my_switch
        me.switch_wait = max(0, round((self.my_switch_at - obs.t) / TURN))
        self.t = obs.t
        self._turns.append((obs.t, self.turn))

    def _observe_fast_phase(self, obs: Observation, turns: int, previous_bar) -> None:
        """Anchor phase independently of the clock used to count energy."""
        foe, mon = self.foe, self.me.mon
        fast = foe.mon.build.fast
        at = obs.foe_hit_at if obs.foe_hits else None
        if at is None and obs.my_hp is not None and self.quiet and turns == 1:
            if previous_bar is not None and previous_bar[:2] == (self.turn - 1, mon):
                drop = previous_bar[2] - round(obs.my_hp * mon.build.hp)
                expected = damage(foe.mon, fast, mon)
                if drop > 0 and abs(drop - expected) <= max(1., expected * .3):
                    at = obs.t
        if at is None or not 0 <= obs.t - at <= fast.turns * TURN:
            return
        key = (foe, fast.id)
        if key != self._foe_hit_clock:
            self._foe_hit_times.clear()
            self._foe_hit_clock = key
        if not self._foe_hit_times or at > self._foe_hit_times[-1]:
            self._foe_resume_at = None
            self._foe_hit_times.append(at)
            del self._foe_hit_times[:-3]

    def foe_phase_odds(self, legacy_busy: int) -> dict[int, float]:
        foe = self.foe
        if foe is None:
            return {}
        fast = foe.mon.build.fast
        period = fast.turns
        if period == 1 or self._foe_hit_clock != (foe, fast.id):
            return {}
        # Project each recent HP step directly in wall time. Fractional turns
        # spread evidence across the neighboring phases. The prior and aging
        # keep one delayed or split bar step from being treated as ground truth.
        votes = {legacy_busy: .5}
        anchors = [(at, 1.) for at in self._foe_hit_times]
        if self._foe_resume_at is not None:
            # The first new attack can begin with the controls or a turn later.
            at = self._foe_resume_at
            anchors.extend(((at, .75), (min(self.t, at + TURN), .5)))
        for at, confidence in anchors:
            age = (self.t - at) / TURN
            if not 0 <= age < 2 * period:
                continue
            elapsed = int(age)
            weight = confidence * (1. - age / (2 * period))
            for turns, share in ((elapsed, 1. - (age - elapsed)), (elapsed + 1, age - elapsed)):
                if share:
                    busy = (-turns) % period
                    votes[busy] = votes.get(busy, 0.) + weight * share
        total = sum(votes.values())
        return {busy: weight / total for busy, weight in votes.items()} if total > .5 else {}

    def _turn_when(self, t: float) -> int:
        """The fighting turn at time t, from the turns counted at the looks around it."""
        k = max(i for i, (when, _) in enumerate(self._turns) if when <= t or i == 0)
        when, turn = self._turns[k]
        nxt = self._turns[k + 1][1] if k + 1 < len(self._turns) else self.turn
        return min(nxt, turn + max(0, round((t - when) / TURN)))

    def their_active_seen(self, t: float, species: str, out_for: float | None = None,
                          form_confirmed: bool = False) -> str | None:
        """Their name, read between looks, says another Pokémon is out: taken now, so a call made before the next look
        (a shield prompt, a throw of ours waiting to start) is made on the one out. The turns since the last look are
        left to the next look, which credits them to the one now out (2026-11-22: 7 of 154 changes of theirs reached
        the tracker 7 to 11 s late, read before a charged move and handed over only at the look after it; Talonflame's
        Flame Charge was met with Florges's count of 0). Returns what _their_active says."""
        if self.foe is None:
            return None
        was = self.foe
        how = self._their_active(Observation(t=t, foe_species=species, foe_form_confirmed=form_confirmed))
        if how not in ("switch", "faint"):
            return how
        if self.by_rhythm:
            came_out = min(self.turn, self._turn_when(t - (out_for or 0.0)))
            if came_out < self.beat:
                # as in update: looks since then credited the old one with the new one's fast moves
                over = (self.beat - came_out) // was.mon.build.fast.turns
                was.lo = max(0, was.lo - over * was.mon.build.fast.energy_gain)
                was.hi = max(0, was.hi - over * was.mon.build.fast.energy_gain)
                was.mon.energy = (was.lo + was.hi) // 2
            self.beat = came_out + (how == "switch")  # a switch costs its turn
        self.ahead = 0
        self.taken = self.dealt = 0.0
        self.hp_turn = self.turn
        self.quiet = self.stretch = False  # the next look's drop in our health spans both: no step for the fit
        return how

    def _measure_hit(self, t: float, mon: Mon, foe: Foe | None) -> None:
        """Their last charged move's damage, from our bar read before it (within 3 fighting turns) and now (within 4
        after), once the bar shows most of it: a ratio for the Pokémon that threw it (Foe.hit_ratios)."""
        check = self._hit_check
        if check is None:
            return
        if self.turn - check["turn"] > 4 or check["mon"] is not mon or check["foe"] is not foe:
            self._hit_check = None
            return
        if check["before"] is None or check["shielded"] or check["move"] is None:
            return
        expected = damage(foe.mon, self.gd.moves[check["move"]], mon)
        lost = check["before"] - mon.hp
        if expected < 25 or lost < 0.6 * expected:
            return  # too small to tell, or the bar has not caught up yet
        foe.hit_ratios.append(round(lost / expected, 3))
        self._hit_check = None
        self._maybe_shadow(t, foe)

    def _maybe_shadow(self, t: float, foe: Foe) -> None:
        """Their Pokémon is a shadow when its charged moves hit ours for 1.13 or more of the rules' damage, by the
        median of two or more measured hits (a shadow does 1.2 times: 2026-11-22, their hits on our Shadow Snorlax
        came to 1.16 and 1.21 of a plain one's; on our others 1.01 to 1.06, single hits up to 1.32). Its health
        share, energy and stages carry over; the name read stays the plain one (form_of)."""
        r = sorted(foe.hit_ratios)
        n = len(r)
        build = foe.mon.build
        shadow = build.species_id + "_shadow"
        if n < 2 or (r[(n - 1) // 2] + r[n // 2]) / 2 < 1.13 or build.species_id.endswith("_shadow") \
                or shadow not in self.gd.species:
            return
        try:
            new = self.gd.build(shadow, [build.fast.id, *(m.id for m in build.charged)], allow_forms=True)
        except (KeyError, ValueError):
            return
        old, mon = build.species_id, foe.mon
        foe.mon = Mon(new, round(max(0, mon.hp) / build.hp * new.hp), mon.energy)
        foe.mon.atk_stage, foe.mon.def_stage = mon.atk_stage, mon.def_stage
        self.form_of[old] = shadow
        self.foes[shadow] = self.foes.pop(old, foe)
        self.order = [shadow if x == old else x for x in self.order]
        self._note(t, "foe_shadow", species=shadow, ratios=r)

    def _doubted(self, target: Mon, hp: int, turns: int, attacker: Mon, whose: Mon, slot: str) -> bool:
        """A reading of target's bar at hp is held back when it is lower than the tracker's count by more than the
        attacker's fast moves could have done in these turns (two more for the timing, and 15% of the bar at least),
        unless the last reading held back was the same within 5%."""
        fast = attacker.build.fast
        room = max((turns // fast.turns + 2) * max(1, damage(attacker, fast, target)), 0.15 * target.build.hp)
        held = getattr(self, slot)
        if target.hp - hp <= room or (held is not None and held[0] is whose and abs(held[1] - hp) <= 0.05 * target.build.hp):
            setattr(self, slot, None)
            return False
        setattr(self, slot, (whose, hp))
        return True

    def their_energy_at_throw(self, fight_seconds: float = 0.0, landed_hits: int = 0) -> tuple[int, int]:
        """Their energy as they throw, asked between looks (at the shield prompt): the count at the last look plus the
        fast moves their rhythm has landed since, the one under way counted, since a charged move goes only once the
        fast move under way has ended (as for ours: in_air in update). fight_seconds: the fight on the screen since
        the last look. Hits seen since that look can catch up the rhythm if it ran behind."""
        foe = self.foe
        if foe is None:
            return 0, 0
        if not self.by_rhythm:
            return foe.lo, foe.hi
        fast = foe.mon.build.fast
        done = self.turn + max(0, round(fight_seconds / TURN)) - self.beat
        uncredited = max(0, landed_hits - self.ahead)
        add = max(uncredited, -(-done // fast.turns)) * fast.energy_gain
        return min(ENERGY_CAP, foe.lo + add), min(ENERGY_CAP, foe.hi + add)

    def their_charge_floor(self) -> int:
        """Minimum payable cost once a real opposing charge has started."""
        foe = self.foe
        build = foe.mon.build
        observed = {move for move, count in foe.used.items() if count > 0}
        legal = {m.id for m in build.charged} | set(self.gd.species[build.species_id]["chargedMoves"])
        # A count can include an inferred move, so retain the full legal pool.
        return min((self.gd.moves[m].energy for m in legal | observed if m in self.gd.moves), default=0)

    def my_switch_tapped(self, t: float) -> None:
        """The player tapped a switch of ours at battle time t: the change it brings is a switch, not a faint."""
        self._my_switch_tap = t

    def my_shield_used(self) -> None:
        """The player shielded their charged move: the look that brings the move takes it as shielded and our shields
        as one fewer, whatever the header says yet (it lags; readings of more are ignored for 8 s)."""
        self._my_shielding = True

    def my_active_corrected(self, kind: str) -> None:
        """The player found another of ours out than it believed, with no switch of ours tapped: the change the next
        look shows is no switch (no switch timer). kind "faint": the one believed out fainted and the game sent in the
        next (our last, sent in unasked; the counter of ours lags it by up to 10 s); "unsure": it may have, and a later
        fall of the counter says so; "none": no faint in it (the game sent in another than the one chosen at the
        replacement prompt, whose faint is already counted)."""
        self._my_correction = kind

    def my_fainted(self) -> None:
        """Ours has fainted (the player saw the prompt to send in the next one): the coming change is a faint."""
        self._my_pending_faint = self.me.mon

    def _my_active(self, obs: Observation) -> str | None:
        """Notice my active Pokémon changing. Returns "switch", "faint" or None."""
        me = self.me
        if obs.my_species is None or obs.my_species == me.mon.build.species_id:
            return None
        slot = next((j for j, m in enumerate(me.team) if m.build.species_id == obs.my_species), None)
        if slot is None:
            if len(me.team) >= 3:
                return None
            me.team.append(Mon(self.gd.default(obs.my_species, allow_forms=True)))  # a team-mate we had not been told about
            self.my_moves_known.append(False)
            self.my_seen_first.append(True)
            slot = len(me.team) - 1
            self._note(obs.t, "my_seen", species=obs.my_species)
        # the counter falling at this look says the one leaving fainted, unless the faints taken already account for
        # the fall (2026-11-22, 191734: Skeledirge's faint, counted 13 s late as the game sent in Melmetal for the
        # Blastoise chosen, put Blastoise at 0)
        down = sum(1 for m in me.team if m is not me.mon and m.hp <= 0)
        counter_says = obs.my_left is not None and obs.my_left < self.my_left and obs.my_left < len(me.team) - down
        if (self._my_pending_faint is me.mon or self._my_correction == "faint"
                or (counter_says and self._my_correction != "none")):
            how = "faint"
            me.mon.hp = 0
            self._last_switch = None  # a change before this one is no longer the one a counter fall could be for
            self._note(obs.t, "my_faint", next=obs.my_species)
        elif self._my_correction is not None:
            # not a switch of ours (my_active_corrected): no switch timer
            how = "corrected"
            me.mon.atk_stage = me.mon.def_stage = 0
            self._last_switch = (obs.t, me.mon, self.my_switch_at, self._my_correction == "unsure", False)
            self._note(obs.t, "my_corrected", to=obs.my_species, unsure=self._my_correction == "unsure")
        else:
            how = "switch"
            me.mon.atk_stage = me.mon.def_stage = 0
            # a switch we tapped is one for sure: a fall of the counter soon after is the one now out fainting
            self._last_switch = (obs.t, me.mon, self.my_switch_at, False, obs.t - self._my_switch_tap < 8.0)
            self.my_switch_at = obs.t + SWITCH_SECONDS
            self._note(obs.t, "my_switch", to=obs.my_species)
        me.active = slot
        self._my_pending_faint = None
        return how

    def _their_active(self, obs: Observation) -> str | None:
        """Notice their active Pokémon changing. Returns "switch", "faint", "first" or None."""
        if obs.foe_species is not None:
            observed = obs.foe_species
            sid = self.known_foe_form(observed)
            if sid is None:
                sid = observed
            elif observed != sid:
                if (obs.foe_form_confirmed and sid != observed + "_shadow"
                        and not self.foes[sid].form_named):
                    self._correct_form(obs.t, self.foes[sid], observed)
                    sid = observed
                else:
                    self.form_of[observed] = sid
            obs = Observation(**{**asdict(obs), "foe_species": sid})
        if obs.foe_species is None or (self.foe and obs.foe_species == self.foe.mon.build.species_id):
            return None
        if obs.foe_species not in self.foes and len(self.foes) >= 3:
            # A team holds three: a fourth name is a misreading, and the one out stays out (2026-11-25, 120840:
            # "Aron" read off "Lucario used Aura Sphere!" made a fourth, and the engine, built for three, failed on
            # 42 decisions over 70 s; 115431: "Marill" for Azumarill)
            if self.foe is not None:
                self._note(obs.t, "foe_misread", species=obs.foe_species)
            return None
        how = "first"
        if self.foe is not None:
            down = sum(1 for f in self.foes.values() if f is not self.foe and f.mon.hp <= 0)
            counter_says = obs.foe_left is not None and obs.foe_left < self.foe_left and obs.foe_left < 3 - down
            if self._foe_pending_faint is self.foe or counter_says:
                how = "faint"
                self.foe.mon.hp = 0
                self._last_foe_switch = None
                self._note(obs.t, "foe_faint", next=obs.foe_species)
            else:
                how = "switch"
                self.foe.mon.atk_stage = self.foe.mon.def_stage = 0
                self._last_foe_switch = (obs.t, self.foe, self.foe_switch_at)
                self.foe_switch_at = obs.t + SWITCH_SECONDS
                self._note(obs.t, "foe_switch", to=obs.foe_species)
        if obs.foe_species not in self.foes:
            # Assume the usual moveset and typical stats for the species until shown otherwise.
            self.foes[obs.foe_species] = Foe(self._usual_build(obs.foe_species))
            if len(self._fast_options(self.foes[obs.foe_species])) == 1:
                self.foes[obs.foe_species].fast_from = "inferred"  # the species has only the one
            told = self.foe_fast.get(obs.foe_species)
            if told in {m.id for m in self._fast_options(self.foes[obs.foe_species])}:
                foe = self.foes[obs.foe_species]
                foe.mon.build = self.gd.build(obs.foe_species, [told, *(m.id for m in foe.mon.build.charged)], allow_forms=True)
                foe.fast_from = "inferred"
                foe.ruled_out = {m.id for m in self._fast_options(foe)} - {told}
            self.order.append(obs.foe_species)
            self._note(obs.t, "foe_seen", species=obs.foe_species)
        self.foe = self.foes[obs.foe_species]
        self._foe_pending_faint = None
        return how

    def _learn_move(self, t: float, foe: Foe, name: str):
        """They threw a charged move we had not assumed: give them that move in place of an unconfirmed one."""
        build = foe.mon.build
        entry = self.gd.species[build.species_id]
        move = next((self.gd.moves[i] for i in entry["chargedMoves"]
                     if i in self.gd.moves and name in (i, self.gd.moves[i].name)), None)
        if move is None:
            return self._other_form(t, foe, name)
        kept = [m.id for m in build.charged if foe.used.get(m.id)]
        spare = [m.id for m in build.charged if not foe.used.get(m.id)]
        charged = ([move.id] + kept + spare)[:max(len(build.charged), 1)]
        foe.mon.build = self.gd.build(build.species_id, [build.fast.id, *charged], level=build.level, ivs=build.ivs, allow_forms=True)
        self._note(t, "foe_move_learned", species=build.species_id, move=move.id)
        return move

    def their_move_named(self, t: float, name: str) -> None:
        """The screen named a charged move of their active Pokémon after the tracker had already had that throw (its
        shield prompt came first): learn the move, and the form it shows, without counting the throw again."""
        foe = self.foe
        if foe is None:
            return
        known = next((m for m in foe.mon.build.charged if name in (m.id, m.name)), None)
        move = known or self._learn_move(t, foe, name)
        # A move in the guessed build named now is a move seen: counted, so a move learned later replaces a guess and
        # not it (2026-11-27, 124932: Quagsire's Stone Edge, guessed and named at 45.6 s, was dropped when Drain Punch
        # was learned at 67.6 s; the shield call at 88.3 s took the move coming for Drain Punch or Aqua Tail, both
        # resisted, and let Stone Edge through: 23 of Araquanid's 24 HP).
        # And the count's attribution gives way to the name (124932 again: Quagsire counted at 48 to 54 could pay only
        # for Aqua Tail, 35, so the throw at 38.8 s was put down to it; the screen then named Stone Edge, 55).
        wrong = foe.attributed if move is not None and foe.attributed not in (None, move.id) else None
        if wrong is not None and foe.used.get(wrong):
            foe.used[wrong] -= 1
        if move is not None and (known is None or foe.unattributed or wrong is not None):
            foe.used[move.id] = foe.used.get(move.id, 0) + 1
        foe.unattributed, foe.attributed = False, None
        pending, foe.pending_spend = foe.pending_spend, None
        if move is not None and pending is not None and 0 <= t - pending[0] <= 12:
            _, lo, hi, gained = pending
            base = (max(lo, move.energy) - move.energy, max(hi, move.energy) - move.energy)
            before = (foe.lo, foe.hi)
            foe.base = base
            foe.lo, foe.hi = (min(ENERGY_CAP, x + gained) for x in base)
            foe.mon.energy = (foe.lo + foe.hi) // 2
            self._note(t, "energy_cost_corrected", move=move.id, before=before, after=(foe.lo, foe.hi))
        check = self._hit_check
        if move is not None and check is not None and check["move"] is None and check["foe"] is foe:
            check["move"] = move.id
        hit, self._their_hit_unapplied = self._their_hit_unapplied, None
        if move is not None and hit is not None and t - hit[0] < 8.0 and hit[1] is self.me.mon:
            # The move went with our bar unread and could have been either of theirs: its damage now it is named
            # (2026-11-22, 184442: Sceptile's Earthquake left Skeledirge on 5%, believed untouched for 3 s; 20 of 153
            # first readings after their throws were over 20% under what the tracker had)
            # (and 2026-11-22, 192542: a guessed move's 20 came off Skeledirge for Snorlax's Earthquake, 105).
            # A bar read since that shows most of the hit is believed; otherwise the hit by the rules.
            mon, before, bar_since = self.me.mon, hit[3], len(hit) > 4
            hurt = 1 if hit[2] else damage(foe.mon, move, mon)
            if not bar_since:
                mon.hp = max(1, before - hurt)  # the rules, in place of any guess
                if not hit[2]:
                    self._hit_ahead = (t, mon, mon.hp, hurt)
            elif before - mon.hp < 0.6 * hurt:
                mon.hp = max(1, min(mon.hp, before - hurt))  # the bar read since had not caught up
            self._note(t, "their_hit_named", move=move.id, shielded=hit[2], hp=mon.hp)

    def _screen_name(self, species_id: str) -> str:
        name = self.gd.species[species_id]["speciesName"]
        return name.split(" (")[0]

    def known_foe_form(self, observed: str) -> str | None:
        """Find the existing slot for a bare name or a different reading of its form."""
        sid = self.form_of.get(observed, observed)
        if sid in self.foes:
            return sid
        name = self._screen_name(sid)
        same = [key for key in self.foes if self._screen_name(key) == name]
        return same[0] if len(same) == 1 else None

    def _usual_build(self, species_id: str):
        """PvPoke's recommended build, or for a species the league's rankings leave out, its likeliest moves at its
        default level (2026-11-08: one unranked species stopped the tracker for a whole Pokémon's stretch)."""
        try:
            return self.gd.default(species_id, allow_forms=True)
        except KeyError:
            odds = self.gd.move_odds(species_id)
            fast = max(odds["fast"], key=odds["fast"].get)
            charged = sorted(odds["charged"], key=odds["charged"].get, reverse=True)[:2]
            return self.gd.build(species_id, [fast, *charged], allow_forms=True)

    def _other_form(self, t: float, foe: Foe, name: str):
        """Their Pokémon threw a move its species cannot have: if exactly one regional form of it can, it is that
        form (2026-11-08: Galarian Stunfisk, named "Stunfisk" on screen, threw Earthquake; the tracker had built the
        regular one, with Thunder Shock and Discharge). Health share, energy and what it has used carry over."""
        build = foe.mon.build
        base = build.species_id.split("_")[0]
        forms = [sid for sid, sp in self.gd.species.items()
                 if sid.split("_")[0] == base and sid != build.species_id and not sid.endswith("_shadow")
                 and any(name in (i, self.gd.moves[i].name) for i in sp.get("chargedMoves", []) if i in self.gd.moves)]
        ranked = {e["speciesId"] for e in self.gd.rankings()}
        if len(forms) > 1 and any(f in ranked for f in forms):
            forms = [f for f in forms if f in ranked]  # Avalanche: Galarian Darmanitan, not its unranked Zen mode
        if len(forms) != 1:
            return None
        form = forms[0]
        move = next(self.gd.moves[i] for i in self.gd.species[form]["chargedMoves"]
                    if i in self.gd.moves and name in (i, self.gd.moves[i].name))
        self._correct_form(t, foe, form, move.id)
        return move

    def _correct_form(self, t: float, foe: Foe, form: str, move_id: str | None = None) -> None:
        """Correct the existing slot in place so a new form never looks like a switch."""
        mon, entry = foe.mon, self.gd.species[form]
        old = mon.build
        fresh = self._usual_build(form)
        fast = old.fast if old.fast.id in entry["fastMoves"] and foe.fast_from == "inferred" else fresh.fast
        used = {m: n for m, n in foe.used.items() if m in entry["chargedMoves"]}
        charged = dict.fromkeys(([move_id] if move_id else []) + [m for m, n in used.items() if n]
                                + [m.id for m in fresh.charged])
        new = self.gd.build(form, [fast.id, *list(charged)[:len(fresh.charged)]], allow_forms=True)
        mon.hp = round(max(0, mon.hp) / old.hp * new.hp)
        mon.build = new
        # Preserve the measured state, but discard move fits learned with the wrong form's stats.
        if fast != old.fast:
            foe.fast_from = "guessed"
        foe.used = used
        foe.ruled_out, foe.misfit, foe.by_move, foe.words = set(), {}, {}, {}
        foe.hit_ratios.clear()
        foe.form_named = move_id is not None
        previous = old.species_id
        self.form_of = {alias: form if target == previous else target
                        for alias, target in self.form_of.items() if alias != form}
        self.form_of[previous] = form
        self.foes[form] = self.foes.pop(previous)
        self.order = [form if sid == previous else sid for sid in self.order]
        self._note(t, "foe_form", was=previous, now=form, move=move_id)

    def _their_rhythm(self, foe: Foe, in_air: bool = False, idle: int = 0) -> None:
        """Credit the fast moves their rhythm says have landed by now."""
        fast = foe.mon.build.fast
        done = self.turn - self.beat - idle
        hits = -(-done // fast.turns) if in_air else done // fast.turns
        if hits > 0:
            self.beat += hits * fast.turns
            self.ahead += hits
            foe.gain(hits * fast.energy_gain)

    def _fit_fast(self, t: float, foe: Foe) -> None:
        """Work out their fast move from the size and rhythm of the steps in my health bar."""
        if sum(1 for step in foe.steps if step[2] > 0) < 3:
            return
        build = foe.mon.build
        options = [m for m in self._fast_options(foe) if m.id not in foe.ruled_out]
        stretches: list[tuple[Mon, list[tuple[int, int]]]] = []  # running totals of turns and health lost
        for target, turns, lost, starts in foe.steps:
            if starts or not stretches:
                stretches.append((target, [(turns, lost)]))
            else:
                run = stretches[-1][1]
                run.append((run[-1][0] + turns, run[-1][1] + lost))

        def misfit(move) -> float:
            """How far the health lost strays from this move landing on its beat without a pause."""
            off = total = 0.0
            for target, run in stretches:
                per_hit = damage(foe.mon, move, target)
                off += min(sum(abs(lost - (turns + phase) // move.turns * per_hit) for turns, lost in run)
                           for phase in range(move.turns))
                total += sum(lost for _, lost in run)
            return off / max(total, 1.0)

        scores = {m.id: misfit(m) for m in options}
        ranked = sorted(options, key=lambda m: scores[m.id])
        best = ranked[0]
        clear = len(ranked) < 2 or scores[best.id] < 0.6 * scores[ranked[1].id] - 0.05
        foe.misfit = {k: round(v, 2) for k, v in scores.items()}
        if not clear or scores[best.id] > 0.3:
            # Not enough to tell the best two apart yet. But a guess that fits far worse than both is dropped for
            # the best, still as a guess (2026-11-08: Raichu's hits fitted Thunder Shock and Spark about equally,
            # so Volt Switch, which fitted neither, was kept all game and their energy counted 16 every 2 s).
            now = scores.get(build.fast.id)
            if best.id != build.fast.id and scores[best.id] <= 0.3 and now is not None and now > 2 * scores[best.id] + 0.15                     and sum(1 for step in foe.steps if step[2] > 0) >= 4:
                self._set_fast(t, foe, best)
                foe.fast_from = "guessed"
            return
        if best.id == build.fast.id:
            foe.fast_from = "inferred"
            return
        if sum(1 for step in foe.steps if step[2] > 0) < 4:
            return  # dropping the usual move takes a little more
        self._set_fast(t, foe, best)

    def their_hit_gaps(self, t: float, gaps: list[float]) -> None:
        """Seconds between their active Pokémon's fast moves landing on my bar, one after another with no charged
        move or change of Pokémon between, timed frame by frame (live: the steps in pogo.android_screen.bars). A fast
        move of n turns lands every n * 0.5 s when its user never pauses, and never more often; the bar shows a hit
        up to a quarter second early or late, and now and then a step is misread.
        - Too slow: a move whose turn is longer than three or more gaps (and a third of them), by 0.35 s, is out
          (2026-11-08: Raichu's hits came 1.0 s apart; the tracker had kept the 4-turn Volt Switch all game).
        - Never at its own pace: after four gaps or more, a move that never once landed within its own turn and a
          bit is out (2026-11-08: Kabutops's hits came 1.2 to 2 s apart; the tracker had the 1-turn Fury Cutter, 4
          energy a hit for Waterfall's 10, and Stunfisk held its moves into a Water Pulse it did not see coming)."""
        foe = self.foe
        if foe is None or not gaps:
            return
        options = [m for m in self._fast_options(foe) if m.id not in foe.ruled_out]
        out = set()
        for m in options:
            short = sum(1 for g in gaps if g < m.turns * TURN - 0.35)
            if short >= 3 and short >= len(gaps) / 3:
                out.add(m.id)
            if len(gaps) >= 4 and min(gaps) > 2 * m.turns * TURN - 0.15:
                out.add(m.id)
        self._drop_fast(t, foe, out)

    def learn_my_move(self, t: float, slot: int, move_id: str) -> int | None:
        """One of ours threw a charged move its assumed moveset did not have (no team sheet, or footage of
        someone else): put it in place of an assumed move not yet seen. Returns its place, or None."""
        mon = self.me.team[slot]
        build = mon.build
        if self.my_moves_known[slot] or move_id not in self.gd.moves \
                or move_id not in self.gd.species[build.species_id]["chargedMoves"]:
            return None
        unseen = [k for k in range(len(build.charged)) if not self.my_used.get((slot, k))]
        if not unseen:
            return None
        ids = [m.id for m in build.charged]
        ids[unseen[-1]] = move_id
        mon.build = self.gd.build(build.species_id, [build.fast.id, *ids], level=build.level, ivs=build.ivs, allow_forms=True)
        self._note(t, "my_move_learned", species=build.species_id, move=move_id)
        return unseen[-1]

    def move_odds(self, foe: Foe) -> dict:
        """What this opposing Pokémon is likely to have, given what has been seen of it so far:
        {"fast": {move id: chance}, "charged": {move id: chance it is one of its two}}."""
        before = self.gd.move_odds(foe.mon.build.species_id)
        if foe.fast_from == "inferred":
            fast = {m: float(m == foe.mon.build.fast.id) for m in before["fast"]}
        else:  # what the usage says, less what is ruled out, weighted by how well each fits the health steps
            fast = spread({m: 0.0 if m in foe.ruled_out else p * math.exp(-3.0 * foe.misfit.get(m, 0.0))
                           for m, p in before["fast"].items()}, 1.0)
        seen = [m for m, n in foe.used.items() if n]
        rest = spread({m: p for m, p in before["charged"].items() if m not in seen},
                      max(0.0, min(2, len(before["charged"])) - len(seen)))
        return {"fast": fast, "charged": {**{m: 1.0 for m in seen}, **rest}}

    def energy_odds(self, foe: Foe) -> dict:
        """{energy: chance}: the count, give or take one fast move, as often as the count has proved to be."""
        gain, out = foe.mon.build.fast.energy_gain, {}
        for off, p in COUNT_ERROR.items():
            e = min(ENERGY_CAP, max(0, foe.mon.energy + off * gain))
            out[e] = out.get(e, 0.0) + p
        return out

    def _fast_options(self, foe: Foe) -> list:
        return [self.gd.moves[i] for i in self.gd.species[foe.mon.build.species_id]["fastMoves"] if i in self.gd.moves]

    def _set_fast(self, t: float, foe: Foe, move) -> None:
        """Change the fast move we believe they have, and count their energy again from where the count restarted."""
        build = foe.mon.build
        foe.mon.build = self.gd.build(build.species_id, [move.id, *(m.id for m in build.charged)], level=build.level,
                                      ivs=build.ivs, allow_forms=True)
        foe.fast_from = "inferred"
        gained, left_over = 0, 0.0
        for target, lost in foe.lost:
            if target is None:
                hits = lost
            else:
                hits, left_over = _whole_hits(left_over + lost, damage(foe.mon, move, target))
            gained += hits * move.energy_gain
        old_hi, old_turns = foe.hi, build.fast.turns
        foe.lo, foe.hi = foe.base
        if foe.pending_spend is not None:
            foe.pending_spend[3] = 0  # gain below reconstructs this entire stretch
        foe.gain(foe.clock // move.turns * move.energy_gain if self.by_rhythm else gained)
        if foe.hi < old_hi and move.turns == old_turns:
            # A move of the same length that charges slower, told apart only by the size of its hits: the top of the
            # range stays where the one believed till now had it, until a charged move of theirs settles it (2026-11-23, 224221: Walrein's Powder Snow refitted as Frost Breath from
            # hits of a pixel or two on our bar, its count put from 64 to 35, and its Earthquake, 65, came 3 s later)
            foe.hi = old_hi
            foe.mon.energy = (foe.lo + foe.hi) // 2
        if foe is self.foe:
            self.taken, self.beat = left_over, self.turn
        self._note(t, "foe_fast_learned", species=build.species_id, move=move.id, misfit=foe.misfit,
                   ruled_out=sorted(foe.ruled_out))

    def _rule_out_fast(self, t: float, foe: Foe, cost: int) -> None:
        """They just paid this much for a charged move. A fast move that could not have earned it, even landing
        without a pause for every turn they have been on the field, is not the one they have."""
        self._drop_fast(t, foe, {m.id for m in self._fast_options(foe)
                                 if foe.base[1] + (foe.clock // m.turns + 1) * m.energy_gain < cost})

    def _effect_words(self, obs: Observation) -> None:
        """The game writes SUPER EFFECTIVE! or NOT VERY EFFECTIVE... when a fast move lands that is one or the
        other. Leaving aside the word my own fast move puts up, a word on screen is their fast move's, and a word
        that never appears while they keep hitting me rules out every fast move that would have shown it."""
        mon, foe = self.me.mon, self.foe
        seen = foe.words.setdefault(self.me.active, {"looks": 0, "super": 0, "weak": 0})
        seen["looks"] += 1
        for word in obs.effects:
            seen[word] += 1
        mine = _word(mon.build.fast.type, foe.mon)
        options = [m for m in self._fast_options(foe) if m.id not in foe.ruled_out]
        out: set[str] = set()
        for word in ("super", "weak"):
            if word == mine:
                continue
            shows = {m.id: _word(m.type, mon) == word for m in options}
            if seen[word] >= 2 and any(shows.values()):
                out |= {i for i, has in shows.items() if not has}
            elif seen[word] == 0 and seen["looks"] >= 8:
                out |= {i for i, has in shows.items() if has}
        self._drop_fast(obs.t, foe, out)

    def _drop_fast(self, t: float, foe: Foe, out: set[str]) -> None:
        options = self._fast_options(foe)
        left = [m for m in options if m.id not in foe.ruled_out and m.id not in out]
        if not left or not out - foe.ruled_out:
            return  # nothing new, or it would rule out everything: then the evidence is at fault
        foe.ruled_out |= out
        if foe.mon.build.fast.id in foe.ruled_out:
            usage = self.gd.move_odds(foe.mon.build.species_id)["fast"]
            self._set_fast(t, foe, min(left, key=lambda m: (foe.misfit.get(m.id, 9.0), -usage.get(m.id, 0.0))))
            if len(left) > 1:
                foe.fast_from = "guessed"  # the best of those left, not yet the only one
        elif len(left) == 1 and foe.fast_from != "inferred":
            foe.fast_from = "inferred"
            self._note(t, "foe_fast_confirmed", species=foe.mon.build.species_id, move=left[0].id,
                       ruled_out=sorted(foe.ruled_out))

    def _their_attacks(self, obs: Observation, drop: int | None, my_shields_before: int, unread: bool = False) -> None:
        """Split a drop in my health into their fast moves and, if they threw one, their charged move.
        unread: my bar was not read, but my Pokémon that was hit is still out and the shield counter was read."""
        mon, foe = self.me.mon, self.foe
        fast = foe.mon.build.fast
        per_hit = damage(foe.mon, fast, mon)
        if not obs.foe_charged:
            landed, clean = 0, drop is not None
            if drop:
                # A hit can show up spread over two looks, so what is left over waits for the next one.
                lost = self.taken + drop
                landed, self.taken = _whole_hits(lost, per_hit)
                landed = min(landed, (self.turn - self.hp_turn) // fast.turns + 1)  # no more than the time allows
                if (abs(lost - landed * per_hit) if landed else -lost) > max(1.0, 0.3 * per_hit):
                    # The drop is not a whole number of their assumed fast move: wrong move, wrong stats, or a misread.
                    clean = False
                    self.warnings += 1
                    self._note(obs.t, "unexplained", what="my health drop", drop=drop, expected_per_hit=per_hit)
                foe.lost.append((mon, drop))
                if landed and not self.by_rhythm and obs.foe_hits is None:
                    foe.gain(landed * fast.energy_gain)
                    # Keep their rhythm if these hits fit it; otherwise restart it from now.
                    on_beat = self.beat + landed * fast.turns
                    self.beat = on_beat if 0 <= self.turn - on_beat < fast.turns else self.turn
            if obs.foe_hits is not None:
                landed, clean = obs.foe_hits, True
                for m in self._fast_options(foe):
                    foe.by_move[m.id] = min(ENERGY_CAP, foe.by_move.get(m.id, 0) + landed * m.energy_gain)
                if landed and not self.by_rhythm:
                    foe.gain(landed * fast.energy_gain)
                    self.beat = self.turn
            if self.by_rhythm and not clean:
                self.ahead = 0  # this look cannot say how many landed
            elif self.by_rhythm:
                # The rhythm does the counting; the hits that are seen keep it in step after a missed look.
                self.ahead -= landed
                if self.ahead < 0:  # more seen than counted: the rhythm was running behind
                    foe.gain(-self.ahead * fast.energy_gain)
                    self.ahead, self.beat = 0, self.turn - self.SEEN_LAG
                elif (self.RESYNC and landed and self.turn - self.hp_turn == 1
                      and (self.turn - self.SEEN_LAG - self.beat) % fast.turns):
                    self.beat = self.turn - self.SEEN_LAG  # one was seen landing this very turn: their next begins now
            self._fit_fast(obs.t, foe)
            return

        moves = [m for m in foe.mon.build.charged if m.energy <= foe.hi] or list(foe.mon.build.charged)
        shielded = self.me.shields < my_shields_before
        named = [m for m in foe.mon.build.charged if obs.foe_move in (m.id, m.name)]
        if obs.foe_move and not named:
            learned = self._learn_move(obs.t, foe, obs.foe_move)
            if learned:
                named = [learned]
        extra = 0  # their fast move in progress lands with the charged move
        if named:
            moves = named
            if drop is not None:
                expected = 1 if shielded else damage(foe.mon, named[0], mon)
                extra = min(1, max(0, round((drop - expected) / per_hit)))
                if drop < 0.6 * expected:  # the bar is still showing the health from before the hit
                    mon.hp = max(1, mon.hp + drop - expected)  # 1 at least: see below
                    if not shielded:
                        self._hit_ahead = (obs.t, mon, mon.hp, expected)
        elif shielded:
            if drop is not None:
                extra = min(1, max(0, round((drop - 1) / per_hit)))
        elif drop is not None and drop < 0.6 * min(damage(foe.mon, m, mon) for m in moves) and not _disguised(mon):
            # Our bar still shows the health from before the hit (it lands after the prompt), and which move is not
            # known: taken off when the screen names it, or now if they could afford one move only (2026-11-22,
            # 185650: Bulldoze left Skeledirge on 55%, believed on 99% until the bar was read 2.5 s later)
            if len(moves) == 1:
                mon.hp = max(1, mon.hp + drop - damage(foe.mon, moves[0], mon))
            else:
                before = mon.hp + drop
                if self.LEAST_HIT:
                    mon.hp = max(1, before - min(damage(foe.mon, m, mon) for m in moves))
                self._their_hit_unapplied = (obs.t, mon, shielded, before)
        elif drop is not None:
            best = min(((abs(drop - damage(foe.mon, m, mon) - j * per_hit), k, j)
                        for k, m in enumerate(moves) for j in (0, 1, 2)))
            moves, extra = [moves[best[1]]], best[2]
        if drop is None and unread and (shielded or len(moves) == 1) and not _disguised(mon):
            # No reading of my bar this look: take the hit off by the rules, as when the bar lags behind it,
            # instead of leaving my health as it was before the move. An unnamed move is taken only when it is
            # the one move they could afford.
            # 1 at least: a hit by the rules is an estimate (their stats are guessed), and only the game says ours
            # fainted (the replacement prompt, the count of ours left). 2026-11-22, 191734: Tinkaton's Bulldoze, our bar
            # unread, put Melmetal from 76 to 0; it lived on 1%, was left off the bench at the next prompt, and the
            # bot tapped for one card where there were two, 21 times, until the game sent in Melmetal itself.
            before = mon.hp
            mon.hp = max(1, mon.hp - (1 if shielded else damage(foe.mon, moves[0], mon)))
            if not shielded:
                self._hit_ahead = (obs.t, mon, mon.hp, before - mon.hp)
            if not named:  # a guess at the move: put right when the screen names it (their_move_named)
                self._their_hit_unapplied = (obs.t, mon, shielded, before)
        elif drop is None and unread and not _disguised(mon):
            # which move is not known yet: the least of them now, the named one's in its place when the screen names it
            before = mon.hp
            if not shielded and self.LEAST_HIT:
                mon.hp = max(1, mon.hp - min(damage(foe.mon, m, mon) for m in moves))
            self._their_hit_unapplied = (obs.t, mon, shielded, before)
        self._rule_out_fast(obs.t, foe, min(m.energy for m in moves))
        if foe.by_move:
            # Hits counted frame by frame: a fast move that would have left it short of the cheapest move it could
            # have thrown, by more than one hit (one can land unseen as the charged move starts), is ruled out.
            cost, short = min(m.energy for m in moves), set()
            for m in self._fast_options(foe):
                have = foe.by_move.get(m.id, 0) + (extra + 1) * m.energy_gain
                if have < cost:
                    short.add(m.id)
                foe.by_move[m.id] = max(0, min(ENERGY_CAP, foe.by_move.get(m.id, 0) + extra * m.energy_gain) - cost)
            self._drop_fast(obs.t, foe, short)
        before, by_clock = [foe.lo, foe.hi], foe.by_clock()
        if foe.hi < min(m.energy for m in moves) <= by_clock:
            foe.hi = by_clock  # the count missed hits while the bars were hidden; the clock is the ceiling
        foe.pending_spend = [obs.t, foe.lo, foe.hi, 0] if not obs.foe_move else None
        foe.spend([m.energy for m in moves])
        if extra and not self.by_rhythm:
            foe.gain(extra * fast.energy_gain)
        foe.base, foe.lost, foe.clock = (foe.lo, foe.hi), [], 0
        if len(moves) == 1:
            foe.used[moves[0].id] = foe.used.get(moves[0].id, 0) + 1
        foe.unattributed = len(moves) != 1
        foe.attributed = moves[0].id if len(moves) == 1 else None
        if len(moves) == 1 and moves[0].buff_chance >= 1:
            apply_buffs(foe.mon, mon, moves[0])
        self._note(obs.t, "foe_charged", move=moves[0].id if len(moves) == 1 else None, shielded=shielded,
                   energy=[foe.lo, foe.hi], energy_before=before, energy_before_by_clock=by_clock)


def _disguised(mon: Mon) -> bool:
    """A Pokémon whose disguise may take a charged move for 1 damage (Mimikyu). The tracker does not follow the
    disguise breaking, so the rules' damage is not trusted for it when the bar is not read."""
    rule = mon.build.rule
    return bool(rule and rule.get("trigger") == "charged_move_damage" and rule.get("effect") == "protect")


def _word(move_type: str, target: Mon) -> str | None:
    """The word the game shows when a move of this type lands on this Pokémon."""
    x = effectiveness(move_type, target.build.types)
    return "super" if x > 1.01 else "weak" if x < 0.99 else None


def _whole_hits(lost: float, per_hit: int) -> tuple[int, float]:
    """How many whole fast moves a loss of health amounts to, and what is left over."""
    landed = max(0, round(lost / per_hit))
    return landed, (0.0 if landed else lost)  # only a part-hit waits; a mismatch must not pile up


def _pokemon(mon: Mon, known_from: str, moves_from: str, used: dict, stats_assumed: bool, cp: int | None,
             fast_from: str | None = None) -> dict:
    b = mon.build
    return {
        "species": b.species_id, "name": b.name, "types": list(b.types), "known_from": known_from,
        "cp": cp if cp is not None else b.cp, "cp_read_from_screen": cp is not None,
        "stats_assumed": stats_assumed, "level": b.level, "ivs": list(b.ivs),
        "hp": max(mon.hp, 0), "hp_max": b.hp, "hp_share": round(max(mon.hp, 0) / b.hp, 3),
        "energy": mon.energy, "fainted": mon.hp <= 0,
        "attack_stage": mon.atk_stage, "defense_stage": mon.def_stage,
        "fast_move": {"id": b.fast.id, "name": b.fast.name, "type": b.fast.type, "turns": b.fast.turns,
                      "energy_gain": b.fast.energy_gain, "known_from": fast_from or moves_from},
        "charged_moves": [{"id": m.id, "name": m.name, "type": m.type, "energy": m.energy,
                           "known_from": "seen" if used.get(m.id) else moves_from, "times_used": used.get(m.id, 0)}
                          for m in b.charged],
    }


def _move_facts(user: Mon, move, target: Mon, charged: bool) -> dict:
    """What a move does right now: damage on the Pokémon in front of it, stat changes included."""
    facts = {"id": move.id, "name": move.name, "type": move.type, "damage": damage(user, move, target)}
    if charged:
        facts["energy"] = move.energy
    else:
        facts.update(energy_gain=move.energy_gain, turns=move.turns)
    return facts


def _matchup(t: Tracker, full: bool) -> dict:
    """Every move in play between the two active Pokémon, with its damage and energy, from PvPoke's data."""
    mine, foe = t.me.mon, t.foe
    theirs = foe.mon
    out = {
        "ours": {
            "fast": _move_facts(mine, mine.build.fast, theirs, False),
            "charged": [dict(_move_facts(mine, m, theirs, True), ready=mine.energy >= m.energy) for m in mine.build.charged],
        },
        "theirs": {
            "stats_assumed": True,  # their damage on us can be off by a point or two until their stats are known
            "fast": _move_facts(theirs, theirs.build.fast, mine, False),
            "charged": [dict(_move_facts(theirs, m, mine, True), could_be_ready=foe.hi >= m.energy, surely_ready=foe.lo >= m.energy)
                        for m in theirs.build.charged],
        },
    }
    if full:  # everything their species can have, for when they turn out not to run the usual moves
        entry = t.gd.species[theirs.build.species_id]
        out["theirs"]["every_fast_move_possible"] = [_move_facts(theirs, t.gd.moves[i], mine, False)
                                                     for i in entry["fastMoves"] if i in t.gd.moves]
        out["theirs"]["every_charged_move_possible"] = [_move_facts(theirs, t.gd.moves[i], mine, True)
                                                        for i in entry["chargedMoves"] if i in t.gd.moves]
    return out


def state(tracker: Tracker, full: bool = False) -> dict:
    """The whole picture of the game right now, as plain data.

    known_from says how we know each thing: "team_sheet" (we were told), "seen" (the screen
    showed it) or "guessed" (the usual choice for that species, not yet confirmed).
    "matchup" gives the damage and energy of every move between the two active Pokémon;
    with full=True it also lists every move the opponent's species could have.
    """
    t, me = tracker, tracker.me
    mine = []
    for j, mon in enumerate(me.team):
        used = {mon.build.charged[k].id: n for (slot, k), n in t.my_used.items() if slot == j}
        mine.append(_pokemon(mon, "seen" if t.my_seen_first[j] else "team_sheet",
                             "team_sheet" if t.my_moves_known[j] else "guessed", used,
                             stats_assumed=not t.my_moves_known[j], cp=t.my_cp.get(j)))
    theirs = []
    for species in t.order:
        foe = t.foes[species]
        entry = _pokemon(foe.mon, "seen", "guessed", foe.used, stats_assumed=True, cp=foe.cp, fast_from=foe.fast_from)
        entry["energy_range"] = [foe.lo, foe.hi]
        entry["energy_by_clock"] = foe.by_clock()
        odds, energy = tracker.move_odds(foe), tracker.energy_odds(foe)
        entry["energy_odds"] = {str(e): round(p, 2) for e, p in sorted(energy.items())}
        entry["fast_move_odds"] = {m: round(p, 2) for m, p in sorted(odds["fast"].items(), key=lambda x: -x[1]) if p >= 0.005}
        entry["charged_move_odds"] = {m: round(p, 2) for m, p in sorted(odds["charged"].items(), key=lambda x: -x[1]) if p >= 0.005}
        # Chance each charged move could be thrown right now: they have it, and they have the energy.
        entry["ready_odds"] = {m: round(p * sum(q for e, q in energy.items() if e >= tracker.gd.moves[m].energy), 2)
                               for m, p in sorted(odds["charged"].items(), key=lambda x: -x[1]) if p >= 0.005}
        entry["fast_move"]["misfit"] = foe.misfit
        theirs.append(entry)
    view = t.view() if t.foe else None
    return {
        "t": round(t.t, 2), "fighting_turns": t.turn, "warnings": t.warnings,
        "matchup": _matchup(t, full) if t.foe else None,
        "me": {
            "active": me.active, "shields": me.shields, "left": t.my_left,
            "switch_ready_in": round(max(0.0, t.my_switch_at - t.t), 1), "pokemon": mine,
        },
        "opponent": {
            "active": t.order.index(t.foe.mon.build.species_id) if t.foe else None,
            "shields": t.foe_shields, "left": t.foe_left,
            "unseen": t.foe_left - sum(1 for f in t.foes.values() if f.mon.hp > 0),
            "switch_ready_in": round(max(0.0, t.foe_switch_at - t.t), 1),
            "fast_move_turns_left": view.foe_busy if view else None,
            "pokemon": theirs,
        },
    }


def describe(obs: Observation) -> dict:
    """An Observation as a plain dictionary without the empty fields, for logging."""
    return {k: v for k, v in asdict(obs).items() if v is not None and v is not False}
