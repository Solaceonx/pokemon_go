# ManGo on the phone: changes for the next trial

This file lists changes to the ManGo adapter ([mango_engine.py](../../scripts/live/mango_engine.py)) and to
[play_android.py](../../scripts/live/play_android.py) that should make ManGo win more on the phone. Changes 1 to
8 come from the 2026-12-09 trial (23 ranked Mega Great League battles, run on this branch's `2eb6286` with changes
that were not committed), a replay of its logs through ManGo, and simulations in ManGo's battle simulator. They
were written 2026-12-10. Changes 9 to 11 come from the 2026-12-10 ranked run (50 battles, 25 won; logs on
`mango-ranked-logs-2026-12-10`) and were added 2026-12-11.

| # | Change | Status |
|---|---|---|
| 1 | Use a ManGo checkout with no patches | ready, code below |
| 2 | Load the league's own data, with PvPoke's top teams as ManGo's team list | ready, optional (no effect measured) |
| 3 | Give ManGo the energy reading the taps use | ready, code below; make change 9 with it |
| 4 | Turn the low-health throw rules off when ManGo plays | ready, code below |
| 5 | Log ManGo's view at every decision | ready, code below |
| 6 | ManGo's standard search settings instead of the adapter's | tested: no change, keep the adapter's |
| 7 | Keep or drop the adapter's own switch and shield bars | tested: no change, keep them |
| 8 | Throws refused for "energy unconfirmed on current frame" | tap layer, for you to look at |
| 9 | Fix change 3 so the look-ahead asks ManGo about the energy ahead | ready, in the patch; most important of 9 to 11 |
| 10 | The low-health guard reads the red sliver of our health bar | ready, in the patch; small |
| 11 | The matchup guard logs which test held a throw, and holds an unread name 1 s at most | ready, in the patch; small |
| — | `save_the_low_one`, `bad_lead`, `farm_down`, the last-Pokémon shield, the charge-timing wait | tested: no change needed |

Changes 1 to 5 were made and tested on a local copy of this branch at `6c00040` (see "Checking changes 1 to 5"
at the end). Changes 3 and 4 matter most: in simulation, the energy error cost 15 points and the throw rules 10.
The 2026-12-10 run had changes 1, 4 and 5 (its logs show the throw rules off and a view at every decision), and
most likely change 3. Changes 9 to 11 are in
[bridge-fixes-2026-12-10.patch](bridge-fixes-2026-12-10.patch) (see "The 2026-12-10 run" below). They haven't
been played on the phone yet.

Make the changes on this branch, not on `main`. The adapter replaces all of ManGo's moves with this repository's
`data/gamemaster.json`. This branch's copy matches PvPoke's game master of 2026-12-09 on every move, including
the 2026-12-06 rebalance of Brutal Swing, Cross Chop, Dig, Heat Wave, Mud Bomb, Rock Slide, Rock Throw and
Triple Axel. The copy on `main` is PvPoke's of 2026-10-04 and differs on 13 moves, so don't bring it over.

In this file:

- **Points** are percentage points of win rate.
- **±** is a 95% interval, compared battle by battle. Each version played the same battles: the same opponent
  team and the same random seed.
- **The simulations** play the trial's team (Clodsire, Rillaboom, Clefable) against PvPoke's 48 top Mega Great
  League teams. ManGo's regular bot plays those teams.

## What the trial showed

The adapter ran ManGo's bot, pomcp-rt, with settings of its own:

- 48 particles and depth 4;
- switches considered only at a new matchup or in the pause after a charged move;
- Great League data with no team list;
- 125 ms per action once asked.

What went wrong, most important first:

1. **The low-health throw rules cost games.** These are the `throw_before_fainting` and `throw_before_theirs`
   rules and the armed low-health throw in `play_android.py`. They made 36% of the trial's charged-move throws.
   In simulation, with the energy known exactly, adding them to ManGo cost 9.7 ± 4.9 points over 288 battles
   each way: 49.3% without them, 39.6% with them. They made the result worse in 41 battles and better in 13.
   - In battles where `throw_before_fainting` fired: −14.3 points (better in 10, worse in 36).
   - In battles where `throw_before_theirs` fired: −18.2 points (better in 3, worse in 19).
   - `farm_down` fired in 6 battles: better in 3, worse in none. Keep it.
