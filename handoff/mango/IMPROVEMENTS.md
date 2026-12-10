# ManGo on the phone: changes for the next trial

This file lists changes to the ManGo adapter ([mango_engine.py](../../scripts/live/mango_engine.py)) and to
[play_android.py](../../scripts/live/play_android.py) that should make ManGo win more on the phone. It is based
on the 2026-12-09 trial (23 ranked Mega Great League battles on this branch at `6c00040`), a replay of its logs
through ManGo, and simulations in ManGo's battle simulator. Written 2026-12-10.

| # | Change | Status |
|---|---|---|
| 1 | Use a ManGo checkout with no patches | ready, code below |
| 2 | Load the league's own data, with PvPoke's top teams as ManGo's team list | ready, code below |
| 3 | Give ManGo the energy reading the taps use | ready, code below |
| 4 | Turn the low-health throw rules off when ManGo plays | ready, code below |
| 5 | Log ManGo's view at every decision | ready, code below |
| 6 | ManGo's standard search settings instead of the adapter's | waiting on simulations |
| 7 | Keep or drop the adapter's own switch and shield bars | waiting on simulations |
| 8 | Throws refused for "energy unconfirmed on current frame" | tap layer, for you to look at |

Changes 1 to 5 were made and tested on a local copy of this branch at `6c00040` (see "Checking the changes" at
the end). Nothing in this file has been played on the phone yet. This file will be updated when the simulations
for 6 and 7 finish.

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
   showing ManGo its energy one fast move short on a random half of its decisions cost about 11 points (an
   interim result; see change 6).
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
2026-12-09 trial", and say there that the trial ran this repository at `6c00040`.

### 2. The league's own data and team list

ManGo's bot is built and tested with a team list:

- PvPoke's top teams;
- a 15% chance that the opponent's team is on the list;
- behind the list, a prior over every Pokémon PvPoke ranks.

The adapter loaded `great_league.json` for every battle. That file has no team list, so ManGo fell back to an
unstructured prior and guessed the opponent's unseen Pokémon with no knowledge of which teams are common.
`mega_great_league.json` has PvPoke's top Mega teams, with `source == "pvpoke"`. Its other teams (`yours`,
`faced`) are not PvPoke's, so filter them out.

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

### 4. Turn the low-health throw rules off for ManGo

These rules stay as they are for the native engine. `POGO_MANGO_RULES=1` turns them back on for ManGo.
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

## Waiting on simulations

### 6. ManGo's standard search settings

In ManGo's own tests, pomcp-rt uses 200 particles, depth 8, switching at any free turn, and the team list from
change 2. The adapter uses 48 particles, depth 4 and switching only at a new matchup or in the pause.

These interim results cover 583 of the 1,344 planned battles. Each version is compared with the adapter's
settings, which won about 42% of these same battles:

| Version | Win | vs the adapter's settings | Shields per prompt | Switches per battle |
|---|---|---|---|---|
| ManGo's standard pomcp-rt | 51.2% | +9.5 ± 14.7 | 48% | 2.57 |
| adapter + switching at any free turn | 39.8% | −2.4 ± 15.0 | 46% | 2.53 |
| adapter + team list (change 2) | 44.0% | +2.4 ± 14.1 | 46% | 2.24 |
| adapter + 200 particles, depth 8 | 36.1% | −6.0 ± 14.4 | 52% | 2.25 |
| adapter + its planner overrides (change 7) | 44.6% | +2.4 ± 12.6 | 39% | 1.78 |
| adapter, energy one fast move short half the time | 31.3% | −10.8 ± 14.3 | 52% | 2.12 |
| the same + the low-health throw rules | 28.9% | −13.3 ± 12.9 | 52% | 2.05 |

None of these differences is significant yet. ManGo's standard bot is ahead, the short-energy versions are
behind, and the rules don't make up for short energy.

**Time is the open question.** In these simulations every version has no clock and gets all 96 search rounds
per decision. On the phone each action gets 125 ms once asked, and in the trial the adapter's settings
finished a median 54 of 96 rounds in that time. ManGo's standard settings need more time per decision:

- each round at depth 8 takes about twice as long as at depth 4;
- with switches allowed at any free turn, the bot has a real choice to search on every turn;
- with no clock, ManGo's standard bot took about 140 s per battle, against 85 s for the adapter's settings.

A second simulation will compare both settings under the phone's clock: 125 ms per action once asked, with
thinking during waits. If ManGo's standard settings still win, change the planner in
`MangoEngine.__init__` to:

```python
        self.planner = _planner_type(RealTime)(
            self.data, prior, particles=200, rollouts=96, depth=8, z_switch=2, styles=("mirror",),
            mirror_eps=0.2, all_decisions=True, switch_at="any", seed=seed,
        )
```

If they lose under the clock, the options are a longer `cap_ms` (a turn is 0.5 s, but tap timing needs part of
it), a middle setting, or a faster computer driving the phone.

### 7. The adapter's own switch and shield bars

`LivePlanner` in `mango_engine.py` changes some of ManGo's choices:

- a voluntary switch outside the pause must beat staying in by 0.10 per unseen opponent Pokémon, averaged over
  the search rounds;
- the default is never a switch;
- at a shield prompt with a bench, when the default is not to shield, the bar for shielding is raised to at
  least `z = 1.5`;
- `_blind_default` shields when the worst likely charged move would knock our Pokémon out.

In simulation these overrides bring shielding from 46 to 52% of prompts down to 39%, close to the phone's 38%.
They also bring switches from about 2.3 per battle down to 1.8. Whether that wins or loses games is not
settled yet (+2.4 ± 12.6 points). If they lose, remove only these four overrides.

Keep the rest of `LivePlanner`, because it handles things ManGo's simulator doesn't model:

- the warm start from pondered trees;
- the per-round deadline;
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

## Checking the changes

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