2. **ManGo was told a different energy from the one the taps used.** `engine_sees` gave ManGo the tracker's
   count of our energy (raised to `paid_bounds`). The taps and the rules went by `self.energy()`, the reading
   of the charged-move buttons. At most readings in the trial the two were about one fast move apart, in either
   direction. At 33 of the trial's 50 rule throws, ManGo had been told the move was not paid for yet, and 26 of
   those throws then went off. So many rule throws covered for ManGo not knowing it could throw. In simulation,
   showing ManGo its energy one fast move short on a random half of its decisions cost 15.1 ± 9.2 points over
   192 battles. Adding the throw rules on top didn't win that back: 3.6 ± 5.9 points more were lost.
3. **The data lacked 20 of the 51 species the trial met.** mango-pomdp now has all of them except Mewtwo,
   which PvPoke doesn't rank at 1500 CP (change 1).
4. **The adapter's planner overrides shield less.** On the phone, ManGo shielded about 38% of the prompts. When
   the same prompts were replayed through ManGo with its standard settings, it shielded 53%. In simulation,
   only the version with the adapter's overrides shields as rarely as on the phone (change 7).

What was not the problem:

- **ManGo's own decisions.** At the views the log records in full (throws, switches, rule throws and shield
  prompts), ManGo re-run offline agreed with the phone's choice 59% of the time. ManGo re-run against itself
  with another random seed agrees 70% of the time. So on the phone it decided much as it does offline.
- **Thinking time.** In simulation with the trial's settings, the 125 ms cap won 44.8%. Thinking through every
  wait won 47.2% (+2.4 ± 7.4 points), and no time limit at all won 44.8% (+0.0 ± 7.5), over 288 battles each.
  This test is `experiments/ponder_ablation.py` in mango-pomdp.

## Ready to implement

### 1. A ManGo checkout with no patches

mango-pomdp `main`, from commit `504a38d` on, has `gamedata.using_data`. This is the scoped data override that
`upstream-code.patch` added, and it keeps the same name and use. It is now a `ContextVar`, so it holds per
thread or task.

That commit also has the December data with the trial's missing species. Every Pokémon and move already in the
files is unchanged, and so are the teams.

In `handoff/mango/README.md`, make "Set up the engine checkout" this:

```sh
git clone https://github.com/Jovenstriker/mango-pomdp.git ../mango-pomdp-phone
export POGO_MANGO="$(cd ../mango-pomdp-phone && pwd)"
unset POGO_LAB
```

Move the current instructions (ManGo `ded6198` with the two patches) under a heading such as "Reproducing the
2026-12-09 trial", and say there that the trial ran this repository at `2eb6286`, with changes that were not
committed.

### 2. The league's own data and team list

ManGo's bot is built and tested with a team list:

- PvPoke's top teams;
- a 15% chance that the opponent's team is on the list;
- behind the list, a prior over every Pokémon PvPoke ranks.

The adapter loaded `great_league.json` for every battle. That file has no team list, so ManGo fell back to an
unstructured prior and guessed the opponent's unseen Pokémon with no knowledge of which teams are common.
`mega_great_league.json` has PvPoke's top Mega teams, with `source == "pvpoke"`. Its other teams (`yours`,
`faced`) are not PvPoke's, so filter them out.

In simulation the team list made no difference to the win rate (−0.5 ± 9.2 points over 192 battles), so this
change is optional. It does make the adapter load the data of the league it is playing.

In `scripts/live/mango_engine.py`, `MangoEngine.__init__`, add `import os` at the top and make these changes:

```diff
-        self.data = gamedata.GameData(checkout / "data" / "great_league.json")
+        # The league's own data: Mega Great League's file has PvPoke's top teams, which ManGo's bot is built to
+        # expect (its team list); POGO_MANGO_FORMAT names a file outright.
+        league = (getattr(live_data, "league_name", "") or "").lower()
+        self.format = os.environ.get("POGO_MANGO_FORMAT") or ("mega_great_league" if "mega" in league else "great_league")
+        self.data = gamedata.GameData(checkout / "data" / f"{self.format}.json")
```

```diff
         prior = TeamPrior(self.data, structured=False)
-        teams = [team for team in self.data.teams if unsupported_forms.isdisjoint(team.species)]
+        # PvPoke's top teams, as pomcp-rt has them in ManGo's arena: a structured prior over every ranked Pokemon
+        # behind the list, and a 15% chance the opponent's team is on it.
+        teams = [team for team in self.data.teams
+                 if team.source == "pvpoke" and unsupported_forms.isdisjoint(team.species)]
         if teams:
-            prior = TeamListPrior(self.data, teams, fallback=prior, listed_share=0.8)
+            prior = TeamListPrior(self.data, teams, fallback=TeamPrior(self.data, top_n=len(self.data.ranked)),
+                                  listed_share=0.15)
```

In `scripts/live/play_android.py`, `main()`, pass on the league as read from the screen:

```diff
     gd = GameData(league=a.cp)  # the engine's opponents and the guessed movesets are the league's
+    gd.league_name = a.league or ""  # as read on screen ("Great League: Mega"): MangoEngine picks its data by it
```

Document `POGO_MANGO_FORMAT` in the README. `great_league`, or any other file in ManGo's `data/`, names the
data outright.

### 3. ManGo decides on the energy the taps use

In `play_android.py`, `engine_sees()`, inside the `try:` just after `bounds = self.paid_bounds()`:

```diff
             bounds = self.paid_bounds()
+            if getattr(self, "mango", None):
+                # ManGo on the energy the taps and the rules go by: the buttons' reading while fresh, else the count,
+                # never under what the names show paid for.
+                have = self.energy()
+                if have is not None:
+                    me.energy = int(have)
+                me.energy = max(me.energy, self.paid_floor_now())
             if bounds is not None:
                 me.energy = max(me.energy, bounds[0])
```

The margin `engine_sees` adds to the opponent's energy is left as it is.

**Make change 9 with this one.** As written above, change 3 also overwrites the energy that `look_ahead` sets
before it asks ManGo whether to throw once the fast move under way has paid. ManGo is then asked about the
energy as it is, answers "fast", and no throw is armed. On 2026-12-10 this happened at every look ahead.

### 4. Turn the low-health throw rules off for ManGo

These rules stay as they are for the native engine. `POGO_MANGO_RULES=1` turns them back on for ManGo. Turn
them off even if change 3 leaves ManGo's energy imperfect: with the energy one fast move short, the rules still
cost 3.6 ± 5.9 points (see "What the trial showed").
`farm_down`, `save_the_low_one`, `bad_lead`, `kept_throw` and the charge-timing wait stay on.

Near the other module-level settings:

```python
# The low-health throws over ManGo's answers (throw_before_fainting, throw_before_theirs, the armed low-health throw):
# off unless POGO_MANGO_RULES=1. In ManGo's simulator, with its own count of the energy (2026-12-10), the trial's
# bot won 49.3% without them and 39.6% with them over 288 battles each (-9.7 +/- 4.9 points).
MANGO_RULES = _os.environ.get("POGO_MANGO_RULES") == "1"
```

In `Player.__init__`, after the `MangoEngine` is made:

```python
        self.throw_rules = not self.mango or MANGO_RULES
```

Add `and getattr(self, "throw_rules", True)` to the conditions of the `throw_before_fainting` branch (the one
with `hp_share < 0.35 and affordable`) and of the `throw_before_theirs` branch (the one with
`affordable and view.me.shields == 0`). Then guard the armed low-health throw:

```diff
-        due = self.low_throw_ahead(t, view, mon, have, soon)
+        due = self.low_throw_ahead(t, view, mon, have, soon) if getattr(self, "throw_rules", True) else None
```

### 5. Log ManGo's view at every decision

The trial's log has a full view only at throws, switches, rule throws and shield prompts. ManGo's fast-move
decisions and replacements have none, so they can't be replayed. Log the view at every ManGo decision:

```diff
-                    if self.decision != FAST or ready is not None or search_charges:  # view as the engine saw it (their energy
+                    if self.decision != FAST or ready is not None or search_charges or getattr(self, "mango", None):  # view as the engine saw it (their energy
```

### A test

In `tests/test_mango_engine.py`, add this test, which checks that a Mega league loads the Mega data and
PvPoke's team list:

```python
    def test_mega_league_uses_its_data_and_team_list(self):
        from mango_pomdp.team_prior import TeamListPrior

        self.data.league_name = "Great League: Mega"
        try:
            engine = MangoEngine(self.data, os.environ["POGO_MANGO"], SimpleNamespace(cap_ms=300, act=self.fallback),
                                 self.log, seed=7)
        finally:
            del self.data.league_name
        self.assertEqual(engine.format, "mega_great_league")
        self.assertIsInstance(engine.planner.prior, TeamListPrior)
        self.assertTrue(all(team.source == "pvpoke" for team in engine.planner.prior.teams))
        view = self.view("clefable")
        self.assertIn(engine.act(view), view.legal())
        self.assertFalse(self.logs)
        self.assertFalse(self.fallback_calls)
        self.assertEqual(self.engine.format, "great_league")  # no league read: as before
```

## Tested in simulation: no change needed

These were played in ManGo's simulator over 192 battles each: the 48 teams on 4 seeds, every version on the
same battles. The baseline is the adapter's search settings with ManGo's own choices, which means without
`LivePlanner`'s overrides. It won 47.9% of these battles.

| Version | Win | vs the baseline | Shields per prompt | Switches per battle |
|---|---|---|---|---|
| ManGo's standard pomcp-rt | 46.9% | −1.0 ± 9.9 | 49% | 2.55 |
| baseline + switching at any free turn | 43.2% | −4.7 ± 8.8 | 47% | 2.38 |
| baseline + team list (change 2) | 47.4% | −0.5 ± 9.2 | 44% | 2.15 |
| baseline + 200 particles, depth 8 | 37.0% | −10.9 ± 9.1 | 50% | 2.29 |
| baseline + `LivePlanner`'s overrides (change 7) | 46.9% | −1.0 ± 8.2 | 37% | 1.82 |
| baseline, energy one fast move short half the time | 32.8% | −15.1 ± 9.2 | 49% | 2.14 |
| the same + the low-health throw rules | 29.2% | −18.8 ± 8.8 | 49% | 2.12 |

### 6. Keep the adapter's search settings

ManGo's standard pomcp-rt uses 200 particles, depth 8, switching at any free turn, and the team list. It did no
better than the adapter's 48 particles, depth 4 and switching only at a new matchup or in the pause
(−1.0 ± 9.9 points). The bigger search on its own did worse (−10.9 ± 9.1). Keep the planner as it is:
`particles=48, rollouts=96, depth=4, switch_at="zero-turn"`.

These simulations gave every version all 96 search rounds per decision, with no clock. ManGo's standard
settings need more time per decision than the adapter's:

- each round at depth 8 takes about twice as long as at depth 4;
- with switches allowed at any free turn, the bot has a real choice to search on every turn.

On the phone's 125 ms they could only do worse, so they weren't tested under the clock.

### 7. Keep `LivePlanner`'s switch and shield bars

`LivePlanner` in `mango_engine.py` changes some of ManGo's choices:

- a voluntary switch outside the pause must beat staying in by 0.10 per unseen opponent Pokémon, averaged over
  the search rounds;
- the default is never a switch;
- at a shield prompt with a bench, when the default is not to shield, the bar for shielding is raised to at
  least `z = 1.5`;
- `_blind_default` shields when the worst likely charged move would knock our Pokémon out.

These overrides bring shielding down to 37% of prompts, from 44 to 50% without them. That is close to the
phone's 38%. They also bring switches down to 1.8 per battle, from about 2.2 without them. Neither changed the
win rate (−1.0 ± 8.2 points), so leave `LivePlanner` as it is.

The simulator doesn't model some of what `LivePlanner` does, so those parts weren't tested:

- the warm start from pondered trees;
- the 0.23 s limit on shields and replacements;
- the draws from `energy_odds` and `phase_odds`;
- the `move_counts` model of the opponent's throws.

## 8. Throws refused for unconfirmed energy (tap layer)

Three of the trial's 23 battles had a Drum Beating throw refused over and over with `throw_cancelled`, "energy
unconfirmed on current frame":

| Log | Refused | Then |
|---|---|---|
| `runs/live/20261209-230803.jsonl` | 31.9–33.0 s, 23 times | Rillaboom fainted with the move unthrown (Clefable came in at 33.4 s) |
| `runs/live/20261209-231943.jsonl` | 88.8–92.0 s, 69 times | thrown at 93.9 s |
| `runs/live/20261209-224120.jsonl` | 109.3–111.4 s, 52 times | thrown at 112.9 s |

There were also 4 `throw_held` events, "button not drawn", of about 1.0 s each (Earthquake, Mystical Fire,
Stone Edge, Moonblast). Two ways to cut the delay:

- allow the throw when an earlier frame confirmed it was paid for, or when `paid_floor_now()` covers it;
- cap how long a refused throw can wait.

On 2026-12-10 this refusal was the first thing in the way of 8 throws that never went out, mostly after ours had
fainted.

## The 2026-12-10 run

ManGo played 50 ranked battles and won 25, with changes 1, 4 and 5 and most likely change 3. The low-health throw
rules were off, but other parts of the live player still stood between ManGo's answers and the taps. This section
counts every time that happened, measures each in ManGo's simulator, and gives the three fixes the numbers support.
All three are in [bridge-fixes-2026-12-10.patch](bridge-fixes-2026-12-10.patch), with tests.

The simulations are as in "Tested in simulation" above: 192 battles, the same for every version. The baseline is
the adapter's settings with ManGo's own choices and no overrides, at 47.9%. Each override was rebuilt from
`play_android.py` as it is on this branch, with how often it fired taken from the 2026-12-10 logs. In every
version, the battles where the override never fired came out the same as the baseline.

### What stopped ManGo's throws

ManGo asked for a charged move 404 times. Here a request is one ask, or the same ask repeated on looks no more
than 1.5 s apart, for the same Pokémon. 262 throws went out and 142 didn't. Of those 142, by the first thing
logged in the way:

| What stopped it | Never thrown |
|---|---|
| Tapped, but their charged move came first (`throw_beaten`) | 44 |
| `charge_timing_wait` | 25 |
| `throw_cancelled`, "charge matchup changed on screen" | 18 |
| Nothing logged | 13 |
| `throw_cancelled`, "attacker faint or HP bar gone" | 10 |
| `throw_cancelled`, "energy unconfirmed on current frame" (change 8) | 8 |
| `farm_down` | 3 |
| `hold_for_better` | 1 |
| Other checks, working as meant: `throw_waits` 6, "button not drawn" 4, "active changed" 4, "target bar and buttons disappeared" 3, `throw_fainted` 2, "fresh paid button or target lost" 1 | 20 |

From the first ask to the throw starting took a median of 1.79 s with nothing in the way, and 2.51 s after a
refusal or a wait.

Three parts of the live player did not work as meant:

- **The look-ahead never armed a throw.** As a result, many throws went one fast move late. See change 9.
- **The low-health guard refused Pokémon still in.** Of the 34 low-health refusals, 23 came after ours had
  fainted, which is the guard doing its job. The other 11 refused a Pokémon still in: it hit or was hit
  afterwards. That is 11 of the 48 throws asked for under 10% health. See change 10.
- **The matchup guard held throws with nothing changed.** In 85 of its 87 refusals the same two Pokémon were out
  and no switch was seen. See change 11.

### 9. Fix change 3 so the look-ahead asks about the energy ahead

A tap made during a fast move is the game's next action. So a fast tap after the hit that pays for a charged move
puts another fast move before the throw. `look_ahead` is there to stop that: it asks the engine whether it would
throw once the fast move under way has paid. If the answer is yes, it arms the throw: no more fast taps, and the
charged tap as soon as the button lights. On 2026-12-10 it never armed one:

| | 2026-12-09 | 2026-12-10 |
|---|---|---|
| Throws armed on ManGo's answer | 53 | 0 |
| Looks ahead where ManGo said "fast" | 65 | 733 |
| Looks ahead whose search picked up the decision before's (the energy as it was) | 2 of 40 | 219 of 219 |
| Throws with a fast move of ours started in the second before the charged tap | 45 of 139 (32%) | 146 of 322 (45%) |
| Their charged move came first, after such a throw | 12 of 45 (27%) | 35 of 146 (24%) |
| Their charged move came first, after any other throw | 9 of 94 (10%) | 21 of 176 (12%) |

On 2026-12-09, 6 of the 30 armed throws had a fast move first (20%), against 39 of the 109 that weren't armed
(36%).

ManGo keeps a search under a key that includes our energy. On 2026-12-10, every look ahead picked up the search
of the decision just before it, so ManGo was asked about the energy as it was, not the energy ahead. Change 3, as
written in this file, does exactly this: `engine_sees` sets ManGo's energy to the buttons' reading, overwriting
the `int(soon)` that `look_ahead` set.

For example, in `20261210-132859` at 7.95 s, Clefable had 45 energy and Moonblast costs 50. The look ahead set
54, but ManGo's search went on from the 37 rounds of the decision before, and ManGo said "fast".

The fix sets the energy ahead again inside `engine_sees`:

```diff
         try:
             with self.engine_sees():
+                # engine_sees gives ManGo the buttons' reading (change 3): asked ahead, it is the energy the move under
+                # way brings (2026-12-10: asked about the reading, ManGo said 'fast' and no throw was armed in 898 looks)
+                me.energy = int(soon)
                 if self.offline_charge_search() and getattr(self.engine, "charge_window_search", False):
```

**Simulated cost.** Sending 30% of throws one fast move late cost 8.9 ± 7.5 points: 39.1%, over 192 battles. The
30% comes from the 96 of 319 throws on 2026-12-10 where a fast move of ours started between the start of ManGo's
search and the charged tap. This is the only effect on the throw path that measured above noise. The fix's own
gain wasn't simulated. It brings the look-ahead back to how it ran on 2026-12-09.

### 10. The low-health guard reads the red sliver of our bar

`charge_attacker_unsafe` refuses a throw when ours is under 10% health and our bar is missing from
`screen.bars()`. But `bars()` needs the bar's light borders, which the thin red sliver at low health hides.
`bars_held()` read the sliver at those moments, at 0.03 to 0.09. The fix adds a check that reads the bar the same
way, without giving out or keeping a reading.

In `pogo/android_screen.py`, after `bars_held`:

```python
def bar_seen(a: np.ndarray, side: str) -> bool:
    """Whether a side's health bar is on this frame, a thin red sliver at low health included: bars() with all its
    checks, or bar_near() where bars_held() last found it. Unlike bars_held(), nothing is given out or kept."""
    if side in bar_places(a):
        return True
    hint = _HINTS.get(side)
    return hint is not None and bar_near(a, hint[1], hint[2]) is not None
```

In `charge_attacker_unsafe`:

```diff
         return (ours.hp < 0.10 * ours.build.hp and screen.header_visible(rgb)
-                and "mine" not in screen.bars(rgb))
+                and not screen.bar_seen(rgb, "mine"))
```

**Simulated cost** of the guard as on 2026-12-10, refusing 11 of 48 low-health throws for 2 s: 0.5 ± 1.8 points.
That is small, but the fix is cheap and those refusals were wrong.

### 11. The matchup guard: say which test fired, and cap the unread name

The guard held 24 of 399 throw requests, for 0.5 to 5.3 s each, with the same two Pokémon out. The worst case was
`20261210-154136`: 19 s of Rillaboom against Clefable with no throw. The log doesn't say which of
`charge_target_uncertain`'s tests fired. The likely one is `names.known(rgb)`. It turns false whenever the pixels
behind their name label change, and here it has no time cap; `switch_tap_safe` caps the same check at 1.5 s.

The patch makes two changes:

- **It logs which test fired.** `charge_target_uncertain` returns which test held the throw, or `None`. The
  `throw_cancelled` event for "charge matchup changed on screen" gets a `test` field: "our side", "their name
  reads another", "their name unread", "their types unseen" or "their types differ". Every caller only tests the
  result for truth, so nothing else changes.
- **It caps the unread name.** An unread name holds a throw for `CHARGE_NAME_HOLD_S` at most: 1.0 s, set with
  `POGO_CHARGE_NAME_HOLD_S`. The type icons and "their name reads another" still hold a throw for as long as they
  disagree.

If the `test` field shows that something other than "their name unread" fires, the cap won't help, and that test
is the one to look at.

**Simulated cost** of the guard as on 2026-12-10, holding 6% of throws for as long as one of the 24 lasted:
1.6 ± 3.7 points.

### Tested in simulation: no change needed

| Version | Win | vs the baseline | Battles where it fired |
|---|---|---|---|
| Baseline (no overrides) | 47.9% | | |
| `charge_timing_wait` | 47.4% | −0.5 ± 4.9 | 115 |
| `save_the_low_one` | 46.9% | −1.0 ± 1.4 | 25 |
| `bad_lead` | 46.9% | −1.0 ± 5.0 | 56 |
| `farm_down` | 48.4% | +0.5 ± 1.0 | 3 |
| The last Pokémon always shields | 47.4% | −0.5 ± 1.0 | 5 |
| `charge_timing_wait`, the matchup guard and the late throws together | 41.7% | −6.2 ± 6.2 | 171 |

- **`charge_timing_wait`** was the first thing in the way of 25 throws that never went out, and in 23 of those
  their move came first. Even so, it cost nothing measurable in simulation. ManGo times its own throws, so the
  wait could be turned off for ManGo, but the numbers don't call for it.
- **`save_the_low_one` and `bad_lead`** score each one-on-one as `pogo.agents.duel` does.
- **The three throw-path effects together** cost about what the late throws cost alone: the gap between −6.2 and
  −8.9 is noise.

### Seen in the logs, not simulated

The switch retaps keep the old target. In `20261210-160618`, the opening switch to Rillaboom was retapped 8
times from 6.0 s. ManGo changed its answer to Clefable at 6.4 s, but the retaps stayed on Rillaboom. The switch
was then logged as not taken and tried again, still to Rillaboom, which came in at 9.8 s. Either retap ManGo's
current answer, or drop the old switch when ManGo's answer changes before the switch is seen.

### Checking changes 9 to 11

The patch applies with `git apply -3 handoff/mango/bridge-fixes-2026-12-10.patch`. It applies to this branch at
`633a9ac`, and to a copy with changes 3, 4 and 5 as written in this file. It adds
`tests/test_mango_bridge_fixes.py`, with 9 tests:

- the look ahead shows ManGo the energy ahead: 46, not 37;
- `bar_seen` reads a red sliver without borders, misses an empty bar, and changes no kept state;
- the guard lets a low Pokémon with a sliver throw;
- `charge_target_uncertain` returns its reasons and lets an unread name go after the cap.

With change 3 in place and change 9 left out, the look-ahead test fails, showing ManGo 37.

Run each test module in its own process. With the patch, 103 modules pass; without it, the 102 others do. The
same 9 fail either way: they need `cv2` or `rapidocr`, which weren't installed, or they raise a `KeyError` on this
branch as it is.

On the phone, two things should change:

- `armed` events should come back. There were 53 in the 23 battles of 2026-12-09, and none in the 50 of
  2026-12-10.
- Each `throw_cancelled` "charge matchup changed on screen" event should carry a `test` field.

## Checking changes 1 to 5

On a local copy of this branch at `6c00040`, with changes 1 to 5 and the test, and `POGO_MANGO` set to
mango-pomdp `504a38d`:

- `python -m unittest discover -s tests -p test_mango_engine.py -v`: 10 tests pass.
- The live player's 31 test modules give the same results with and without the changes: 29 pass, and 2 fail on
  both because they need recordings or packages that weren't installed. Run each module in its own process;
  run together, their stubs clash.

Before a live session:

1. Replay a recording with `scripts/live/replay.py`. The log should have no `throw_before_fainting` or
   `throw_before_theirs` events, and every `decision` event should have a `view` field.
2. Do a dry run on the phone, without `--live`.
