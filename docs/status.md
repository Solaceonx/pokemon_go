# Project status, for anyone picking this up

Read this before suggesting improvements. It says what the project is, what has been
measured, what has already been tried and did not work, and what is open. The README
says how to run things.

Last updated 2026-10-18.

## Goal

A bot that plays Pokémon GO trainer battles (Great League, three against three). Given
any team, it should find how to win with it, against good players who play much as an
expert does. The end state: feed in any game state and get back the next action and an
idea of how the rest of the game goes.

It is being built algorithm first, in a simulator. Reading the phone screen and sending
taps come later. Automating the real game breaks Niantic's terms and risks a ban.

## What exists

| Part | Where | State |
|---|---|---|
| Battle rules engine | `pogo/battle.py`, `pogo/gamedata.py` | Reproduces 108 of 108 PvPoke one-on-one battles hit for hit (`scripts/check_pvpoke.py`) |
| Hand-written player ("Planner") | `pogo/agents.py` | Strongest hand-written pilot; every part can be switched off |
| Opponent crowd | `varied()` in `pogo/agents.py` | The Planner with every habit jittered, drawn fresh each battle |
| Per-decision learner | `pogo/learner.py`, `scripts/decide.py` | **The method that works**; see results |
| Bounded exact endgame player | `pogo/endgame.py` | Revealed positions with at most two survivors each; Learner fallback; [checks and results](endgame.md) |
| State tracker | `pogo/tracker.py`, `scripts/track.py` | Builds the full game state from "looks" at the screen; tested on the owner's recordings and public footage, and replayed as if live (`scripts/recording/live_replay.py`) |
| Screen reading of recordings | `scripts/recording/` | Owner's iPhone recordings and Twitch/YouTube footage to looks and tracked games; whole recordings cut into battles |
| Search player ("engine") | `pogo/engine.py`, `pogo/evaluation.py` | **Strongest player measured** (65.0% ± 1.9 against the trained bot); too slow for live play until task 23 |
| Browser game | `scripts/play.py` | Play the trained bot or the engine in real time, with sprites |
| Advice from a state | `scripts/advise.py` | Next action, shield advice, win chance, one typical continuation |
| Team search | `scripts/teams.py` | Done: `data/teams.json` holds 81 teams from the wide search (random starts plus breeding), 25 of them with every lead tested |
| Phone link | `helper/phonectl.swift`, `pogo/phone.py` | Compiles; never run against a phone |

## Results so far

- 2026-10-09: Task 6 PvPoke single-matchup AI port complete in `pogo/pvpoke_ai.py`, from commit `c15fb6f7e8613169740d904d6f96baa1824de480`: acceptance matches 108/108 battles with the same winner in 108; all 26 unit tests pass. No playing-strength improvement measured; team AI remains outside this stage. See [`PORT_NOTES.md`](PORT_NOTES.md) for the port mapping and coverage limits.

Scores are win share (wins plus half of draws) with a 95% margin. "Against the Planner"
means the same teams and battles for both pilots.

| What | Result |
|---|---|
| Planner against a button-masher | 82-84% |
| **Per-decision learning, one model for any team (shield, throw, swap, replace)** | **+13.6 ± 1.9 points over the Planner on random teams (71.3% against 57.7%), 3,000 fresh battles.** After one turn of adversarial training (below): +13.9 ± 1.9 and harder to exploit |
| The same model piloting Melmetal / Jellicent / Altaria | +13.2 ± 1.9 points over the Planner (79.0% against 65.8%), 3,000 fresh battles |
| The same model against a tougher crowd (half the opponents use its own learned decisions, half the teams from the team list) | 61.7% ± 1.9, against 46.9% ± 2.0 for the Planner, 2,500 battles |
| Per-decision learning, one team, shield and throw decisions only | +8.1 ± 1.8 points over the Planner, 3,000 battles |
| Tracker with a perfect simulated camera | Opponent's energy exact on 99% of turns; Planner plays as well from it as from the truth (50.6% ± 4.0) |
| Tracker with a rough camera (1 look in 5 missed, coarse bars, move not named) | Costs about 7 points (42.7% ± 4.0) |
| PvPoke's AI (`pogo/pvpoke_ai.py`), one-on-one, 2,000 battles per seed, seeds 101 and 202, today's rules and model (2026-10-11) | Beats the Planner (43.3% / 43.3%, ± 1.3) and the Learner (42.5% / 43.2%, ± 1.4) |
| PvPoke's fast/charged choice in the final one-on-one only (`pogo/hybrid.py`), `scripts/check_endgame_throws.py`, seeds 101 and 202, today's rules and model | Against PvPoke one-on-one: 49.3% / 49.0% ± 0.6 for both players (mostly a mirror there). 3v3 no cost: Learner against varied / expert / Planner moves +1.1 / +1.2 / +0.5 on seed 101 and +0.3 / +0.4 / −0.6 on seed 202; Planner +0.2 to +1.6 (margins about ± 2.5 per cell, ± 1.3 against the Planner) |

Worth of each hand-written rule, head-to-head against the same player without it:
move timing 56.4% ± 0.8; shields by lookahead 55.8% ± 1.0; sacrifice play 52.2% ± 1.0;
energy farming 51.8% ± 0.8.

## Tried and did not help

Do not re-propose these without a new angle.

- **Learning from win or loss of whole battles** (policy gradient self-play): 60,000
  battles for one team ended at -0.6 ± 0.6 points against the Planner.
- **A learned value of "what I have left against unseen opponents"**: predicted held-out
  positions better than the hand tally (84.2% against 82.2%) but won no more games
  (49.4% ± 1.1).
- **Safe swap against hard-counter swap**, and bringing the hard counter when the
  opponent's switch is locked: no measurable difference. Possibly because simulated
  opponents do not punish counter swaps as people do.
- **Counting stored energy** in the lookahead's tally; **choosing replacements by
  lookahead**: no measurable difference.
- **Length of a charged move** set to 6, 10 or 14 seconds: no measurable difference to
  which player wins.
- **More per-decision training against tougher opponents.** A further hour, with half
  the opponents using our own learned decisions and half the teams drawn from the team
  list, gave a model (`runs/general-decide/q_v2.npz`) no better than the first: -1.5 ± 1.9
  points on the original yardstick, +0.8 ± 1.9 against the tougher crowd, 51.6% ± 1.5
  head to head. `q.npz` is still the first model. The method looks to have levelled off
  with its current inputs.
- **A fixed roster of crude opponent styles**: rejected as unrepresentative of real play.
- **Racing a Pokémon with no shields left** (`Planner(rush=True)`, 2026-10-13): 47.5% ± 0.9 head to head,
  -3.4 ± 0.9 against the crowd. Only once holding no longer pays (`rush_threat=True`): 50.1% ± 0.7. Details
  under the owner's guidance below.
- **Punishing harder** (`Planner(punish_gain=...)`, 2026-10-13, the owner: the bot does not punish with harder
  counters): when they have just switched and are locked in, bring the counter that beats staying by 0.3 (or 0.5)
  even when already ahead. 50.6% ± 0.7 and 50.2% ± 0.6 head to head, +0.0 against the crowd
  (`runs/t23_*.out`). A count over 300 battles first showed that the bot already brings a counter in 70 of the
  82 moments when it was losing the matchup with a counter at least 0.3 better on the bench; the moments this rule
  adds (already ahead, or only a little behind) come up a few times in 262.
- **Switching freely to a counter of a team seen in full** (`Planner(known_team=True)`, 2026-10-13): 50.2% ±
  0.6 head to head; the chance comes about once in three battles and the rule acted on it rarely.
- **A learned mid-matchup swap head at a fixed total example budget (task 20).** Two fresh
  models, each trained on 180,000 retained decisions after 60 minutes of collection with
  three workers, differed by +0.6 ± 1.5 points against the crowd; the new head scored
  51.3% ± 1.3 head to head against the control, on 4,000 fresh battles. No clear overall
  improvement established. It also lost to the model current at the time (version 3, since replaced by the task 19 model), 44.6% ± 1.3 head to head.
  The head remains available for experiments; the current model is unchanged. Full
  counts, commands and comparisons are below.
- **Shortlisting teams by one-on-one coverage score**: a team that ranked 3,818th of
  19,024 on that score came 4th in real battles, so the score is a poor filter.
- **Setting up a sweeper after a losing-lead swap** (task 18, rule 1):
  `Planner(sweeper=0.5, sweep_chance=0.5)` scored **50.1% ± 0.6 head to head**
  on 4,000 fresh battles (seed 90317), and **+0.1 ± 0.2 points** against the
  crowd on the same battles as the baseline. No confirmed gain; `sweeper=0.0`
  remains the default. Details and limitations are under the owner's guidance below.

- **Fainting with a shield in hand, task 18 rule 2 (2026-10-11).** This attempt did
  not help. `Planner(shield_matchups=True, shield_matchup_hp=0.3)` compares shielding
  a nearly fainted Pokémon with saving that shield for its teammates. The existing
  lookahead already includes revealed bench Pokémon; this option lets both rollout
  players choose switches and replacements by one-on-one matchups instead of staying
  in and using a fixed replacement order. Remaining shields carry into those matchups;
  future shield choices still use the quick threshold rule. Unrevealed opponents are
  not guessed. Health cutoffs of 20%, 30% and 50% were tried with `rule_trial.py`,
  4,000 battles per setting, seed 181 (`runs/t18-shield-tuning.out`, selection data
  only). The best head-to-head setting, 30%, was fixed before testing fresh seed 9181:
  **49.7% ± 0.8 head to head**, and against the crowd **56.2% ± 1.5 versus the
  standard player's 56.0% ± 1.5**, a paired difference of **+0.2 ± 0.6 points**
  (`runs/t18-shield-confirm.out`). Each score uses 4,000 battles; head-to-head teams
  are played both ways and all margins are 95%. The separate 800-battle energy
  diagnostic was 6.5 versus 6.6 energy left on fainted Pokémon with a move ready.
  The fresh-seed gain did not exceed its margin, so `shield_matchups` stays **off**
  by default and the crowd is unchanged. The 107-test suite passes, with six existing
  PyAV-dependent skips (`runs/t18-shield-tests.out`), including new checks that the
  remaining teammate can change the shield choice, hidden opponents cannot affect
  it, and rollouts preserve the live state. No promotion, standalone PvPoke command,
  speed-baseline save or learned-layer comparison was run. The other four rules in
  task 18 were not attempted.

- **Catch a charged move with a switch (task 18, rule 3, 2026-10-11): no confirmed gain.**
  `Planner(catch=True, catch_gain=0.4)` reads the exact energy and fast-move readiness
  in the simulator's `View`, including after the initial matchup has been judged.
  Into shields it weighs affordable moves by the existing soft/hard bait read;
  without shields it expects the cheapest knockout or the best damage per energy.
  It chooses a bench Pokémon that resists and survives every move in that read,
  requiring the expected health saved to exceed `catch_gain` (fractions of each
  Pokémon's full health). Having energy does not guarantee a throw this turn;
  the rule does not know the opponent's chosen action.
  Tried thresholds 0.1, 0.2, 0.3 and 0.4 on seed 41, 4,000 battles per setting.
  The last two tied at the printed head-to-head precision; 0.4 had the slightly
  better crowd result and was selected before opening fresh seed 104729.
  On those **4,000 fresh battles**, head to head was **50.5% ± 0.7**; against
  the crowd it scored **56.1% ± 1.5**, versus **55.9% ± 1.5** for the standard
  player on the same battles: **+0.2 ± 0.3 points**. Neither gain exceeds its
  95% margin. Both left 6.5 energy per battle on fainted Pokémon with a move
  ready in the separate 800-battle diagnostic. This implementation did not help
  measurably, so `catch=False` remains the default and the crowd is unchanged.
  `rule_trial.py` now prints margins for raw crowd scores and uses repeatable
  pilot seeds independent of setting order, pairing pilot dice as well as teams
  and opponents. [Tuning output](../runs/t18-catch-tuning.out) is selection data,
  not evidence of improvement; [confirmation output](../runs/t18-catch-confirmation.out)
  is the acceptance check. The [full suite](../runs/t18-catch-tests.out) reports
  110 tests, OK (6 existing video checks skipped because PyAV is unavailable),
  including 8 new catch tests. The rule-3 "Done when" check was run and the
  negative result is recorded here; the other four rules were outside this task.
  Conditional promotion steps 5–8 were not taken (the full suite and this
  negative write-up were required separately). No speed baseline was saved or
  learned-layer comparison run. [Exact commands and outputs](../runs/t18-catch-commands.txt).

## How per-decision learning works

At a decision met in ordinary play, the battle is frozen and played out once for each
option with identical dice: shield or not; throw either charged move, or hold for one,
four or ten more fast moves; stay or swap; which replacement. A small network learns the
chance of winning after each option from what the player can see. The bot follows the
Planner except where the network rates another option clearly higher. The biggest change
it learned was to hold where the Planner would throw.

The best model so far is `runs/general-decide/q.npz` (one hour of examples: about 184,000
shield, 64,000 throw, 163,000 swap and 37,000 replacement decisions). Per battle it
overrules the Planner about 1.9 times on throws, 1.0 on shields, 0.5 on swaps and almost
never on replacements. All of this is measured against the Planner and its variations;
nothing yet says how it does against an outside opponent.

## Strategy guidance from the project owner (a former top player)

1. Type advantage first.
2. Two shields; use them wisely. Shielding in a neutral lead has no fixed rule.
3. Time charged moves to the opponent's fast move, unless about to faint or needing to
   throw first. Sometimes waiting a very long time is right.
4. Bait: farm to the dearer move's energy, then throw the cheaper. Good players bait
   about half the time and read the opponent when facing a possible bait.
5. Neutral lead: stay in and weigh switch advantage against shield advantage. Bad lead:
   swap to the safe swap; aim to win alignment or draw shields and leave with energy.
6. Punish a hard-counter swap; how hard depends on the matchup.
7. Farm energy with a Pokémon that takes little damage. Watch the switch timer.
8. Save a nearly fainted Pokémon as a third shield; bring it in on a read.
9. Opponents are good players with similar strategy, so optimise against that.
10. In linear games without much switching, focus on winning the matchups and keeping the switch (2026-10-28;
    measured as task 35's `switch_edge` and `stay_after_replace`).

### Farm until they are about to get a move (2026-10-10): helps

The owner's rule: do not throw a charged move the moment it is ready; keep building energy
with fast moves until the opponent is about to reach a charged move of their own, as long as
it is not costing too much health. `Planner(hold=True, hold_cost=0.5)`: with a move ready, use
another fast move if it will be over before their energy reaches their cheapest charged move,
energy is not full, and their fast moves in that time take no more than `hold_cost` of current
health. `scripts/hold_rule.py`:

| Their fast moves may take | Head to head against the same player without the rule | Against the crowd, same battles |
|---|---|---|
| 10% of current health | 50.9% ± 0.9 | +0.7 ± 0.7 |
| 20% | 52.0% ± 1.0 | +1.4 ± 1.1 |
| 30% | 52.2% ± 1.1 | +1.6 ± 1.2 |
| 50% | 53.4% ± 1.2 | +2.7 ± 1.4 |
| 100% (always) | 53.3% ± 1.3 | +2.6 ± 1.5 |
| 50%, again on 6,000 fresh battles | 53.6% ± 0.9 | +2.3 ± 0.9 |

So the looser the limit the better, up to about half of current health, after which it makes
no difference. On top of the trained bot (which was trained without the rule): 53.5% ± 1.1
head to head, and against the crowd 71.6% against 70.3%, +1.2 ± 1.1 on the same 4,000 battles.

**Now part of the baseline (2026-10-11).** At the owner's direction the standard player is
being raised with general rules, for any team and any game state. `Planner()` now holds by
default (`hold=True, hold_cost=0.5`), and four in five of the simulated opponents hold too
(`varied_settings`). To reproduce a number from before this date, pass `hold=False` and note
that the crowd it was measured against did not hold. Against the new crowd, same 4,000 battles:

| Player | Wins |
|---|---|
| Rules without the hold rule | 53.2% ± 1.5 |
| Rules as they now stand | 56.8% ± 1.5 (+3.5 ± 1.2) |
| Trained bot on top of the new rules (`Learner(q=..., margin=0.02)`) | 69.0% ± 1.4 (+12.2 ± 1.7 over the rules) |

The learned decisions were trained around a player that throws early and have not been
retrained yet.

### Throw before you faint, and farming that keeps its timing (2026-10-11)

Both at the owner's direction, both now part of the standard player and of four in five
simulated opponents.

**Throw before you faint** (`Planner(last_gasp=True)`). With a move ready and a knock-out
coming before the next chance to act (their fast moves, or a charged move that would not be
blocked), throw now. It comes before every other rule, including finishing them with a fast
move we may not live to land. Before it, 13% of our faints took a ready move down with them
(49 energy each, about 13 a battle). Where that came from: 47% let a charged move through
with a shield in hand, 26% the energy arrived on the last fast move, 19% had thrown once and
still held another move's worth, 8% were waiting. With the rule the energy thrown away falls
from 14.4 to 8.0 a battle.

**Farming that keeps its timing** (`timed_farm=True`). While farming or holding, the throw is
planned for the latest turn that gives the opponent's fast move the fewest turns to run,
before they reach a move or our energy is full, instead of farming until forced. Measured
directly it changes little, because timing was already mostly right: 64% of charged moves
were thrown at the ideal moment before and 66% after (0.42 and 0.40 turns given away a throw).

| On fresh battles (`scripts/rule_trial.py`) | Head to head against the player without it | Against the crowd, same battles |
|---|---|---|
| Throw before you faint | 51.1% ± 1.0 (51.6% ± 1.0 on another set) | +0.9 ± 1.0 |
| Both | 51.1% ± 1.1 | +1.4 ± 1.1 |

Where the standard player stands, against today's crowd on the same 4,000 battles:

| Player | Wins |
|---|---|
| Rules as of 10 October | 51.1% ± 1.5 |
| + hold until they are about to get a move | 53.8% ± 1.5 (+2.7 ± 1.2) |
| + throw before fainting, timed farming | 56.0% ± 1.5 (+2.2 ± 1.1) |
| Trained bot on top (not yet retrained on these rules) | 66.9% ± 1.5 (+10.8 ± 1.7) |

Today's rules beat the rules of 10 October 55.2% ± 1.2 head to head.

### Winning the switch (2026-10-11): the counter-swap helps, the shield bonus does not

The owner's rule: if you win the lead and they swap, try to win the switch; if you lose the
lead, swap, they swap too and it is winnable, either set up a sweeper (rarer) or try to win
the switch.

**Counter-swap when they are locked in** (`Planner(win_switch=0.1)`, now standard). When the
opponent has just swapped they cannot swap again for 45 seconds, so the matchup is ours to
choose. If we are not already winning it (one-on-one margin under 0.15), bring the Pokémon
whose one-on-one against theirs beats staying by at least `win_switch`, with no weight on
being a safe choice, since they cannot answer. The one-on-ones are played out from the real
health, energy and shields with our own simulator, which reproduces PvPoke's battles hit for
hit, so this is the PvPoke matchup estimate the owner asked for, for any pair in any state.

| Must beat staying by | Head to head against the standard player | Against the crowd, same battles |
|---|---|---|
| 0.0 | 51.9% ± 0.9 | +2.6 ± 0.8 |
| 0.15 | 51.2% ± 0.8 (51.8% ± 0.8 on another set) | +2.2 ± 0.8 (+2.0 ± 0.8) |
| 0.3 | 51.5% ± 0.8 | +1.6 ± 0.7 |
| 0.5 | 50.7% ± 0.7 | +0.9 ± 0.6 |
| 0.1, on 6,000 fresh battles | 52.3% ± 0.7 | +2.0 ± 0.6 |

An earlier attempt at this ("bring the hard counter when the opponent's switch is locked")
showed nothing, because it still waited for the present matchup to be bad (worse than -0.2)
and for the counter to be better by 0.35. The gain is in taking small edges too.

**Valuing the win when shielding** (`switch_worth`): while a switch clock is running, add a
bonus to the shield choice that leaves us the winner of the present matchup. No difference at
0.2 or 0.5 (50.4% ± 0.7 and 50.2% ± 0.8 head to head). Left at zero. Setting up a sweeper
is tested separately below.

Where the standard player stands, against today's crowd (four in five opponents use each
rule) on the same 4,000 battles:

| Player | Wins |
|---|---|
| Rules as of 10 October | 50.5% ± 1.5 |
| + hold, throw before fainting, timed farming | 53.1% ± 1.5 (+2.6 ± 1.3) |
| + win the switch | 54.7% ± 1.5 (+1.6 ± 0.8) |
| Trained bot on top (not yet retrained on these rules) | 65.2% ± 1.5 (+10.5 ± 1.6) |

Today's rules beat the rules of 10 October 57.2% ± 1.2 head to head.

### No shields left: knock them out fast; their team known: switch freely (2026-10-13): no gain

Two more rules from the owner, both off by default (`tests/test_owner_rules_2.py`):

- **When they have no shields, kill their Pokémon as fast as you can before it does too much**
  (`Planner(rush=True)`). Once their shields are gone the player stops holding and farming and plays the
  shortest way, in turns, to knock the Pokémon out with its own moves (a search over our energy and their
  health), still timing a throw to their fast move when that does not make the knock-out later, and still
  throwing before fainting. `rush_threat=True` does this only once holding no longer pays: they have a
  charged move ready or soon, or waiting costs too much health.
- **If you know their whole team, you can sometimes switch freely when one of yours counters several of
  theirs** (`Planner(known_team=True)`). Once every Pokémon they have left has been seen and we are not
  already winning the matchup, swap in a bench Pokémon that beats at least two of them (one-on-one ahead by
  `known_edge`), without the usual margin, since whatever they switch to is a matchup we win.

`scripts/rule_trial.py --battles 4000 --seed 41` (`runs/t22_*.out`):

| Setting | Head to head against the standard player | Against the crowd, same battles |
|---|---|---|
| `rush=True` | 47.5% ± 0.9 | -3.4 ± 0.9 (energy lost on faints 7.9 a battle, against 6.3) |
| `rush=True, rush_threat=True` | 50.1% ± 0.7 | -0.3 ± 0.4 |
| `known_team=True` (beaten by 0.15) | 50.2% ± 0.6 | -0.0 ± 0.1 |
| `known_team=True, known_edge=0.0` | 50.3% ± 0.7 | +0.1 ± 0.2 |

Racing every unshielded Pokémon loses: the hold rule's banked energy is worth more than the turns saved, and
the existing play with no shields already takes a knock-out with the cheapest move that does it. Racing only
once they threaten is neutral. Seeing their whole team with two or more left came up in 31 of 100 battles,
and a bench Pokémon beating two of them while the present matchup was not already won was found once; the
simulated opponents may also counter-swap less than people do, which is what this rule protects against.
Nothing gained on the first seed, so no second seed was run.

### Get into the good matchup (task 18, rule 5; 2026-10-11): confirmed gain

`Planner(good_matchup=True, matchup_weight=0.75)` blends the saved one-on-one table
(`data/matchups.json`, fresh Pokémon averaged over zero, one and two shields) with the
existing duel from the current health, energy and shields. The table has 75% of the
weight. This guides ordinary swaps, counter-swaps, rescue destinations and replacements
chosen by outlook; switch cooldowns and sacrifice priorities still apply. Missing pairs
and a fainted opponent use the live duel alone. The table assumes usual builds and moves,
so this is a heuristic, not a fresh simulation of every possible moveset or state.

The option started off. Weights 0.25, 0.5 and 0.75 were tried with
`scripts/rule_trial.py --battles 4000 --seed 41`; those are tuning results only, saved in
`runs/t18_matchup_tuning.out`. The best head-to-head setting, 0.75, was frozen and tested
on seed 18051, with 4,000 fresh battles per comparison:

| Comparison | Win share or paired gain, with 95% margin |
|---|---|
| Rule against the standard player, each team pairing both ways | 52.0% ± 1.2 |
| Standard player against the crowd | 56.3% ± 1.5 |
| Rule against the same crowd on the same battles | 58.4% ± 1.5 |
| Rule's paired gain against the crowd | +2.1 ± 1.4 points |

The head-to-head gain exceeds its margin on the second seed, so the rule is now the
default, and 80% of `varied_settings` opponents use it. `good_matchup=False` restores the
previous rule for comparisons. Both trials preceded promotion: their standard player
and crowd had the new rule off. The trial script now prints margins for absolute crowd
scores as well as the paired difference. Fresh results: `runs/t18_matchup_fresh.out`.

Validation: 109 unit tests ran, passing with six PyAV-dependent video tests skipped;
108 of 108 PvPoke battles reproduced exactly; `scripts/speedcheck.py save` refreshed the
intentionally changed behavior fingerprints. Tests that isolate earlier tactics disable
the new rule. The initial suite exposed four wrong unusual-fast-move inferences in a
tracker fixture (limit one) after the new pilot changed its battle trajectories. Both
tracker fixtures now explicitly retain the old pilot, rather than changing tracker code
or loosening their assertions. This does not validate tracker inference on the new
pilot's unusual-moveset trajectories. Logs are under `runs/t18_matchup_*`.

The learned layer still helps after promotion. `scripts/compare_models.py` with
`runs/general-decide/q.npz:0.02`, 4,000 fresh battles, seed 18061 and one worker, against
the updated crowd: Planner **55.1% ± 1.5**, learned layer **64.1% ± 1.5**, paired gain
**+8.9 ± 1.6 points**. The direct command stopped when the sandbox denied its worker's
priority change; a temporary wrapper reran the same comparison while retaining the
existing below-normal priority of 5. `nice` was requested for every long job, and
numerical threads and workers were limited to one. Exact commands, wrapper source and
outputs are recorded in `runs/t18_matchup_commands.txt`; the successful model log is
`runs/t18_matchup_models_final.out`.

Rule 5's "Done when" check ran and passed: a confirmed second-seed gain, followed by
promotion and all required checks. Rules 1–4 of task 18 were outside this change.

### Set up a sweeper (2026-10-11, task 18 rule 1): no confirmed gain

`Planner(sweeper=0.0, sweep_chance=0.75)` adds an off-by-default experiment.
After our losing lead swaps and the opponent counter-swaps, a winnable new
matchup can become a setup opportunity. Each bench candidate plays through the
other two opponents with their shields removed, carrying health, energy and our
remaining shields through both opponents. It must win in both orders. A hidden
last Pokémon is averaged over `field`, or the top 50 if no field was supplied;
the actual hidden roster is never read. `sweep_chance` is the required fraction
of those candidate teams swept. For a qualifying teammate, `sweeper` adds value
to shields saved and drawn in the existing shield and charged-move lookahead.
If our setup Pokémon faints while the matchup is still locked, that teammate
comes in; the existing farming rule can build its energy from the remainder.

Three settings were tried on seed 41, each with `--battles 4000`: shield bonus
0.5 with sweep thresholds 0.5 and 0.75, and bonus 1.0 with threshold 0.5.
Those are selection data only, in `runs/t18-sweeper-tuning-seed41.out`.
The reported head-to-head scores tied; the smaller bonus and less restrictive
gate were selected before the fresh run (`runs/t18-sweeper-selection.txt`).
No setting was retuned on the confirmation battles.

**Held-out result**, seed 90317, 4,000 head-to-head battles (2,000 team pairings,
each played both ways), plus 4,000 paired battles against the unchanged crowd:

| Measure | `sweeper=0.5, sweep_chance=0.5` |
|---|---|
| Head to head against the standard Planner | 50.1% ± 0.6 |
| Against the crowd | 54.9% ± 1.5 |
| Standard Planner against the same crowd battles | 54.8% ± 1.5 |
| Paired difference against the crowd | +0.1 ± 0.2 points |

All margins are 95%. Energy discarded on faints with a charged move ready was
6.5 per battle for both, over the separate 800-battle diagnostic. Raw output:
`runs/t18-sweeper-confirm-seed90317.out`. `rule_trial.py` now reports margins on
the absolute crowd scores too, and repeats pilot seeds across settings so its
paired comparisons share the pilot's dice as well as teams and opponents.
Exact commands and check results are in `runs/t18-sweeper-commands.txt`.

**Did not help measurably.** The fresh head-to-head advantage is smaller than
its margin, so rule 1's gain check ran and failed. The negative outcome is
recorded under "Tried and did not help"; the option remains off, and the crowd
and other rule defaults stay unchanged. This tests a narrow setup heuristic:
the sweep projection assumes the current counter-swap is removed, uses simple
duel pilots, and treats an unseen last opponent as a field prior. It does not
prove that a real player's setup judgment cannot help.

All 111 unit tests pass (six existing skips), including nine setup tests and
the existing 108 PvPoke reference duels. The setup tests cover the losing-lead
sequence, continuous sweep resources, hidden-team independence, a real changed
shield decision, replacement, plan expiry and cloning. No promotion, crowd
change, speed-baseline save, or learned-layer comparison was done because the
fresh gain was not confirmed. Rules 2–5 and task 18's full five-rule completion
check are outside this run. Jobs were sequential with numerical-library thread
limits of one; `nice -n 10` was invoked but the sandbox denied its priority
change and allowed the jobs to continue.

## Adversarial training (task 14)

An exploiter is a model trained the same way as the bot, but with the bot itself as its
only opponent. One full turn of the loop has been run. Version 1 is the first general
model; version 3 is version 1 retrained for an hour against a crowd that includes the
exploiter and version 1 (version 2 was an earlier retraining that changed nothing).

| Match, 3,000 battles on random teams | Score of the first named |
|---|---|
| Exploiter 1 against version 1 | 55.1% ± 1.5 |
| Exploiter 1 against version 3 | 51.2% ± 1.6 |
| Version 3 against version 1 | 52.2% ± 1.5 |
| Exploiter 2 (trained against version 3) against version 3 | 53.2% ± 1.8 |
| Planner against version 1 | 36.1% ± 1.7 |

| Against the old crowd, points over the Planner | |
|---|---|
| Version 1 | +13.6 ± 1.9 |
| Version 3 | +13.9 ± 1.9 (and +0.5 ± 1.7 against version 1 on the same battles) |
| Exploiter 1 | +9.1 ± 2.0 |
| Exploiter 2 | +10.7 ± 2.0 |

Version 1 could be beaten by about 5 points by something aimed at it. Version 3 closes
that to about 1 point, beats version 1 head to head, and gives up nothing against the old
crowd, so **version 3 is now the best bot** (`runs/general-decide/q.npz`; the versions are
kept beside it as `q_v1.npz`, `q_v2.npz`, `q_v3.npz`).

What exploiter 1 did against version 1: held a ready charged move twice as often (1.58
against 0.75 times a battle), threw the second move where the Planner would throw the
first far more (0.67 against 0.12), swapped more and shielded more.

A second turn of the loop was then run and changed nothing, so the loop has settled.
Each line is 3,000 battles, every pairing played both ways:

| Match | Score of the first named |
|---|---|
| Exploiter 2 against version 3 | 50.6% ± 1.5 (an earlier one-sided test gave 53.2% ± 1.8; pooled with a third sample, about 51.7%) |
| Version 4 (version 3 retrained against both exploiters) against version 3 | 49.6% ± 1.4 |
| Exploiter 2 against version 4 | 50.0% ± 1.5 |
| Exploiter 1 against version 4 | 49.1% ± 1.5 |
| Version 4 against the old crowd, compared with version 3 on the same battles | +1.1 ± 1.5 points |

Version 4 is level with version 3 on every test, so **version 3 stays the best bot**
(version 4 is kept as `q_v4.npz`). Neither exploiter beats version 3 by more than the
margin when each pairing is played both ways. With this method, this crowd and these
inputs, the bot is about as hard to exploit as we can measure. Further gains need
something new: an outside opponent (task 6), a guess at the hidden team (task 8), or
real games.

## Team list

`data/teams.json` is the wide list. Best teams, as win share piloted by the Planner
against a field of half finalists and half random teams, 600 battles each:
Altaria / Charjabug / Corviknight 73.2% ± 3.5; Altaria / Shadow Charjabug / Corviknight
70.9% ± 3.6; Corviknight / Tinkaton / Mandibuzz 66.1% ± 3.8; the owner's Melmetal /
Altaria / Jellicent 64.7% ± 3.8 (4th of the 25 fully tested). Tinkaton is on 39 of the 81
saved teams, Shadow Annihilape on 31, Corviknight on 25. "Best" means best with this
pilot against this field; the `seen` counts for teams met in real games are all still zero.

### Teams better than the owner's, in simulation (2026-10-10)

`python3 scripts/better_teams.py` plays the owner's team (with their real moves), the ten best
teams from the search above, and sixteen one-change versions of the owner's team on the same
1,000 battles, then replays the leaders on 3,000 fresh battles with every choice of lead.
Pilot: the trained bot. Opponents: the usual varied crowd, on teams drawn half from the
good-team list and half at random from the top 50. Second round only:

| Team (best lead first) | Wins | Against the owner's team, same battles |
|---|---|---|
| Corviknight / Tinkaton / Mandibuzz | 83.0% ± 1.3 | +6.5 ± 2.0 |
| Mandibuzz / Tinkaton / Annihilape | 82.4% ± 1.4 | +5.9 ± 2.0 |
| Jellicent / Melmetal / Tinkaton (Altaria changed for Tinkaton) | 81.8% ± 1.4 | +5.3 ± 1.9 |
| Altaria / Shadow Charjabug / Corviknight | 79.5% ± 1.4 | +3.0 ± 2.0 |
| Altaria / Charjabug / Corviknight | 78.5% ± 1.5 | +2.0 ± 2.0 |
| Jellicent / Melmetal / Altaria (the owner's) | 76.5% ± 1.5 | |

For the owner's team the lead hardly matters here (76.3, 75.9, 76.5). Limits: the field is
PvPoke's top 50 for the open Great League with usual moves and IVs, while the owner is playing
the Mega Edition of the league and has met Cramorant, Oinkologne, Talonflame, Stunfisk,
Quagsire, Snorlax, Dusclops and Mimikyu, most of which are not in that field; Mega Pokémon and
Pokémon that change form are not simulated. A field built from teams actually met is the fix,
and needs many more tracked battles.

## Latency

One game turn is 500 ms. The whole path from something appearing on screen to the tap
landing must fit in that 99% of the time, with a target of about 215 ms. Targets are the
owner's; measurements are from `scripts/latency.py` on an Apple-silicon Mac, in pure Python.

| Step | Target | Measured |
|---|---|---|
| Screen capture and transfer | 50 ms | not measured (needs the phone) |
| Visual recognition | 50 ms | not measured. Reading text took 66 ms on a test image, so text cannot be read on every frame |
| Battle tracker update | 5 ms | 0.02 ms at worst |
| AI decision | 10 ms | 0.6 ms at the 99th percentile, 1.0 ms at worst (learned decisions); 5.2 ms at worst for the plain Planner |
| Input transmission and execution | 100 ms | not measured (needs the phone) |

So the software brain uses about 1 ms of the budget. Speed is not a reason to change it.

## Speed of training

Measured 2026-10-10 with `scripts/speedcheck.py`, which also fingerprints every result so
a speed-up can be shown to change nothing.

- **The engine is not where the time goes.** Engine alone (two button-mashers): about
  9,900 battles per CPU second. Planner against the crowd: about 245. Learned bot against
  learned bot: about 127. Nearly all the time is the players looking ahead, which means
  playing out the rest of the visible battle several times per decision.
- **Hot-path pass, done.** Rewriting `Battle.step`, `damage` and `View` for speed gave
  1.40, 1.24 and 1.22 times on those three workloads with identical results.
- **Several cores, done.** `scripts/decide.py --workers 4` produced 3.8 times the examples
  in the same time.
- **What is left** (task 11) is making the look-ahead itself cheaper. That changes what
  the players decide, so it has to be re-measured for strength, not only for speed.

## How the exploiter differs from the bot

`scripts/habits.py` compares two players over 1,500 battles against each other. Exploiter 2
against version 3: it throws the dearer move more often when it could throw either (44%
against 38%, and 34% against 27% into shields) and shields less (65% against 72% of hits
worth over half its health). Everything else is the same to within a point or two: both
throw on the best-timed turn about 91% of the time, hold 53 energy on average when
throwing, and switch about 1.7 times a battle. In that sample the two were level
(50.2% against 48.9%), so the exploiter's true edge is small.

Both leave about 47 energy on Pokémon that faint, per battle: nearly a charged move
wasted every game. Nobody has yet looked at whether that can be reduced.

## Endgames, measured

In 600 simulated battles, 46% reached last Pokémon against last Pokémon: 32% of all
battles with no shields on either side, 13% with shields on one side, 2% on both. That
final one-on-one lasted a median of 6 fighting turns, so it holds few decisions. A full
library of solved one-on-ones for every pair, health and energy would be enormous;
solving one from the actual position is small (about 32,000 positions with no shields).

## IVs

Measured 2026-10-10 with `scripts/ivs.py melmetal jellicent altaria`. Opponents have
PvPoke's default IVs. Stat product is attack x defence x HP; rank 1 is the highest.

How much they matter, the whole team on one kind of spread, best bot piloting, 3,000
battles (the same battles for every row):

| Spread | Win share | Against default |
|---|---|---|
| Best (rank 1: 1/15/14, 1/14/14, 0/14/15) | 84.4% ± 1.3 | +2.9 ± 1.5 |
| PvPoke default (ranks 33, 31, 103) | 81.5% ± 1.4 | |
| 15/15/15 | 74.4% ± 1.6 | -7.1 ± 1.9 |
| Most attack | 75.1% ± 1.5 | -6.4 ± 1.9 |
| Worst stat product | 68.3% ± 1.7 | -13.2 ± 2.0 |
| Random IVs (ten teams) | | -6.3 ± 1.2 |

So about 16 points separate the best spread from the worst, although the stat product
differs by only about 10%. Breakpoints explain why attack does not pay: against the 49
other top-50 Pokémon, the most-attack spread makes our fast move do one more damage to
10, 16 and 7 of them (Melmetal, Jellicent, Altaria) but lets 10, 15 and 10 of them do one
more to us, and it has less HP besides.

Working out an opponent's IVs: the CP shown fits between 92 and 433 combinations for the
five species tried, with attack uncertain by 7 to 10 points. Their fast move's damage on
us, our fast move's share of their bar, and who throws first barely narrow that (for
example 433 to 341, 168 to 167; Tinkaton 101 to 34 was the best case). Fast-move damage
is too small a number to pin stats. The practical route is not to recover IVs but to
learn the damage numbers themselves from the first hits (task 4); charged-move damage,
being a much larger number, should narrow attack far more and has not been tried.

## Screen reader

A first reader for recorded video exists on the `screen-reader-video-pipeline` branch.
Reviewed 2026-10-10: its tests pass, the per-frame path takes 11 ms without text reading,
and values it reads match the frames, but health readings are intermittent and are not
exported to the tracker without a person approving them, and it has no accuracy figure.
Details and the bar it must clear are in [`screen_reader_review.md`](screen_reader_review.md).

On screen, health bars are not in the header: they float above each Pokémon. The header
holds the name, CP, party markers and shield markers.

### First real recording, tracked end to end (2026-10-10)

One of the owner's own battles: iPhone screen recording, 1206×2622 at 60 frames a second,
191 s, a Great League win with Melmetal / Altaria / Jellicent over Cramorant / Oinkologne /
Talonflame. The reader's pixel readings on every frame, plus the announcement text read
three times a second, were turned into 121 looks and fed to the tracker
(`scripts/recording/`, result in `games/lyxia-2026-10-10/`).

What came out right, checked against the announcements in the video:

- every change of Pokémon in order: 2 switches and 4 faints;
- all 10 charged moves, each with its name and who threw it, and the 3 that were shielded;
- Talonflame threw Flame Charge, which was not in its assumed moves; the tracker swapped it in;
- no look was rejected.

Measured on this recording:

| | |
|---|---|
| Health read while bars are on screen | ours 92.6% of half-seconds, theirs 88.3% |
| Longest stretch with no reading | ours 2.5 s, theirs 4.5 s (bars are hidden for a while after a switch) |
| Pixel reading, per frame at full size | 28.9 ms median, 34.2 ms at the 99th percentile |
| Text reading, per look | 0.7 to 1 s, far too slow for live play |
| Real time taken by a charged move | 9.5 to 10 s, shielded or not (the simulator assumes 10 s) |

What is not right yet:

- Hit flashes shift a reading by up to 3 pixels of 138 and now and then read the bar as empty
  or full. Taking the commonest reading in each half-second and refusing any rise deals with
  it (10 readings set aside), but the reader itself should not emit them.
- A yellow bar (25 to 50%) and the orange part that is draining get the same colour label.
- Not read at all: our energy and move buttons, the switch timer.
- The phase templates do not fit this phone's layout, so the start of the fight and our team
  were given by hand, and the text reader stood in for them.
- The text reader missed one "BLOCKED!"; the shield counter in the header did not, so shield
  counts now come from the header.
- Cramorant's "spits out its prey" (22 damage to our Altaria and a defence drop when it was hit
  by a charged move) is not modelled, so it shows up as an unexplained loss of health.

Timing within a charged move, from the cue ("Get Ready!" or "Attack incoming!"): the shield
counter changes at about 8.5 s, the damage lands at about 9.5 s, fighting resumes at 10 s.
The health bar comes back before the damage lands, so a look taken then shows the old health.

**Opponent's fast move and energy.** The first pass assumed the usual fast move for each
opponent and, at 2 of their 5 charged moves, believed they could not afford the move.
Oinkologne was assumed to have Take Down; the steps in our health bars (about 13 on Melmetal
and 3 on Altaria, every 1.5 s) fit only Mud Slap. The tracker now works the fast move out
from the size and rhythm of those steps (`Tracker._fit_fast`): it kept Peck and Incinerate,
and replaced Take Down with Mud Slap 20 s into the battle, recounting the energy.

Their energy just before each charged move, two ways:

| Their charged move | By counting hits | By the clock | Cost |
|---|---|---|---|
| Oinkologne, Body Slam | 50 | 40 | 40 |
| Cramorant, Dive | 32 | 56 | 40 |
| Cramorant, Dive | 48 to 64 | 80 | 40 |
| Talonflame, Flame Charge | 80 | 100 | 50 |
| Talonflame, Flame Charge | 70 | 70 | 50 |

"By the clock" assumes they never pause between fast moves. Counting hits misses any that
land while the bars are hidden (the start of the battle, and a few seconds after every switch
or faint), so the count is a floor and the clock a ceiling; see the totals over both
recordings below. (These numbers are from the first pass, with the start of the fight typed
in; the committed game uses the automatic start, 0.3 s earlier, and differs a little.)

**Steps, frame by frame.** `assemble.py` now follows each bar on every frame (median of the
last ten frames; a step is a fall of two pixels or more; a step from a misread is taken back
when half a second of readings sit above it; a bar that was lower and reads full is an attack
animation covering it, and is skipped). Hits of 4 pixels or more come out clean:

| Hitting | Steps seen | Size, pixels of 138 | Gap between steps |
|---|---|---|---|
| Cramorant on Altaria (Peck: 4, every 2 turns) | 11 | 4 in 8 of them; one of 23 is the spat-out prey | 2 turns in 5 of 7 |
| Oinkologne on Melmetal (Mud Slap: 13, every 3 turns) | 2 | 12 and 13 | 3 turns |
| Talonflame on Jellicent (Incinerate: 11 to 13 with attack raised, every 5 turns) | 4 | 12, 12, 14, and one of 4 | 5 turns, once |
| Oinkologne on Altaria (Mud Slap: 3) | 5 | 2 or 3 | 1, 2 and 3 turns: at the noise floor |

Steps of 2 or 3 pixels (our Altaria's Dragon Breath, Mud Slap on a double resist) are at the
noise floor at this size: their sizes and gaps scatter. Reading the bar at full resolution
(it is about 330 pixels wide in the recording, 138 after the reader's rescale) is the fix.

In simulation, with a perfect camera, the fast move was worked out 148
times in 60 battles and never wrongly; with the rough camera, 1 of 140 was wrong.

Changes made to the tracker for this: it follows Pokémon that change form (Cramorant), learns
a named charged move it had not assumed, carries a part-hit from one look to the next, works
out the opponent's fast move, never counts more fast moves than the time allows, and takes a
charged move's damage off by the rules when the bar has not caught up yet.

### Second real recording (2026-10-10, later the same day)

254 s, a win with the same team over Stunfisk / Melmetal / Quagsire; result in
`games/lyxia-2026-10-10b/`. Nothing was typed in by hand this time: `assemble.py` takes our
team from the header names and starts when both bars are first on screen.

- 157 looks, none rejected. All 15 charged moves named, with the 3 that were shielded; 4 faints
  and 4 switches in order; the tracker ends with them on 0 Pokémon and us on 1, and the
  result screen says win. Both sides threw a charged move on the same turn once (our Dynamic
  Punch, their Mud Bomb) and both were followed.
- Both teams had a Melmetal. "Go, Melmetal!" is now given to the side whose header changes to
  that name.
- The opponent took 10 s to send out a replacement after Stunfisk fainted. A faint is now
  read from the header's count of Pokémon left, not from how soon the next one appears. The
  fight is stopped during that wait, which the tracker's turn clock does not yet allow for.
- The header shows a regional form under the plain name ("Stunfisk" for both kinds). Here
  Discharge settled it; in general the reader needs the types or the picture.
- Fast moves from the health steps alone: Quagsire's Mud Shot confirmed; Stunfisk's left as
  the usual guess because neither candidate fitted well. The words on screen settled it (below).

**Words on screen settle the fast move** (the owner's suggestion). The game writes SUPER
EFFECTIVE! or NOT VERY EFFECTIVE... when a fast move lands that is one or the other. Setting
aside the word our own fast move puts up, a word on screen belongs to their fast move, and a
word that never appears over 4 s of quiet fighting rules out every fast move that would have
shown it (`Tracker._effect_words`, the `effects` field of a look). On the two recordings:

| Opponent | Outcome | When |
|---|---|---|
| Stunfisk | Thunder Shock confirmed; Mud Shot ruled out (it would be super effective on Melmetal). The owner confirms Thunder Shock | 7 s in |
| Oinkologne | Mud Slap; Tackle and Take Down ruled out. This is before its first charged move; the health steps alone were too late with the automatic start | 19.5 s in |
| Cramorant | Peck confirmed; Water Gun ruled out | 66 s in |
| Talonflame, Quagsire | Incinerate and Mud Shot, from the health steps as before | |
| Their Melmetal | Thunder Shock: the species has no other fast move | on sight |

So every opponent fast move in both recordings is now worked out rather than guessed.

**Their energy across both recordings, 13 charged moves.** The hit count was below the cost
of the move they threw 5 times. The ceiling (`energy_by_clock`: never pausing, plus one hit,
because the moment a Pokémon comes out is only known to within a turn or two) was never below
it. So on real footage the count is a floor, and the range a player should plan against runs
from the count up to the ceiling. The tracker uses the ceiling only when the count has just
been shown to be short; using it as the top of the range all the time is the next change,
and it needs the simulated check (`scripts/check_tracker.py`) kept honest while doing it.

### Energy from the rhythm of fast moves (now the tracker's default)

The owner's point: energy is just fast moves times energy per fast move, so count the fast
moves. Counting them from steps in the health bars (the first approach) misses hits whenever
the bars are hidden. Counting them from the clock does not need the bars at all: a fast move
lands every so many turns for as long as its user is on the field and the fight is running.
`Tracker(energy="rhythm")` does this for both sides and is the default; `energy="hits"` is
the old way (`scripts/track.py --hits`, `scripts/check_tracker.py --hits`).

What the count needs to know, all measured on the recordings:

- the fight starts about 1 s after the bars first appear;
- a charged move stops the fight for 10 s from its cue, and a fast move that was in the air
  when the other side threw lands after it;
- after a faint nobody attacks until the replacement is out (the `paused` field of a look);
- a Pokémon attacks from about 0.2 s after its "Go, X!" is first read; a switch costs its turn;
- our switching does not interrupt their rhythm.

Checked against every charged move thrown in the two recordings, since whoever throws must
have had the cost:

| | Charged moves | Tracked energy below the cost |
|---|---|---|
| Ours, counting hits | 12 | 4 |
| Theirs, counting hits | 13 | 4 |
| Ours, by rhythm | 12 | 0 |
| Theirs, by rhythm | 13 | 0 |

By rhythm the tracked energy was within about one fast move of the cost for 10 of the 25
(for example our Dynamic Punch at 45 of 45, Surf at 46 of 45, their Dive at 48 of 40). The
other 15 had more to spare, up to a full bar. Some of that is real (Altaria was farmed to
100 before three Sky Attacks), but the true number is not on screen, so over-counting cannot
be ruled out; Stunfisk's spare energy grew over its five Discharges (14, 10, 24, 29, 25).

The rhythm does the counting, and the hits that are seen keep it in step: if more hits are
seen landing than it had counted, it was running behind and is caught up; if one is seen
landing off its beat, the beat is moved. Pausing is rare (the owner) and is not handled.

In simulation (`check_tracker.py`, 400 battles a camera):

| Camera | Their energy exact, by hits | by rhythm | Their place in the fast move right, by hits | by rhythm |
|---|---|---|---|---|
| Perfect | 98% | 98% | 99% | 100% |
| Rough (one look in five missed, coarse bars) | 56% | 64% | 94% | 96% |

`scripts/recording/rhythm.py` is an independent version of the same count working from exact
times instead of half-second looks; it agrees (25 of 25 payable).

### Recordings in bulk (2026-10-10)

`python3 scripts/recording/run.py recording.mp4 ...` reads each recording once, splits it into
battles, tracks each and gives a pass/fail verdict with nobody watching
(`scripts/recording/README.md`). On the two recordings so far, both battles pass.

Speed of reading, the slow step, for a 254 s recording on this Mac:

| | Seconds | Times real time |
|---|---|---|
| First version: every frame, text read at full size in two bands | 710 + 362 (two passes) | about 2.8 running both at once |
| Now: one pass, 15 frames a second, header text every 2 s, middle band only, text finder on a smaller copy | 224 | 0.88 |

Where the 224 s go: bars and header pixels 90, header text 49, announcement text 40, decoding
the video and the rest 45. Two recordings side by side took 247 s for 445 s of video. The
recordings are about 110 MB a minute, so a gigabyte is about 9 minutes of video and about as
long to read with one job.

Each speed-up was checked against the full reading of the same recording: the tracked result
(every charged move, faint and switch, the fast moves worked out, energy against costs) is the
same at 10 frames a second and with the lower text band dropped. The smaller text finder
catches 96 of 99 announcements per look, each of which stays up for several looks, but it
did lose one cue outright ("Attack incoming!" under an effectiveness line). The assembly now
also builds a charged move from its "X used Y!" line when the cue was not read, and the
verdict fails a game whose shields used do not match the charged moves tracked as blocked,
which is how that miss would have been caught.

What the verdict checks is listed in `scripts/recording/verdict.py`. It needs no ground truth,
so it can pass a game that is wrong in a way the checks do not cover; the shield check was
added after exactly that happened.

### Our energy, read off the charged-move buttons (2026-10-10)

The two buttons at the bottom of the screen each fill from the bottom as energy builds: the
filled share of the height is energy / cost, and once full the button starts again from empty
for a second helping. `scripts/recording/buttons.py` reads the fill and whether the buttons
are on screen; `assemble.py` turns the two fills into one energy (two buttons with different
costs pin down which helping each is on) and puts it in the look as `my_energy`. Which button
is which move is worked out from which pairing agrees. Example, Jellicent with Hex (13 a hit),
Surf at 45: the Surf button read 0.28, 0.58, 0.87 of full, which is 13, 26, 39.

This is the first real measurement of energy we have, so it was used to test the count:

| Compared at the end of each stretch of fighting, while under both costs | Stretches | Count exact | Within one fast move |
|---|---|---|---|
| First recording | 5 | 2 | 5 |
| Second recording | 9 | 4 | 9 |

So the fast-move count is good to one fast move either way, and the verdict now allows a
thrower to be one fast move short. The tracker takes the buttons over its own count when they
disagree by more than 4 for three looks running (the fill lags a hit by a look or two, and
more than that on the second helping, so a single look is not believed): 4 and 8 times in
the two battles.

What the buttons taught about timing, each found as a disagreement with the count:

- A switch takes effect about a second before "Go, X!" is read. Jellicent had landed its
  first fast move 0.7 s before its text; Altaria stopped gaining 1.5 s before "Go, Melmetal!".
  The assembly now puts a switch 1 s before its text (`SWAPPED`).
- The wait after a faint is longer than the header suggested: up to 3 s in which the count
  kept crediting fast moves. Waits are now timed from the buttons going to half a second
  before they return.
- A charged move does not always take 10 s. Cramorant spitting out its prey stretched one to
  13.5 s, and the count over-credited 6 fast moves there until the buttons corrected it.

Tried and worse: using "buttons on screen" as the fight's clock. They go a second early when
we tap a charged move and come back half a second after fighting resumes, and counting only
that time left the opponent short of energy for 9 of 13 moves they threw. Also tried, with no
difference on the measure above: holding a fast move over a charged move instead of landing
it with the move.

Not done yet: reading the move names under the buttons (our moves without a team sheet), and
a one-move Pokémon, whose single button sits elsewhere.

### Third and fourth recordings (2026-10-10): what broke, and the count's real accuracy

Two more of the owner's battles, both wins: against Altaria / Mimikyu / Melmetal, and against
Snorlax / Dusclops / Cramorant. Both failed the verdict at first, each for reasons the first
two recordings could not show. All four now pass.

- **Both teams had Altaria and Melmetal.** Names no longer said whose Pokémon or whose move
  it was. Who is out now comes from the name in each side's header, with the matching
  "Go, X!" giving the moment; whose charged move it is comes from the cue ("Get Ready!" is
  ours), and without a cue from NICE! / GREAT! / EXCELLENT!, which only our own moves show.
- **The battle ended on a fast-move knock-out**, with no replacement to announce the faint.
  The result screen now closes the battle: the Pokémon then out on the losing side is down.
- **The opponent left with a Pokémon still standing.** The result said win, the tracker had
  them on one. The verdict accepts that only when the header's own count of their Pokémon
  agrees with the tracker's up to the last blow, so a missed faint still fails.
- **The last charged move ended the battle before its name came up.** Noted, not failed.
- **A lingering "BLOCKED!"** from our move was taken for the next move's, giving us three
  shields used. A block is now counted only late in its own move.
- **Buttons ignored.** The test for "the buttons are really there" wanted them on screen for
  15% of the battle; with many charged moves they are on for less. Now 4%, at least 5 s.

**The fast-move count against the buttons, all four battles.** At the end of each stretch of
fighting, while under both costs, buttons minus count in fast moves:

| | Stretches | Exact | Within one | Within two | Worse |
|---|---|---|---|---|---|
| First two battles | 14 | 6 | 14 | 14 | 0 |
| Third and fourth | 10 | 2 | 5 | 9 | 1 (four out) |
| All | 24 | 8 | 19 | 23 | 1 |

So "good to one fast move" was too kind: it is within one four times in five, and within two
almost always. The verdict's allowance is about a second of fast moves (two of a one-turn
move). On our side the buttons then correct the count (4 to 8 times a battle). On their side
nothing corrects it, so their energy should be read as the count give or take one or two fast
moves; `energy_odds` in the state file carries exactly these frequencies.

### Chances instead of certainties (2026-10-10)

The owner's direction: much of this should be probabilistic, starting with which moves the
opponent has. Now in the state file for each opposing Pokémon:

- `fast_move_odds` and `charged_move_odds`: the chance of each move, starting from how often
  PvPoke's simulations prefer it (`GameData.move_odds`) and updated by what is seen: a fast
  move ruled out drops to nothing, one confirmed goes to certain, a charged move thrown is
  certain and the rest share what is left of the two slots. Talonflame's Flame Charge, which
  the old picture did not have at all, starts at 0.44.
- `energy_odds`: the count give or take one or two fast moves, at the frequencies measured above.
- `ready_odds`: for each charged move, the chance they have it and can pay for it now.

PvPoke's numbers are a stand-in. The real ones are how often each move turns up in recorded
battles, which is one more reason to track many of them.

Tried, no gain yet: deciding shields by weighing every move they may have by its chance
(`Planner(odds=True)`), against taking their usual two moves as certain. 600 battles against
opponents whose movesets were drawn from the odds (86% carried something unusual), same
battles for both: 70.5% against 69.8%, difference +0.7 ± 2.5 points
(`scripts/moveset_odds.py`). It is off by default. The odds are still worth having for the
tracked games themselves.

### Handing the bulk work on

`handoff/vod_pipeline_instructions.md` tells another agent how to set the pipeline up, what
it has and has not been run on, what will break on other footage, and how to tell a correctly
tracked battle from a wrong one.

### How much of the game state is right: two screens of the same match (2026-10-11)

The official broadcast in the Twitch pilot shows both players' screens. A player's own screen
is the better witness for their own Pokémon, health, shields and (from the buttons) energy,
so it stands in for the truth about what the other screen can only work out. Three complete
matches, each seen from both sides (`scripts/recording/paired_state.py`,
`paired_energy.py`):

| One view's picture of the opponent, against the opponent's own screen | Right | Moments |
|---|---|---|
| Who is out | 98.7% | 818 |
| Health within 3% of the bar | 88.2% | 807 |
| Health within 10% | 96.2% | 807 |
| Shields | 100% | 818 |
| Pokémon left | 99.6% | 818 |
| All of the above at once (health within 10%) | 94.6% | 818 |
| Energy within one fast move | 54.4% | 274 |
| Energy within two fast moves | 69.0% | 274 |
| Everything at once, energy within two | 66.8% | 274 |

The two views also give the same 11, 14 and 15 charged moves, mirrored, with the same names,
and the same switches at the same moments.

So the events and everything the screen shows directly are right about 95% of the time, and
the opponent's energy is the weak part: the count is off by 12 on average (median 9), 2.8 too
high on balance. This is the first measurement of it; until now it had only been checked
against the cost of moves thrown. Part of the difference is the reference itself (the button
fill lags a hit, and the players' own fast moves are guessed in public footage: the two
views assumed the same fast move in 73% of moments).

Under the ending rule used for the owner's recordings (the result screen closes the battle,
checked against the header's count), 7 of the 23 public views would pass every check, 7 more
fail only because their clip has no result screen, and 9 have something else wrong.

### Timing fitted to the truth (2026-10-11)

With the other player's own energy as truth in the two-screen matches, and the owner's own in
their recordings, the timing settings in `assemble.py` were fitted one at a time
(`runs/timing_fit.out`). What changed:

| Setting | Was | Now | Why |
|---|---|---|---|
| The opponent's switch takes effect | 1 s before its "Go, X!" | 0.5 s after | The 1 s head start was measured on our own switches; for theirs it handed the new Pokémon two fast moves it had not made |
| A replacement after a faint starts attacking | 0.2 s after its text | 0.7 s after | |
| The fight starts | 0.7 s after the bars appear | 0.2 s after | |
| Fighting resumes before the buttons return by | 0.5 s | 0.8 s | |
| A long gap in the buttons counts as a pause | only with a faint seen | always | |
| A wait after a faint that comes before a charged move in the same gap | missed | counted | |

| One view's count of the opponent's energy, against their own buttons | Before | After |
|---|---|---|
| Average error | 12.8 | 9.4 |
| Within one fast move | 57% | 69% |
| Within two | 76% | 88% |

Three of the six view-directions improve a lot, two are unchanged and one is slightly worse.
The settings were fitted on these same three matches, so the "after" column is not a test;
it needs new two-screen matches. Also tried: telling each view the other player's real fast
moves (read from single rises of their button energy, which names Thunder Shock, Dragon Breath
and Hex correctly on the owner's recordings). It did not reduce the energy error, so the
error is in the timing and not in which fast move is assumed.

The owner's Pokémon are described in `data/owner_team.json` (moves, CP, IVs), read before the
battle starts. Altaria 0/14/15 is level 29 at exactly the CP shown (1497; the best spread of
4,096) and Jellicent 6/12/11 is level 24 at exactly 1496. Melmetal, given as 2/15/12 (the
second-best spread), is CP 1500 at level 15.5, while every recording shows 1496; 2/14/12 would
be 1496 exactly. The nearest level is used (15.5), which is within one IV point either way. With real stats the count of unexplained health
changes in the four recordings is about the same (32 before, 34 after): the opponent's stats
are still assumed.
Task 9 result (2026-10-09): `scripts/check_endgame.py` printed independent brute-force
agreement **12/12**, independent multi-turn agreement **3/3**, and uncached-tree
agreement **9/9**. The bounded exact player scored **53.33 ± 2.06%** against the best
Learner on 300 fresh battles; the Learner baseline on the same battles scored
51.67 ± 1.78%, for a paired improvement of **+1.67 ± 1.44 points** (95% margins,
150 team-pair clusters, seed 90261019, 210.6 seconds on one core). It solved 1,279
turn decisions and fell back after 3,738 capped searches. Low-health synthetic
1-vs-1 fixtures took 1.2 / 16.6 / 17.2 ms with 0 / 1 / 2 shields per side;
2-vs-1 took 18.9 / 340.9 / 773.2 ms. A 2-vs-2 fixture with one shield each needed
145,413 states and 22.0 seconds; two shields exceeded 200,000 states. Exact search
is still too expensive for many positions. All 32 tests pass. See
[`endgame.md`](endgame.md) for assumptions, commands, limits and full timings.

Replication on fresh battles (same command, `--seed 424242`): endgame player
50.50 ± 1.99%, Learner baseline 49.83 ± 1.77%, paired improvement **+0.67 ± 0.92
points**, which is not distinguishable from zero. Re-running seed 90261019 reproduced
the figures above exactly, so the first result is real but sat at the lucky end. In both
runs about three quarters of endgame decisions hit the search cap and fell back to the
Learner (seed 424242: 1,379 solved, 3,361 capped), and the 0.05-second budget is five
times the 10 ms decision target in the latency table. Verdict: the solver is exact, but
under this budget it does not measurably win more games; a faster engine (task 11) is
the way to let it solve more positions.

## Known gaps in the simulator

- Form-changing Pokémon are left out (Aegislash, Mimikyu, Cramorant, Morpeko).
- Switching and chance-based stat changes have not been checked against PvPoke.
- The real length of a charged move on the clock is unconfirmed; 10 seconds is assumed.
- Opponents' stats are assumed typical for the species.
- Every charged move counts as fully charged.

## Open directions

Each of these has a full brief in [`tasks.md`](tasks.md), with its state and the commands at the top of
that file.

- **The engine in real time** (task 23): search during our own fast moves, with a deadline and the trained
  bot's pick as the fallback. Measured to fit; not built.
- **Live assembly** (task 24): incremental, so a live update is not a rebuild of the whole battle.
- **Shields in the engine** (task 25).
- **Opposing teams as good as ours** (task 21), so team choice is not decided by a lopsided list.
- **Learn from tracked games** (task 5) and **predict hidden teams** (task 8), now that footage is tracked.
- **Opponent stats from CP, charge-move priority and damage per hit** (task 7). Secondary.
- **Form-changing Pokémon** (task 10).
- **Handling uncertain information** (task 15): on hold until real-game testing.
- **The phone** (task 13, the owner only): whether iPhone Mirroring passes synthetic drags is untested.

Not worth repeating without a new idea: more strategy rules of the simple kind, more training of the
current kind, and distilling the engine (all in the results above).

## Rules for proposing a change

- Say which script measures it and against what. An idea that cannot be measured in the
  simulator should say what data it needs.
- Report results as a score with a margin, on battles not used for tuning.
- Training and testing must run unattended, on one core, without a language model in the
  loop.
- The owner is short on assistant usage: prefer changes that are small, local and cheap
  to verify.
- **Opponents (owner, 2026-10-18): realistic, but do not overfit.** New measurements, team choice and opening
  books use the mixed field (`--field mixed`, `pogo.teamshape.mixed_field`: teams as PvPoke's usage data has them
  three times in four, the usual broad draw otherwise). A change is adopted only if it gains on the mixed field,
  confirmed on a fresh seed, and does not lose beyond its margin on the usual field (`--field standard`).
  PvPoke's data is one snapshot of its training battles, not GBL; refresh it rather than tuning to it.

## Twitch intake pilot (2026-10-10)

`scripts/recording/vod.py` now downloads calibrated completed Twitch recordings,
keeps one playable source, discovers battle candidates and exports cropped clips
with compressed source-frame alignment. Details and rerun commands are in
`scripts/recording/VOD_README.md`; `data/vod_pilot_report.json` holds the measured
source intervals, checksums, storage and evaluation roles. Media remains outside Git.

Two sources produced 19 match candidates and 23 player-view clips: 15 from
HomeSliceHenry and four from the official Pokémon GO broadcast with two views
each. Three replay sections were excluded, and the official opening match stays
incomplete. The broadcaster's replay badge is read separately from the phone UI,
including entrances whose phone header appears before the badge. Paired views
share a match ID and evaluation group.

The download aborts on missing fragments, checks the expected duration, and
normalizes Twitch's nonzero MPEG-TS timestamp origin by packet-copying into MP4.
An interrupted metadata update is recoverable without losing the original.
Unchanged clips can be reused after correcting replay metadata; different source
bytes, crop rectangles or boundaries are rejected.

All 41 unit tests passed. All 228,285 saved video frames decoded and matched their
source-alignment logs within 0.000687 seconds; playback and seeking worked in
Chrome on a Henry clip and both official views. Originals plus clips and their
alignment/metadata occupy 4.737 GB. No tracker changes were made.

This is intake and media validation: full game-state tracking and its verdict have
not run on these clips. Sampled boundaries still need review. Henry is development
data; the official footage is exposed regression data after layout calibration.
Neither is an untouched accuracy test, and possible YouTube overlap is unchecked.

## Public VOD tracking (2026-10-10)

`Track Battle Videos.cmd` now reads the 23 saved clips and opens their synchronized
viewer. `vod_track.py` samples screen pixels at 15 Hz and text at 3 Hz, keeps
immutable raw readings, and publishes a causal evidence ledger alongside the
existing tracker's inferred states. Public footage uses observed move labels
instead of the owner's fixed movesets. Expanded health regions handle shorter
Pokemon; faint markers and both tournament cameras have separate calibration.
The core tracker and its decision logic are unchanged.

The run produced 57,079 screen samples and 2,568 model states over all saved clip
time. The viewer shows HP fraction ranges, shields, party counters, observed and
guessed moves, energy ranges, inferred stages and switch estimates, and remembered
bench readings with their ages. Exact HP stays unknown without verified maximum
HP. Forms, unseen teammates, some fast moves and exact clocks remain unresolved.

No view passes every strict consistency check: all 23 retain an ending/terminal
roster failure. Four also have charged-event disagreements, three have energy
failures, one has a shield failure, and two start mid-match. The original
assembler filled in a zero-HP terminal knockout; the public-footage adapter now
keeps only the named attack and leaves unobserved damage/counts out. Result-screen
outcomes remain recorded separately. An unresolved final faint is not a pass.
These are consistency checks, not ground-truth field accuracy.

Without correcting the model from buttons, its energy differed from button
estimates by 12.15 units on average over 1,147 looks; two partial views had no
coverage. Equal energy rates still cannot distinguish fast moves such as Bite
and Dragon Breath. Button estimates themselves need labelled validation.

All 62 pipeline tests and 107 reader tests passed. All 108 PvPoke reference duels
still reproduced exactly. The default tracker simulation produced byte-identical
before/after output across 2,400 battles per run. Source timestamps matched for
all 57,079 readings; compressed logs reproduced a Henry clip's model states and
events byte for byte. Chrome playback, seeking, the 17-column values table,
partial-clip flags and split filters passed on four clips.

Portable results occupy 2.23 MB for all 23 views in `games/twitch/`. Local current
clip data occupies 35.75 MB plus 84.06 MB of historical calibration analyses;
media and saved clip data total 4.852 GB. Videos remain outside Git. Details,
rerun commands, runtime-cache limits and storage are in
`scripts/recording/VOD_README.md`; `data/vod_pilot_report.json` holds the receipts.
Henry remains development footage and the official broadcast exposed regression
footage. Paired views stay together; there is still no untouched accuracy test.

## Public transition accuracy iteration (2026-10-10)

A party counter can fall before the replacement header appears. The core tracker
previously consumed that count immediately and called the later replacement a
voluntary switch, incorrectly restarting its 45-second timer. It now remembers
the outgoing identity until the replacement arrives. The evidence ledger also
assigns a delayed counter confirmation to the identity at the start of the run,
rather than marking the incoming Pokemon fainted.

The public assembler now uses local counter drops and replacement prompts.
Low HP alone no longer proves a faint; a six-second lookahead no longer mistakes
a later faint for the cause of an earlier switch. In official left match 02,
Melmetal switches out alive for Quagsire, then later briefly returns before
fainting. Both real switches were previously labelled as faints. Uninterrupted
counter runs are required, and counters cannot restore fainted party members.
Timeline entries retain their header timestamps and transition evidence.

Visual review produced 15 incoming-transition labels in Henry match 01 and
official left match 02, saved with video checksums and source frame timestamps in
`data/vod_transition_labels.json`. Against baseline `1750c52`, assembly kind/order
improved from 13/15 to 15/15; the saved model's switch/faint events improved from
8/15 to 15/15. `scripts/recording/check_transition_labels.py` reproduces that
comparison; `data/vod_transition_validation.json` holds its receipts. These two
exposed clips guided the fix. The labels are agent-reviewed, not independently
adjudicated by the user, and do not validate exact timing or whole-game accuracy.

All 23 views were rebuilt using the existing raw OCR, with no new downloads.
All 73 pipeline tests and 108 PvPoke reference duels pass. The default synthetic
tracker run remains byte-identical before/after across 2,400 battles per run;
targeted tests additionally cover delayed replacement counters on both sides,
partial initial counters, timer preservation and ledger ownership. Source PTS,
code fingerprints and uncertainty checks pass for all 57,079 samples. The
compressed Henry export replays identically. Four-clip Chrome playback and the
17-column table remain verified.

An unnamed public final charge now fails the move check and is described as an
unverified resolution. A cut during an attack does not prove that attack ended
the battle. All 23 views still fail the strict ending check; four also fail
moves, three energy, one shields and two coverage. Categories count affected
views once even when a view has several failures in that category. Blind energy
disagreement worsened from 12.15 to 12.77 units over the same 1,147 looks. That is
reported honestly: corrected faint/switch behavior does not establish energy
accuracy, and button readings themselves remain unvalidated.

Current clip data occupies 35.81 MB, with 116.17 MB of retained analysis history.
Videos plus data total 4.885 GB; portable results occupy 2.30 MB. The rebuilt
41-clip viewer is 23.93 MB and embeds no videos. Exact HP, forms, fast moves,
energy, final outcomes and an untouched test source remain unresolved.

## Animation continuity (2026-10-10)

The public evidence ledger now carries known identities, moves, unaffected
counters and fresh pre-animation readings through charged animations. An
incoming attack marks the defender's health and shield decision pending; our
charge marks our energy pending. Resolution also considers a fast move already
in flight and possible faints. A readable move announcement records its exact
energy cost once. It does not invent a resulting energy balance or damage.
Normal fighting must resume before unchanged bars and counters resolve pending
changes; an actual counter decrease can resolve its own change during animation.

The viewer's cards, remembered teams and values table share those statuses.
Retained means carried from evidence; pending means a last known value awaiting
the attack's outcome; stale means current validity is unconfirmed. A fainted
Pokemon's old bar and energy are historical. Unknown initial facts stay unknown,
and an animation cannot make an already uncertain balance reliable. The raw
visible bar and clickable controls continue to describe only the current frame.
The user confirmed that switch cooldown continues during charged attacks. Both
the per-frame model display and playback timer now follow elapsed video time,
while the switch's cause and exact timer start remain inferred.

All 88 pipeline tests, 107 reader tests, 13 viewer-value checks and 108 PvPoke
reference duels pass. Browser checks cover an incoming charge, its resolution,
our minigame, timer progress, four-clip playback and the previously reviewed
Melmetal replacement sequence. All 57,079 readings in 23 views have matching
compressed continuity exports and source timestamps. Core observations, states
and events are byte-identical to commit 2fc5765 on all 23 views; the 15 reviewed
transition labels still pass. This verifies persistence and provenance, not
whole-game recognition accuracy. The existing consistency failures and 12.77
unit blind energy disagreement remain unchanged.

`data/vod_continuity_validation.json` records the new checks. Per-frame evidence
is portable as gzip JSON Lines in `games/twitch/*/continuity.jsonl.gz`; no video
was downloaded or duplicated and the immutable OCR cache was reused.
<!-- Current continuity storage -->

Current data for the 23 Twitch views is 53.76 MB (2.34 MB per view on average), plus 175.30 MB of retained analysis history. The portable results total 14.63 MB, including 12.33 MB of continuity records. Videos plus saved data total 4.962 GB. The 41-clip HTML is 31.22 MB and embeds no videos. A typical complete view's video remains 30.2 MB (median). These are measured sizes for this pilot; repeated calibration archives are separate from current data.

## Official paired battle sample (2026-10-11)

The owner requested about ten new games from the official pokemongo Twitch
channel, with both players' views. Original VODs 2897166800 and 2897312743 now
provide ten reviewed complete games and twenty player clips, five games per VOD.
Their source broadcast intervals do not overlap. Rebroadcast VODs were not
downloaded; eighteen instant-replay perspective candidates were excluded within
the discovery windows. Both views share a match ID and synchronized coverage.
The rebuilt library contains 61 video views, with a **New official sample** filter.

Intake now bounds discovery, limits unique games while preserving paired views,
recognizes broadcast result graphics, keeps a live game immediately after a
replay, and joins header fragments under complete peer coverage. Brief result
graphics between native keyframes receive quarter-second sampling near endings.
If only one phone shows the result, the peer clip retains attributed
`paired_result_visible` evidence. Missing source edges remain partial. Review
frames, original fragment intervals and camera-specific evidence are saved.

All twenty videos passed checksum, crop, audio, duration and source-alignment
verification over 224,002 decoded frames; maximum alignment error was 0.001084
seconds. Four browser playback checks cover both views of both VODs, pending
analysis, unknown values, lazy data loading and separation from training and
regression filters. All 102 pipeline tests and 108 PvPoke reference duels pass;
the reader branch's 24 core tests and 108 reference duels also pass.

The state tracker remains at 7fd4650. Fourteen state-processing files match that
commit, and all nine pixel-reader hashes match an existing pre-collection raw
cache. New clips are `not_analyzed`, with zero state readings. Layout/boundary
review exposed the sources, and intake rules improved on these cases; this is a
reserved state-evaluation sample, not an untouched end-to-end pipeline test.
Full state accuracy and exact action timing remain unmeasured. The earlier
23-view pilot/continuity reports are preserved as separate measurements.

The new cropped videos occupy 774.40 MB, plus 4.27 MB of alignment and metadata.
A sampled game averages 77.44 MB of video and 0.427 MB of saved data for both
views; state-analysis data has not yet been generated. One retained original
per VOD occupies 11.86 GB combined, including unused games and broadcast breaks.
The additional media and clip data total 12.64 GB, excluding caches, review
images and the shared runtime. The 61-view HTML remains 31.22 MB and embeds no
videos. `data/vod_additional_sample.json` holds the receipts;
`docs/official_sample.md` explains reproduction and the Windows launcher.

## Retraining on the new rules (2026-10-11)

The model in `runs/general-decide` was trained before the hold, throw-before-fainting, timed-farming and
win-the-switch rules existed. `runs/general-rules2` is a fresh model trained with them: 65 minutes on one
core, 5,020 battles, 30k shield / 11k throw / 20k swap / 5k replacement examples. The old model has eleven
times as many (336k / 115k / 298k / 66k). Compared with `scripts/compare_models.py` on the same 3,000 battles
(teams half from the good-team list and half random, today's crowd):

| Pilot | Score | Over the Planner | Against the old model |
|---|---|---|---|
| Planner alone | 55.9% ± 1.8 | | |
| Old model, margin 0.02 | 66.7% ± 1.7 | +10.8 ± 2.0 | |
| Retrained, margin 0.05 (its own choice) | 62.4% ± 1.7 | +6.5 ± 1.7 | −4.2 ± 1.8 |
| Retrained, margin 0.02 | 60.9% ± 1.7 | +4.9 ± 2.0 | −5.8 ± 2.0 |
| Fitted on both sets of examples, margin 0.02 | 67.3% ± 1.7 | +11.4 ± 1.9 | +0.6 ± 1.7 |

Head to head on 2,000 battles the retrained model gets 44.6% ± 1.8 against the old one.

The old model stays. An hour of examples played out under the right rules is worth less than eleven hours
played out under slightly older ones, and adding the new examples to the old changes nothing measurable.
Matching the old volume with new-rule examples would take about eleven core-hours; the expected gain is a
few points at most, so it has not been run. Log: `runs/general-rules2.out`, `runs/compare_models_1.out`.

### Task 19: the full-size retrain (2026-10-12)

Two runs of `decide.py --minutes 180 --rounds 3 --teams data/teams.json --workers 4` (12 core-hours each):
`runs/retrain-today` (today's crowd) and `runs/retrain-today-rivals` (the same with
`--opponents runs/general-decide/q.npz`, so half the opposing pilots use the old model). Each ended with
1.2 to 1.4 million shield examples, about four times the old model's 336k.

`compare_models.py`, all three on the same 4,000 battles (seed 19019, `runs/compare_task19.out`):

| Pilot | Score | Over the Planner | Against the old model |
|---|---|---|---|
| Planner alone | 55.6% ± 1.5 | | |
| Old model (version 3) | 64.3% ± 1.5 | +8.7 ± 1.7 | |
| Retrained | 66.3% ± 1.5 | +10.7 ± 1.6 | +2.0 ± 1.5 |
| Retrained with learned opponents | 67.5% ± 1.4 | +11.9 ± 1.6 | +3.2 ± 1.5 |

Head to head against the old model: retrained 50.9% ± 1.3; retrained with learned opponents 51.8% ± 1.3.

Only the second meets both parts of the rule. Picked from two, so it was rechecked alone on fresh battles
(seed 29029, `runs/compare_task19_confirm.out`): 68.4% ± 1.4 against 65.8% ± 1.5, **+2.6 ± 1.5** against the
crowd, and **53.6% ± 1.3** head to head. **It replaces the old model** in `runs/general-decide/q.npz`
(margin 0.02). Version 3 is kept as `q_v5.npz`, the name the hand-off asks for.

With the good-matchup rule on as well (seed 39039, `runs/compare_rule5_with_new_model.out`), the new model
is still ahead of version 3, by less: +1.6 ± 1.5 against the crowd, 51.5% ± 1.2 head to head.

A third run with the good-matchup rule on during training (`runs/retrain-rule5`, `--minutes 90 --workers 8`,
the same 12 core-hours, 1.2 million shield examples, half the opponents on the new model) did not beat the
new model: −1.9 ± 1.4 and +0.0 ± 1.4 against the crowd, 49.5% ± 1.2 and 49.6% ± 1.3 head to head (seeds 49049
and 59059, `runs/compare_rule5_a.out`, `_b.out`). The new model stays.

## Learned mid-matchup swaps (task 20, 2026-10-12)

`Q_HEADS` now includes `mid_swap`: stay, or bring in either living bench Pokémon. The
`Learner` offers it in an already judged matchup when the switch is ready, our active
Pokémon can act, and the opponent is at most two of its fast moves from its cheapest
charged move, including a move already ready. It uses `Learner._decide`, with the
Planner's sacrifice/rescue choice as its default; the training script plays out each
legal option with the same dice. Choosing a switch clears any pending fast-move hold.
Models without the head keep their previous behavior. `Learner(mid_swap=False)` and
`scripts/decide.py --no-mid-swap` provide explicit ablations.

**Training.** Both models started fresh, with the same seed (20000), three rounds,
three workers, team source (half `data/teams.json`, half random top-50 threes), usual
Planner crowd, network/fit settings, and margin-selection procedure. The new-head run
finished before the control started. Each collected for 60 minutes: 60.07 and 60.03
measured minutes, respectively; including fitting, validation and the final test, they
took 64.6 and 64.7 minutes. Both selected margin 0.02 on validation seeds 20051–20053.

Equal wall time can produce different amounts of data, so `--examples-per-round 60000`
retained exactly 60,000 fresh decisions per round, uniformly sampled across heads,
and each fit used all retained rounds. Generated totals were 720,555 with the new head
and 692,086 without; each final model was fitted on **180,000** decisions. The cap was
fixed before either full run or acceptance test. Per-head retained counts:

| Model | Shield | Throw | New-matchup swap | Replacement | Mid-matchup swap | Total |
|---|---:|---:|---:|---:|---:|---:|
| `runs/task20-with/q.npz` | 38,053 | 13,510 | 25,493 | 5,672 | 97,272 | 180,000 |
| `runs/task20-without/q.npz` | 84,661 | 29,039 | 54,257 | 12,043 | 0 | 180,000 |

This measures a fixed total decision budget: the new head uses about 54% of it, leaving
fewer examples for each original head. The result applies to that allocation. Each
run's `training.json` records generated and retained counts by round; the ignored
`examples.npz` files retain the actual fitting samples.

**Fresh evaluation.** The training scripts' final tests used seed 20999, 3,000 battles,
separate from margin selection. With the new head: 64.4% ± 1.7 against 55.4% ± 1.8 for
the Planner, a paired +8.9 ± 2.0 points. Without it: 64.4% ± 1.7 against the same
55.4% ± 1.8, a paired +9.0 ± 1.8 points. These are supporting checks; the task's
acceptance comparison uses `scripts/compare_models.py` on 4,000 other battles, seed
20261020, reserved before training and never used for tuning:

| Pilot, margin 0.02 for each model | Against the crowd | Over the Planner | Against the control, paired |
|---|---|---|---|
| Planner | 54.9% ± 1.5 | | |
| Control, without the new head | 65.4% ± 1.5 | +10.4 ± 1.6 | |
| With the new head | 66.0% ± 1.5 | +11.0 ± 1.7 | +0.6 ± 1.5 |
| Current model, `runs/general-decide/q.npz` | 65.2% ± 1.5 | +10.2 ± 1.7 | −0.2 ± 1.6 |

Head to head uses seed 20261021, 2,000 random team pairings played both ways (4,000
battles), also unused for tuning:

| Match | First named player's score |
|---|---|
| With the new head against the control | 51.3% ± 1.3 |
| Current model against the control | 53.5% ± 1.3 |
| With the new head against the current model | 44.6% ± 1.3 |

The second `compare_models.py` command directly compared the new model with the current
one, repeating the same crowd battles and adding their direct match. Its paired crowd
difference was +0.8 ± 1.7 points; both crowd scores reproduced the first command exactly.

**Outcome.** No clear overall improvement from the new head at this budget: the paired
crowd gain is smaller than its margin, and the head-to-head result is near the 50%
boundary. Task 20's **Done when check was run**: equally sized training sets were
verified and the two trained models were compared with `compare_models.py`. The new
model also loses clearly to the current model head to head and fails the replacement
criteria. No files in `runs/general-decide/` were replaced or changed.

**Reproduction and checks.** Exact commands, including environment settings and seeds,
are in [`runs/task20/commands.txt`](../runs/task20/commands.txt). Full training output:
[`task20-with.out`](../runs/task20-with.out) and
[`task20-without.out`](../runs/task20-without.out). Acceptance output:
[`compare.out`](../runs/task20/compare.out) and
[`compare-current.out`](../runs/task20/compare-current.out). Every reported score above is win share
with a 95% margin on battles excluded from tuning; validation scores in the training
logs are tuning diagnostics.

The full suite passed: 111 tests run, with six existing video checks skipped because
PyAV is absent from the requested interpreter. All 108 PvPoke reference battles
reproduced exactly.
Tests cover the two-fast-move boundary, switch availability, masks, slot mappings,
catching an actual charged move, forced play-outs, old models/policies, and sampling.
An additional 100 old-model battle logs matched the pre-edit `Learner` exactly. The
saved `speedcheck.py` baseline is stale for the unchanged Planner too; it was not
overwritten. Artifact checks verify array shapes, finite model weights, equal training
settings and totals, and the presence/absence of the new head. Input hashes and every
file in `runs/general-decide/` also verified unchanged. Comparison workers now reset
pilot seeds per job so worker reuse does not change the comparison's random choices.

All long commands were invoked with `nice`, with one NumPy/BLAS thread per worker.
The sandbox denied further priority reductions; the scripts retained their inherited
low priority (`nice=5`), with at most three workers. Models and logs are small; large
example archives remain ignored. These are simulator results against the existing
crowd and learned models, with exact battle information.

## Best teams from the owner's own Pokémon (2026-10-11)

**Do not use the table in this section to pick a team.** The owner rejected it: at their level the game
is close to 50-50, so 82% means the opposition was too weak. It was, in two ways, measured by re-scoring
the same 15 line-ups on 2,000 battles each (`runs/roster_calibration.out`):

| Opponents | Best line-up | Current three, Melmetal lead |
|---|---|---|
| The crowd on random teams from the top 100 (the table below) | 82% | 78% |
| The same bot as ours on random teams from the top 100 | 70% | 64% |
| The same bot as ours on teams from the good-team list | 60% | 60%, and it is the best of the 15 |

With an opponent as good as we are on good teams, the Umbreon line-ups fall four points or more behind
the current three. `roster_teams.py` now takes `--rival bot` and `--listed SHARE` for this; the rerun of
the full search is the next section. What follows is the first run, kept as a record.

`scripts/roster_teams.py` searches every line-up the owner can field. Their 20 Pokémon are in
`data/owner_team.json` (the current three) and `data/owner_roster.json` (17 more, with IVs; moves are the usual
ones except where the owner gave them; each is taken to be at the highest level within 1500). That is 3,366
line-ups counting who leads (Quagsire and Shadow Quagsire cannot share a team).

Opponents, as the owner asked: a random legal three from the top 100 supported Pokémon, every such team
equally likely (about 485,000 with the lead counted), played by the usual crowd. Each candidate meets a random
sample of them, the same sample for every candidate, piloted by the trained bot. Stages: 150 battles each,
keep 500; 600 more, keep 50; 3,000 more, keep 12; then 6,000 fresh battles each, which are the only numbers
reported. 47 minutes on three cores, about a million battles.

| Line-up (lead first) | Score | Against the top line |
|---|---|---|
| Umbreon / Melmetal / Altaria | 82.1% ± 1.0 | |
| Altaria / Melmetal / Araquanid | 80.9% ± 1.0 | −1.2 ± 1.3 |
| Altaria / Melmetal / Umbreon | 80.7% ± 1.0 | −1.4 ± 1.2 |
| Melmetal / Altaria / Umbreon | 80.3% ± 1.0 | −1.7 ± 1.3 |
| Melmetal / Altaria / Araquanid | 80.1% ± 1.0 | −2.0 ± 1.4 |
| Umbreon / Melmetal / Feraligatr | 79.8% ± 1.0 | −2.2 ± 1.2 |
| Umbreon / Altaria / Empoleon | 79.1% ± 1.0 | −3.0 ± 1.2 |
| Melmetal / Altaria / Jellicent (current, best lead) | 77.6% ± 1.1 | −4.5 ± 1.4 |

Melmetal is in 11 of the 12 survivors, Umbreon in 9, Altaria in 7, Araquanid in 5. Jellicent is the slot to
change: Umbreon in its place is worth about four points, Araquanid about three. The full list is in
`data/roster_teams.json`; log in `runs/roster_teams.out`.

What this does not show: random threes from the top 100 are easier than the teams real opponents build, so
the scores are high and the gaps may shrink or reorder against coherent teams; form-changers (Cramorant,
Mimikyu, Aegislash, Morpeko) are not in the pool; and Umbreon is assumed to have Snarl with Dark Pulse and
Last Resort.

## The team search again, with an opponent as good as we are (2026-10-11)

`python3 scripts/roster_teams.py --rival bot --listed 0.8`: the same trained bot pilots both sides, and 80%
of opposing teams come from the good-team list (`data/teams.json`), the rest random threes from the top 100.
All 3,366 line-ups, stages 120:450, 500:40, 2500:12, then 5,000 fresh battles each (50 minutes, three cores).
The second column re-scores the same line-ups against the same bot on random top-100 teams only (2,000
battles each, `runs/roster_recheck_2.out`).

| Line-up (lead first) | Against the good-team list (80%) | Against random top-100 teams |
|---|---|---|
| Stunfisk / Melmetal / Altaria | 74.4% ± 1.2 | 58.1% ± 2.2 |
| Ninetales / Melmetal / Jellicent | 70.0% ± 1.3 | 58.7% ± 2.2 |
| Feraligatr / Melmetal / Mantine | 69.9% ± 1.3 | 56.9% ± 2.2 |
| Feraligatr / Melmetal / Altaria | 69.6% ± 1.3 | 60.8% ± 2.1 |
| Feraligatr / Altaria / Stunfisk | 69.2% ± 1.3 | 51.1% ± 2.2 |
| Ninetales / Stunfisk / Empoleon | 68.6% ± 1.3 | 49.0% ± 2.2 |
| Melmetal / Altaria / Jellicent (current) | 60.6% ± 1.4 | 64.1% ± 2.1 |

**This is still not an answer.** By the owner's test (the game is near 50-50 between equals), 74% says the
opposing teams are beatable, and the second column shows how: the line-ups that top the first column fall
to 49 to 61% once the opposing teams change, and the current three, last in the first column, are first in
the second. The good-team list is narrow and heavy with Steel types (Tinkaton in 39 of 81 teams,
Corviknight in 25), so the search found its counters: Stunfisk, Ninetales and Feraligatr. Real opponents
would not keep bringing teams that lose three games in four.

What the two columns do agree on: Melmetal is in every line-up that holds up in both, and the current
three are not beaten in both columns by anything. Feraligatr / Melmetal / Altaria matches them in the
worse of its two columns (60.8 against 60.6) and is nine points better against the list.

The order of teams is decided by what the opponents bring, and that is the missing piece: a set of
opposing teams whose own best teams score about 50% against it (task 21 in `tasks.md`), or the teams the
owner actually meets. The script now prints a caution, and writes it into `data/roster_teams.json`, when
its best line-up wins more than 65%.

## Opposing team mixture (task 21, 2026-10-12): reduced run did not meet the target

**The new list is experimental, not an accepted replacement.**
`scripts/self_consistent_teams.py` now builds a weighted mixture with the same trained bot on both sides
(`runs/general-decide/q.npz`, margin 0.02), using the top 100 supported Pokémon. It measures a matrix of
three-on-three battles, fits a zero-sum mixture by fictitious play, searches for counters among random
threes and every one-member change to its strongest parents, adds counters and fits again. Earlier teams
stay in the population. No one-on-one coverage filter is used. `pogo.teamlist.drawer` understands explicit
mixture weights while preserving the original score/seen weighting for old lists.

The smaller run used eight rounds, 256 random threes per round with every lead, two mutation parents,
stages of 8 and 64 mirrored pairs, and 12 pairs per matrix entry. It examined 16,185 distinct line-ups
during fitting and retained 145. None of the eight rounds met the development stopping condition.
The weights were then frozen in **`data/teams_v2.json`**; `data/teams.json` was not changed.

An independent counter search screened another 3,397 line-ups against the frozen mixture. Its ten
finalists and every retained member were tested on **1,000 untouched mirrored pairs (2,000 battles) per
team**, 154 teams altogether. Margins below are 95% intervals across independent pairs, not across their
two correlated battles. No final-test battles affected fitting, stopping or candidate selection.

| Fresh check | Score against the new list |
|---|---|
| Strongest counter found: Shadow Annihilape / Guzzlord / Stunfisk | **62.7% ± 3.0** |
| Shadow Empoleon / Jellicent / Stunfisk | 62.1% ± 3.0 |
| Forretress / Jellicent / Stunfisk | 62.0% ± 3.0 |
| Best retained member: Carbink / Feraligatr / Marowak | 53.2% ± 3.1 |

The eight highest-scoring tested teams were outside the fitted population. The matrix fit holds up much
better within its retained population than against newcomers: candidate coverage and more counter-search
rounds are still needed. The task's counter check **ran and failed**, printing:

```text
Done-when counter check: FAIL (best found under 55%); simultaneous 95% upper-bound check: FAIL
```

Selected audit candidates were also tested against the old list with matching draw uniforms, pilot seeds
and battle dice, on the same 1,000 fresh pair indices per column:

| Team | Old list | New list | New minus old, paired points |
|---|---|---|---|
| Shadow Annihilape / Guzzlord / Stunfisk | 47.3% ± 3.0 | 62.7% ± 3.0 | +15.4 ± 4.3 |
| Shadow Empoleon / Jellicent / Stunfisk | 63.5% ± 3.0 | 62.1% ± 3.0 | −1.5 ± 4.2 |
| Clefable / Hippowdon / Lapras | 65.8% ± 2.9 | 52.1% ± 3.1 | −13.7 ± 4.2 |

So this budget did **not** solve the opposing-field problem. The mix resists Clefable / Hippowdon /
Lapras better, leaves the Shadow Empoleon counter essentially unchanged, and loses much more often to
the strongest new counter. A 50% average for a mixture playing itself would be a zero-sum identity,
not an acceptance test.

The build and audit took 108.2 minutes on three workers. This is a sampled search, not enumeration of
all 474,270 legal top-100 line-ups. The broader run was not attempted: its first-stage screens alone
would require several million battles, beyond three hours at the measured rate, before matrix fitting,
validation and the roster comparison. [The rerun guide](team_mixture.md) gives the exact smaller and
larger commands, an exhaustive-screening option, the method and its limits.
`runs/teams_v2.out` contains the printed results; `data/teams_v2.report.json` contains every held-out
score, simultaneous uncertainty bounds, paired comparisons, settings, seeds and model/code/data hashes.

`--observed` imports cumulative sighting snapshots and preserves `seen` counts without changing fitted
weights again at draw time. Real-game sighting aggregation (task 5) was not performed; the saved counts
remain zero. No real ladder distribution is claimed. The battle engine and learned pilot are unchanged.
All 113 unit tests ran successfully (107 passed, six optional video checks skipped); all 108 PvPoke
reference battles reproduced exactly. A small end-to-end replay produced identical weights and held-out
results with one and three workers, and verified cumulative sighting import. All saved source, model,
input and list hashes matched the audit.

### Owner's roster against both lists

The paired roster search screened all **3,366** legal owner line-ups against each list, using their
actual IVs and moves. It kept twelve finalists from each search plus every lead of the current three:
26 distinct line-ups. Each was then tested on **2,000 new mirrored pairs (4,000 battles) per list**,
with the trained bot on both sides and 100% listed opponents. These final battles were not used to
select candidates. The draw uniforms, battle dice and pilot seeds match between columns; the selected
opposing team changes with the list. Within each column every line-up faces identical opponents.

This table contains the ten highest fresh scores under **each** list, plus the current line-up.
Ranks are among the 26 finalists; close ranks need not be distinguishable. All margins are 95%,
computed across independent mirrored pairs. These 100%-listed results differ from the earlier
80%-listed experiment above.

| Owner line-up (lead first) | Old rank | Old list | New rank | New list |
|---|---:|---|---:|---|
| Mantine / Jellicent / Umbreon | 25 | 41.6% ± 2.2 | 1 | **69.5% ± 2.0** |
| Ninetales / Melmetal / Jellicent | 8 | 71.2% ± 2.0 | 2 | 68.2% ± 2.0 |
| Melmetal / Shadow Quagsire / Azumarill | 20 | 52.8% ± 2.2 | 3 | 66.6% ± 2.1 |
| Feraligatr / Jellicent / Stunfisk | 13 | 68.1% ± 2.0 | 4 | 65.3% ± 2.1 |
| Empoleon / Ninetales / Feraligatr | 23 | 50.3% ± 2.2 | 5 | 65.0% ± 2.1 |
| Empoleon / Jellicent / Feraligatr | 24 | 48.4% ± 2.2 | 6 | 64.8% ± 2.1 |
| Azumarill / Jellicent / Ninetales | 16 | 58.2% ± 2.2 | 7 | 64.6% ± 2.1 |
| Melmetal / Altaria / Ninetales | 18 | 54.4% ± 2.2 | 8 | 64.5% ± 2.1 |
| Melmetal / Jellicent / Feraligatr | 17 | 57.1% ± 2.2 | 9 | 64.5% ± 2.1 |
| Stunfisk / Vigoroth / Umbreon | 22 | 52.3% ± 2.2 | 10 | 62.7% ± 2.1 |
| Stunfisk / Melmetal / Altaria | 1 | **78.1% ± 1.8** | 13 | 60.7% ± 2.1 |
| Jellicent / Stunfisk / Fearow | 7 | 71.2% ± 2.0 | 14 | 59.3% ± 2.2 |
| Ninetales / Stunfisk / Empoleon | 2 | 74.2% ± 1.9 | 17 | 51.5% ± 2.2 |
| Shadow Quagsire / Jellicent / Stunfisk | 9 | 71.1% ± 2.0 | 18 | 50.8% ± 2.2 |
| Feraligatr / Melmetal / Altaria | 6 | 71.9% ± 2.0 | 19 | 50.5% ± 2.2 |
| Jellicent / Ninetales / Stunfisk | 3 | 73.7% ± 1.9 | 20 | 49.0% ± 2.2 |
| Feraligatr / Altaria / Stunfisk | 4 | 72.4% ± 2.0 | 21 | 49.0% ± 2.2 |
| Melmetal / Altaria / Jellicent (current) | 15 | 59.0% ± 2.2 | 22 | 48.9% ± 2.2 |
| Stunfisk / Ninetales / Empoleon | 5 | 72.4% ± 2.0 | 25 | 41.1% ± 2.2 |
| Shadow Quagsire / Melmetal / Stunfisk | 10 | 69.9% ± 2.0 | 26 | 39.9% ± 2.1 |

The old winner's score falls **17.4 ± 2.8 percentage points** under the new field, while the new
winner gains **27.9 ± 3.0 points**. The field still determines the recommendation, and the new list
still has large vulnerabilities. This does not establish Mantine / Jellicent / Umbreon as the best
real-world choice. The roster-reporting part of the task's "Done when" check is complete; the
under-55% counter requirement failed, so task 21 remains unfinished as a validated opponent model.

The comparison took 64.0 minutes, bringing the two reduced experiments to **172.2 minutes** on at most
three workers. `data/roster_teams_v2.json` holds all 26 rows, paired changes, differences from the
current line-up, seeds and provenance; `runs/roster_teams_v2.out` has the printed output. The original
`data/roster_teams.json` is preserved. Exact commands for both results and the larger continuation are
in [the rerun guide](team_mixture.md).

**Fuller builder run (2026-10-12).** The continuation in the rerun guide, run with `--workers 6` instead
of 3 (`runs/teams_v2_full.out`, 408.7 minutes, ten rounds from `data/teams_v2.json`), wrote
`data/teams_v2_full.json`. The strongest counter found now scores **58.3% ± 1.7** against the list (was 62.7%
± 3.0), still above 55%, so the check still fails. The roster comparison against this fuller list had not
finished when this was written.

## Reserved official sample: frozen state evaluation (2026-10-11)

The latest GitHub handoff at 0fd98ff requested the twenty reserved views' readings
without tuning the state tracker on them. All ten games are now read at 15 FPS
and three text looks per second: 56,034 screen readings,
2,534 published model states and matching lossless
continuity records. Videos stay local. Both sources retain the reserved role.
The three protected tracker files and all nine pixel-reader hashes are unchanged.
New source IDs inherit identical prior button geometry, with no numeric fit.

The exact before/fitted `--told` comparison on these ten games gives mean energy
disagreement 16.32 → 14.15
and within-two-fast-move agreement
73.4% → 75.7%.
These compare eligible looks against the other camera's imperfect saved readings,
not independently verified truth. Full per-field results and denominators are in
`docs/reserved_state_evaluation.md` and `data/vod_reserved_state_evaluation.json`.
Strict ending checks fail in 20 of twenty views. A reviewed frame shows combat by
4.517 seconds while one view starts its battle model at 20.7 seconds. Forms,
exact HP and unobserved events remain unresolved; nothing was tuned on this case.

All 102 pipeline tests and 108 reference duels pass. Export audits cover all
twenty clips; browser checks cover four player views, playback and twelve seeks,
populated live values, single-view decompression and dataset separation. Current
new data occupies 55.36 MB, retained history
10.16 MB and portable exports
15.31 MB, alongside the unchanged 774.40 MB
of cropped video. The 61-view HTML is 58.92 MB
and embeds no video. Earlier collection and 23-view reports remain historical
measurements, separate from these results.

## Tracking live, replayed from recordings (2026-10-13)

Until now every tracked game was built after the battle, from the whole recording: `assemble.py` smooths a
health bar with later frames, takes back a step that later frames contradict, works out a faint from the
header up to six seconds later, and closes the battle from the result screen. A live bot has only what has
been seen so far. `scripts/recording/live_replay.py` measures what that costs. At every half-second t it
rebuilds the looks from the readings up to t only (`assemble(..., now=t)`), with each text reading arriving
`--text-delay` seconds after its frame, and hands the tracker the looks for that half-second as soon as they
exist; a look that only appears later is lost, since the tracker cannot go back. No video is needed: it runs
on the saved readings in `games/*/raw/`.

`assemble.py` is now a function as well as a command (`assemble(rows, texts, argv, span, now)`); the command's
output is byte-identical to before on all 47 recordings and clips with saved readings. With the whole battle
in hand, live mode gives exactly the offline looks (`tests/test_live_assembly.py`).

**Bugs that only show live, found and fixed.** Each was a rule written for a finished recording:

- "The battle ended on our charged move" fired at every moment one of our moves was still playing. It now
  needs the result screen.
- On public footage, a charged move still playing was taken for the clip ending on a named attack, so the
  tracker was told of the same move up to seven times and spent the opponent's energy each time. This alone
  had live public tracking at 72.9% (energy within two fast moves) against 79.2% offline.
- A gap in the buttons that had not closed yet counted as a pause even after the replacement was out and
  fighting (20 energy short on one Talonflame). It now ends when a Pokémon comes out.
- With text read late, the effectiveness words never reached a look; they now go to the look in which they
  are read.

**Your recordings, against the offline picture** (four battles, every half-second; offline is not the truth
but it is what seeing the future gives):

| Live, text read on time | Agrees with offline |
|---|---|
| Who is out, shields, Pokémon left, both sides | 98 to 100% |
| Health within 3%, both sides | 99.4% (ours), 99.8% (theirs) |
| Their energy within one fast move | 93.0% (95.1% before the change below) |
| Every switch, faint and charged move | all 71 seen, at the same look; our own switches 1.0 s later |

Waiting a second before believing a look (`--lag 1`) changes little: our energy agrees with offline 84.4% at
no wait and 86.6% at one second (the buttons are smoothed over frames that come after), their energy 95.1% either
way (measured before the late-switch change below).

**The opponent's energy against the truth.** In the three two-screen matches already used for fitting
(`2897295240`, both views each), each view's count of the opponent's energy is set against the other
player's own buttons:

| | Average error | Within one fast move | Within two |
|---|---|---|---|
| Offline | 9.2 | 64.3% | 79.2% |
| Live, text on time | 7.7 | 71.0% | 81.0% |
| Live, text 1 s late | 8.9 | 60.1% | 81.2% |
| Live, text 1 s late, buttons stop the fight (below) | 8.7 | 63.4% | 79.8% |
| Live, text on time, buttons stop the fight | 8.0 | 67.5% | 81.2% |

So live tracking is no worse than offline; if anything better (offline's look-ahead rules were fitted to
these same matches, and some of them were costing it). Text read a second late costs about ten points within
one fast move and nothing within two. Who is out, health, shields and Pokémon left are the same live as
offline (96.7%, 89.2% within 3%, 100%, 99.6%).

Settings were then fixed and the same replay run once on the reserved sample (ten matches, twenty views, never
used for any of the above):

| Reserved sample, 744 to 750 moments | Average error | Within one fast move | Within two |
|---|---|---|---|
| Offline | 15.1 | 59.0% | 73.3% |
| Live, text on time | 14.3 | 59.9% | 75.7% |
| Live, text 1 s late | 14.8 | 57.3% | 73.5% |

Who is out 95.6 to 96.1%, health within 3% 77.9%, shields 95.0 to 95.1%, Pokémon left 99.5 to 99.6% in all
three. So on footage nothing was tuned on, tracking live is as good as tracking afterwards, and reading text a
second late costs about two points within one fast move. The opponent's energy remains the weak part, as it
is offline: about one moment in four is more than two fast moves out. Seeing the future was never what held
it back.

**Charged moves from pixels.** The two charged-move buttons vanish the moment either side starts a charged
move. On your four recordings they went before the text cue every time: for the opponent's 21 moves a median
0.4 s before "Attack incoming!" was read (0.07 to 1.2 s), for our 20 a median 1.0 s before "Get Ready!" (in
play the bot knows its own taps anyway). Of 160 other gaps in the buttons, 130 were flickers under 0.25 s and
30 were switches, faints and the wobble as fighting resumes. So "buttons gone for 0.25 s" is a signal that a
charged move (or a faint or switch) has begun, from pixels, before any text. Used to hold looks back until the
text says why (`--buttons-stop 0.25`), it made no measurable difference to the opponent's energy (table
above), so it is off by default; it stays the way to know a charged move has started without reading text.

Why late text costs energy: looks given in the first second of a charged move the tracker has not been told
of yet credit fighting turns; when the charged move arrives, the tracker's clock would go negative and is held
at zero, so those turns stay counted.

**A change of their Pokémon learnt late.** Live, the header shows a new opponent a second or two after it came
out, and the tracker used to give all that time to the one that left. A look may now say how long the new one
has been out (`Observation.foe_out_for`), and the tracker counts from then. Tested
(`tests/test_live_assembly.py`), but no measurable gain on the two-screen matches (7.7 against 7.8 average error).

**Energy only goes down when a charged move is thrown** (the owner). The tracker already keeps to it for the
opponent: their energy fell between charged moves 4 times in 1,333 live looks, each when it re-identified the
fast move and recounted. Our button reading does not: 7 of 231 readings fell with no charged move of ours,
by 6 to 58 energy, mostly the wrong helping of a button that had filled once. `--monotone-buttons yes` sets
such a reading aside unless four frames in a row agree on it. On the four recordings it changed how far our
count sits from the buttons by nothing measurable (5.3 against 5.4), so it is off by default.

**Speed.** Rebuilding from scratch every half-second takes 3 ms early in a battle and 150 ms by its end (one
core), too slow to run live in a 500 ms turn next to recognition. The live path needs the assembly made
incremental; the replay is the yardstick it must match.

What this does not cover: the readings are the recorded ones, at 15 frames a second and with text every third
of a second; a live reader on the phone will be slower and rougher. Phone capture and taps are still unmeasured.

### Whole-recording battle extraction — 2026-10-13

The owner's extraction target accepts clipped starts and endings. The former
Windows menu silently applied five-game limits and 40–45-minute scans. Full
intake now accepts completed Twitch/YouTube links, scans the entire recording,
keeps partial fragments down to three seconds, and offers automatic phone-crop
proposals for unfamiliar source IDs. Unknown layouts fail explicitly for review.
The earlier sample workflow remains available only through explicit limits.

Observed false splits during long charged animations and stale party/shield
resets across lobbies were corrected. Readable-HUD lookahead catches a reviewed
restart even when a shield was spent before the next usable sample. Asymmetric
camera coverage can retain paired partial starts. Displayed player-name changes
separate official highlight montages into partial excerpts instead of combining
several matchups into one apparent game.

The two official sources were scanned across 15,206 seconds: 32 ordinary game
interval candidates and ten edited excerpts, each with two views, yield 84 clips.
This is not a claim of 42 unique games. All 760,904 decoded frames passed source,
crop and timestamp verification (maximum error 0.0016671 seconds). Coverage checks
found no ten-second uncovered detected-HUD runs outside selections and labelled
replay exclusions. Both reviewed YouTube sources match all nine known battle
intervals each at IoU >= 0.5, with no extras. Independent recall on unfamiliar
recordings remains unmeasured.

The twenty reserved clips' four protected files per view retain their original
hashes. Their state-evaluation report is unchanged; no state-engine or fitted
recognition parameter changes are included. New footage from these sources stays
outside training. New clips are pending analysis, and the existing tracked clips
still populate the playback table. Browser checks pass for both POVs of ordinary
and edited new clips, both POVs of both tracked sources, twelve tracked seeks,
and sample separation. All 187 repository tests and 108 reference duels pass;
two upstream Linux-only assumptions were made portable to Windows.

Sources occupy 11.86 GB; selected clip media 2.63 GB; saved clip data 73.08 MB.
Nineteen earlier cuts were reused. Four superseded montage clips (106.04 MB)
remain on disk and are hidden from the active viewer. The viewer has 126 active
views and a 58.93 MB HTML file with zero embedded video bytes. Receipts, code and
source hashes, per-clip storage, and limitations are in
`data/vod_full_extraction_validation.json`. Double-click `Extract all battles.cmd`;
details are in `docs/full_vod_extraction.md`. Accurate full game-state tracking
and independently measured whole-VOD battle recall remain separate next work.

## The bot against real players' decisions (2026-10-13)

`scripts/real_decisions.py` takes tracked battles and, at every decision the player on our side made, rebuilds
the position from the tracker's state and asks the trained bot what it would do: throw or keep fast-moving (and
which move), shield or not, switch or stay. Where the two differ, the position is played on 200 times each way
with the same dice, the player's choice first and then the bot's, both continued by the bot against the varied
crowd (their unseen Pokémon and exact energy drawn as `advise.py` does). 47 tracked views: the owner's four
recordings, 15 HomeSliceHenry clips and 28 official broadcast views (20 of them the reserved sample, used here
only to score, not to tune). Cramorant and Mimikyu are played in the form they start in. Rows are in
`runs/real_decisions/`.

| Decisions, all 47 views | How many | Bot agrees with the player | Where they differ: the bot's choice wins more often by | Bot better / player better (by over 2 points) |
|---|---|---|---|---|
| Throw or hold, which move | 694 | 51% | +1.8 ± 1.8 points | 91 / 61 |
| Shield | 197 | 71% | +1.6 ± 3.6 | 20 / 17 |
| Switch or stay | 261 | 61% | +0.2 ± 3.4 | 39 / 29 |

By player: the owner (four recordings) 58% / 77% / 60% agreement on throws / shields / switches, and on the
owner's 8 switch decisions where the bot differed the owner's choice did better in 6 (-10.6 ± 17.1 points for the
bot); the official broadcast's players 44 to 50% / 64 to 66% / 56 to 69%; Henry 53% / 81% / 64%.

What it says: the bot and good players make different choices about half the time, and where they do, neither is
clearly better even when judged by the bot's own simulator, which favours the bot (it is the world the bot was
trained in, and the bot plays on after either choice). The commonest difference by far: **the player keeps
fast-moving where the bot would throw** (187 of 337 throw disagreements), against 69 the other way, 50 where
the bot would switch instead and 31 where both throw but different moves. Real players hold ready charged moves
far more than the bot does, which is the owner's hold rule pushed further. Shields split both ways (32 shielded
where the bot would not, 25 the reverse); switches lean towards players switching where the bot stays (56
against 38).

Limits: our side's energy in public footage is off by about 10 on average, so a "hold" there is counted only when
the buttons showed enough energy; the opponent's energy is the tracker's estimate; players' fast moves and IVs
in public footage are guessed; and the judge is the simulator, not the result of the real battle.

## Playing the bot in a browser (2026-10-13)

`python3 scripts/play.py` opens a page where a person plays the trained bot in real time on the same engine:
sprites (Pokémon Showdown's, falling back to PokeAPI's, then a badge), both health bars, our energy on the two
charged-move buttons, shields, party, the switch timer and a shield prompt when the bot throws. Fast moves are
used all the time, as if holding the screen; charged moves count as fully charged (no swiping), and hold the
screen for two seconds (`--charged-pause`) while the clock loses ten. The opponent's energy is not shown. Each
battle is saved to `games/played/` (teams, every turn, every choice) with a running tally in
`games/played/results.jsonl`, so games against people can be studied like the recordings. Tested end to end in
a headless browser (`tests/test_play.py` for the player logic); not yet played by a person.

## How decisive a win was, and an engine's evaluation (2026-10-13, the owner's idea)

**The score.** `pogo.arena.decisive(battle, side)` says how well a finished battle went, from 0 to 1: the
winner's health share left on each Pokémon plus 0.35 per unused shield (the worth the Planner's lookahead gives a
shield), over the most it could have (`left_over`), blended so that any win scores above any loss. A narrow win
is 0.75, a win losing nothing 1.0, a narrow loss 0.25, a rout 0, a draw 0.5. Over 200 ordinary battles, wins
scored 0.75 to 0.87 and losses 0.13 to 0.25: the typical winner keeps about 15% of what it started with.
`tests/test_decisive.py`.

**Learning from it.** `scripts/decide.py --score margin` scores each played-out option by this instead of by win
or loss alone. Win/loss says nothing when every option wins (or every option loses); the score still ranks them
by how comfortably. The test is two fresh models on exactly the same number of decisions and the same battles
(`--examples-per-round 40000 --rounds 3 --teams data/teams.json --opponents runs/general-decide/q.npz`), one
scored each way: `runs/score-result/` and `runs/score-margin/` (120,000 decisions each; the second was resumed
after its second round fell 192 decisions short of the quota, so its later battles differ). On the same 4,000
fresh battles (`runs/compare_score.out`):

| Pilot | Against the crowd | Over the Planner |
|---|---|---|
| Planner | 56.3% ± 1.5 | |
| Scored by win / loss | 60.5% ± 1.5 | +4.2 ± 1.3 |
| Scored by decisiveness | 60.9% ± 1.5 | +4.5 ± 1.4 (+0.4 ± 1.4 over win / loss; 51.4% ± 1.2 head to head) |
| Current model, about ten times the decisions | 66.2% ± 1.5 | +9.8 ± 1.6 |

So scoring by decisiveness is at most a small help at this budget, inside the margin; the amount of training is
what decides strength. Each model's own final test had suggested +5.0 against +3.0, but those were different
battles.

**A longer run.** `runs/general-margin/`: the same settings scored by decisiveness, two cores, every decision kept,
stopped by a container restart during its fourth round; the round-3 model has about 540,000 decisions (+8.2 ± 3.2
over the Planner on 1,000 validation battles). Against the current model on the same 4,000 fresh battles
(`runs/compare_general_margin.out`): 64.2% ± 1.5 against 66.3% ± 1.5, -2.1 ± 1.4 points, and 47.9% ± 1.3 head
to head. Not better than the current model, which was trained on more than twice as many decisions; the current
model stays.

Resumed for a fourth round (`runs/general-margin-part2.out`; 772,000 decisions, +9.8 ± 3.0 over the Planner on
its validation battles, margin 0.02); another container restart stopped the fifth during collection. Against the
current model on the same 4,000 battles (`runs/compare_general_margin_round4.out`): 64.5% ± 1.5 against
66.4% ± 1.5, -1.8 ± 1.4 points, and 46.3% ± 1.3 head to head. Still not better; this run stops here.

**Its weights.** `scripts/score_study.py`: 800 positions from ordinary battles, each played on 30 times with fresh
dice for its true chance of winning (`runs/score_study.out`, raw play-outs in `runs/score_study.json`). One
play-out's plain result explains 93.7% of the spread in true chances; decisiveness with a bare win at 0.5 (as
used) 93.5%, at 0.75 93.8%, at 0.25 90.1%; the shield weight hardly matters. In the 45 contested positions (true
chance 20% to 80%) the order is the same (28.2% for the plain result, 27.0% as used). As a predictor of who
wins, decisiveness is no better than the result; whatever it adds is in ranking options within wins and within
losses. Only 45 of 800 random positions were contested at all: most simulated battles are settled early, largely
by the teams.

**An engine's evaluation.** A chess engine has an evaluation (how good a position is) and a search (which moves
lead to the best positions). `pogo.evaluation.Evaluator` is the first: from what one player can see (the same 45
numbers the trained bot reads), the expected decisiveness of the battle from here. `pogo.evaluation.material` is
the plain count to beat, as a chess player counts pieces: health and shields on each side, unseen Pokémon taken as
untouched. `scripts/train_eval.py` trains the evaluation on positions from simulated battles (the trained bot
against the crowd and against itself) and tests it on battles kept back: 777,318 positions from 39,997 battles,
3,999 battles held out (`runs/eval/eval.npz`, `runs/eval/report.json`, `runs/eval_train.out`).

| Points to the eventual winner | Early (first third) | Middle | Late | All |
|---|---|---|---|---|
| Learned evaluation | 65.6% | 74.0% | 86.8% | 74.5% |
| Material count | 58.0% | 68.5% | 80.6% | 68.0% |

Off by 0.188 from the final decisiveness on average, against 0.259 for the count. It is an expected
decisiveness, not a win chance: positions rated 0.6 to 0.7 were won 72% of the time, 0.7 to 0.8 91%, 0.4 to 0.5
36%. The browser game uses it for its review when the file is there.

How the rest of a chess engine maps onto this game:

| Chess engine | Here | State |
|---|---|---|
| Evaluation | `Evaluator` (learned) or `material` | built (above) |
| Search | `pogo.engine.Engine`: at each judgement call (throw or hold, swap or stay, which replacement), play each option a few turns ahead in several imagined battles (their unseen Pokémon drawn at random, the same dice for every option) and judge where it ends up with the evaluation; take the best if it beats the trained bot's pick by `edge`. Both players choose at once, so a fuller search would treat a choice as a small game to solve (`solve_2x2` exists) rather than a minimax | first version built; see below |
| Endgame tablebase | `pogo/endgame.py`, Marco's exact solver for at most two Pokémon a side | built; too slow for most two-against-two |
| Opening book | the lead and team choice | the team searches |
| Game review | the evaluation over a battle, and the moments it swung | in the browser game's end screen |

The difference from chess that matters most: a decision has to be made within a fraction of a 500 ms turn, so
the search must be shallow and the evaluation cheap, which is why the evaluation is a small network.

### The first search (2026-10-13)

`scripts/engine_trial.py`: the engine against the trained bot (`runs/general-decide/q.npz`, margin 0.02), head to
head on random teams with every pair played both ways, and both against the usual crowd on the same battles.
Judged by the learned evaluation unless said otherwise; 20 turns ahead, 6 imagined battles per option.

| Variant (seed 51 for the first two, 61 for the rest) | Head to head | Against the crowd, engine minus bot | Decisions changed |
|---|---|---|---|
| Quick players inside the look-ahead, 2,000 pairings | 37.0% ± 1.4 | -8.0 ± 2.6 | 33% |
| The same judged by the plain count | 35.3% ± 1.3 | -9.3 ± 2.6 | 31% |
| Quick players, override only when ahead by 0.05 (500) | 44.2% ± 2.6 | -2.1 ± 4.7 | 13% |
| Quick players, switches and replacements only (500) | 42.9% ± 2.6 | -1.6 ± 4.7 | 43% of those |
| Quick players, 40 turns ahead (500) | 36.7% ± 2.6 | -8.4 ± 5.3 | 31% |
| **The trained bot playing both sides inside the look-ahead**, 4 per option, edge 0.03 (500) | **65.0% ± 2.5** | **+6.8 ± 4.8** | 15% |

With cheap players inside, the look-ahead imagines a different game from the one being played, and the more the
engine trusts it the worse it does. With the trained bot itself playing both sides inside, it is the strongest
player measured in this project so far, by a wide margin. Two cautions before believing the size: it is the best of
four variants on 500 pairings, and head to head the engine imagines its opponent as the trained bot, which is
exactly what it is playing, so the head-to-head figure is flattered; the crowd figure is the fairer one and has a
wide margin.

**Confirmed on fresh battles** (seed 71, 800 pairings, the settings fixed beforehand; `runs/engine_D_confirm.out`):
head to head **65.0% ± 1.9** against the trained bot; against the crowd 71.4% ± 3.1 against 66.1% ± 3.3 for the
trained bot on the same battles, **+5.4 ± 3.7 points**. The crowd is not what the engine imagines its opponents
to be, so that is the fairer figure, and it is now clear of its margin. It changed the trained bot's pick at 15%
of the 54,059 decisions it searched.

**Does it punish?** (the owner's complaint that the bot does not punish with harder counters;
`scripts/punish_count.py 300`, `runs/punish_engine.out`). Moments when the opponent has just switched and our
switch is ready, 300 battles against the crowd each:

| Matchup now, and the best counter on our bench | Trained bot brings a counter | Engine brings a counter |
|---|---|---|
| Losing, a counter 0.3 or more better | 70 of 82 (85%) | 74 of 85 (87%) |
| Losing, a counter less than 0.3 better | 37 of 80 (46%) | 48 of 78 (62%) |
| Even or ahead, a counter 0.3 or more better | 8 of 11 | 10 of 11 |
| Ahead, a counter less than 0.3 better | 18 of 89 (20%) | 29 of 101 (29%) |

The engine punishes more often, most of all when only a little behind, in the direction the owner described; the
hand-written version of the same idea (`punish_gain`, above) gained nothing, the search does it with judgement.

Looking 40 turns ahead instead of 20, with the trained bot inside (seed 81, 300 pairings,
`runs/engine_E_bot_h40.out`): 66.2% ± 3.4 head to head, -1.8 ± 6.3 against the crowd. No better; 20 stays.

Cost: a searched decision takes a median of 45 ms, 141 ms at the 90th percentile and 273 ms at worst (one core,
shared), against 10 ms budgeted for a decision in live play. Fine inside the browser game's 0.75 s turns:
`python3 scripts/play.py --bot engine`.


### What the engine does differently, and whether it makes rules (2026-10-13)

`scripts/engine_habits.py` (2,000 battles against the crowd, seed 91, `runs/engine_habits.json`, reports in
`runs/engine_habits.out`, `runs/engine_habits_spots.out`, `runs/engine_habits_rules.out`): the engine as
confirmed above, writing down every decision it searched (45,856) with the trained bot's pick, its own, and the
look-ahead's worth of each option. It overruled the bot at 14% of throws, 16% of swaps and 22% of replacements.
Where it overrules most often, by one or two simple conditions:

| The bot's pick | Engine's change | Most often when | Rate there |
|---|---|---|---|
| Stay in | Switch to the bench's better matchup | Losing, and they have a charged move ready / their switch is locked | 31% / 28% |
| Hold the charged move | Throw the cheaper one | They have a move ready and we would faint within two of their fast moves; or losing with a move of theirs ready | 21% / 18% |
| Throw the cheaper move | Hold and keep fast-moving | They have both shields and we are winning the matchup | 21% |
| After a faint, bring the better matchup | Bring the other one | Their Pokémon is under a third of its health | 28% |

So the tendencies are: get out of a losing matchup before their charged move lands, throw rather than faint holding
energy, don't throw cheap moves into two shields while winning, and don't spend the best answer on a Pokémon that
is nearly finished. None of them is a habit: even in the best spot the engine overrules less than a third of the
time.

**As rules they gain nothing.** Scored by the look-ahead's own worths, "in this situation always do X" (every
choice X, under every one or two of 24 simple conditions, 300 or more decisions each) never beats the bot's pick:
the best of each kind is within its margin of zero or below it (the best, always staying in at a swap, is
+0.0006 ± 0.0010; always switching to the better matchup when one is 0.3 better and their switch is locked,
-0.0008 ± 0.0053). Rules with up to three numeric thresholds (energy over each move's cost, their energy, fast
moves to a knockout each way, outlooks, Pokémon left, turn), searched for on half the decisions and scored on the
other half, do no better: what looks best on the first half is at or below zero on the second. This agrees with
the hand-written owner rules above (`rush`, `known_team`, `punish_gain`), none of which gained: the trained bot
already plays the simple strategies about as well as simple conditions allow, and what the engine adds depends
on the particular position. The way to keep it is to teach the bot the engine's worths (below), not more rules.

Real players' decisions (`runs/real_decisions/`, above) say the same at much smaller size: where the bot wanted
to switch out but the player held and kept fast-moving, the player did better (14 of 18 clear cases; bot -5.6 ±
5.2 points over 34), the only direction close to a margin, and too small to build on yet.

### Teaching the bot the engine's judgement (distillation): worse (2026-10-13)

If the engine's edge is not in rules, perhaps a network can learn it: `scripts/distill.py collect` (6,000 battles,
seed 301, the engine against training's crowd on teams half from the list) wrote down, at 136,208 throw, swap and
replacement decisions, what the bot's networks see and the look-ahead's worth of every option;
`scripts/distill.py fit` refitted the throw, swap and replacement networks to those worths, starting from the
trained bot's (`runs/distill/q.npz`) or from scratch. On held-out decisions the refitted swap network follows the
engine's preferences far better than the trained bot's does (correlation 0.48 against 0.21); throws and
replacements no better (0.32 against 0.32, 0.28 against 0.27). In battles it is worse
(`runs/compare_distill.out`, seed 7301, 4,000 battles against the crowd, the same for all; head to head against
the trained bot, every pair both ways):

| Model | Against the crowd, minus the trained bot | Head to head against the trained bot |
|---|---|---|
| The trained bot with the distilled swap network | -3.5 ± 1.1 | 46.5% ± 1.1 |
| ... and the distilled replacement network | -3.4 ± 1.1 | 46.7% ± 1.1 |
| All three distilled (margin 0.02) | -3.5 ± 1.4 | 45.7% ± 1.2 |
| All three distilled, margin 0 | -6.7 ± 1.6 | 43.8% ± 1.3 |

The look-ahead's worths are short-sighted: it plays 20 turns (10 seconds) and judges the position there, while a
swap mostly pays later; the trained bot's networks learned from whole battles played out. The engine does well
because it leaves the trained bot's pick only when its search is clearly convinced (edge 0.03), not because its
worths are better values. Not adopted; the engine stays the strongest player and the trained bot the fast one.

### Thinking while the fast move plays out (2026-10-13, the owner's idea)

The 10 ms for a decision in the latency table is a target from when the brain was the trained bot alone, not a
rule of the game. What the game asks is that the next action be ready when the current fast move ends, and while
a fast move plays out there is nothing to choose. `scripts/engine_timing.py` (600 battles against the crowd, seed
401, `runs/engine_timing.out`) has the engine predict, each time it starts a fast move, the position when that move
ends, from what it can see and assuming the opponent keeps fast-moving; at its next decision the prediction is
checked, and every searched decision is timed (one cloud core each, three at once).

| What came before the searched decision (13,377) | Share | Search time, median / 90th / worst (ms) | Ready in time |
|---|---|---|---|
| Our fast move of 1 turn, predicted exactly | 28% | 45 / 114 / 395 | 99.9% within 300 ms |
| Our fast move of 2 turns, predicted exactly | 27% | 46 / 114 / 337 | 100% within 800 ms |
| Our fast move of 3 or 4 turns, predicted exactly | 9% | 45 / 118 / 273 | 100% within 1.3 s |
| A charged move (theirs, or ours) | 19% | 41 / 98 / 258 | the game pauses for it |
| A faint, or choosing the replacement | 10% | 30 / 57 / 173 | an animation, and a choice of replacement |
| The start of the battle | 4% | 76 / 108 / 174 | the countdown |
| They switched during our fast move | 3% | 42 / 103 / 209 | whatever is left of our fast move |

"Ready in time" is the fast move's length at 500 ms a turn, less 200 ms for seeing the screen and for the tap.
The prediction never failed except for something the player sees happen (a charged move, a switch, a faint): when
the opponent only fast-moves, the position at the end of our fast move is known exactly. So the engine as it is
fits live play if it starts searching when its fast move starts: 64% of its searches are then done well ahead
of time, almost all of the rest follow a pause, and the few that cannot finish (their switch in the last turn of
our fast move, or the slowest 0.1% after a one-turn move) can fall back on the trained bot's own pick, which takes
about a millisecond.

## Is the network too small? No (2026-10-14)

The last two long training runs gave models no better than the current one, so before more of the same: the
bot's networks have 48 hidden units each. Refitted at 48, 128 and 256 on the same 772,000 saved decisions
(`runs/general-margin/examples.npz`, nine tenths fitted, one tenth held out; `runs/capacity/h*.out`), the
held-out squared error barely moves (throw 0.0539, 0.0532, 0.0530; replacement 0.0585, 0.0575, 0.0575;
shield, swap and mid-matchup swap the same to the third digit). In battles, against the current model on the
same 4,000 (`runs/compare_capacity.out`, seed 61061): -2.8 ± 1.4, -3.3 ± 1.5 and -2.5 ± 1.4 points against the
crowd, 47.3%, 45.9% and 45.9% (± 1.3) head to head. Size makes no difference; the noise of a single play-out
per option is what limits how well the networks can predict, and 48 stays.

## Does the bot need to see their other Pokémon? Predicts better, plays the same (2026-10-14)

The bot's inputs (`describe()`) cover the matchup in play: how each of ours does against their Pokémon in
front of us, and nothing about their Pokémon already seen and off the field. The engine sees those, and its
clearest habit (bring the other Pokémon when theirs is nearly finished) is about them. `pogo.learner.known_foes`
adds them as twelve optional inputs: for each of their seen Pokémon off the field (up to two), whether it is
up, its health and energy, and the saved one-on-one of each of ours against it (`data/matchups.json`). A
model trained with `decide.py --wide` takes them; older models are unaffected.

The test holds everything else fixed. The current bot piloted all the training battles (three 40-minute
rounds, three workers, its model put back before each; `runs/wide-collect-*.out`), with the new inputs
recorded: 14,000 battles a round, 564,000 decisions in all (no mid-matchup swaps). Two networks were fitted
on exactly those examples, one with the new inputs and one without (`scripts/fit_examples.py`, same seed;
`runs/wide-fit*.out`).

| Held-out squared error (one tenth) | Shield | Throw | Swap | Replacement |
|---|---|---|---|---|
| Without the new inputs | 0.1765 | 0.1660 | 0.1796 | 0.1783 |
| With them | 0.1637 | 0.1515 | 0.1697 | 0.1606 |

They predict the result much better (6 to 10% less error, against under 2% for a network five times the
size). In battles (`runs/compare_wide.out`, seed 71071, 4,000 against the crowd, then every pair of teams
both ways):

| Model, margin 0.02 | Against the crowd | Against the one without, same battles | Head to head against it |
|---|---|---|---|
| Fitted without the new inputs | 64.2% ± 1.5 | | |
| Fitted with them | 64.2% ± 1.5 | +0.0 ± 1.3 | 50.3% ± 1.2 |
| The current model | 65.5% ± 1.5 | +1.4 ± 1.4 | 51.3% ± 1.2 |

No difference. What the new inputs predict is who is winning the battle, which is the same for every
option at a decision; they do not change which option is better. Not adopted (the option stays, off unless
`--wide`). With the size test above and the two long runs, three ways of improving the trained bot by
training (more examples, a bigger network, more information) leave it where it is. A side result: 564,000
decisions played out by the current bot give a model level with it (head to head 48.7% ± 1.2 for the refit),
from far fewer examples than it was trained on.

## Learning from both sides of the bot's battles against itself: better head to head (2026-10-14, the owner's idea)

In every training battle so far only our side's decisions became examples; the opponent's were thrown away,
even when the opponent was a copy of the bot. `decide.py --both-sides SHARE` makes that share of battles the
learner against itself and plays out and keeps both players' decisions, each scored from its own side
(`play_out(..., side=1)`; `tests/test_both_sides.py` checks that replaying either player's real choice gives
the real result).

The test copies the known-foes run above in everything else (the current bot piloting every round, its model
put back before each; three 40-minute rounds on three workers; teams half from the list; half the crowd on the
current model; no mid-matchup swaps; then `scripts/fit_examples.py`), with `--both-sides 0.5`
(`runs/both-collect-*.out`). Battles of the bot against itself are slower, but each teaches two players:
8,500 to 8,800 battles a round against 13,300 to 14,500, and 512,000 decisions in all against 564,000. The
control is that run's network without the extra inputs (`runs/wide/q_narrow.npz`), made the same way from
crowd battles only.

| Model, margin 0.02 | Seed 81081: against the control, crowd / head to head | Seed 91091: against the current model, crowd / head to head |
|---|---|---|
| Control (crowd battles only) | | -1.0 ± 1.4 / 49.3% ± 1.2 |
| Half its battles against itself, both sides kept | -1.1 ± 1.5 / **52.8% ± 1.3** | -1.3 ± 1.4 / 51.0% ± 1.3 |
| Current model | +1.8 ± 1.4 / 51.8% ± 1.2 | |

(`runs/compare_both.out`, `runs/compare_both_confirm.out`.) Learning from both sides gains about two points head
to head at the same cost, clear of the margin on the first seed and in the same direction on the second, and
costs nothing measurable against the crowd. From 40% of the current model's examples it is level with it: not
yet the replacement the rule asks for (ahead against the crowd and above 50% head to head, both beyond the
margin), but the first change since task 19 that moves head to head play, which is the test against opponents
as good as the bot. The next step is the full-size version: more rounds, with the newest model on both sides.

**Full size (`runs/both-full`, found unrecorded on 17 October).** The same with `--both-sides`, half the opponents
using the learned model and 12 workers: 409k shield, 136k throw, 271k swap and 63k replacement examples in one
round. On the same 4,000 battles (`runs/compare_both_full.out`): +8.4 ± 1.6 over the Planner against the current
model's +8.8 ± 1.6 (−0.4 ± 1.5 between them), and 52.6% ± 1.2 head to head against the current model. Better head
to head, level against the crowd: by the acceptance rule (ahead against the crowd beyond the margin, and above 50%
head to head) it is not adopted. Whether head to head alone should decide is the owner's call: it is the test
against an opponent as good as ours.

## Learning from the bot's own losses (task 26, 2026-10-16, the owner's idea): no change survives

`scripts/losses.py` replays every decision of every lost battle of the bot against itself with each other legal
choice (the opponent becomes a different variation of the bot after the changed decision). Checked first:
with the opponent left unvaried, replaying the choice actually made repeats the battle's result for all 553
decisions of 8 battles, wins and losses (`tests/test_losses.py`, `win_chance(..., vary=False)`).

**The losses** (`python3 scripts/losses.py --battles 1200 --workers 3 --confirm 48 --seed 3`, `runs/losses.out`;
`--confirm` doubled from 24 to cut false positives): side 0 lost 598 of 1,200; 25,988 decisions were tried
every other way. In 432 of the 598 (72%) one different decision would have won (the alternative won at least
half its 48 fresh play-outs where ours won under a quarter), 4.5 such decisions per battle that had one.
The earliest such decision in each battle:

| What we did -> what would have won | Share | Typical situation |
|---|---|---|
| fast move -> switch | 48% | first minute 72%, all three each 67%, losing the matchup 56%; 190 of all 1,108 at turns 0-9 |
| shield decision the other way | 15% | split evenly: 86 "no shield -> shield", 79 "shield -> no shield" |
| fast move -> charged move | 12% | our move ready (100%), their switch locked 70% |
| everything else | 25% | none above 6% |

**On balance, counting wins** (`scripts/losses_balance.py --kinds "fast->switch,fast->throw,no shield->shield,shield->no shield"
--battles 600 --workers 3 --confirm 32 --per-battle 2 --seed 11`, `runs/losses_balance.out`): fresh battles,
won and lost alike; at up to two sampled moments per battle where the change was possible, the best
alternative of that kind against the bot's own choice on the same 32 play-outs. Change in win chance:

| Change | All battles | Battles won | Battles lost |
|---|---|---|---|
| fast move -> switch (1,188 moments) | **−2.5 ± 1.8** | −14.0 ± 2.6 | +7.8 ± 2.2 |
| fast move -> charged move (1,184) | **−1.8 ± 1.2** | −7.6 ± 2.0 | +3.3 ± 1.4 |
| no shield -> shield (1,035) | **−6.3 ± 1.7** | −18.2 ± 2.5 | +3.9 ± 2.0 |
| shield -> no shield (1,121) | **−10.3 ± 2.0** | −25.5 ± 3.3 | +2.8 ± 1.9 |

Every change helps in the battles that were lost and costs more in the ones that were won, so none helps
on balance. No situation in the split is clearly positive: the best are fast -> switch with all three each
(+1.2 ± 2.6) and fast -> charged move in the first minute (+0.4 ± 2.1). Switching at the lead (turns 0-4) is
+0.9 ± 5.4 (151 moments); only badly lost leads (matchup below −0.3, a cut chosen after looking) reach
+9.3 ± 12.5, on 30 moments. The 72% above is mostly hindsight: looking only at losses picks the moments
where the dice later went against us.

**The swap thresholds, as the one change the losses point at** (`rule_trial.py --battles 4000 --seed 2601`,
`runs/task26_swap_thresholds.out`). The Planner leaves a new matchup only below `bad_matchup` (−0.2) and for a
bench Pokémon `switch_margin` (0.35) better; neither had been tuned. Switching more readily gains nothing:

| Setting | Head to head | Against the crowd |
|---|---|---|
| `switch_margin=0.25` | 50.1% ± 0.7 | −0.0 ± 0.5 |
| `switch_margin=0.15` | 50.3% ± 0.8 | −0.1 ± 0.7 |
| `bad_matchup=-0.1` | 50.1% ± 0.8 | −0.2 ± 0.4 |
| `bad_matchup=-0.1, switch_margin=0.25` | 50.2% ± 0.9 | −0.1 ± 0.7 |

None was close enough to rerun on a fresh seed. Defaults unchanged. Not done: the optional engine-as-side-0
comparison (step 5), and a weighted retrain on these positions, which the balance numbers give no reason to
expect to help.

## The engine in real time (task 23, 2026-10-17)

`pogo/realtime.py`: `RealTime` is the engine with a deadline on every search, set by what came before the
decision (the owner's point: a fast move of n turns leaves n half-seconds, and charged moves stop the game for
seconds). Budgets: a predicted decision gets the fast move's turns at 500 ms less 200 ms for seeing and tapping
(Incinerate: 2.3 s); after a charged move 2 s; after a faint or for a replacement 1 s; the start 2 s; unforeseen
(their switch, our switch, a failed prediction) 300 ms. The pause lengths are cautious guesses, not measured.
The search (`pogo/engine.py`) now goes round by round, one imagined battle per option, and decides on the
complete rounds when time is up; with none it plays the trained bot's pick. Without a deadline it plays exactly
as before (`tests/test_realtime.py`: same battle logs).

`python3 scripts/realtime_trial.py --timing 300` (`runs/realtime_timing.out`, CPU time on the owner's Mac):

| | Default budgets | Every budget a fifth as long |
|---|---|---|
| Searched decisions | 6,736 | 6,690 |
| Search time, median / 99th percentile / worst | 18 / 69 / 126 ms | 18 / 62 / 129 ms |
| Cut short by the deadline | 0.0% | 0.8% |
| No complete round (trained bot's pick) | 0.0% | 0.0% |
| Decisions with any wait when due | 2.9% (unforeseen only; worst 53 ms) | 3.2% |
| Predicted from the start of our fast move | 66% | 66% |

So on this machine the real-time engine makes the unhurried engine's choices: nothing is cut, and 97% of
decisions are ready before they are due. The head-to-head check against the unhurried engine
(`--pairings 600 --crowd 1000`, hours) only matters on a slower machine or with tighter budgets; it has not
been run. Searches here are about 2.5 times faster than the 13 October measurement (45 ms median), which used
wall-clock time on another machine. `scripts/play.py --bot engine` now plays `RealTime` on the wall clock, with
no search allowed longer than one of the game's turns, and saves every search's timing with the game.

## Learning from games against a person, and the line-up's win chance (2026-10-17)

`scripts/play.py` now saves each game's seeds and exact teams, so `python3 scripts/losses.py --played` can replay
every saved game the bot lost and try each of its decisions every other way, as task 26 did for the bot against
itself; after a changed decision the person is played by variations of the bot. Checked: a game saved as the
browser saves it replays exactly (`tests/test_losses.py`), including a headless game against the real-time
engine. Games saved before today have no seeds and cannot be replayed.

`pogo/lineup.py` / `python3 scripts/lineup.py A B C --vs D E F`: the chance that one team beats another, both
known, with both sides played by the bot with shifted habits; also with each of our Pokémon leading. Example:
Melmetal / Altaria / Jellicent against Corviknight / Tinkaton / Mandibuzz, 300 battles: Melmetal leading 38% ± 5,
Altaria 66% ± 5, Jellicent 81% ± 4. The browser game shows this number for the two teams after each battle and
saves it.

**Teams that should beat the owner's** (`python3 scripts/counters.py`, 2026-10-17): 543 candidates (the good-team
list with each lead, and 300 random threes from the top 50) scored against Melmetal / Altaria / Jellicent as the
browser game builds it, Melmetal leading, both sides the bot with shifted habits; 25 survivors on 300 fresh
battles each won 88 to 99% (Corviknight / Mandibuzz / Thievul 99%). Saved to
`data/counters/melmetal-altaria-jellicent.json`; `python3 scripts/play.py --counters` draws the bot's team from it.
At the owner's request the saved list is now the band below that (`--least 0.7 --most 0.9`, stages keeping the
teams nearest 80%): 30 teams winning 77 to 89% on 300 fresh battles each, for example Tinkaton / Thievul /
Galarian Corsola 89%, Corviknight / Guzzlord / Altaria 85%, Quagsire / Azumarill / Thievul 80%. The owner's own
three with Jellicent leading are in it at 78%.
The lead decides much of it: against Annihilape / Mandibuzz / Tinkaton the owner's three win 8% ± 4 with Melmetal
leading and 87% ± 5 with Altaria (`scripts/lineup.py`). Lopsided numbers like 0% between equal players say the
bot, on the losing side, rarely finds a way back; games against the owner will show whether a person does.

## Holes by lead, and a fast move before swapping (2026-10-17, the owner's points)

**Averages hide holes.** The owner: a team that scores well on average can still have no answer to a lead, for
example Shadow Empoleon / Jellicent / Stunfisk into a Charjabug lead. `scripts/lead_holes.py` plays a team against
each of the top 50 as the opposing lead (random back two from the top 50, both sides the bot with shifted habits,
60 battles per lead; `runs/lead_holes_1.out`):

| Team (lead first) | Average over leads | Leads it loses to | Worst leads |
|---|---|---|---|
| Shadow Annihilape / Guzzlord / Stunfisk | 63% | 9 of 50 | Galarian Corsola 20%, Shadow Sableye 27%, Sableye 34% |
| Melmetal / Altaria / Jellicent | 56% | 16 | Stunfisk 13%, Shadow Charjabug 18%, Annihilape 30% |
| Clefable / Hippowdon / Lapras | 51% | 20 | Corviknight 7%, Shadow Corviknight 7%, Shadow Ninetales 17% |
| Shadow Empoleon / Jellicent / Stunfisk | 50% | 21 | Thievul 10%, Charjabug 15%, Marowak 18% |
| Ninetales / Melmetal / Jellicent | 49% | 30 | Shadow Hydreigon 22%, Mantine 27%, Guzzlord 27% |

The team that looked most robust against the two opposing lists (Shadow Empoleon / Jellicent / Stunfisk, about
62% against both) is only level against random teams by lead, with the Charjabug hole the owner named. Which team
is best still depends on what the opponents bring; a lead-by-lead table shows where a team breaks.

**A fast move before swapping.** The owner: players, above all with fast moves of two turns or more, often use one
fast move in a new matchup before swapping out. `Planner(fast_first=p)` does that with chance p per matchup (fast
moves of 2+ turns only). For our own side it does not help (`rule_trial.py --seed 2701`, `runs/fast_first_trial.out`):
always 48.9% ± 1.0 head to head, half the time 49.1% ± 0.8; off by default. As a habit of opponents it is now in
the crowd (`varied_settings`: a third never, a third half the time, a third always), which changes the crowd for
every later measurement. Against it the trained bot is +10.5 ± 1.6 over the Planner (65.8% against 55.3%, 4,000
battles, `runs/compare_fast_first_crowd.out`), as before.

## On the owner's website (2026-10-17)

`python3 scripts/build_pvpbot_site.py FOLDER` builds `solaceonx.github.io/pokemon_go_pvpbot/` (pushed to the
website repo `Solaceonx/solaceonx.github.io`, folder `pokemon_go_pvpbot/`). Everything runs in the visitor's
browser with Pyodide (Python in WebAssembly, with numpy): `bundle.zip` holds the simulator's modules, the game data,
the trained model and the engine's evaluation (about 0.5 MB; Pyodide and numpy add about 15 MB on first visit).

- **Line-up odds** (`index.html`): any two teams, every lead against every lead, 120 battles a cell; about 10 s on
  the owner's Mac (three background workers), same numbers as `scripts/lineup_site.py`.
- **Battle the bot** (`play.html`): the battle screen of `scripts/play.py` driven by `play_api.py` one turn at a
  time; a shield or replacement prompt winds the turn back and plays it again with the answer. Opponents: random
  from the top 50, a top team from `data/teams.json`, or custom; the trained bot or the engine (`RealTime`, no search
  longer than a turn less 100 ms). In the browser the engine's searches took 16 ms median, 218 ms worst over three
  games on the owner's Mac, inside its limit; a slower device falls back to the trained bot's pick more often.
  After each game: the line-up's win chance, the engine's evaluation over the battle with its biggest swings, and a
  notes box. Games and notes stay in that browser; "Download my games" gives a file that
  `python3 scripts/import_played.py FILE` puts in `games/played/` for `scripts/losses.py --played`. Checked: a game
  against the trained bot played on the page replays exactly; an engine game replays exactly only if no search was
  cut (each game saves its search times as `bot_searches`).

## Six against six: which three to bring (2026-10-17, the owner's question)

The Play! Pokémon GO format: both players register six and see each other's six; before each game each picks three
in secret, the first leading. That is a simultaneous zero-sum game with 60 choices a side. `scripts/sixes.py`
(`pogo/sixes.py`) simulates every choice against every choice (both sides the trained bot with shifted habits, the
same battles down each column) and solves the table (regret matching+, averaged); the mix is also found on half the
battles and scored on the other half. Each game is treated on its own: choices that depend on earlier games of a
set are not modelled.

First case (40 battles for each of 3,600 pairs, 9 minutes on three cores, `runs/sixes_1.out`): the owner's
Melmetal / Altaria / Jellicent / Stunfisk / Shadow Quagsire / Umbreon (their IVs) against Tinkaton / Shadow Annihilape /
Corviknight / Mandibuzz / Carbink / Thievul, the Pokémon most common in `data/teams.json`.

- When both sides choose well the owner wins 40% (38% when the mix is scored on battles it was not found on).
- The opponent's right answer is nearly always the Dark core: Mandibuzz, Thievul and Shadow Annihilape together in
  75% of their mix, mostly Mandibuzz or Thievul leading.
- The owner's mix brings Melmetal 97% and Stunfisk 92% of the time, Altaria 58%, Umbreon 36%, Jellicent 18%,
  Shadow Quagsire never. Leads: Melmetal 27%, Umbreon 33%, Stunfisk 23%, Jellicent 18%.
- Best single choice without mixing: Stunfisk leading, Melmetal and Altaria behind: 40% against their mix, 22% at worst.
- The choice that is best on average against a random three of theirs (Stunfisk / Melmetal / Jellicent, 72% on
  average) gets only 33% against their right answer: averages over the opponent's choices mislead when the opponent
  chooses too.

So with open sheets the six decides much: one of the owner's six is never worth bringing here, and the six has no good
answer to a Dark core. Choosing which six to register needs these tables for many sixes against many sixes; one
table costs 144,000 battles, so that search is for a bigger machine or a cache of three-against-three results.

## More engine samples and longer look-ahead (task 27, 2026-10-18): initial runs superseded by cache-isolation fix

**Superseded selection data; not valid for adoption.** The prescribed `time-grid` command ran with seven workers,
seed 2701, 1,000 head-to-head team pairings (each both ways), 1,000 crowd battles and 500 PvPoke AI battles per
setting. Baseline: 4 samples, 20 turns, edge 0.03, bot rollouts, margin 0.02. Every score and paired difference
has its 95% margin; timing columns are observed CPU-time quantiles, not confidence intervals. No reader probe
was requested for this task. The code, models and data hashed before the run remained unchanged throughout it.

The baseline scored 69.5% ± 2.8 against the crowd and 76.7% ± 3.7 against PvPoke's AI. Parentheses below are paired
percentage-point differences from that baseline; all grid settings use edge 0.03.

| Samples / horizon | Head to head | Crowd score (difference) | PvPoke score (difference) | Search CPU ms, median / p99 / maximum |
|---|---|---|---|---|
| 8 / 20 | 51.8% ± 1.7 | 72.1% ± 2.8 (+2.6 ± 2.9) | 79.0% ± 3.6 (+2.3 ± 3.6) | 57 / 208 / 488 |
| 16 / 20 | 52.2% ± 1.7 | 73.2% ± 2.7 (+3.8 ± 2.8) | 79.2% ± 3.6 (+2.5 ± 3.5) | 123 / 455 / 1193 |
| 32 / 20 | 53.0% ± 1.7 | 75.0% ± 2.7 (+5.6 ± 2.8) | 78.0% ± 3.6 (+1.3 ± 3.5) | 250 / 921 / 2403 |
| 4 / 30 | 48.7% ± 1.9 | 67.6% ± 2.9 (-1.8 ± 3.1) | 71.6% ± 4.0 (-5.1 ± 4.0) | 42 / 153 / 362 |
| 4 / 40 | 48.4% ± 1.9 | 65.6% ± 2.9 (-3.8 ± 3.2) | 71.9% ± 3.9 (-4.8 ± 4.4) | 48 / 185 / 395 |
| 16 / 30 | 50.9% ± 1.8 | 73.2% ± 2.7 (+3.8 ± 3.1) | 77.4% ± 3.7 (+0.7 ± 3.8) | 168 / 592 / 1404 |
| 16 / 40 | 55.0% ± 1.9 | 71.8% ± 2.8 (+2.4 ± 3.2) | 75.9% ± 3.7 (-0.8 ± 4.1) | 190 / 728 / 1543 |
| 32 / 40 | 54.1% ± 1.8 | 74.5% ± 2.7 (+5.1 ± 3.1) | 77.8% ± 3.6 (+1.1 ± 4.0) | 384 / 1453 / 3526 |

The highest eligible head-to-head score selected **16 samples / 40 turns**. Longer horizons with only four
samples did not help: both lost ground against PvPoke beyond the margin, and 40 turns also lost ground against
the crowd. More samples at 20 turns helped in these selection battles, but 32 samples / 40 turns scored lower against the baseline
than 16 / 40 did; those two settings were not compared directly. Grid times use the search rows retained by `engine_versus.py`; the separate
`realtime_trial.py --timing` checks will measure the deadline-limited player before any live recommendation.

**The repeatability check failed before confirmation.** Repeating 16 / 40 / edge 0.03 on seed 2701 changed
223 of 1,000 head-to-head pair results, 44 of 1,000 crowd results and 20 of 500 PvPoke results. Even the
unchanged baseline changed 39 of 1,000 crowd results and 23 of 500 PvPoke results. Source/model hashes were
unchanged. `engine_versus.py` shared one mutable `Evaluator` across players and worker jobs; its cached
matchup features are keyed by team slot and opposing species, not our team's identity. Evaluating another
team first changed three features for the same subsequent position in a small reproducer. Thus worker
assignment and preceding searches could alter the supposedly paired games.

The queue was stopped before opening reserved confirmation seed **272701**. The partial edge results are
retained in [the interrupted-run summary](../runs/task27-time-edge-interrupted-summary.out). These original
tables describe what printed, but do not establish a reliable setting ranking or a gain. Corrected runs
will use new tags so that their checkpoints cannot mix cache-sharing policies.

The fix shares only model weights, with a fresh evaluation cache for each player in each battle. It applies
to the comparison and timing harnesses and isolates the local/website bot from the human-side review cache.
It does not change the model, the simulator, or a player's existing within-game look-ahead. The regression
check in `tests/test_engine_versus.py` covers interference from another player and from a preceding battle.
After this fix, the direct full suite ran **223 tests: OK, seven skipped**, and the reference check printed
**108 of 108 PvPoke battles reproduced exactly**. A seven-worker repeat with chunk sizes 1 and 5 matched every score exactly (10 head-to-head pairings,
10 crowd and 5 PvPoke battles per candidate, plus baseline fields); these are reproducibility checks, not
strength estimates. Logs: [first](../runs/task27-repeat-a.out), [second](../runs/task27-repeat-b.out),
[exact comparison](../runs/task27-repeat-check.out). The harness rejects checkpoints without the new
cache-policy metadata.

The corrected run is underway with tag `time-grid-isolated`; it repeats the full prescribed grid. It will
then run `time-edge-isolated`, confirm only the selected setting on untouched seed 272701 with tag
`time-confirm-isolated-seed272701` (2,000 pairings, 2,000 crowd, 1,000 PvPoke), and measure baseline/candidate
timing on 300 battles using CPU and wall clocks, including the 400 ms website cap.
[Corrected input hashes](../runs/task27-isolated-provenance.json) and
[exact launched commands](../runs/task27-isolated-pipeline-commands.json) are saved.
No new sample/horizon/edge defaults have been adopted.

Outputs: [grid](../runs/task27-time-grid.out), [resumable scores](../runs/engine_versus/time-grid.json),
[selection](../runs/task27-time-grid-selection.json), [input hashes and selection rule](../runs/task27-provenance.json).
All long jobs request `nice -n 10`; the sandbox refuses further lowering and the workers retain inherited
`nice=15`. NumPy threads are limited to one per worker, with at most seven workers in this task.

Before repository edits, the PvPoke reference check reproduced **108 of 108** battles exactly. The initial
unit command hit two sandbox `os.nice(10)` errors; a temporary launcher retaining the already-low priority
then ran **222 tests: OK, seven skipped**. `scripts/losses.py` now uses the existing `low_priority()` helper
so the suite can run directly. `scripts/realtime_trial.py` now accepts samples, horizon, edge, clock
and a search cap instead of measuring only the fixed old settings. Neither script was imported by the
running grid. The final acceptance result remains pending.

### Task 27, corrected runs (after the cache-isolation fix): 32 imagined battles adopted

The grid again, with isolated caches (`engine_versus.py --tag time-grid-isolated --workers 7 --pairings 1000 --crowd 1000
--pvpoke 500 --seed 2701`, `runs/task27-time-grid-isolated.out`; interrupted once when the agent running it stopped, resumed
by tag). Baseline: 4 imagined battles, 20 turns, edge 0.03. Differences are paired, in points:

| Setting | Head to head | Crowd | PvPoke | Search ms, median / 99th / worst |
|---|---|---|---|---|
| samples 8 | — (see file) | | | 58 / 212 / 526 |
| samples 16 | 51.4% ± 1.7 | +4.6 ± 2.7 | +3.1 ± 3.3 | 116 / 430 / 1,075 |
| **samples 32** | **53.7% ± 1.7** | **+6.6 ± 2.9** | **+3.7 ± 3.3** | 240 / 885 / 2,132 |
| horizon 30 | 48.9% ± 1.9 | −0.2 ± 3.2 | −3.9 ± 4.0 | 41 / 145 / 314 |
| horizon 40 | 50.3% ± 1.9 | −1.8 ± 3.3 | −3.7 ± 4.4 | 46 / 181 / 337 |
| samples 16, horizon 30 | 51.1% ± 1.8 | +5.0 ± 3.1 | +2.3 ± 3.9 | 164 / 581 / 1,375 |
| samples 16, horizon 40 | 53.4% ± 1.8 | +3.5 ± 3.3 | −0.1 ± 4.0 | 193 / 726 / 1,604 |
| samples 32, horizon 40 | 55.0% ± 1.9 | +6.3 ± 3.2 | +1.3 ± 4.0 | 390 / 1,453 / 3,404 |

More imagined battles help; a longer look-ahead does not. 32 / 20 was taken forward over 32 / 40: level head to head
within the margins, better against PvPoke, and its worst search fits the live budgets (300–2,300 ms) where 32 / 40's does
not. Edge at 32 samples (`--tag time-edge-isolated`, same battles): 0.01 49.8% ± 1.8 (+3.0 ± 3.0, +2.1 ± 3.4); 0.03 as above;
0.05 53.5% ± 1.8 (+8.0 ± 2.8, +2.9 ± 3.6). Level, so edge stays 0.03.

**Confirmed on the untouched seed 272701** (`--tag time-confirm-isolated-seed272701 --pairings 2000 --crowd 2000 --pvpoke 1000`,
`runs/task27-time-confirm-isolated.out`): samples 32 against the current engine, **head to head 53.4% ± 1.2; against the crowd
+1.7 ± 1.9; against PvPoke's AI +5.5 ± 2.4** (82.3% against 76.8%). Better head to head beyond the margin and not worse
against either field: adopted.

**In real time** (`realtime_trial.py --timing 300 --samples 32 --seed 2704`, CPU clock, `runs/task27-timing-samples32.out`):
7,069 searched decisions, median 225 ms, 99th percentile 782, worst 1,233; 12.7% cut short by the deadline (41.6% of those
after a one-turn fast move, which has 300 ms), 0.0% left with no complete round; 4.5% of decisions wait at all, worst 302 ms.
Cut short, it still plays as well as unhurried (`realtime_trial.py --pairings 600 --crowd 1000 --samples 32 --seed 2705`,
`runs/task27-realtime-vs-unhurried-samples32.out`): real-time against unhurried 50.7% ± 2.0 head to head; against the crowd
71.5% against 71.4%, +0.1 ± 0.8; real-time minus the trained bot +4.3 ± 2.9. These times are on Marco's Mac (Apple
silicon); the owner's Mac should be checked with the same `--timing` command before relying on the margins.

## Mixed choices and randomisation (task 29, 2026-10-18): no confirmed gain

**Adopt no randomisation setting.** All seven policies were measured, and the best screened candidate,
`mix=1`, failed fresh-seed confirmation: head to head **48.7% ± 1.2**, reader paired change
**+0.8 ± 1.7 points** (95% margins). It loses head to head and has no clear reader improvement.
The task's performance criterion was not met. All mixing and randomisation flags remain off; retain the
cache-isolation correctness fix described below.

**Measurement correction.** The original grid and partial extension results below used a
worker-shared evaluator cache and are retained as diagnostics, **not adoption evidence**. Repeating the
same seeded baseline changed 8 of 500 crowd outcomes, 6 of 250 PvPoke outcomes and 41 of 250 reader pairs.
`Evaluator` keeps `Learner._outlooks` across players and battles, but its key omits our Pokémon. With the
same Melmetal opponent, warming the cache with Altaria makes Stunfisk inherit an outlook of −0.562
instead of its fresh +0.512. This exposes worker-history dependence despite fixed seeds and inputs.
The extension run was stopped before code changes. Its saved baseline is 67.5% ± 4.1 crowd (500),
78.4% ± 5.1 PvPoke (250), 49.8% ± 3.8 reader (250 pairs); its incomplete shield-only control is
50.7% ± 4.4 head to head (140 pairings). No extension candidate completed.

The comparison and timing scripts now give each player a private evaluator cache while sharing the
loaded model weights. Production defaults and models are unchanged. Legacy checkpoints are explicitly
rejected for resumption under the corrected method; new runs use new tags. The suite passes 234 tests
with seven skips and PvPoke remains 108/108. The chunk-size repeatability check passes: all 110 scores
match with chunks of five and one on three workers. With a separate fresh evaluator for each original
and modified player, all 25 compatibility game logs also match exactly. The corrected full grid completed
under tag `mixing-isolated`, with the prescribed counts and reader (28,000 rows / 41,000 battles). All 16
input hashes in `runs/task29-inputs-isolated.json` remain unchanged.

The same cache sharing also affected the browser game factories. `scripts/play.py` and the website's
`play_api.py` now give each new bot and its human-side evaluation graph separate caches, sharing only
model weights. These modules were not imported by the running comparison. Both new integration
regressions pass in the full suite (234 tests, seven skips); PvPoke remains 108/108. An offline website
build passes ZIP and syntax checks for all 15 Python modules, then loads its models and advances two new
games five turns each with independent, reset caches. The smoke script's initial path assertion needed
`/tmp` normalized to `/private/tmp`; no repository code needed changing. No randomisation setting has been adopted.

Completed corrected selection grid (`mixing-isolated`; private evaluator caches; 95% margins):

| Setting | Head to head, 2,000 pairings both ways | Crowd, 2,000 battles | PvPoke, 1,000 battles | Reader, 1,000 pairings both ways |
|---|---|---|---|---|
| Confirmed baseline | — | 67.6% ± 2.0 | 76.2% ± 2.6 | 51.4% ± 1.8 |
| `mix=1` | 50.0% ± 1.2 | 67.0% ± 2.1; paired −0.6 ± 1.3 points | 77.2% ± 2.6; paired +0.9 ± 1.8 points | 51.3% ± 1.8; paired −0.1 ± 1.7 points |
| `temperature=0.01` | 48.8% ± 1.3 | 67.8% ± 2.0; paired +0.1 ± 1.6 points | 75.9% ± 2.6; paired −0.3 ± 1.9 points | 50.3% ± 1.8; paired −1.1 ± 1.8 points |
| `temperature=0.03` | 42.4% ± 1.3 | 60.4% ± 2.1; paired −7.2 ± 2.2 points | 70.2% ± 2.8; paired −6.1 ± 2.8 points | 43.0% ± 1.9; paired −8.5 ± 2.3 points |
| `mix=1,temperature=0.02` | 46.1% ± 1.3 | 64.9% ± 2.1; paired −2.7 ± 2.1 points | 72.4% ± 2.8; paired −3.9 ± 2.7 points | 46.3% ± 1.8; paired −5.1 ± 2.2 points |

The first two candidates show no clear improvement. `temperature=0.03` loses beyond the margin
on all four comparisons, as does the combined setting. These are selection data, not a fresh-seed
confirmation. Grid search times (median / p99 / worst, ms) are 32 / 225 / 487 for `mix=1`,
29 / 106 / 243 for temperature 0.01, 31 / 105 / 248 for temperature 0.03, and 34 / 233 / 524 for
the combined setting. The separate `realtime_trial.py --timing` measurement is recorded below.

The corrected extension screen completed as `mixing-extensions-isolated`, seed 2701, three workers,
500 head-to-head pairings, 500 crowd battles, 250 PvPoke battles and 250 reader pairings per setting.
It includes a shield-head control, shield mixing with that head, simultaneous-switch mixing and variable
hold lengths. Its 20 frozen input hashes are in `runs/task29-inputs-extensions-isolated.json`.
All 1,000 baseline scores exactly match the corresponding corrected full-grid scores despite the
different job plan: 500 crowd, 250 PvPoke and 250 reader pairs. These repeated cases are not pooled as
additional evidence. The extension baseline is **66.6% ± 4.1 crowd**, **76.0% ± 5.3 PvPoke** and
**50.8% ± 3.5 reader**. Completed extension blocks (95% margins):

| Setting | Head to head, 500 pairings both ways | Crowd, 500 battles | PvPoke, 250 battles | Reader, 250 pairings both ways |
|---|---|---|---|---|
| Shield-search control (`heads=throw+swap+mid_swap+replace+shield`) | 49.2% ± 2.6 | 64.5% ± 4.2; paired −2.1 ± 4.3 points | 72.2% ± 5.6; paired −3.8 ± 6.1 points | 49.1% ± 3.6; paired −1.7 ± 4.3 points |
| Shield mixing (control plus `mix_shield=1`) | 46.0% ± 2.5 | 59.7% ± 4.3; paired −6.9 ± 4.5 points | 71.4% ± 5.6; paired −4.6 ± 6.2 points | 48.2% ± 3.7; paired −2.6 ± 4.6 points |
| Simultaneous-switch mixing (`mix_switch=1`) | 41.4% ± 2.6 | 56.0% ± 4.3; paired −10.6 ± 5.0 points | 69.8% ± 5.7; paired −6.2 ± 6.4 points | 41.3% ± 3.7; paired −9.5 ± 4.8 points |
| Variable hold lengths (`random_hold=1`) | 50.6% ± 2.5 | 68.1% ± 4.1; paired +1.5 ± 2.1 points | 74.8% ± 5.4; paired −1.2 ± 2.4 points | 47.9% ± 3.5; paired −2.9 ± 2.3 points |

The control shows no clear change and is not a task-29 adoption candidate. Shield mixing has clear
head-to-head and crowd losses, with no reader benefit. Its paired effect versus shield search alone is
**−4.8 ± 3.4 points crowd**, **−0.8 ± 4.7 points PvPoke** and **−0.9 ± 3.5 points reader**: the crowd
loss is attributable to mixing. Simultaneous-switch mixing has clear head-to-head, crowd and reader losses;
its PvPoke difference is not clear at this sample size. Variable hold lengths show no clear head-to-head
or field change, but lose against the reader beyond the margin. Extension grid search times (median /
p99 / worst, ms) are 29 / 116 / 230 for the shield control, 35 / 160 / 320 for shield mixing,
49 / 290 / 825 for simultaneous-switch mixing, and 31 / 110 / 190 for variable holds. All 20 input
hashes remained unchanged over the 7,000 result rows / 10,250 battles.

**Choice frozen before confirmation:** `mix=1`. The rule selects the largest mean paired reader change
among settings with no clear head-to-head, crowd or PvPoke loss; exact ties prefer more reader cases,
then the original candidate order. This selects `mix=1` (−0.1 ± 1.7 reader points) over temperature 0.01
(−1.1 ± 1.8) and variable holds (−2.9 ± 2.3). The other settings have clear losses in the required
comparisons; the shield control is not a task-29 adoption candidate. **No screened setting demonstrates
a gain.** The fixed choice, raw metrics, dataset hashes, input manifest and acceptance rule are in
`runs/task29-selection.json`. Fresh confirmation completed with seed **2902027**, tag
`mixing-confirm-2902027`, three workers and the full prescribed counts. The choice was not changed after
reading that result. All 20 input hashes and both selection datasets remained unchanged.

| Setting | Head to head, 2,000 pairings both ways | Crowd, 2,000 battles | PvPoke, 1,000 battles | Reader, 1,000 pairings both ways |
|---|---|---|---|---|
| Confirmed baseline | — | 68.8% ± 2.0 | 74.7% ± 2.7 | 50.9% ± 1.8 |
| Frozen `mix=1` candidate | 48.7% ± 1.2 | 67.5% ± 2.0; paired −1.3 ± 1.5 points | 75.1% ± 2.7; paired +0.4 ± 1.7 points | 51.7% ± 1.8; paired +0.8 ± 1.7 points |

The fresh head-to-head upper 95% bound is below 50%, using unrounded values. The reader change does not
exceed its paired margin; crowd and PvPoke differences are also unclear. The frozen adoption criterion
therefore fails on both head-to-head safety and reader improvement. No alternative was selected after
confirmation. The complete checkpoint has 10,000 rows / 14,000 battles; raw metrics and acceptance checks
are in `runs/task29-confirmation-summary.json`. This grid's CPU search times (median / p99 / worst) were
35 / 238 / 571 ms; the required real-time timing measurement is recorded separately below.

**Legacy shared-cache runs below are invalidated as adoption evidence.**

The prescribed four-candidate grid completed with three workers, seed 2701 and tag `mixing`,
including the reader probe (28,000 result rows, 41,000 battles). It is retained only as legacy output.
The exact command and check history are in [`runs/task29-commands.txt`](../runs/task29-commands.txt);
the output is [`runs/task29-mixing.out`](../runs/task29-mixing.out), with a saved legacy checkpoint
at `runs/engine_versus/mixing.json`. Source, model and data hashes at launch are in
[`runs/task29-inputs.json`](../runs/task29-inputs.json). These legacy tags cannot resume under the corrected method.

Legacy grid (printed win shares and nominal 95% margins; invalidated as adoption evidence):

| Setting | Head to head, 2,000 pairings both ways | Crowd, 2,000 battles | PvPoke, 1,000 battles | Reader, 1,000 pairings both ways |
|---|---|---|---|---|
| Confirmed baseline | — | 68.5% ± 2.0 | 76.2% ± 2.6 | 51.7% ± 1.8 |
| `mix=1` | 50.0% ± 1.2 | 68.0% ± 2.0; paired −0.5 ± 1.6 points | 77.8% ± 2.6; paired +1.6 ± 2.1 points | 51.4% ± 1.9; paired −0.3 ± 1.9 points |
| `temperature=0.01` | 48.8% ± 1.3 | 67.8% ± 2.0; paired −0.7 ± 1.7 points | 75.7% ± 2.7; paired −0.5 ± 2.0 points | 50.5% ± 1.8; paired −1.2 ± 1.8 points |
| `temperature=0.03` | 42.2% ± 1.3 | 59.9% ± 2.1; paired −8.6 ± 2.3 points | 68.5% ± 2.9; paired −7.8 ± 2.8 points | 44.5% ± 1.9; paired −7.2 ± 2.4 points |
| `mix=1,temperature=0.02` | 45.7% ± 1.3 | 64.8% ± 2.1; paired −3.8 ± 2.1 points | 72.6% ± 2.8; paired −3.6 ± 2.7 points | 45.4% ± 1.8; paired −6.3 ± 2.4 points |

The printed legacy grid had no apparent gain. These figures are retained for diagnosis and were not
used to select or adopt a setting; the corrected runs above replace them as measurement evidence.
Legacy grid CPU times (median / p99 / worst, ms), in the table's candidate order, were
34 / 243 / 572, 31 / 112 / 283, 31 / 107 / 234 and 35 / 239 / 648.

Three additional options are implemented, off by default, and measured in the corrected screen above:
`mix_shield=1` solves shielding against the affordable incoming moves (requires the shield head);
`mix_switch=1` solves all legal first actions (fast moves, ready charged moves, switches) against their
possible actions when both switches are free and both active Pokémon idle, including ongoing matchups
without a learned mid-swap head, using imagined hidden bench slots; `random_hold=1` samples equally well-timed moments inside the hold rule's
existing safe window. Each uses the private, cloneable mixing generator. Mixed searches now record changed
choices and incomplete rounds; real shield prompts receive a timed charged-move pause.
`scripts/realtime_trial.py --settings SPEC` selects the engine setting to time.

Before changes, the exact full-suite command encountered two sandbox `os.nice(10)` permission errors.
The untouched suite then passed with a priority-only wrapper: 222 tests, seven optional skips. PvPoke
reproduced 108 of 108 battles. `scripts/losses.py` now uses the existing `low_priority()` helper, which
retains an inherited positive nice level when further lowering is denied. After implementation, the exact
suite passed: 228 tests, seven optional skips, and PvPoke remained 108 of 108. Five default-engine game logs
matched the original engine exactly. The mixing seed hash also matched in three fresh Python processes.
The sandbox retains inherited nice=15; all long jobs request `nice`, with at most three workers and one
numerical-library thread per worker.

The legacy grid retained all 14 launch hashes. After the extension changes, 231 tests passed with seven
skips and PvPoke remained 108 of 108; 25 complete game logs (five per original setting, including baseline)
matched the original engine exactly. Before the cache-method guard was added, a zero-job resume preserved
every score and timing frequency and printed the identical summary; exact timing histograms reduced the
checkpoint from 3,971,221 to 475,715 bytes.

The two three-game functionality smokes combined all mixing flags and the shield head, before the
cache correction. Each recorded 81 searched decisions. CPU median / p99 / worst was 41 / 194 / 214 ms
before the switch-action correction and 66 / 371 / 413 ms afterward; both had 0.0% deadline cuts and
0.0% fallbacks. Wait median / p99 / worst was 0 / 7 / 35 ms and 0 / 6 / 32 ms respectively, with 1.2%
of decisions waiting in each. These were functionality checks, not the final timing measurement or
strength evidence.

The required `realtime_trial.py --timing 300` runs completed sequentially, with three workers, one
numerical-library thread per worker and seed **2903027**, using the default real-time budgets:

| Setting | Searched decisions | CPU search median / p99 / worst | Wait median / p99 / worst | Decisions with any wait |
|---|---|---|---|---|
| `mix=1` | 6,689 | 31 / 251 / 478 ms | 0 / 34 / 238 ms | 3.0% |
| Confirmed baseline | 6,638 | 28 / 107 / 231 ms | 0 / 33 / 101 ms | 2.9% |

Both print 0.0% overall deadline cuts and 0.0% fallbacks, rounded to one decimal. **The mixed run did
have cuts:** its one-turn fast-move group prints 0.1% cuts, with a 332 ms worst search against a 300 ms
budget. The baseline prints 0.0% cuts in every group. Timing quantiles and wait rates are observed
measurements, not strength scores or confidence intervals; these use the script's CPU clock, not
wall-clock scheduling latency under other workloads. Full per-cause tables are in
`runs/task29-timing-mix1.out` and `runs/task29-timing-baseline.out`.

Final source matches the tested version: **234 tests, OK (seven optional skips)**, and
**108 of 108 PvPoke battles reproduced exactly**. The 20 frozen source/model/data hashes remain
unchanged after confirmation and timing. The task-29 table row and heading record the negative finding,
preserving the existing owner claim. No randomisation defaults or models changed; all work is uncommitted.
The exact experiment and check commands, including failures and discarded measurements, are in
[`runs/task29-commands.txt`](../runs/task29-commands.txt).

## Task 28: mixed look-ahead opponents and listed teams (2026-10-18)

**No setting adopted.** On fresh seed 280281, the selected `opponents=mix,profile=1` gains +3.4 ± 2.1
points against the crowd and +5.6 ± 2.6 against PvPoke, but scores 48.4% ± 1.3 head to head against the
current engine. That head-to-head loss exceeds its margin and fails task 28's adoption rule. Playing
defaults remain unchanged. Timing is comfortably inside the simulated budgets on this Mac.
The original run sheet completed, but a shared evaluator cache made its outcomes depend on worker job order.
Those numbers are retained below as exploratory only; all six candidates were remeasured with independent
player caches before selection and confirmation.
[Exact commands and outputs](../runs/task28/commands.txt) accompany the results.

All jobs use `/Users/marco/Developer/pokemon_go/.venv/bin/python`, `nice -n 10`, at most three workers and one
numerical-library thread per worker. The sandbox denies further priority changes; the existing helper retains
inherited nice=15. No network, git-history changes, other worktrees, or reserved official footage were used.

**Calibrate before profiling.** `calibrate_styles.py --battles 4000 --workers 3` ran before the comparisons.
The original script printed rounded rates only. It now checkpoints by tag, retains exact event counts, and
reports 95% margins treating battles as independent clusters. Repeating all 4,000 battles per style reproduced
every probability used by the first comparison exactly; a second invocation resumed with zero new chunks.

| Imagined opponent | Shields used / opportunities | Shield rate | Cheaper throws / opportunities with both moves ready | Cheaper-throw rate |
|---|---:|---|---:|---|
| Trained bot | 7,394 / 20,449 | 36.2% ± 0.5 | 8,511 / 15,232 | 55.9% ± 0.9 |
| Bot with varied habits | 7,553 / 18,574 | 40.7% ± 0.6 | 9,113 / 14,837 | 61.4% ± 0.9 |
| Original human-like guess | 7,557 / 19,572 | 38.6% ± 0.5 | 9,306 / 15,665 | 59.4% ± 0.9 |
| PvPoke AI | 8,000 / 8,302 | 96.4% ± 0.4 | 5,593 / 9,993 | 56.0% ± 1.1 |

Rates and counts are in `data/opponent_styles.json`; the original rates are also preserved under
`runs/task28/`. The mixture weights remain 0.4 / 0.3 / 0.2 / 0.1. These are simulated style rates against the
crowd, not estimates of real players' shield or bait frequencies.

**Original grid, seed 2701 — invalid for adoption because of shared evaluator caches.** Each candidate played 2,000 team pairings both ways against the confirmed engine
(4,000 battles), plus 2,000 crowd and 1,000 PvPoke battles. The field battles, teams and dice are paired across
settings. All score margins below are 95%; head-to-head margins use the independent team-pair averages.
The baseline retains four samples, 20 turns, edge 0.03, trained-bot rollouts and margin 0.02.

| Setting | Head to head vs current engine | Crowd score | Paired crowd change | PvPoke score | Paired PvPoke change |
|---|---|---|---|---|---|
| Current engine | — | 68.0% ± 2.0 | — | 75.8% ± 2.7 | — |
| `opponents=mix` | 49.6% ± 1.3 | 71.6% ± 2.0 | +3.7 ± 2.2 | 79.8% ± 2.5 | +4.0 ± 2.7 |
| `opponents=mix,profile=1` | 49.0% ± 1.3 | 71.4% ± 2.0 | +3.5 ± 2.1 | 81.8% ± 2.4 | +5.9 ± 2.7 |
| `unseen=teams` | 49.4% ± 1.3 | 67.7% ± 2.0 | −0.3 ± 2.1 | 73.6% ± 2.7 | −2.2 ± 2.8 |
| `opponents=mix,profile=1,unseen=teams` | 50.1% ± 1.3 | 71.5% ± 2.0 | +3.6 ± 2.2 | 80.9% ± 2.4 | +5.1 ± 2.7 |

Changes are percentage points, calculated before rounding. These are the margins printed by the original
script; cross-battle cache dependence undermines their independence assumption. They must not be used to
claim a gain or select the final candidate. The reader probe was not used (`--reader 0`).

`engine_versus.py` printed descriptive search times (median / 99th percentile / observed worst, CPU ms):
28 / 106 / 267 for the plain mixture; 29 / 106 / 244 with profiling; 31 / 114 / 243 for the team prior alone;
28 / 102 / 228 for the combination. These are its capped per-chunk timing samples; the dedicated
`realtime_trial.py --timing` measurement is separate. The original grid took about 201 minutes on this Mac.
All source/model/data fingerprints recorded before that run were unchanged afterward.
Full output: [`opponents.out`](../runs/task28/opponents.out); compact exploratory scores:
[`opponents-exploratory.json`](../runs/task28/opponents-exploratory.json). Large resumable checkpoints,
including raw search-time arrays, remain local and are ignored by git.

**Human-style attempt: stronger existing holding and farming settings.** `check_human_style.py` uses the
15 Henry development clips for selection and reports the four owner recordings separately. It follows
`real_decisions.py`'s reconstructed-state method, averaging 16 seeded style draws per decision. No official
recordings are loaded. `games/played/` is absent in this worktree. Henry held in 228 of 290 recorded throw
decisions; the owner held in 57 of 81. This motivated changing existing hold/farm settings, without adding a
new tactical rule or changing our own pilot's rules.

| Human-style variant | Henry throw agreement | Paired change | Owner throw agreement | Paired change |
|---|---|---|---|---|
| Original | 54.1% ± 3.6 | — | 60.3% ± 17.5 | — |
| `hold_cost=1.5` | 54.5% ± 3.7 | +0.4 ± 0.6 | 60.5% ± 17.2 | +0.2 ± 0.6 |
| `farm=True,farm_cost=0.7` | 55.0% ± 3.6 | +0.9 ± 1.2 | 60.5% ± 17.4 | +0.2 ± 2.4 |
| Both | 55.4% ± 3.7 | +1.3 ± 1.4 | 60.6% ± 17.3 | +0.3 ± 2.4 |

These margins resample whole games and pair variants within the same games. **None establishes better
imitation beyond its margin.** The best attempted change on Henry's throw agreement, both settings, was frozen
for an engine test; the owner check did not choose it. Predicted hold rates changed from 52.4% ± 4.9 to
54.4% ± 5.1 on Henry and from 60.8% ± 14.0 to 63.6% ± 15.1 on the owner. Shield agreement stayed at
82.2% ± 6.8 on Henry (57 decisions) and 71.3% ± 11.8 on the owner (22); switch agreement stayed at
64.0% ± 7.6 (86) and 70.3% ± 14.8 (20), respectively. Full results for every variant, including hold rates,
are in [`human-style.out`](../runs/task28/human-style.out) and its JSON.

The stronger variant uses `hold_cost=1.5` instead of the original jittered value around 0.9, and always enables
farming with `farm_cost=0.7` instead of the varied settings around 0.35. Fast-first behavior, last-gasp frequency,
the learned model and its margin distribution are unchanged. A separate 4,000-battle-per-style calibration
records human shielding 38.5% ± 0.5 (7,546 / 19,613), cheaper throws 59.8% ± 0.9 (9,515 / 15,904);
the other three styles reproduce the original rates exactly. `style_file` supplies the calibrated rates and
optional `human_settings` together, so testing this variant does not silently replace the original mixture.

**The v2 prior needs its actual weights and species.** The original engine hard-coded `data/teams.json`,
floored explicit weights at 0.02 and substituted pool members for listed species outside the top 50.
`team_file` now selects the prior; `weights_for()` preserves its explicit mixture weights, zero-weight matches
are excluded, and listed unseen builds are retained. If no positive-weight team matches what was seen, the
fallback remains the original top-50 pool. The original list contains no out-of-pool species and all its seen
counts are zero, so its behavior is preserved. The v2 list contains 21 out-of-pool species.

The two extension candidates use the combined setting above: one with the stronger human-style file, one with
`team_file=data/teams_v2.json`. Both are included at the full original counts on seed 2701 in the corrected grid
below. The structure choice and rule for selecting a final candidate were saved before these trials in
`runs/task28/extension-plan.json`: avoid a head-to-head loss beyond its margin, then maximize the smaller of
the crowd and PvPoke paired lower 95% bounds. The best setting must still pass on a new seed and tag.

**Why the measurements were restarted.** Comparing the unchanged baseline on the same seed found 142 of
2,000 crowd outcomes and 43 of 1,000 PvPoke outcomes differed between runs. `engine_versus.evaluator()`
returned one cached `Evaluator` per worker, shared by every player and game. Its internal `Learner.outlook()`
cache is indexed by team slot, opposing build, shields and coarse health, without our build; its entries
therefore carry unrelated teams' values into later games. A direct two-team check reproduced three wrong
outlook features. This is an existing evaluation-harness issue, independent of the new opponent settings.

The extension run was stopped with 3,290 saved rows (the 3,000 baseline rows and 290 partial head-to-head
pairings). Its checkpoint and log remain; partial scores are preserved in
[`opponents-extensions-exploratory.json`](../runs/task28/opponents-extensions-exploratory.json).
The harness now shares only immutable network weights and creates an independent evaluator for each player.
The timing harness does the same. The engine's decision rules and its within-player cache behavior are
unchanged. A three-worker check repeated 30 battles across three settings in reversed job order: all scores
matched exactly. A regression test checks that a player's evaluator cannot inherit another team's cache.
The normal suite then passed 228 tests (seven optional skips); PvPoke remained 108/108.

The corrected grid, tag `opponents-isolated`, evaluated all six settings together on seed 2701 and the full
2,000 / 2,000 / 1,000 counts. Its source/data hashes and unchanged selection rule are frozen in
`runs/task28/isolated-inputs.json`. `runs/task28/batch.py` ran that grid, froze one choice, confirmed it on
seed 280281, timed it on seed 280282, and compared it and the old engine against the trained bot on seed
280283, sequentially with three workers. Corrected results, not the exploratory table above, decide adoption.

**Corrected selection grid, seed 2701.** All 33,000 result rows completed (45,000 battles), with 2,000 mirrored
head-to-head pairings, 2,000 crowd games and 1,000 PvPoke games per candidate. Every player has its own evaluator
cache. All recorded source/model/data fingerprints matched after the run. Margins below are 95%; changes are
paired percentage-point differences from the current engine on the same teams and seeds.

| Setting | Head to head vs current engine | Crowd score | Paired crowd change | PvPoke score | Paired PvPoke change |
|---|---|---|---|---|---|
| Current engine | — | 67.6% ± 2.0 | — | 76.2% ± 2.6 | — |
| Mixture | 49.3% ± 1.3 | 72.5% ± 2.0 | +4.9 ± 2.1 | 78.7% ± 2.5 | +2.5 ± 2.7 |
| Mixture + profiling | 49.4% ± 1.3 | 72.0% ± 2.0 | +4.4 ± 2.1 | 82.6% ± 2.4 | +6.3 ± 2.6 |
| Original team prior only | 50.4% ± 1.2 | 67.5% ± 2.1 | −0.2 ± 1.9 | 73.7% ± 2.7 | −2.6 ± 2.6 |
| Mixture + profiling + original team prior | 49.9% ± 1.2 | 71.3% ± 2.0 | +3.7 ± 2.2 | 81.1% ± 2.4 | +4.9 ± 2.7 |
| Same combination, stronger human style | 49.9% ± 1.2 | 71.8% ± 2.0 | +4.1 ± 2.2 | 80.8% ± 2.4 | +4.5 ± 2.7 |
| Same combination, v2 team prior | 49.2% ± 1.3 | 71.7% ± 2.0 | +4.1 ± 2.2 | 81.0% ± 2.4 | +4.7 ± 2.8 |

The human-style change alone, compared with the original combination, adds +0.4 ± 0.6 crowd points and
−0.4 ± 0.7 PvPoke points. Replacing the prior with v2 adds +0.4 ± 1.9 and −0.2 ± 2.2, respectively.
Neither extension helps beyond its margin. The original team prior alone does not help; the plain mixture
does not clear its PvPoke margin. The predeclared rule selects **mixture + profiling**: its weaker paired
lower bound is +2.27 points. This is a selection result, not a confirmed gain. The exact choice and rule were
written to [`selection.json`](../runs/task28/selection.json) before starting seed 280281.

Descriptive `engine_versus.py` search times, in table order after baseline (median / 99th / observed maximum,
CPU ms): 28 / 103 / 204; 27 / 99 / 215; 29 / 108 / 236; 25 / 96 / 228; 27 / 97 / 225; 27 / 100 / 238.
These capped per-chunk samples do not replace the dedicated timing run. Reader was not used. Full printed
output: [`isolated.out`](../runs/task28/isolated.out). The small
[`opponents-isolated-summary.json`](../runs/task28/opponents-isolated-summary.json) retains exact scores,
margins and all individual outcomes as quarter-point strings in battle-number order.

**Fresh-seed confirmation, seed 280281, tag `opponents-confirm`.** The frozen mixture + profiling candidate
completed another 2,000 mirrored pairings, 2,000 crowd games and 1,000 PvPoke games. The score and paired-change
margins are 95%.

| Player | Head to head vs current engine | Crowd | Paired crowd change | PvPoke | Paired PvPoke change |
|---|---|---|---|---|---|
| Current engine | — | 70.5% ± 2.0 | — | 76.3% ± 2.6 | — |
| Mixture + profiling | 48.4% ± 1.3 | 73.9% ± 1.9 | +3.4 ± 2.1 | 81.9% ± 2.4 | +5.6 ± 2.6 |

The exact head-to-head upper confidence limit is 49.644%, below 50%. Although both outside-opponent gains
exceed their margins, **the full acceptance criterion fails**. No alternative was chosen after inspecting
this confirmation seed. No engine setting is promoted to desktop or website defaults, and no site build or
publication is needed. Full output: [`confirmation.out`](../runs/task28/confirmation.out); exact scores and
outcomes: [`opponents-confirm-summary.json`](../runs/task28/opponents-confirm-summary.json);
machine-readable decision: [`verdict.json`](../runs/task28/verdict.json). Its descriptive search times were
27 / 101 / 231 CPU ms (median / 99th / observed maximum).

**Dedicated real-time measurement, seed 280282.** `realtime_trial.py --timing 300 --workers 3
--settings 'opponents=mix,profile=1'` measured 6,974 searched decisions with the real-time wrapper's default
budgets, independent evaluator caches, and process CPU time on macOS 26.6.2 arm64 / Python 3.13.13.
Whole-battle bootstrap 95% intervals:

| Measurement | Estimate | 95% interval |
|---|---:|---|
| Median search time | 24.41 ms | 22.69–26.02 ms |
| 99th-percentile search time | 96.82 ms | 91.05–101.69 ms |
| Decisions requiring any wait | 2.72% | 2.37–3.10% |

The observed maximum search was **172.66 ms** and maximum wait **85.77 ms**. These are sample maxima,
not population limits with inferential margins. No search was cut short and none fell back to the trained
bot; the exact one-sided 95% upper bound on the probability of a battle having either observed-zero event
is 0.994% for each event type. A zero-event bootstrap alone would incorrectly suggest no uncertainty.
The smallest simulated search budget was 300 ms; all observed searches fit. CPU timing on this native Mac
does not establish loaded wall-clock or browser/Pyodide performance. Full per-cause table:
[`timing.out`](../runs/task28/timing.out); exact measurements: [`timing.json`](../runs/task28/timing.json).

**Its edge against the trained bot, fresh seed 280283.** Each engine played 1,000 mirrored pairings against
the trained bot (2,000 battles each). The current engine scored **63.9% ± 1.8**; mixture + profiling scored
**64.1% ± 1.8**, a paired change of **+0.2 ± 2.1 points** (all 95%). There is no measured shrinkage or gain
in this edge. This secondary comparison was not used for selection or adoption. Its descriptive search times
were 33 / 114 / 239 CPU ms for the current engine and 31 / 103 / 231 for the candidate (median / 99th / maximum).
Full output: [`bot-confirmation.out`](../runs/task28/bot-confirmation.out); exact scores, paired difference and
individual outcomes: [`opponents-bot-confirm-summary.json`](../runs/task28/opponents-bot-confirm-summary.json).

**Checks and unsuccessful execution attempts.** The initial exact unit command failed only at two raw
`os.nice(10)` calls in `scripts/losses.py`. A process-local priority fallback passed all 222 tests with seven
optional skips before any repository change. `losses.py` now uses the existing `low_priority()` helper;
the normal command passed 227 tests after the option changes, with the same seven skips, including new checks for weighted unseen teams,
out-of-pool species, missing calibration files and human-style routing. PvPoke reproduces 108/108 before and
after these changes. The first human audit included a raw-only folder without tracked states; discovery was
corrected to the exact saved development-summary names and the failed log was preserved. No game or tracker
data was changed. The initial command and its failed fallback, successful retries, and logs are in
[`commands.txt`](../runs/task28/commands.txt).

**Final checks.** The full normal suite passed **228 tests, seven optional skips**, in 10.503 seconds;
`check_pvpoke.py` reproduced **108/108** battles exactly. All 22 frozen source/model/data fingerprints still
matched after the complete corrected batch. `git diff --check` passed. The learned networks, battle rules,
team-list data and desktop/website defaults were not changed. All changes remain uncommitted. Large raw
checkpoints are retained locally for resumption and excluded by exact `.gitignore` entries; the retained
text/JSON summaries contain the scores needed to verify every reported margin.

## Shield decisions in the engine (task 25, 2026-10-18): no gain

**Corrected run (2026-10-18).** The first comparison below was made before a bug in `scripts/engine_versus.py` was
fixed: one evaluation cache was shared between both players and across worker jobs, so paired games could be
changed by earlier searches (found and fixed in task 27; see that section). Rerun with the fix, under a new tag and a
fresh seed (`engine_versus.py --tag shields-isolated --seed 2502 --workers 3 --pairings 2000 --crowd 2000 --pvpoke 1000
--candidates "heads=throw+swap+mid_swap+replace+shield"`, `runs/task25/shields-isolated.out`): head to head **50.8% ± 1.3**;
against the crowd **−3.5 ± 2.2** points; against PvPoke's AI **−0.9 ± 2.8** points; search time median 28 ms, 99th
percentile 116, worst 279. The conclusion stands: shield search stays off.

**Keep shield search off by default.** The already-built shield head was measured with the run sheet's
task-25 command, without changing its decision logic. Both engines use the confirmed settings: the trained
bot inside the look-ahead, four samples per option, 20 turns, edge 0.03 and learned margin 0.02. The candidate
adds `shield` to `throw+swap+mid_swap+replace`. No alternative settings were tried.

The full comparison used seed 2701 and three workers: 2,000 team pairings played both ways head to head
(4,000 battles), plus 2,000 crowd and 1,000 PvPoke battles per setting on matching seeds, teams and opponents.
All score margins below are 95%; head-to-head uncertainty is across independent pairings, and differences
against the outside opponents are paired battle differences, computed before rounding.

| Measure | Current engine | With shield search | Candidate minus current |
|---|---|---|---|
| Candidate head to head against current | — | 49.2% ± 1.3 | −0.8 ± 1.3 points from 50% |
| Against the crowd, 2,000 battles each | 68.1% ± 2.0 | 65.7% ± 2.1 | −2.4 ± 2.2 points |
| Against PvPoke's AI, 1,000 battles each | 76.3% ± 2.6 | 73.2% ± 2.7 | −3.2 ± 3.0 points |

The head-to-head gain check failed, and both outside-opponent differences are negative beyond their margins.
**Nothing helped in this experiment.** No fresh-seed strength confirmation was run because the candidate did
not look better; seed 25025 had been reserved for that confirmation but was not used. The reader was not run
(`--reader 0`, as in the task-25 run sheet). Defaults in the engine, browser game and website are unchanged;
there was no promotion or website build. This measures this shield implementation at the confirmed search
settings, not every possible shield-search method.

**Timing.** `RealTime` previously inherited the shield method without timing or bounding its searches, so
those searches were absent from its timing rows. It now wraps shield decisions with the existing charged-pause
budget (2,000 ms, subject to `cap_ms`). `scripts/realtime_trial.py` accepts `--heads`, applied to both the
real-time and unhurried engines. Tests check that an unlimited shield search matches the unhurried engine,
leaves the live position unchanged, and falls back to the learned bot when the deadline leaves no search time.

Both timing commands used `--timing 300 --workers 3 --seed 2501`, sequentially, on this shared arm64 Mac
(macOS 26.6.2, Python 3.13.13), with one numerical-library thread per worker and default live budgets.
The second adds `--heads throw+swap+mid_swap+replace+shield`.

| Searched decisions | Median CPU ms | 99th percentile CPU ms | Worst CPU ms |
|---|---:|---:|---:|
| Current engine, all 6,748 searches | 30 | 109 | 170 |
| Shield candidate, all 8,759 searches | 27 | 116 | 202 |
| Shield decisions within the candidate | 26 | 70 | 94 |

Both printed 0.0% cut short and 0.0% with no complete round. Wait at the decision, median / 99th / worst:
current 0 / 35 / 100 ms (2.9% with any wait), candidate 0 / 29 / 107 ms (2.4%). The strength run also printed
candidate search time 28 / 119 / 286 ms. These are observed timing and deadline statistics, not confidence
intervals; the clock measures process CPU time and does not include time descheduled by other jobs.
Adding shields changes the mixture of searched decisions; the shield-only row isolates their measured cost.
The timing seed is fresh, but this is not a fresh-seed strength confirmation. Speed fits the configured
budgets here; it does not rescue the negative strength result.

**Reproduction and validation.** [Exact commands and output summary](../runs/task25/commands.txt),
[full comparison output](../runs/task25/shields.out), [resumable scores](../runs/engine_versus/shields.json),
[baseline timing](../runs/task25/timing-baseline.out), [shield timing](../runs/task25/timing-shields.out),
and [input hashes and environment](../runs/task25/provenance.json). All long jobs requested `nice -n 10`
and used at most three workers. The sandbox denied further priority reductions, so the batch scripts
retained inherited nice level 15. No code imported by a running job was edited.

Before edits, the literal unittest command failed in two existing `scripts/losses.py` priority calls;
with a temporary `/tmp/e25-runtime/sitecustomize.py` retaining already-low priority when that call is
denied, all 222 tests passed (7 existing skips). It changes no battle or test logic; its source is in the
command receipt. The final [224-test run](../runs/task25/tests-final.out) passes (7 skips), and the final
[PvPoke check](../runs/task25/pvpoke-final.out) reproduces all 108 of 108 reference battles exactly.
The [saved-result audit](../runs/task25/audit.json) verifies every requested battle/pair index and unchanged
input hashes. No game rules, model weights or task claims changed. All work remains uncommitted.

## Self-play improvement loop (task 31, 2026-10-18): round 1 not adopted

`python3 scripts/selfplay_eval.py --run selfplay-1 --workers 3 --rounds 5 --games 20000 --compare 1500` (`runs/selfplay-1.out`,
`runs/selfplay/selfplay-1/rounds.json`). Before running it, the script was changed to give each player and the position
recorder a fresh evaluation cache in every game. The shared `Evaluator` cache is keyed by team slot and opposing species,
not by our team, so a cache carried across games or players can change a position's features (the bug found in task 27).
`scripts/engine_versus.py` has the same fix.

Round 1: 20,000 engine-against-engine games (192 minutes on three cores) gave 196,256 positions. The evaluation
refitted on them predicts better on the held-out tenth of games (log loss 0.6308 against 0.6443 for the current one), but
plays no better, on 1,500 pairings both ways and 1,500 crowd battles (comparison seed 4018): head to head **49.2% ± 1.5**; against the
crowd **−1.7 ± 2.4** points (current engine 70.7% ± 2.3). The loop's rule (head to head above 50% beyond the margin and not
worse against the crowd) stopped it after round 1. As with the extra inputs (status: "Does the bot need to see their
other Pokémon?"), a better-predicting evaluation does not by itself make better decisions.

## Evolving the rulebook (task 30, 2026-10-18, the owner's idea): a confirmed gain

`python3 scripts/evolve_rules.py --run rules-1 --workers 3 --generations 100 --population 32 --pairings 2000` (`runs/rules-1.out`,
about 15 hours on three cores): CMA-ES over the `Planner`'s 34 genes, fitness head to head against the standard rules on the
same 2,000 pairings for the whole generation. Best / median of each generation (the best is the top of 32, so flattered):

| Generation | 1 | 10 | 25 | 50 | 75 | 100 |
|---|---|---|---|---|---|---|
| Best | 51.0% | 52.1% | 53.8% | 54.1% | 53.7% | 55.0% |
| Median | 46.9% | 50.2% | 52.2% | 53.0% | 52.8% | 53.7% |

`--final` re-scored the five best on 5,000 fresh pairings each (`runs/rules-1-final.out`): 54.9%, 54.7%, 54.6%, 54.4%, 54.2%
against the standard. The best (generation 93) was confirmed with the printed command on a new seed
(`rule_trial.py ... --battles 8000 --seed 3008`, `runs/rules-1-confirm.out`): **head to head 54.0% ± 0.9; against the crowd
59.1% ± 1.1 against 55.8% ± 1.1, +3.4 ± 1.0 points.**

**The trained bot on top** (`scripts/bot_on_rules.py`; `runs/rules-1-bot-on-top.out`, seed 3030): the bot on
the evolved rules against the bot on the standard rules, 4,000 pairings both ways, **51.6% ± 0.8** head to head (margin over
chunks of 50 pairings); against the crowd on the same 4,000 battles 67.9% ± 1.4 against 67.3% ± 1.5, **+0.6 ± 1.1**. So the bot
on top is not worse, and is better head to head. Both conditions for adoption hold.

The settings that changed (the on/off rules and the bait and shield styles kept their defaults; `catch_gain`,
`shield_matchup_hp` and `sweep_chance` belong to rules that stay off, so their values do nothing):

| Setting | Standard | Evolved |
|---|---|---|
| `switch_margin` | 0.35 | 0.058 |
| `shield_share` | 0.4 | 0.972 |
| `energy_worth` | 0.0 | 0.5 |
| `hold_cost` | 0.5 | 0.903 |
| `switch_worth` | 0.0 | 0.289 |
| `safe_weight` | 0.0 | 0.212 |
| `win_switch` | 0.1 | 0.0 |
| `expect_shield` | 0.7 | 0.446 |
| `known_edge` | 0.15 | 0.4 |
| `sac_margin` | 0.1 | 0.029 |
| `shield_worth` | 0.35 | 0.392 |
| `belief` | 2.0 | 1.840 |
| `bad_matchup` | −0.2 | −0.179 |
| `farm_cost` | 0.35 | 0.387 |
| `matchup_weight` | 0.75 | 0.741 |

The largest change is a much lower `switch_margin`: swap for a bench Pokémon only slightly better, where the standard needed
0.35. Lowering it on its own gained nothing (task 26: 0.25 and 0.15, 50.1–50.3% head to head), so the gain comes from the
combination, which is what the evolution was for. **The second run, with the trained bot on top during evolution** (`evolve_rules.py --run rules-bot-1 --pilot bot --workers 3
--generations 60 --population 24 --pairings 1500`, `runs/rules-bot-1.out`): `--final` re-scored its five best at 51.9–52.5%
(bot on top against the bot on the standard rules, 5,000 fresh pairings; `runs/rules-bot-1-final.out`). On fresh seeds the
bot on its best rules beat the bot on the standard rules 51.9% ± 0.8 head to head (crowd ±0.0 ± 1.3,
`runs/rules-bot-1-bot-on-top.out`) and the bot on the rules-1 rules 51.0% ± 0.9 (crowd +0.2 ± 1.2,
`runs/rules-bot-1-vs-rules-1.out`). But **those rules on their own do not beat the standard**: 49.9% ± 0.9 head to head, crowd
−1.3 ± 1.1 (`rule_trial.py ... --battles 8000 --seed 3009`, `runs/rules-bot-1-confirm.out`). Only the rules-1 rulebook meets
both conditions, so that is the one kept.

**Kept as a preset, not yet the default:** `pogo.agents.EVOLVED_RULES` holds the rules-1 settings above
(`Planner(**EVOLVED_RULES)`, likewise `Learner(q=..., **EVOLVED_RULES)`). Making them the default changes the trained bot
and the engine on the website, and part of the crowd too: `varied_settings` sets most of these values explicitly around
the standard ones, but not `energy_worth`, `switch_worth`, `sac_margin`, `known_edge` or `belief`, which crowd players take
from the defaults. That changes the yardstick every result is measured against, so it is left to the owner, with the
crowd re-centred and a retrain of the learned layer on the new rules as the follow-ups. Still running when this was written:
`engine-1` (the engine's settings).

## Real pause lengths (2026-10-17)

`scripts/recording/pause_lengths.py` over the 49 tracked battles with timelines (the owner's recordings and the public
clips; `runs/pause_lengths.out`):

| Pause | Count | Median | 10th to 90th percentile |
|---|---|---|---|
| Charged move: start to its damage on the bar | 280 | 9.4 s | 8.9 to 11.9 |
| Charged move: damage shown to play resuming | 239 | 0.9 s | 0.4 to 2.2 |
| Charged move, start to play resuming: unblocked / blocked | 239 / 155 | 10.4 / 9.4 s | 9.6 to 13.3 / 7.6 to 10.8 |
| Faint: knockout to the replacement in | 137 | 10.6 s | 2.5 to 15.7 |
| Faint: replacement in to play resuming | 143 | 1.2 s | 0.4 to 2.5 |
| Start: the lead's "Go" to the first hit | 49 | 3.0 s | 0 to 4.8 |

The guesses in `pogo/realtime.py` (2 s after a charged move, 1 s after a faint) assumed the search starts once the
outcome is on screen; measured, that leaves only 0.4 s at the 10th percentile. The defaults are now those 10th
percentiles (400 ms after a charged move, 350 ms after a faint, 2 s for choosing a replacement, 1 s at the start).
With them nothing is cut either (`runs/realtime_timing_measured.out`: 6,748 searched decisions, worst 132 ms, none
cut). The bigger opening is the 9 s while a charged move plays: only the shield and which move are unknown, so the
engine could search those few outcomes during it. That matters once a slower, stronger setting is adopted (task 27).

## Form-changing Pokémon in the engine (task 10, 2026-10-17)

Aegislash, Mimikyu, Cramorant and Morpeko now change form in battle as PvPoke's simulator does (its `Battle.js`
and `Pokemon.js`, read on 17 October):

- **Aegislash** fights in Shield form (fast moves do 1 damage and give 6 energy), takes Blade form just before a
  charged move (at a level recomputed to fit the league: for the default build, level 22, attack 172.9, defence
  69.5, health kept at 139) and goes back to Shield form when it shields or switches out.
- **Mimikyu**: the first unshielded charged move against it does 1 damage (its disguise), then it is Busted for the
  rest of the battle, with Defence one stage lower, switches included.
- **Cramorant**: after Surf or Dive it is Gulping (above half health) or Gorging. The next unshielded charged move
  against it is answered at once by Gulp Missile: 15% of the attacker's maximum health plus 1, unshieldable, even if
  Cramorant fainted, with Defence -1 (Arrokuda) or Attack -2 (Pikachu) on the attacker; then it is back to normal.
  Switching out resets it.
- **Morpeko**: changes mode with every charged attack (Aura Wheel Electric in Full Belly Mode, Dark in Hangry Mode)
  and starts each entry in Full Belly Mode, as the game does (Bulbapedia, "Morpeko (GO)"). PvPoke's simulator only
  ever turns it Hangry; `scripts/check_pvpoke.py` uses that rule (`pogo.battle.MORPEKO_TOGGLES = False`) while it
  compares with PvPoke's battles.

`tests/data/pvpoke_forms.txt`: 132 one-on-one battles (each of the four against ten common opponents and each other,
0 to 2 shields) played by PvPoke's own simulator on pvpoke.com. `python3 scripts/check_pvpoke.py --forms`:
**132 of 132 reproduced exactly** (130 before matching PvPoke's Morpeko); the original 108 still all match, and the
speed check's results are identical. Every Pokémon is now built with its forms by default (`allow_forms=True`);
the pools simulations draw from (`GameData.meta`) still leave the four out unless `forms=True`, so every model and
result so far stays comparable. The line-up tools (`lineup.py`, `lineup_site.py`, `sixes.py`, the website build)
list them. The trained bot and the rules have never played them; their predictions (one-on-one outlooks, damage
counts) ignore form changes.

**Which six to register** (`runs/sixes_swaps.out`, same opposing six, 40 battles for each of 3,600 pairs each): the
owner's six with Shadow Quagsire (never brought) replaced.

| Sixth Pokémon | Win chance, both choosing well | Scored on separate battles | Against their best single reply | How often it is brought |
|---|---|---|---|---|
| Shadow Quagsire (as registered) | 40% | 38% | 26% | 0% |
| **Azumarill** | **53%** | **52%** | **48%** | 75% |
| Mantine | 45% | 45% | 39% | 59% |
| Fearow | 44% | 43% | 33% | 84% |
| Vigoroth | 40% | 38% | 26% | 0% |

Azumarill (Fairy, resists Dark and Fighting) turns the matchup: with it the opponent's best answer is no longer the
Dark core alone (their mix spreads over Tinkaton, Shadow Annihilape, Corviknight and Thievul), and the owner's mix
leans on Stunfisk leading with Melmetal and Azumarill behind (22%). Vigoroth is never brought, like Shadow Quagsire.
One opposing six only; the next question is how each six does against several opposing sixes.

## From decisions to touches on the phone, and the minigame (task 13, 2026-10-17)

**Where to touch** (`pogo/controls.py`). Measured on frames of the owner's recordings
(`scripts/recording/contact_sheet.py`) and checked by drawing every planned touch onto real frames
(`scripts/recording/overlay_controls.py`): fast move, a tap on the open field (0.50, 0.45); charged moves, the two
buttons (0.31 and 0.69 across, 0.89 down); switch, the bench portrait at the right edge (0.915 across; 0.585 the
earlier team slot, 0.67 the later; with one left it moves to the top); the shield prompt's shield (0.50, 0.815) and
"Not now" (0.50, 0.95); after a faint, the two choices side by side in team order (0.33 and 0.67, 0.865) or one in
the middle. Every touch is checked against keep-out zones (the flee button at the top left forfeits the battle), and
`Controller` sends through `pogo.phone.Phone` only when `live=True`, with a cap on touches per battle and a log.
`tests/test_controls.py`. Not yet tested on the phone (step 1: does iPhone Mirroring pass synthetic taps and drags).

**The minigame.** It scales a charged move's damage from a quarter to all of it (Excellent: 95% of the icons swiped),
so every number the engine learned assumes the bot does it well. Icons are discs in the type's colour with a white
symbol; they vary in size a lot, fade once swiped, and Flying icons are pale against clouds. A first detector
(`pogo/minigame.py`: circles with a flat colour and a white middle; `scripts/recording/minigame_eval.py` over the 24
recorded minigames, `runs/minigame_eval_1.out`) finds Water icons well (Surf: 1 to 2 a frame, an estimated 60% swiped
with 100 ms between seeing and swiping) and others poorly (23% on average at 100 ms, 7% at 300 ms): not usable as is.

What the recordings show instead: **the pattern is fixed for each move, with a few variants.** The first icon appears
1.5 to 1.65 s after the move starts in every run; two of the three Surfs have icons at the same places at the same
moments (median 0.07 radii apart), and the six Double Iron Bashes fall into two groups of three that match the same
way (0.04 to 0.07 radii). Sky Attack and the others cannot be compared yet because the detector misses too many of
their icons. So the bot does not need to chase icons live: it can replay a swipe path per pattern variant, chosen by
where the first icons appear. The owner's own swipes in these recordings reached Excellent and the game draws the
touch trail, so the paths can be learned from them. Next: read the owner's touch trails per run, group runs by
variant, and test replayed paths against the recorded icons; and a continuous multi-point drag in the phone helper
(`helper/phonectl.swift` lifts the finger between segments today).

The owner confirms the minigame is one pattern per type (not per move), which agrees with the runs above. Reading the
owner's own swipes off the video is harder than expected: the touch ring is about a quarter of the screen across and
faint, and vanishes against white Pokémon (Jellicent), so the per-type paths will come from the icon patterns
combined over several runs of a type. The phone helper now has an unbroken multi-point swipe (`phonectl path`,
`Phone.path`, used by `Controller` for drags); `python3 scripts/probe.py --path` tests it on the phone.

**Per-type minigame library, first attempt** (`scripts/recording/minigame_library.py`, 2026-10-17; the owner: "a little
minigame for each type"). The owner's 24 recorded minigames cover five types: Flying (9 Sky Attacks), Steel (6 Double
Iron Bash), Water, Fire and Fighting (3 each). Steps: the type's icon colour from confident detections, icons found by
colour (`pogo.minigame.detect_colour`), followed, timed from the first icon, runs grouped into variants, a swipe
schedule per variant, and each run scored on the schedule built without it. Not usable yet:

| Type | Colour found | Icons followed per run | Variants | Held-out run hit by the schedule |
|---|---|---|---|---|
| Fighting | red (209, 58, 84) | 35 to 38 | 3 of 1 run | none to test on |
| Fire | orange (246, 156, 73) | 38 to 57 | 1 of 3 | 35% |
| Flying | pale blue (150, 175, 225) | 104 to 145 | 7 + 2 | 10 to 15% |
| Steel | teal (73, 139, 152) | 79 to 107 | 1 of 6 | 20% |
| Water | blue (85, 161, 216) | 127 to 143 | 1 of 3 | 27% |

A minigame shows perhaps 15 to 30 icons, so the counts say colour alone also catches other things, and the frames
show which: collected icons swell into large faded discs as they burst, the move's own animation shares the colour
(Dynamic Punch's orange fists, Flamethrower's flames), and Flying and Steel are close to the sky. What only a live icon
has is its crisp white type symbol (fist, flame, drop, wing, steel emblem). Next: match each type's symbol (templates
cut from clean frames) to find live icons, then rebuild the schedules; and more recordings per type (the owner offered
to record each type).

**Zones and circling swipes for 14 types** (`scripts/recording/minigame_zones.py`, `data/minigame/<type>.json`,
2026-10-17). The owner added two recordings for more types ("they're always at the same place"; "most of them you
can just swipe circles in the same place"), so the library is now a zone per type plus a swipe that circles in it,
started 1.45 s after the move (the first icon comes 1.30 to 1.54 s after it, by type). Live icons are found by their
white symbol inside a ring of the type's colour (`pogo.minigame.detect_symbol`): precise, but it misses many, so the
zone pools every sighting over a type's runs. A plain loop at the zone's edge misses icons in its middle; a spiral
that breathes in and out does better. Share of detected icons the chosen swipe crosses while they are on screen:

| Type | Runs | Zone (centre) | Loop | Best spiral |
|---|---|---|---|---|
| Fire | 3 | 0.51, 0.73 | 65% | 76% |
| Ice | 2 | 0.52, 0.71 | 65% | 76% |
| Bug | 1 | 0.21, 0.57 | 67% | 72% |
| Electric | 1 | 0.60, 0.54 | 32% | 61% |
| Water | 3 | 0.74, 0.48 | 56% | 57% |
| Rock | 1 | 0.27, 0.48 | 33% | 53% |
| Flying | 9 | 0.85, 0.56 | 45% | 51% |
| Grass | 1 | 0.25, 0.54 | 36% | 48% |
| Poison | 4 | 0.53, 0.74 | 29% | 43% |
| Fighting | 3 | 0.51, 0.61 | 35% | 42% |
| Normal | 1 | 0.42, 0.71 | 20% | 40% |
| Steel | 6 | 0.55, 0.63 | 28% | 39% |
| Dark, Fairy | 1 each | 0.48, 0.63 / 0.38, 0.70 | 24% / 19% | 32% / 32% |

These are estimates from the recordings (the detector's icons only, the best of seven shapes chosen on the same runs,
one run for several types), not the game's count. Missing: Dragon, Ghost, Ground, Psychic. The owner's other idea is
better still: record their own swipes and replay them. `phonectl record <seconds> <out.jsonl>` (`Phone.record`) now
listens (never acts) to the mouse in the iPhone Mirroring window and writes each press, drag and release with its time
and position; the owner plays minigames through iPhone Mirroring with the trackpad, and those swipes become the
library. It needs the Input Monitoring permission and has not been run yet.


## An opening book: a plan for every opposing lead (2026-10-17, the owner's idea)

`pogo/openings.py` (`Booked` wraps any player with a book {their lead: plan}) and `scripts/openings.py`. Plans: stay
in; swap to either team-mate at once or after 2, 4 or 8 fast moves; throw our first charged move, then swap. Each of
the top 50 leads (their back two from listed teams holding it, 70%, else random), 200 battles per plan, trained bot
with shifted habits on both sides; a plan is kept if it beats staying in by more than its margin. For Melmetal /
Altaria / Jellicent (`runs/openings_1.out`, `data/openings/melmetal-altaria-jellicent.json`) 20 of 50 leads got a
plan, e.g. Stunfisk: swap to Jellicent at once; Hippowdon: swap to Altaria at once; Melmetal, Ninetales: two fast
moves then Jellicent; Clodsire, Deoxys-D: four fast moves then Altaria; Araquanid, Feraligatr: throw first then
Jellicent. **Check on 3,000 fresh battles: 56.0% ± 1.8 with the book, 53.8% ± 1.8 without, +2.2 ± 0.9 points.**
The per-lead gains (+8 to +32) are the best of nine plans each and so flattered; the fresh check is the number. Not
yet in the book: Cramorant and Mimikyu leads (see below), and books for other teams.

## Team shapes, and PvPoke's public team data (2026-10-17, the owner's rule)

The owner: balanced teams (ABC, ABB) are common, BAB and AAA are not. `pogo/teamshape.py` gives each Pokémon a
letter by its one-on-one record (two share a letter when their records against the pool correlate 0.3 or more) and
draws opposing teams by shape (`shaped_drawer`, `pogo.teamlist.drawer(style="shaped")`).

Public data: PvPoke publishes usage from its training battles (players and bots at Elite and Champion; 14,540
Great League teams, updated 2026-10-17): each Pokémon's games, the best-scoring teams with 20+ games, and the 37
hand-made teams its bots bring. Saved in `data/pvpoke_training_1500.json`; `scripts/pvpoke_teams.py` →
`runs/pvpoke_teams.out`. No official GBL usage or tournament team lists were found (Silph and Pikalytics pages seen
are predictions or not Pokémon GO data).

- **Our opponent pool misses the two most-used Pokémon.** Cramorant (8.5% of team slots, the lead in 16% of listed
  team games) and Mimikyu (8.0%) are left out of `gd.meta()` because they change form; Melmetal (8.5%) and Tinkaton
  (6.2%) are in. Our pool holds 60% of team slots, 76% with the form-changers; Morpeko, Jumpluff and Lickilicky
  (1.1, 1.0, 0.6%) are not in our top 50 at all. Every model and measurement so far has met neither Cramorant nor
  Mimikyu.
- **Shapes** (letters over 65 Pokémon: our pool with form-changers plus everything PvPoke lists, one-on-ones in
  `data/matchups_wide.json`): listed teams ABC 94 / ABB 6 / AAB 0 / AAA 0 (98 / 2 / 0 / 0 by games), bot teams
  92 / 3 / 5 / 0, random threes by usage 73 / 8 / 19 / 0. So the owner's rule holds for AAB and AAA, and ABB is
  rarer than guessed (0.2 times its random share). `PVPOKE_WEIGHTS` (1, 0.2, 0.05, 0.01) with `usage=pvpoke_usage()`
  draws 97 / 2 / 1 / 0. The listed teams are the best-scoring ones, so they lean balanced; bots' teams are
  hand-picked; neither is GBL itself.

## The engine, the bot and the opening book against teams as PvPoke's data has them (task 32, 2026-10-18)

The field: `pogo.teamshape.pvpoke_field` (our top 50 with Cramorant and Mimikyu, plus Morpeko, Jumpluff and
Lickilicky; teams by PvPoke usage and `PVPOKE_WEIGHTS`). `scripts/engine_versus.py --field pvpoke` and
`scripts/openings.py --field pvpoke`; the same runs on the usual field, same seed, for comparison.
Cramorant or Mimikyu is in 74% of these battles.

| | usual field | PvPoke field |
|---|---|---|
| engine head to head against the bot, 3,000 pairings both ways | 64.4% ± 1.0 | 66.3% ± 1.1 |
| bot against the crowd, 4,000 | 66.5% ± 1.5 | 67.1% ± 1.4 |
| engine against the crowd, same battles | 69.0% ± 1.4 (+2.6 ± 1.6) | 71.2% ± 1.4 (+4.0 ± 1.6) |

(`runs/field_standard.out`, `runs/field_pvpoke.out`.) **The engine's edge holds on the realistic field, and the bot
does not fall off against form-changers.** Split by Cramorant or Mimikyu (`scripts/field_breakdown.py`,
`runs/field_breakdown.out`): engine against bot 66.1% ± 1.2 with one of them in the battle, 66.8% ± 2.0 without;
against the crowd the bot is 67.1 / 65.9 / 68.5 (± 2.9) with them on our side / theirs / neither, the engine
70.1 / 69.2 / 74.9 (± 2.8): perhaps a smaller edge when they are present, within the margins.

**Opening book on the PvPoke field** (Melmetal / Altaria / Jellicent; 30 most-used leads, 300 battles per plan;
`runs/openings_pvpoke.out`, `data/openings/melmetal-altaria-jellicent-pvpoke.json`): on 4,000 fresh battles **51.9% ±
1.5 with the book, 46.2% ± 1.5 without, +5.8 ± 1.2 points**, against +2.2 ± 0.9 for the book built on the usual
field. Cramorant (71% staying in) and Mimikyu (63%) leads: stay in. Changes from the usual-field book: against
Stunfisk and Araquanid four fast moves then Jellicent; against Melmetal and Clodsire four fast moves then Altaria;
Deoxys-D two then Altaria; Shadow Ninetales, Ninetales and Shadow Quagsire: Jellicent at once. Note the team itself:
46.2% without the book here against 53.8% on the usual field; the usual field flatters it.

**Task 27 under the measured pauses (2026-10-18).** After the pauses measured from recordings became the defaults in
`pogo/realtime.py` (400 ms after a charged move, 350 ms after a faint, where the guesses were 2,000 and 1,000), 32
imagined battles was timed again on the merged code (`realtime_trial.py --timing 300 --samples 32 --seed 2706`,
`runs/task27-timing-samples32-new-pauses.out`): median 244 ms, 99th percentile 791, worst 1,241; 19.8% cut short by the
deadline (45% after a one-turn fast move, 23% after their charged move), 0.2% left with no complete round. Real time
against unhurried (`realtime_trial.py --pairings 600 --crowd 1000 --samples 32 --seed 2707`,
`runs/task27-realtime-vs-unhurried-samples32-new-pauses.out`): **head to head 49.8% ± 1.9; against the crowd 73.4% against
74.6%, −1.2 ± 0.9**; real time minus the trained bot +7.6 ± 3.0. So under the measured pauses the deadlines cost about a
point against the crowd and nothing head to head. Live, 32 imagined battles keeps its head-to-head gain and is about level
with the current engine against the crowd (+1.7 ± 1.9 unhurried, less about 1.2). If the owner prefers a margin for slower
machines, 16 imagined battles (51.4% ± 1.7, +4.6 ± 2.7 crowd unhurried, median 116 ms) would be cut far less often.

### Which opening book fits only its own field (2026-10-18, the owner: "try not to overfit")

Three books for Melmetal / Altaria / Jellicent, built on the usual field, the PvPoke field and the mixed field
(`--field mixed`: 30 most-used leads plus the usual top 50, 55 leads; `runs/openings_mixed.out`), each checked on
4,000 fresh battles (seed 77, not used to build any of them) on every field (`--book`, `runs/openings_cross.out`).
Points gained over the bot without a book:

| book built on \ checked on | usual field | PvPoke field | mixed field |
|---|---|---|---|
| usual | +2.8 ± 0.9 | +4.6 ± 1.2 | +3.9 ± 1.1 |
| PvPoke | +0.2 ± 0.9 | +5.4 ± 1.2 | +4.3 ± 1.1 |
| mixed | +1.2 ± 0.7 | +5.4 ± 1.2 | +5.2 ± 1.1 |

The PvPoke-only book is overfit: nothing on the usual field. The mixed book meets the rule (gains on the mixed field
on fresh battles, no loss on the usual) and is the one to use: `data/openings/melmetal-altaria-jellicent-mixed.json`
(18 of 55 leads get a plan; Cramorant and Mimikyu: stay in). The usual book is the most even across fields, a
sign that much of what a book learns is about our own team, not the field.

### Task 30, the engine's own settings: stopped after 12 of 30 generations, not adopted (2026-10-19)

`evolve_rules.py --run engine-1 --engine --generations 30 --population 16 --pairings 300` (`runs/engine-1.out`; three
workers for generation 1, then twelve; `engine_versus.py` with the cache fix). Fitness is head to head against the current
engine on 300 pairings per candidate, so each score is noisy (about ± 3) and the best of 16 is flattered.

| Generation | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Best | 52.8% | 56.8% | 54.3% | 56.5% | 56.2% | 56.0% | 59.8% | 56.5% | 57.2% | 52.8% | 55.9% | 55.2% |
| Median | 48.6% | 50.8% | 52.0% | 51.8% | 52.4% | 52.8% | 54.6% | 54.2% | 54.5% | 51.2% | 54.0% | 53.6% |

The median rose to about 54% by generation 7 and has not improved since. The search moved towards about 30 imagined
battles and a 60-turn look-ahead (the best seen: samples 31, horizon 60, edge 0.067, margin 0.028), so generations slowed
from under an hour to about two and a half. It was stopped after generation 12 (about 20 hours) to free the machine.

**Re-scored and confirmed: not adopted.** `evolve_rules.py --run engine-1 --engine --workers 14 --final --final-pairings 600`
(`runs/engine-1-final.out`) played the five best seen on 600 fresh pairings each against the old engine (4 imagined
battles): 58.4%, 55.3%, 55.1%, 54.1% and 53.8%. Every one has a 60-turn look-ahead. The winner (`runs/evolve/engine-1/best.json`):
samples 29, horizon 60, edge 0.036, margin 0.015.

Against the engine now live (32 imagined battles, 20 turns; task 27), on a fresh seed
(`engine_versus.py --tag engine-1-confirm-vs-live --baseline "samples=32" --pairings 1000 --crowd 1000 --pvpoke 500 --seed 3133`,
`runs/engine-1-confirm.out`): **head to head 54.4% ± 1.8; against the crowd +0.9 ± 2.8; against PvPoke's AI −3.2 ± 3.5**; search
time median 350 ms, 99th percentile 1,566, worst 3,994. In real time under the measured pauses
(`realtime_trial.py --timing 300 --settings "edge=0.0362,samples=29,horizon=60,margin=0.0152" --seed 3134`,
`runs/engine-1-timing.out`): median 290 ms, 99th percentile 1,015, worst 1,299; **31.2% of decisions cut short by the deadline**
(19.8% for the live engine), 0.4% left with no complete round.

It is the same pattern as task 27's longer look-aheads: better head to head, level against the crowd, leaning worse
against PvPoke's AI, and it gives up more of its searching to the deadlines. Not adopted; the live engine stays at 32
imagined battles, 20 turns. The evolution's fitness (head to head against one engine) rewards exactly this, so a rerun
should score candidates against the crowd and PvPoke as well, and cap the horizon or the search time.

## Team choice on the mixed field, cross-checked on the usual one (2026-10-18)

`scripts/roster_teams.py --field mixed --rival bot` (the default field is now mixed): all 3,366 line-ups from the
owner's 20 Pokémon, opponents piloted by the same bot; `runs/roster_teams_mixed.out`, `data/roster_teams_mixed.json`.
Then the 15 finalists rechecked on the usual field (80% listed good teams, `--recheck --field standard --listed 0.8`,
`runs/roster_teams_mixed_on_standard.out`). 6,000 fresh battles each:

| line-up (lead first) | mixed field | usual field |
|---|---|---|
| Vigoroth / Altaria / Stunfisk | 64.4% ± 1.2 | 45.3% ± 1.3 |
| Vigoroth / Stunfisk / Umbreon | 64.1 | 47.4 |
| Jellicent / Stunfisk / Vigoroth | 63.6 | 67.1 |
| Jellicent / Stunfisk / Umbreon | 60.2 | 69.9 |
| Jellicent / Melmetal / Altaria | 59.4 | 71.2 |
| Altaria / Melmetal / Jellicent | 50.6 | 55.5 |
| Melmetal / Altaria / Jellicent | 48.0 | 53.8 |

The mixed field's winners with a Vigoroth lead are overfit to it: below 50% on the usual field. Robust on both:
Jellicent leads. **The owner's own three with Jellicent leading** (59.4 / 71.2) are as good as any line-up on both
fields together; with Melmetal leading they are 11 to 17 points worse. The opening book (built for a Melmetal lead)
brings that lead to about 53% on the mixed field, still below a Jellicent lead.

## Answers whenever a new opposing Pokémon comes in, not only the lead (2026-10-18, idea from the owner's friend)

`pogo.openings.Answers` (book {ours: {theirs: plan}}, starting when theirs arrives: lead, switch or replacement) and
`scripts/answers.py`; Melmetal / Altaria / Jellicent, 55 opposing Pokémon, up to 500 battles per pair, each plan
replayed from the arrival on the same battles; `runs/answers_1.out`, `data/openings/melmetal-altaria-jellicent-answers.json`.
21 pairs got a plan (14 with Melmetal in, mostly the opening ones; 4 with Altaria in; 3 with Jellicent in, +2 to +8).
Check on 4,000 fresh battles, points over the bot with no book:

| | answers book | opening book alone | answers on top of the opening book |
|---|---|---|---|
| mixed field | +4.8 ± 1.2 | +5.7 ± 1.1 | −0.9 ± 1.1 |
| usual field | +1.9 ± 1.2 | +0.9 ± 0.7 | +1.0 ± 1.2 |

**Not adopted: fixed plans help in the opening only;** after that the bot's own play is as good as any fixed plan.
The friend's examples: Ninetales arriving on Melmetal, best plan one fast move then Jellicent (+6 ± 5); Shadow
Ninetales, Sableye, Shadow Sableye: nothing beats the bot's own play, including Double Iron Bash then Altaria.

## The evolved rulebook is the default (2026-10-19, the owner)

`Planner()` (and so the trained bot, the engine's look-ahead bot and the website) now uses `EVOLVED_RULES` (task 30:
alone 54.0% ± 0.9 against the standard rules, the bot on top 51.6% ± 0.8). Kept as they were, so that results stay
comparable: the crowd (`varied_settings` now sets the six values it used to take from the defaults to
`STANDARD_RULES`), and the quick player inside the rulebook's own shield look-ahead (`_rollout`, with which the
evolved rules were found). Rule tests that pin mechanisms down use `STANDARD_RULES`. Checks: 257 tests OK (7
skipped), PvPoke 108 of 108 and 132 of 132 with form-changers. Follow-up: task 33 retrains the networks on these rules;
numbers for "the bot" measured before today are on the standard rules.

## The owner's team played out thousands of times against PvPoke's most-played teams (2026-10-19, the owner)

`scripts/best_lines.py` (the trained bot on our side choosing at random a third of the time at shields, swaps and
replacements and a tenth at throws; their side the bot with shifted habits; each battle summed up as a line: what
our lead did, our first three shield calls, the lead's first charged move, whom we sent in after the first faint).
Melmetal / Altaria / Jellicent, Melmetal leading, against the five most-played teams in PvPoke's data, 3,000 battles
each plus 600 of the bot alone (`runs/best_lines_1.out`, `runs/best_lines/melmetal-altaria-jellicent.json`):

| Their team | bot alone | what stands out |
|---|---|---|
| Melmetal / Galarian Corsola / Cramorant | 8% ± 2 | swapping Melmetal out at once to Altaria 30% ± 5 against staying 11% ± 1 (the bot stays three times in four) |
| Melmetal / Altaria / Shadow Ninetales | 74% ± 3 | Melmetal stays and opens with Dynamic Punch (41% against 21% for Double Iron Bash); swapping out at once 10–20% |
| Cramorant / Jumpluff / Stunfisk | 67% ± 4 | stay a while, then Jellicent; Double Iron Bash first; Altaria after the first faint |
| Cramorant / Marowak / Shadow Sableye | 97% ± 1 | the bot's own play is close to perfect |
| Stunfisk / Cramorant / Mimikyu | 7% ± 2 | no line above 12%: a team problem, not a play problem |

Line scores include the random choices made elsewhere in those battles, so they are compared with each other, not
with the bot's own score; lines seen fewer than about 50 times are flattered as the best of many small groups.

## The website games, replayed from their logs (2026-10-19)

22 games came back from the store (`import_played.py --store`): 14 by the owner (6 won, 8 lost against the engine),
8 by a friend with a Water team against an all-Fire team (all won; line-up 100%). `scripts/losses.py --played` now
replays a game from its log (the person's choices and the bot's logged moves, `Logged`), so a game replays exactly
whatever version of the bot played it (13 of 14; one has two of the bot's switches logged on the same turn), and
tries every other choice at the loser's decisions: the owner's in games they lost, the bot's in games it lost
(`runs/losses_website_2.out`, `runs/losses/played.jsonl`). With Melmetal / Altaria / Jellicent, choices better by 0.3
or more: staying in with Melmetal against Annihilape (25–38%) where swapping to Altaria at once won 62–75% (the
opening book's plan too); Double Iron Bash into Thievul (8%) where waiting for Dynamic Punch won 75%; a nearly
fainted Altaria left against a fresh Clodsire (8%) where Jellicent won 75%. The bot's: a Corviknight shield at 34%
health (33%; no shield 83%), and Corviknight switching to Shadow Annihilape (0%) where Altaria won 54%. Its Moonblasts
into Jellicent (the owner's note) were not among its losing choices: neutral on Jellicent and its hardest-hitting
move. Hindsight flatters losses (task 26); these are examples to judge, not rules.

## Bait rates, and calls calibrated to the risk and reward of each bait (2026-10-19, the owner): measured, not adopted

`scripts/bait_rates.py` (`runs/bait_rates.out`): in 4,000 battles on the mixed field, of 29,918 charged moves thrown
while the defender had a shield and the thrower could pay for both, the softer move came 34% of the time: 30% from
the trained bot, 47% from the crowd; 57–61% when the softer move would knock out, 20% (bot) and 45% (crowd) when only
the harder would, 25% and 44% when neither would. Shields and health matter little. Defenders shielded the harder
move or let the softer through 48% of the time (not shielding a hard hit can be a choice, so this is not an error rate).

The owner: a bait rate calibrated to how risky or rewarding the bait is. As a two-by-two game, the bait rate at
which the defender is indifferent is p = saves / (saves + wastes) (what shielding the harder move saves, what
shielding a bait wastes); the shield rate at which the thrower is indifferent is the matching ratio of what the
harder move adds if taken to what it loses if shielded. `bait="calibrated"` and `guess="calibrated"` start from
those, move towards the opponent's record (worth `belief` observations), play the mix while the record is within
0.05, and best-respond once it is not. The trained bot on top, against the current bot, mixed field, 4,000 pairings
both ways and 4,000 crowd battles (`bot_on_rules.py ... --field mixed`, seed 3101, `runs/bait_calibrated_1.out`):

| | head to head | crowd, paired |
|---|---|---|
| both calibrated | 49.2% ± 0.6 | −1.1 ± 0.8 |
| shield calls only | 49.1% ± 0.6 | −1.1 ± 0.8 |
| bait choice only | 49.8% ± 0.5 | −0.2 ± 0.2 |

No gain, a small loss from the shield calls. The current defaults stay (`bait="mix"`, already the equilibrium mix
from the same values; `guess="read"`, a 50% prior read towards the opponent's record). Starting the read from the
equilibrium and mixing loses against players who are not at it: these opponents bait far less than evenly (the bot
a quarter of the time), and a fixed 50% that is soon corrected exploits that better than playing the safe mix.

## The Melmetal mirror, one on one, solved (2026-10-19, the owner)

`scripts/mirror.py` (`runs/mirror_melmetal.out`): each side has 72 plans (cheaper or dearer move for each of its first
three throws while the other has a shield; shield, take it, or shield only if the dearer move was affordable for the
first two throws it faces), every plan against every plan, the table solved for both sides' best mixes; the trained
bot against itself as a check (it agrees in every case). Owner's Melmetal (attack 119.9, 145 HP) against PvPoke's
default (attack 121.0, 146 HP), from full health:

| shields ours-theirs | ours wins, best play | ours wins with the higher attack (`--swap`) |
|---|---|---|
| 2-2 | 0% | 100% |
| 2-1 | 100% | 100% |
| 1-2 | 0% | 0% |
| 1-1 | 50% (every line a draw: both Dynamic Punches land, both faint together) | 50% |

Both reach 45 energy on the same turn, so both throw Dynamic Punch together and the stronger attack goes first;
with two shields each the third punch decides, and the faster one lands it. No choice of bait or shield changes any
of these: the mirror is decided by shields in hand and by attack, not by play. The owner's Melmetal loses the tie to
a default-IV one; the opening book's answer to a Melmetal lead (four fast moves, then Altaria) fits.

**The owner: "if I bait once and they shield, I outpace them."** The plans above baited only as soon as the cheaper
move was affordable (35 energy), when a defender counting energy knows it cannot be Dynamic Punch. With the real
bait added (Double Iron Bash once Dynamic Punch is affordable too, 243 plans a side, `runs/mirror_melmetal_2.out`):
shield it and the baiter keeps 10 energy, throws its next Dynamic Punch at turn 59 against 80, and wins. At 2-2 the
side that loses ties now wins **44.4%** with best play (from 0%); 1-1 stays a draw, uneven shields stay decided.
The trained bot against itself still gives 0%: it always shields on its last Pokémon, so it can be baited this way.
Deciding the last Pokémon's shields by the rulebook's look-ahead instead (`last_always=False`, bot on top against
the current bot, mixed field, seed 3201, `runs/last_shield_1.out`): 48.9% ± 0.5 head to head, −1.0 ± 0.5 against the
crowd. Worse on average against these opponents, who rarely bait at full energy; `last_always` stays True. A real fix
needs the endgame solved as this game is (the guessing between baits and shield timing), not a look-ahead.

## Last-Pokémon fights solved as a game (2026-10-19, the owner): neutral, +1 against a baiter, not adopted

`pogo/finale.py`: once both sides are on their last Pokémon, `Finale` solves the rest as `mirror.py` does (plans of
the next two throws: cheaper move at once, the bait at the dearer move's energy, or the dearer; and the next two
shield calls: shield, take it, or shield only if the dearer move was affordable; every plan against every plan from
the position as it stands, both mixes solved), plays a plan drawn from its mix, and solves again after every charged
move (about 0.4 s a solve, about one a battle). `scripts/finale_trial.py`, mixed field, seed 4401
(`runs/finale_trial_1.out`):

| | solved | as it is |
|---|---|---|
| head to head, 2,000 pairings both ways | 50.0% ± 0.6 | |
| against the crowd, 3,000 battles (paired) | 66.0% ± 1.7 | 66.5% ± 1.7 (−0.5 ± 0.6) |
| against a baiter that opens every last-Pokémon fight with the bait at full energy, 2,000 pairings | 51.2% ± 0.6 | 50.2% ± 0.6 (+1.0 ± 0.6) |

The baiter hardly punishes the bot's always-shield (50.2%): few endgames turn on that one bait. Solving them gains
a point against it and nothing against the bot or the crowd, so it stays an option (`Finale`), off by default; worth
switching on if real opponents turn out to bait at full energy on their last Pokémon often.

## Farming right up until they have a move, again (2026-10-20, the owner): no gain

In the 14 website games (replayed from their logs), 46 of the bot's 100 charged moves came while the person still
needed two or more fast moves for a move, 44 of them with room to keep farming and not for a knock-out; those games
were played on the standard rules (`hold_cost` 0.5, the hold rule gives up when the wait costs half the health left).
On today's evolved rules (`hold_cost` 0.9), in 400 simulated battles on the mixed field, 250 of 2,631 throws were
early in that sense (above 30% health): in 94 the rulebook was still farming and the networks threw anyway, in 156
the rulebook itself threw because waiting cost too much health. Both closed off, the trained bot against the current
one, mixed field, seed 3301 (`runs/respect_hold_1.out`): the networks may not cut farming short (`respect_hold=True`)
50.1% ± 0.5 head to head, +0.1 ± 0.5 against the crowd; and with any health cost allowed (`hold_cost=2.0`) as well
49.6% ± 0.6, −1.0 ± 0.7. The farming window already throws at the best-timed fast move within it (`_latest_good_turn`:
the moment that gives their fast move in progress the fewest free turns, the latest of equally good). Nothing kept.

## Throw timing and the last hit (2026-10-20, the owner): the bot mostly does both; enforcing them, no clear gain

Two rules already in the rulebook: throw on the fast move that leaves the opponent's fast move in progress the fewest
free turns (it lands in full when a charged move is thrown), and throw before a fast move would knock us out
(`last_gasp`). Measured as free turns beyond the best timing within reach (`scripts/timing_check.py` on the website
games; the same count in 400 simulated battles), leaving out knock-outs and throws when about to faint:

| | best timing | 1 turn more | 2+ more | fainted to a fast move with a move ready |
|---|---|---|---|---|
| the owner, website games | 62 of 79 | 12 | 5 | 4 of 35 faints |
| the bot (engine, older rules), website games | 62 of 78 | 9 | 7 | 4 of 27 |
| the trained bot now, simulated | 1,943 of 2,037 | 73 | 21 | 74 of 779 |
| the same, networks not allowed to break either rule | 1,997 of 2,039 | 32 | 10 | 80 of 771 |

(Two Pokémon with two-turn fast moves in step cannot avoid one free turn, so it is counted against the best timing in
reach, not against zero.) `Learner(respect_timing=True)` against the current bot, mixed field, seed 3401
(`runs/respect_timing_1.out`): 50.3% ± 0.5 head to head, +0.4 ± 0.6 against the crowd: no clear gain; left off.
On the phone the other half matters: a charged-move tap before our own fast move has registered can lose that fast
move, so the live controller should tap only once the fast move has landed (task 13).

## How well we can predict the opponent (2026-10-20, the owner: "try very hard to predict the opponent")

`scripts/predict_bench.py` (`runs/predict_bench_1.out`): the opponent's decisions at every turn they could throw (fast
move, either charged move, switch) and every shield call, from 150 battles on the mixed field against each kind of
opponent and from the owner's 14 website games. Each style (the trained bot; the bot with shifted habits, 6 of them;
the human-like style, 6; PvPoke's AI) is asked what it would do in the copied position. Predictors: `bot` (they play
like us: what the engine assumes), `mix` (task 28's fixed style mix), `profile` (that mix reweighted by their shield
and bait rates: task 28's profile=1), `match` (reweighted by how likely each style made every decision so far in
the battle), `habit` (their own shares so far). Geometric-mean chance given to what they did / top guess right:

| throw, fast or switch | bot | mix | profile | match | habit |
|---|---|---|---|---|---|
| the bot (3,078) | 87% / 98% | 79 / 98 | 81 / 97 | 86 / 98 | 36 / 66 |
| the crowd (2,847) | 39 / 76 | 60 / 78 | 58 / 78 | 64 / 84 | 36 / 63 |
| human-like style (3,259) | 58 / 87 | 69 / 88 | 68 / 87 | 73 / 91 | 38 / 67 |
| PvPoke's AI (1,885) | 16 / 51 | 42 / 54 | 56 / 66 | 78 / 92 | 31 / 51 |
| the owner (249) | 18 / 55 | 29 / 56 | 27 / 57 | 27 / 57 | 34 / 59 |

| shield calls | bot | mix | profile | match | habit |
|---|---|---|---|---|---|
| the bot (723) | 91 / 98 | 82 / 97 | 84 / 98 | 87 / 98 | 43 / 43 |
| the crowd (567) | 38 / 69 | 54 / 69 | 54 / 69 | 56 / 75 | 45 / 51 |
| human-like style (644) | 60 / 84 | 71 / 85 | 72 / 85 | 72 / 87 | 43 / 43 |
| PvPoke's AI (310) | 9 / 22 | 22 / 22 | 25 / 22 | 38 / 25 | 58 / 93 |
| the owner (72) | 39 / 69 | 53 / 69 | 52 / 69 | 53 / 71 | 44 / 50 |

Matching every decision recognises a simulated opponent within the battle (close to the right model for each),
where profiling by shield and bait rates barely moves from the fixed mix: the calibrated rates of the bot, the
varied bot and the human-like style are nearly the same (data/opponent_styles.json), which is why task 28's profile
could not tell a copy of our engine from the crowd. A real person is predicted badly by every style (the owner:
about 27% per decision, against 87% for the bot predicting itself); their own running habits do best. Next: the
engine with `match` instead of `profile`, and a human style fitted to real decisions as games come in.

## The engine weighing opponent styles by every decision (2026-10-20): better against the crowd and PvPoke, level head to head

`Engine(opponents="mix", matching=True)`: at every turn the opponent could throw, and at every shield call of theirs,
each style is asked what it would have done in their place (in a battle imagined from what we can see: their unseen
Pokémon are drawn, not read), and its weight moves with how likely that made what they did (`scripts/predict_bench.py`
showed this recognises simulated opponents within a battle where task 28's shield-and-bait profile cannot). Against
the confirmed engine (4 imagined battles), mixed field, seed 3501 (`runs/matching_1.out`):

| | head to head, 2,000 pairings both ways | crowd, 2,000 (paired) | PvPoke's AI, 1,000 (paired) |
|---|---|---|---|
| the style mix, profiled (task 28) | 49.6% ± 1.3 | +2.9 ± 2.1 | +7.0 ± 2.5 |
| the style mix, matched | 49.0% ± 1.3 | +4.3 ± 2.1 | +9.2 ± 2.4 |

(Confirmed engine: crowd 70.8% ± 2.0, PvPoke 81.0% ± 2.4.) Matching gains more than profiling against both outside
opponents; head to head both stay level within the margin (the engine it plays is not one of the styles, so it is
never recognised exactly). The adoption rule asks for a head-to-head gain, so not adopted on this run; on a fresh seed
and the usual field it would be the owner's call whether level head to head with these outside gains is enough.

Also found on the way: PvPoke's AI failed after a form change (Morpeko's Aura Wheel changes id), and in a worker
the error (StopIteration) ended `engine_versus.py`'s result loop quietly, as if all jobs were done; both fixed.

## The bot's charged-move choices in the website games, and "readable baits" (2026-10-23, the owner): kept

`scripts/throw_choices.py`: of the bot's 84 throws in the website games with both moves affordable, none with no
shield left was the weaker move (except to knock out); into a shield it threw the cheaper move 18 times and the harder
47 (the mix of baits, sometimes a resisted move as the bait). 15 throws were the cheaper move into a shield before the
dearer one was affordable, which the defender's energy count gives away (Corviknight's Air Cutter into Melmetal at
44 energy, Iron Head at 50); today's rulebook and networks keep fast-moving in 8 of the 10 above 30% health, so
these come from the engine's search. Forbidding them in the search (`no_tell_bait=1`: the bot's own pick or another
fast move instead, unless waiting is unsafe), against the confirmed engine, mixed field, seed 3601
(`runs/tell_bait_1.out`): **47.7% ± 1.5 head to head**, −1.6 ± 1.8 against the crowd, −1.1 ± 2.0 against PvPoke's
AI. Worse: the early cheaper move pays in these battles as tempo (damage now, the next move sooner), not as a bait.
Left off.

## Reviewing website games: a truer graph, the full log, and marked mistakes (2026-10-28, the owner)

- **The graph** plots the learned evaluation (`runs/eval/eval.npz`) from the person's side. `scripts/eval_calibration.py`
  (`runs/eval_calibration.out`): the side it favours wins 74% of 3,611 simulated positions (65% in the first third,
  85% in the last) and 77% of 1,689 website positions, but it is too timid (where it says 70-80% that side wins 88%,
  20-30% wins 6-8%). Its log-odds stretched by 1.75 (fitted on 500 simulated battles) bring held-out log loss from
  0.524 to 0.479 and the buckets in line (80-100% → 91%); the website graph now uses the stretch.
- **The full log**: every move that lands is noted with its turn; the finish screen has a "Full log, with fast moves"
  list (runs of the same fast move as one line, "Thunder Shock x6, 6 damage").
- **Marked mistakes** (`pogo/review.py`, run in the browser after the game): the game is replayed exactly from its
  record (the person's choices, the bot's logged moves); every charged move thrown, switch, replacement, shield call,
  new matchup with the switch ready, and missed knock-out is played out for each choice (4 play-outs, 12 for those
  that look costly; the choice forced, then the bot on both sides, theirs with shifted habits, the same dice for every
  choice); the costliest are marked like chess.com: ?? blunder (25 points of win chance or more), ? mistake (15),
  ?! inaccuracy (8). On the owner's 10-18 game against Annihilape / Melmetal / Altaria it marks staying in with
  Melmetal against Annihilape at the start a blunder (17% against 75% for Jellicent), as the opening book says.

**How you could have won** (2026-10-28, the owner): after the decision review of a lost game, the decision whose best
different choice gave the best chance (at least 30%, and 15 points over what was done) is shown with one play-out in
which that choice goes on to win (`pogo.review.winning_line`; the bot on both sides after it), as its key events. On
the owner's 10-18 game: Jellicent at the start instead of staying in with Melmetal against Annihilape, 75% against 17%.

## Why the engine loses to the owner on the website (2026-10-28, the owner: "I've been beating the engine a lot")

- **Results against what the line-ups predicted.** 27 website games: the owner won 13; the line-up chances (bot
  against bot with the same teams) predicted 15.2. By chance band: below 0.4, 1 won of 0.8 predicted; 0.4-0.6, 6 of
  6.6; above 0.6, 6 of 7.9. The wins mostly follow the match-ups (on 10-28: 4 won of 4.3 predicted; two of those
  bot teams gave the owner 99% and 94%).
- **The bot's costly decisions in its 13 losses** (`scripts/losses.py --played`, `runs/bot_losses_web.out`; a
  decision is listed when another choice wins at least 30 points more in play-outs): 31 in 9 games. Staying in
  (fast move) where switching wins: 13, in about 8 episodes across 6 games (Shadow Altaria at 25% down to 8% against
  Altaria for five turns; Carbink at 40% against Jellicent). Shields: 5, three of them a shield on a Pokémon
  at about a third of its health where not shielding wins 83-90%. Annihilape (Shadow) threw Rage Fist at Altaria
  twice (once with no shield left; Ice Punch did 120 to a 121-HP Altaria): 96-100% against 12-21%. Hindsight
  flatters losses, so only repeated patterns count.
- **The Rage Fist throws come from the engine's search,** not the trained bot (both the rulebook and the trained
  bot pick Ice Punch there). Once all three of the person's Pokémon have been seen, the 32 imagined battles are
  identical (one distinct value per option at every late decision checked): the imagined opponent is the
  trained bot, nothing unseen is left to draw, so the search is one look-ahead. Each option is judged after
  `horizon` steps, at different moments: Rage Fist's line stopped as full-health Tinkaton came in against a 51-HP
  Altaria with Flamethrower ready (0.478); Ice Punch's ran on past Altaria's Flamethrower and faint (0.240).
  Varied imagined opponents were measured in task 28 (`opponents=mix`: +3.4 crowd, +5.6 PvPoke, 48.4% head to
  head on a fresh seed) and as `matching` (+4.3, +9.2, 49.0%): both gain against outside opponents and stay at
  or just under level against the engine itself, the one opponent a single bot-like look-ahead models exactly.

## Two charged moves of the same cost into a shield (2026-10-28, the owner): adopted

The owner's game of 10-28 14:14: Empoleon threw resisted Hydro Cannon (40 damage) at Jellicent over Drill Peck (46),
both 40 energy. The rulebook, with a shield up, throws the cheaper move as the bait, and with both the same cost took
the first listed, whatever it did; the trained bot copied it. 12 of the mixed field's 55 Pokémon have such a pair,
several with a sure stat change (Rage Fist, Drain Punch, Superpower, Wild Charge). New Planner option `even_cost`:
"first" (the old rule) or "best", the move that leaves us better off after the throw, shielded or not as the
opponent's shield record says (`_after_throw`, which counts a sure stat change even when shielded). Measured with
`scripts/even_cost_trial.py`, the trained bot with each against the other (`runs/even_cost_*.out`):

| Field, seed | Head to head | Teams with a same-cost Pokémon | Crowd | PvPoke's AI |
|---|---|---|---|---|
| mixed, 4501 | 50.2% ± 0.3 | 50.9% ± 0.3 | +0.3 ± 0.1 | +0.0 ± 0.1 |
| mixed, 4502 (fresh) | 50.6% ± 0.3 | 51.5% ± 0.3 | +0.2 ± 0.1 | −0.1 ± 0.1 |
| usual, 4503 | 50.6% ± 0.3 | 50.7% ± 0.4 | +0.2 ± 0.2 | +0.1 ± 0.1 |

The confirmed engine with `even_cost=best` (its own pick and its look-ahead's player for itself), against the
engine as it was, mixed field, seed 4511 (`runs/even_cost_engine.out`): 51.6% ± 1.7 head to head, +0.2 ± 0.9 crowd,
+0.4 ± 1.0 PvPoke. **Adopted: "best" is the default.** A small gain, as expected from a rule that only matters for
one Pokémon in five. (The Annihilape Rage Fist throws in the owner's games are a different cause: the engine's
search, above.)

Also fixed: games where the bot sends a Pokémon in after a faint and switches straight out of it on the same turn
did not replay for the website review (both were read as the replacement); 4 of 27 website games. All 27 replay now.

## The same-cost rule nested look-aheads (found 2026-10-31, fixed): a mistake in adopting it

Making `even_cost="best"` the default on 10-28 also changed `_rollout`, the quick player inside `_play_out`, which had
kept the default. So each same-cost throw inside a play-out started more play-outs (`_after_throw`), up to 8 levels deep
(Empoleon, Malamar, Charjabug). What was measured and adopted was the rule at the top level only, with "first" inside
rollouts; what shipped was not. Found by profiling the slowest decisions of task 35, whose 18-269 s worst times are CPU
time (`realtime.py` defaults to `process_time`), so not machine stalls. Fixed: `_rollout` sets `even_cost="first"`, which
is the configuration measured (`tests/test_engine_options.py` checks the depth is 1; it was 8). Unlimited search, 32
imagined battles, `opponents=mix,matching=1`, the same 69 battles: 99th percentile 1,211 ms to 477, slowest decision
12.5 s to 2.4. Everything from 16488d3's flip until this fix ran on the nested build: the website (published 10-28, not
yet republished) and all of task 35 (its comparisons are between settings on one build; `look-switch` replicates its
winner on the fixed one).

## After the fix: speed, `matching` again, and keeping the switch (2026-10-31, overnight on the Mac)

**Speed under the website's time limits** (`scripts/realtime_trial.py --timing 30 --workers 1 --seed 3553`, CPU clock, 32
imagined battles; `runs/look_timing_*.out`). The nesting cost the website real thinking: three times as many decisions
were cut short by the deadline. `matching` is no slower than the plain engine.

| build, settings | median ms | 99th | worst | cut short | no complete round |
|---|---|---|---|---|---|
| nested, plain | 220 | 1,292 | 2,024 | 30.4% | 0.5% |
| nested, mix + matching | 170 | 1,043 | 1,844 | 23.5% | 0.9% |
| fixed, plain | 180 | 475 | 670 | 11.4% | 0.0% |
| fixed, mix + matching | 152 | 447 | 584 | 7.8% | 0.0% |

Still unmeasured: the same in the browser (Pyodide), which is what the website runs.

**Keeping the switch** (the owner's item 10; `scripts/engine_versus.py --tag look-switch --field mixed --seed 3561`, 8
imagined battles, 1,000 pairings both ways, 1,000 crowd, 500 PvPoke; baseline crowd 72.9, PvPoke 82.7; `runs/look_switch.out`).
No version helps. With task 35's `switch_edge` 0.05 and 0.1, each combined with `stay_after_replace` (37-38% head to head on the nested
build), the costs run from nothing to very large; none gains.

| candidate | head to head | crowd | PvPoke |
|---|---|---|---|
| `stay_after_replace` | 48.4 ± 1.6 | +0.7 ± 1.4 | +0.7 ± 2.2 |
| `switch_edge=0.01` | 48.9 ± 1.6 | -0.1 ± 0.7 | +0.6 ± 0.9 |
| `switch_edge=0.02` | 49.3 ± 1.6 | +0.1 ± 1.1 | +1.0 ± 1.0 |
| mix + matching | 48.8 ± 1.8 | +2.5 ± 2.9 | +8.2 ± 3.3 |
| mix + matching + `stay_after_replace` | 48.9 ± 1.8 | +2.9 ± 2.9 | +8.5 ± 3.3 |

These are blanket versions: the same cost on a switch in every game. The owner's guidance is about linear games, and
what makes a game linear has not been defined or tested. It also fits the losses to the owner, where the bot's most
common error was staying in when a switch wins (13 of 31 flagged), not switching too much.

**`matching`, three measurements.** PvPoke's AI: +11.2 ± 3.6 (task 35 grid, 8 imagined, nested), +8.9 ± 2.1 (task 35 confirm,
32, nested), +8.2 ± 3.3 (above, 8, fixed): a real gain on all three. The crowd: +4.8 ± 2.9, +3.2 ± 1.9, +2.5 ± 2.9: probably
real and smaller. Head to head against the plain engine: 51.0 ± 1.8, 51.7 ± 1.2, 48.8 ± 1.8: about even. So it plays
better against opponents unlike itself, not better against itself. The usual field (`--tag look-matching-usual --field
standard --seed 3571`, 8 imagined, fixed; baseline crowd 69.3, PvPoke 80.5; `runs/look_matching_usual.out`): head to head
50.5 ± 1.8, crowd +4.7 ± 2.8, PvPoke +5.8 ± 3.2, so no loss there and a gain. That meets the adoption rule in simulation;
not measured: 32 imagined battles on the fixed build, the browser's speed, and real people.

The website got the rollout fix on 2026-11-01 (site commit b6fddc5; `matching` not switched on).

Task 35's section (merged 2026-11-03, below) had put its worst search times down to stalls of the machine; it is corrected
there: the clock is CPU time and the cause was the nesting.

## Benchmarks evaluated (2026-11-01, the owner: "much better benchmarking", and how to evaluate a benchmark)

Plan, judges and results are in `docs/benchmarking.md`; `python3 scripts/bench.py check` reruns them (`runs/bench/check.out`).
Battles catch gross damage best (crowd: 5 of 6 broken bots; ladder 10 of 10). Exact endgames (`pogo.endgame.action_values`, 318
frozen positions) need about twenty times fewer samples but catch only 2 of 6. Agreement with the owner fails as a strength
score: a bot that never switches beats the unbroken one on it. The reader's gain fails as built. **The engine's gain over the
trained bot falls with how far the opponent is from what it imagines: +17 against the trained bot, +4 against the crowd, -2
against PvPoke's AI (margins about ±6).** So head-to-head gains overstate what it gains against people. The owner's exam
(`scripts/exam_positions.py`, `scripts/exam_page/`, 40 positions) is published and not yet taken.

Release check built and passed on commit 4105bda (`scripts/release_check.py`; the site build now needs it). A small model of the
owner's decisions gets the top choice right 66% of the time on unseen games, against 62% for the trained bot and 54% for the
engine, and flattens after about 10 training games (`scripts/people_model.py`), so more of the owner's games do not help a model this
small; other players are untested.

The owner's exam, scored 2026-11-02 (`docs/benchmarking.md`): how often each plays the owner's answer on 36 positions chosen where versions
disagree: rulebook 67%, trained bot 58%, `matching` 47%, engine 36%. Where the engine overrides the trained bot the owner sides with the trained bot
11 to 3. The owner switches far less than the engine (2 against 7 of 26) and shields far more than the networks (6 against 1 of 7). The play-out judge's top
choice matches the owner no better than chance (42% against 38%), so the earlier "staying in when a switch wins" finding, which came from it, is not
supported. Website exam for friends: `exam.html`; `import_played.py --store` files their answers in `runs/exam/answers/` (not in git).

A second, stronger player (top 30 in the world several times) took the whole exam, 2026-11-02 (`docs/benchmarking.md`): rulebook 56%, trained
bot 58%, engine 56%, `matching` 44% (±16). After 26 answers the engine led at 65%; the last ten removed it. The two players give the same answer on
26 of 36. On those 26 the rulebook plays it 69%, the trained bot 65%, the engine 50%, `matching` 46%; where the engine overrides the trained bot
there, both players side with the trained bot 7 to 3. The engine's misses on them: 4 switches where both stay in, 3 unshielded hits both shield,
3 farms where both throw, 2 throws where both farm. The play-out judge matches the second player 31%. Sure answers repeat for both players
(5 of 5 pairs); answers given as leaning do not.

## Faster play-outs: exact caches for duels and the shield rule's play-outs (2026-11-02, Marco): about 2× faster, the same games

Profiling self-play at the website's settings (task 39's games, cProfile) put about 55% of the time in the play-outs of the
rest of the visible battle that `Planner.shield` runs for each option (`_play_out` with `_rollout` players; reached from the
trained bot's shield prompts and from `_doomed`, which asks its own shield advice while planning a throw), and about 20% in
one-on-one `duel`s for outlooks. Both use fixed dice (seed 0) and players that keep nothing between battles, so the result
depends only on the starting position, and inside the engine's imagined battles the same positions come up again and again:
86-90% of duels and 73-79% of play-outs were repeats. `pogo/agents.py` now caches both, keyed by every Pokémon's full state
(build, health, energy, stat stages), shields, switch waits and the Morpeko rule (which `scripts/check_pvpoke.py` switches
off), up to 50,000 entries each (about 85 MB when both are full); `PLAYOUT_CACHE = False` turns it off.

The same 6 self-play games (task 39's first-round seed, games 10-15, the website's settings with no clock), on Marco's PC
with task 39's job busy on 16 other threads: 14.0 CPU seconds a game before, 6.6 after (2.1×), and every logged move, winner
and turn count identical. A prototype on 7 other games gave 2.1× and 3.0×. `tests/test_playout_cache.py` plays the same games
with and without the cache for the trained bot, the rulebook and the engine, and checks that a hit equals a fresh play-out and
that the Morpeko rule and the size limit hold. 266 tests pass; PvPoke 108 of 108.

On the website the engine's searches get about twice as fast, so fewer are cut short by the time limits: live play changes
(more imagined battles finish in time), so `scripts/release_check.py` has to pass again before a build. It was not run here
(it calls `nice`, which Windows does not have). Not measured: speed and memory in the browser.

**Merged and published 2026-11-03 (the owner's yes).** The caches are capped at 15,000 entries each (about 25 MB, for phones; the
size changes only the speed). Release check on the owner's Mac, commit b8e7318 (`runs/bench/release.json`): passed; searches
median **66 ms** (was 183), 99th percentile **245 ms** (was 477), **0% cut short** (was 11.3%), no fallbacks; crowd 69.0% ± 6.4
against the trained bot's 66.5% ± 6.5. The website build ran a game against the engine in the browser without errors (site
commit 31ec8c4). Browser speed and memory are still not measured.

**2026-11-03, the owner's yes:** the website's decision review now says it is the simulator's opinion, which two strong players' exam
answers do not support (site commit a5d78bb; built with `--unchecked`, a caption change only, after the release check above).
**A higher bar for the engine's switches, screened on the exam** (`scripts/exam_variants.py`, `docs/benchmarking.md`): `switch_edge=0.1`
changes 6 of 35 picks and lifts agreement where both players agree from 48% to 60% (12 to 15 of 25); 0.02 and 0.05 change almost
nothing, `stay_after_replace` nothing. Against bots keep-the-switch settings have lost (task 35; 0.01–0.02 on the fixed code).
Not adopted: it goes into exam 2 as a version, for fresh positions.
**2026-11-04, the owner's request:** the website offers ready-made teams (the owner's, Quagsire / shadow Sableye / shadow Corviknight,
Jellicent / Clodsire with Araquanid or Mandibuzz, the top three of the list), and the bot's team now defaults to a top team and the speed
to game speed. Release check passed (commit 299a514, which includes the robust-choice merge): median 67 ms, 99th percentile 253 ms, 0% cut
short, crowd 69.0% ± 6.4, the same as before.
**2026-11-04, two website bugs the owner hit:** (1) the end-of-battle box was fixed to the screen without scrolling, so once the decision
review and "how you could have won" made it taller than the screen, Play again / Change teams were out of reach (`scripts/play/index.html`:
the overlay scrolls). (2) A shield or replace prompt rewinds the step to a snapshot of the bot, and `RealTime.clone()` starts with no
search rows, so every website record before this kept only the searches after the person's last prompt (1–8 per game, against ~17 when
the same game is replayed on the Mac): the engine searched as usual, the record lost them (`play_api.step` keeps them now; test in
`tests/test_game_evaluators.py`). The browser's search times in older records are therefore a partial sample. Built with `--unchecked`:
neither change touches a decision or its timing.
**2026-11-04, why the engine kept Tinkaton in against the owner's Quagsire** (website game, owner's question): the swap question is
asked only when a matchup starts, and the website network has no mid-matchup swap head, so later swaps are the rulebook's. At the
lead it rated stay 54%, Florges 37%, Rillaboom 38%. Both real teams known, trained bot on both sides, 300 games each: Florges 77% ± 5,
stay 27% ± 5, Rillaboom 21% ± 5. The engine with the owner's real back line: horizon 20 still says stay (56%), play-outs to the end say
Florges (80%); with guessed back lines it says stay either way. Asked afresh at 3:40 (Tinkaton 50 HP): Florges 60%, Rillaboom 62%,
stay 46%. Task 43 lets the engine search mid-matchup swaps.

## Training the engine on its own games (task 39, 2026-11-02, Marco): built and timed

`scripts/engine_loop.py` does the brief. Each round plays E_{r-1} against itself on the mixed field (the website's settings: 32
imagined battles, horizon 20, no clock; a fresh evaluation cache for each player and for each side's position recorder in every
game), keeping every decision of both sides as the trained bot sees it (its inputs and legal options, its pick, the engine's pick,
who won) and both sides' positions at 5% of turns. It then fits a new eval on the round's positions as task 31 does (64 and 32
hidden units, 30 epochs, from scratch) and refits each head of q from the previous round's: the chosen option's output to who won
(log loss, as `QNet.fit`) plus 0.3 × cross-entropy toward the engine's pick over the head's outputs divided by 0.02. Throw options
are read as the bot reads them: holding is worth the best of its three hold lengths. The fit settings are `QNet.fit`'s own (40
epochs, batches of 256, rate 0.002, decay 0.0001), chosen before any data. A tenth of the games are held back; on them the script
prints the fit (log loss of the chosen option) and the agreement (the bot, with its margin over the rulebook's advice, plays the
engine's pick), new against old. Each round is then measured against E_0 by `scripts/engine_versus.py` (new key `q=`, a path to a
q.npz) on the same battles every round (seed 3902, mixed field): 1,500 pairings both ways, 1,500 crowd, 750 PvPoke. `--confirm`
plays the best round again on seed 3903 (2,000 / 2,000 / 1,000). Games are saved in parts as they finish, and every stage resumes.
It runs only while Marco says: while `runs/engine-loop/PAUSE` exists, workers finish what they are on and wait (also in
`engine_versus.py`, `--pause-file`).

Two traps, both handled in the recorder: the trained bot's decision log (`Learner.log`) also switches on mid-matchup swap
decisions when its q has no head for them, so the recorder sets it only during each decision; and `Planner._doomed` asks the
player's own shield advice in the middle of a throw decision, which is not a decision of the game and is not recorded. A test
checks that a recorded game is, move for move, the game an unrecorded engine plays.

Timing (`python3 scripts/engine_loop.py --run engine-loop-timing --timing 50 --workers 3`, `runs/engine-loop-timing.out`, Marco's
PC, Ryzen 9 9950X3D): **15.9 core-seconds a game** (median 16.1, 90th percentile 22.6, longest 31.4); 356 turns and 54 decisions a
game; the engine overrode the trained bot at 12.6% of decisions. That is under 40, so 10,000 games a round. The script's rough
total for three rounds, their measuring and the confirmation is about 224 core-hours (self-play 133, measuring 55, E_0's own
battles 5, confirmation 31), below the brief's 300-350. The fits printed in that run (45 games to fit on) only show that the
pipeline works.

**Round 1, from Marco's report (2026-11-03):** 10,000 games; against E_0 48.6% ± 1.5 head to head,
crowd −0.7 ± 2.6, PvPoke −1.6 ± 2.9: no gain. Round 2 is paused at about game 3,900. The scripts were merged into `main` while
paused (the owner's yes); Marco's run uses its own checkout.

Round 1's files (Marco, 2026-11-03): `runs/engine-loop/round_1/q.npz` and `eval.npz` (the round's networks), `fit.json`,
`runs/engine-loop/rounds.json` (the round's fit and measurement) and the run's log `runs/engine-loop.out`. Self-play took 18.6
core-seconds a game (16 workers on the PC, before the play-out caches), the whole round 297 minutes. On the held-back tenth of
the games the new q predicts who won a little better than the old one on every head (log loss of the chosen option: throw 0.497
against 0.505, swap 0.555 against 0.568, shield 0.563 against 0.582, replace 0.528 against 0.542) but plays the engine's pick
less often (throw 80.9% against 85.0%, swap 80.6% against 83.9%, replace 73.4% against 75.9%), and where the engine overrode
the trained bot (throws, swaps and replacements; no shield calls) it plays the engine's pick only 3–10% of the time. The engine overrode at 12.8% of the round's decisions
(71,056 of 554,063). Measured searches were slower with the round's networks: median 344 ms against 250 ms for E_0 in the same run.

**Round 2 (Marco, 2026-11-03): worse head to head; by the owner's rule, no round 3 and no confirmation. Task 39 ends here.**
10,000 games from round 1's networks (seed 390102), in three stretches: games 0-3,909 on the old code (20.9 core-seconds a
game, 16 workers), 3,910-6,299 with the play-out caches from `main` (7.9, 16 workers), 6,300-9,999 at 32 workers on the 16-core
PC (9.1; two threads a core inflate CPU time a game). The caches leave the games as they were; the pauses and the worker count
change nothing either. Self-play took 37 core-hours (round 1: 52). On the held-back tenth the new networks are no better than
round 1's: eval log loss 0.638 against 0.634; q's fit to who won throw 0.4882 against 0.4883, swap 0.545 against 0.547, shield
0.546 against 0.542, replace 0.521 against 0.525; the engine's pick played throw 84.0% against 84.4%, swap 81.8% against 84.1%,
shield 98.3% against 100%, replace 74.7% against 74.9%, and where the engine overrode the trained bot (13.5% of the round's
570,000 decisions) 0-3%. Against E_0 on the same battles as round 1 (seed 3902): **head to head 46.9% ± 1.5**, below 50%
beyond the margin; crowd 73.0% against 73.8%, −0.8 ± 2.5; PvPoke's AI 82.7% against 84.7%, −1.9 ± 3.0. Searches with the
caches: median 141 ms, 99th percentile 719, worst 1,438 (32 workers; E_0's 250 ms is from round 1 on the old code, so the two
are not comparable). The owner's rule (2026-11-03) was a round 3 only if round 2 beat E_0 by more than its margin; it lost. So
in two rounds the trained bot did not take up what the engine finds by search: with this loss and 10,000 games a round it
learns to predict who won about as well and copies almost none of the overrides, and the engine built on it plays no better
(round 1) and then worse (round 2). Files: `runs/engine-loop/round_2/q.npz`, `eval.npz`, `fit.json`, `rounds.json` (both
rounds; round 2's `minutes` covers only the last stretch) and the log `runs/engine-loop.out`. Not scored on the exam here: the
players' answers are not in the repo.

## Fixing the engine's look-ahead (task 35, 2026-10-29/30): varied imagined opponents help; keeping the switch does not

Defaults and the website are unchanged; the owner decides on adoption after checking the search times in the browser.
Merged 2026-11-03 as a record (the owner's yes). Every run here predates the fix of the same-cost rule's nesting (2026-10-31,
above), so the search times below are the nesting's, and the scores are of the nested build.

**Grid, mixed field** (`engine_versus.py --tag look-grid --field mixed --seed 3551 --pairings 1000 --crowd 1000 --pvpoke 500
--baseline "samples=8"` with the eight candidates from the task 35 run sheet, `runs/look_grid.out`; started on 6 workers,
interrupted by hand and resumed by tag on 2). Baseline: 8 imagined battles, 72.0% ± 2.8 against
the crowd and 80.9% ± 3.4 against PvPoke's AI. Differences are paired, in points:

| Setting (all with samples=8) | Head to head | Crowd | PvPoke | Search ms, median / 99th / worst |
|---|---|---|---|---|
| judge=turn, horizon=40 | 50.2% ± 1.8 | +0.9 ± 2.9 | +4.2 ± 3.5 | 36 / 630 / 18,041 |
| judge=turn, horizon=80 | 49.4% ± 1.8 | +0.3 ± 2.8 | +1.3 ± 3.4 | 56 / 1,012 / 18,362 |
| judge=end | 52.2% ± 1.9 | −2.0 ± 3.5 | −5.1 ± 4.7 | 79 / 1,631 / 18,614 |
| **opponents=mix, matching=1** | **51.0% ± 1.8** | **+4.8 ± 2.9** | **+11.2 ± 3.6** | 42 / 708 / 23,227 |
| opponents=mix, matching=1, judge=end | 51.7% ± 1.9 | +1.7 ± 3.3 | +7.8 ± 4.0 | 65 / 1,374 / 23,366 |
| switch_edge=0.05, stay_after_replace=1 | 37.9% ± 2.0 | −10.8 ± 3.3 | −3.5 ± 3.6 | 47 / 679 / 18,342 |
| switch_edge=0.1, stay_after_replace=1 | 36.9% ± 2.0 | −11.7 ± 3.4 | −4.9 ± 3.8 | 61 / 1,018 / 35,553 |
| all of mix, judge=end, switch_edge=0.05, stay_after_replace=1 | 41.1% ± 2.0 | −6.5 ± 3.6 | +4.6 ± 4.2 | 81 / 1,793 / 35,558 |

Varied imagined opponents are the clear best by the run sheet's rule (largest crowd and PvPoke gain, head to head not
below 50%); no other candidate is close, so only it was confirmed. Judging every look at the same turn changes little;
playing it to the end costs time and does not help. Keeping the switch (`switch_edge`, `stay_after_replace`) loses
heavily head to head and against the crowd: in simulation, the swaps the search finds are worth making.

**Confirmed at the live 32 imagined battles on the fresh seed 3552** (`engine_versus.py --tag look-confirm --field mixed
--seed 3552 --workers 18 --pairings 2000 --crowd 2000 --pvpoke 1000 --baseline "samples=32" --candidates
"samples=32,opponents=mix,matching=1"`, `runs/look_confirm.out`): **head to head 51.7% ± 1.2; against the crowd 76.3%
against 73.1%, +3.2 ± 1.9; against PvPoke's AI 92.8% against 83.9%, +8.9 ± 2.1.** Better against both fields beyond the
margin and better head to head.

**Search time is not settled.** Confirm run, per searched decision: median 271 ms, 99th percentile 4,157, worst 269,149
(18 workers on 6 performance and 12 efficiency cores). Task 27's plain 32 on 7 workers was 240 / 885 / 2,132. The medians
are close, but the tails are not comparable: every grid candidate, including ones that only change the judging, has a worst
of 18–36 s. (Corrected 2026-11-03: these were first put down to stalls of the machine, but the clock is CPU time; the cause
was the same-cost rule nesting look-aheads, fixed 2026-10-31.) The live budget is 300–2,300 ms a decision, so
`samples=32,opponents=mix,matching=1` needs a clean timing (one worker, `realtime_trial.py --timing`) and the browser check
before it can be adopted. Since then the exam (`docs/benchmarking.md`): where the two players agree, `matching` plays their
answer least often of the four versions (46%), so it stays off.

## Robust choice across the opponent styles (2026-11-03, Marco): no gain at 8 imagined battles; playing for the worst style loses

A best response to one imagined opponent is only right against that opponent (`docs/benchmarking.md`: the engine's gain falls
from +17 against the trained bot to -2 against PvPoke's AI), and a probe of 200 `matching` searches found the styles disagreeing
on the best option 36% of the time. `Engine(robust=p)` (branch `robust-choice`, needs `opponents="mix"`) sends the imagined
opponents round the styles in turn so each style judges every option with looks of its own, then scores an option at
(1 - p) x the styles' weighted mean + p x its worst style; `engine_versus.py` reads `robust=`. Screen on the PC, 16 workers,
27 minutes: `--field mixed --seed 4601`, samples=8, 1,000 pairings both ways, 1,000 crowd, 500 PvPoke, 250 reader pairs,
baseline the plain engine at samples=8 (crowd 71.9% ± 2.8, PvPoke 84.6% ± 3.2, reader 51.3% ± 3.8).

| candidate (all samples=8) | head to head | crowd | PvPoke's AI | reader |
|---|---|---|---|---|
| `opponents=mix,matching=1` (control) | 50.3% ± 1.7 | +3.7 ± 3.0 | +9.0 ± 3.2 | +2.1 ± 4.6 |
| control + `robust=0.5` | 50.8% ± 1.8 | +3.9 ± 2.9 | +7.1 ± 3.2 | +3.1 ± 4.9 |
| control + `robust=1` | 47.2% ± 1.8 | +1.8 ± 3.1 | +2.0 ± 3.4 | +0.7 ± 4.8 |

Playing for the worst style loses: it is beaten by the plain engine head to head and gives up most of `matching`'s gain against
PvPoke's AI and the crowd. `robust=0.5` is the control within the margins on every judge (0.2 to 1.9 points apart). With 8 looks
over 4 styles each style's mean rests on 2 play-outs, so the worst of them is mostly noise, and the gain against PvPoke's AI comes
from `matching` telling the styles apart, which the worst case throws away. Not taken to 32 imagined battles: the adoption rule
wants a gain on the mixed field first and there is none. A `robust=0` candidate meant to separate the per-style looks from the
worst-case weight came out identical to the control because the code took 0 as off; fixed afterwards (`None` is off), not rerun.
The control repeats task 35 at 8 imagined battles (its confirm at 32: crowd +3.2 ± 1.9, PvPoke +8.9 ± 2.1). Search time with
`robust` is the control's (median 31 ms, 99th percentile 141-156 on the PC). Printout `runs/robust_screen.out`; the per-battle file `runs/engine_versus/robust-screen.json` is on Marco's PC.
Merged 2026-11-03 as a record (the owner's yes); no default changes. Next: screen `robust=0.5` on the exam, where people play
less like the imagined styles than bots do.

## Task 41: separate shield-head controls (2026-11-04, Marco): **no gain against bots; more shielding loses**

`Learner` now accepts a separate `shield_margin` (defaulting to its existing margin) and `shield_toward=1`
(the learned head may add a shield but cannot overrule a rulebook shield), passed through the engine's own calls;
both players inside imagined battles keep their default settings. `bench.py`, `engine_versus.py` and
`exam_variants.py` accept the keys, and `engine_versus.py` saves and prints actual shields per shield prompt for
candidates and baseline.

**Judge 1, exact endgames** (`runs/task41_screen.out`, seed 4101): lower points lost is better.
Fixture correction: `runs/bench/endgame-1.jsonl.gz` has 318 positions, **48 shield calls, 6 from real games**;
22 is the total number of real-game positions, not real-game shield calls. **37 of the 48 shield calls are on
our last Pokémon** (3 of the 6 real-game calls): counted by loading each shield row with `bench.restore`, backed
by `GameData`, and checking `battle.views[row["side"]].me.left() == 1`, exactly the condition in `Learner.shield`.
Those calls go to the rulebook whatever these settings, leaving only 11 calls where the head can differ;
judge 1 can barely separate the settings.

| Setting (all `samples=32`) | Total points lost | Shield-call points lost |
|---|---|---|
| Website engine | 5.24 ± 2.26 | 3.12 |
| `shield_margin=0.05` | 5.24 ± 2.26 | 3.12 |
| `shield_margin=0.1` | 5.56 ± 2.28 | 5.21 |
| `shield_margin=1` | 5.56 ± 2.28 | 5.21 |
| `shield_toward=1` | 5.24 ± 2.26 | 3.12 |

**Judge 2, mixed bot fields** (`runs/task41_screen.out`, seed 4101): 1,500 pairings both ways,
1,500 crowd battles and 750 PvPoke battles per build, against the website engine at `samples=32`, without
website time limits. Scores are win shares; margins are 95%; parentheses give the paired difference from
the baseline in points. Shield counts include only actual prompts with a shield available, not imagined battles;
the baseline's head-to-head count pools all candidate matchups.

| Setting (all `samples=32`) | Head to head | Crowd score (Δ points) | PvPoke score (Δ points) | Head-to-head shields / prompts | Crowd shields / prompts | PvPoke shields / prompts |
|---|---|---|---|---|---|---|
| Website engine | — | 74.3% ± 2.2 | 83.9% ± 2.6 | 22848/59900 (38.1%) | 2779/7713 (36.0%) | 1298/3583 (36.2%) |
| `shield_margin=0.05` | 49.9% ± 1.4 | 74.2% ± 2.2 (-0.0 ± 1.5) | 84.9% ± 2.5 (+1.0 ± 1.5) | 5732/14606 (39.2%) | 2790/7446 (37.5%) | 1303/3484 (37.4%) |
| `shield_margin=0.1` | 48.0% ± 1.5 | 72.2% ± 2.3 (-2.1 ± 1.7) | 82.8% ± 2.7 (-1.1 ± 2.0) | 5747/13859 (41.5%) | 2804/7040 (39.8%) | 1324/3334 (39.7%) |
| `shield_margin=1` | 47.0% ± 1.5 | 70.4% ± 2.3 (-3.9 ± 1.9) | 82.1% ± 2.7 (-1.8 ± 2.1) | 5744/13340 (43.1%) | 2783/6885 (40.4%) | 1319/3273 (40.3%) |
| `shield_toward=1` | 46.7% ± 1.5 | 71.4% ± 2.3 (-2.9 ± 1.7) | 82.7% ± 2.7 (-1.2 ± 1.9) | 5846/12904 (45.3%) | 2855/6682 (42.7%) | 1349/3191 (42.3%) |

Baseline head-to-head shields / prompts against each candidate in row order:
5712/15084 (37.9%); 5706/14989 (38.1%); 5710/14923 (38.3%); 5720/14904 (38.4%).

**Confirmation, fresh seed 4141** (`runs/task41_confirm.out`): `shield_margin=0.05`, the best setting on
judges 1–2, on 2,000 pairings both ways, 2,000 crowd and 1,000 PvPoke. Head to head **49.5% ± 1.2**;
crowd **71.0% ± 2.0** against **71.7% ± 2.0**, **−0.8 ± 1.2 points**; PvPoke **82.4% ± 2.4** against
**83.5% ± 2.3**, **−1.1 ± 1.4 points**. Shields / prompts, candidate against baseline: head to head
7619/19537 (39.0%) against 7606/20126 (37.8%); crowd 3712/9856 (37.7%) against 3714/10223 (36.3%);
PvPoke 1773/4732 (37.5%) against 1768/4897 (36.1%).

Against bots no setting helps. Shielding more often loses: `shield_toward=1` and `shield_margin` 0.1 and 1
lose beyond the margin both head to head and against the crowd. `shield_margin=0.05` equals the website
engine within the margins, including on the fresh seed. **Defaults unchanged. The exam on Luke's Mac decides**,
since people bait in ways bots do not; score all the candidates with `scripts/exam_variants.py` before deciding.
The exam has not been run here.

**Commands as run** (`runs/task41-screen.cmd`, then `runs/task41-confirm.cmd`):

```cmd
cd /d "C:\Users\marco\Developer\pokemon_go-task41" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\bench.py score "samples=32" "samples=32,shield_margin=0.05" "samples=32,shield_margin=0.1" "samples=32,shield_margin=1" "samples=32,shield_toward=1" --rulers endgame --workers 32 --seed 4101 --label task41-screen >> runs\task41_screen.out 2>&1 && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\engine_versus.py --field mixed --pairings 1500 --crowd 1500 --pvpoke 750 --workers 32 --seed 4101 --tag task41-screen --baseline "samples=32" --candidates "samples=32,shield_margin=0.05" "samples=32,shield_margin=0.1" "samples=32,shield_margin=1" "samples=32,shield_toward=1" >> runs\task41_screen.out 2>&1
```

```cmd
cd /d "C:\Users\marco\Developer\pokemon_go-task41" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\engine_versus.py --field mixed --pairings 2000 --crowd 2000 --pvpoke 1000 --workers 32 --seed 4141 --tag task41-confirm --baseline "samples=32" --candidates "samples=32,shield_margin=0.05" >> runs\task41_confirm.out 2>&1
```

**Time and cost, Marco's PC, 2026-11-04:** Ryzen 9 9950X3D, 16 physical cores / 32 hardware threads,
32 workers, one NumPy thread per worker. Screen 5:58–7:16 am: about 78 minutes including about a minute for
bench; confirmation 7:19–7:50 am: about 31 minutes (the log's final progress line says 32 minutes).
From Marco's wall times, screen ≈41.6 worker-thread-hours / 20.8 physical-core-hours; confirmation ≈16.5 / 8.3;
total **≈58.1 thread-hours, or 29.1 physical-core-hours**. These are elapsed time × workers or physical cores,
not measured summed CPU time. The full suite passes on Marco's PC: 287 tests, 7 skipped; PvPoke 108 of 108.

## Mid-matchup swap search (task 43, 2026-11-04, Marco): **no gain against bots; on the exam next**

`Engine(mid_swap_search=...)`, off by default, reopens the swap question in an already judged matchup when switching is legal,
through three gates: `ready` when they are at most two fast moves from their cheapest charged move (including one already ready),
`hit` once after their charged move lands on us, and `both` for either. It changes only the engine's own decisions; the imagined
players keep their defaults.

**Screen, mixed field** (`runs/task43_screen.out`, seed 4301): website settings, 32 imagined battles, 1,500 head-to-head
pairings both ways, 1,500 crowd battles and 750 PvPoke battles. All margins are 95%; differences are paired points on the
baseline, as printed, not differences of the rounded scores. In the tables, `+ edge` means `switch_edge=0.05`.

| Gate (all samples=32) | Head to head | Crowd | Crowd points on baseline | PvPoke's AI | PvPoke points on baseline |
|---|---|---|---|---|---|
| website engine (baseline) | — | 73.9% ± 2.2 | — | 83.9% ± 2.6 | — |
| `ready` | 45.3% ± 1.5 | 66.4% ± 2.4 | -7.5 ± 2.6 | 81.4% ± 2.8 | -2.5 ± 3.2 |
| `hit` | 49.6% ± 1.4 | 72.1% ± 2.3 | -1.8 ± 1.9 | 83.5% ± 2.6 | -0.3 ± 2.5 |
| `both` | 44.9% ± 1.5 | 67.2% ± 2.4 | -6.7 ± 2.6 | 81.0% ± 2.8 | -2.9 ± 3.3 |
| `ready` + edge | 41.1% ± 1.6 | 59.7% ± 2.5 | -14.1 ± 3.0 | 81.2% ± 2.8 | -2.7 ± 3.3 |
| `hit` + edge | 38.7% ± 1.6 | 60.3% ± 2.5 | -13.5 ± 2.8 | 79.9% ± 2.9 | -3.9 ± 3.1 |
| `both` + edge | 42.4% ± 1.6 | 60.4% ± 2.5 | -13.5 ± 3.0 | 81.2% ± 2.8 | -2.7 ± 3.3 |

**Mid-matchup activity in the screen.** Each cell is swaps / searches per battle, as printed. The swap counter counts
voluntary switches after turn zero, excluding replacements; the search counter counts the `mid_swap` head. The baseline's
head-to-head activity differs with the candidate it faces; the crowd and PvPoke baseline battles are shared.

| Gate | Head to head, candidate | Head to head, baseline | Crowd | PvPoke's AI |
|---|---|---|---|---|
| website engine (baseline) | — | — | 1.701 / 0.000 | 1.195 / 0.000 |
| `ready` | 2.578 / 4.095 | 2.491 / 0.000 | 2.490 / 5.672 | 2.159 / 7.973 |
| `hit` | 2.205 / 1.072 | 2.188 / 0.000 | 1.988 / 1.485 | 1.553 / 2.052 |
| `both` | 2.589 / 4.319 | 2.501 / 0.000 | 2.503 / 6.136 | 2.193 / 8.655 |
| `ready` + edge | 1.891 / 10.738 | 2.334 / 0.000 | 1.723 / 12.491 | 1.531 / 13.092 |
| `hit` + edge | 1.171 / 2.252 | 1.901 / 0.000 | 1.061 / 2.589 | 1.015 / 2.820 |
| `both` + edge | 1.931 / 11.462 | 2.353 / 0.000 | 1.745 / 13.463 | 1.489 / 14.708 |

**Confirmation on fresh seed 4343** (`runs/task43_confirm.out`): `hit` was the best of the screen and the only candidate
with no loss beyond the margin on any field. Rechecked on the mixed field with 2,000 pairings both ways, 2,000 crowd and
1,000 PvPoke battles, it loses against the crowd beyond the margin (-2.1 ± 1.6); head to head includes 50% within its
margin, and the PvPoke gain includes zero. It fails the brief's no-loss requirement.

| Setting (samples=32) | Head to head | Crowd | Crowd points on baseline | PvPoke's AI | PvPoke points on baseline |
|---|---|---|---|---|---|
| website engine (baseline) | — | 74.2% ± 1.9 | — | 83.9% ± 2.3 | — |
| `mid_swap_search=hit` | 48.9% ± 1.2 | 72.1% ± 2.0 | -2.1 ± 1.6 | 85.2% ± 2.2 | +1.4 ± 2.0 |

**Live timing, immediately after confirmation** (`runs/task43_timing.out`, `runs/task43-timing.json`,
`runs/task43-timing-baseline.json`): `realtime_trial.py --timing 30 --workers 1 --seed 3553`, each setting against the crowd
under live deadlines. The clock is `cpu`, as printed. `hit` passes the brief's timing limits: p99 below 800 ms and fewer
than 20% cut short; this is the PC measurement, not a browser timing.

| Setting (samples=32) | Searched decisions | Median ms | 99th ms | Worst ms | Cut short | No complete round |
|---|---|---|---|---|---|---|
| website engine | 822 | 94 | 312 | 391 | 1.2% | 0.0% |
| `mid_swap_search=hit` | 838 | 109 | 385 | 406 | 2.5% | 0.0% |

**Cost, Marco's PC, Ryzen 9 9950X3D (16 physical cores / 32 threads).** Both strength runs used 32 workers, one NumPy
thread each. The screen's logged elapsed time is 8,999.9 seconds: **80.0 thread-hours / 40.0 physical-core-hours**;
confirmation is 2,001.3 seconds: **17.8 thread-hours / 8.9 physical-core-hours**. Together: **97.8 thread-hours /
48.9 physical-core-hours**. These are elapsed time × 32 threads or × 16 physical cores, divided by 3,600, not measured CPU
utilisation. The timing
runs do not record elapsed time, so their cost is not included.

**Commands as run** (Windows `cmd`; `runs/task43-screen.cmd`, then `runs/task43-confirm.cmd`; the latter chains the
confirmation and both timing runs):

```cmd
cd /d C:\Users\marco\Developer\pokemon_go-task43 && set "OMP_NUM_THREADS=1" && C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe -X utf8 -u scripts\engine_versus.py --field mixed --pairings 1500 --crowd 1500 --pvpoke 750 --workers 32 --seed 4301 --tag task43-screen --baseline "samples=32" --candidates "samples=32,mid_swap_search=ready" "samples=32,mid_swap_search=hit" "samples=32,mid_swap_search=both" "samples=32,mid_swap_search=ready,switch_edge=0.05" "samples=32,mid_swap_search=hit,switch_edge=0.05" "samples=32,mid_swap_search=both,switch_edge=0.05" >> runs\task43_screen.out 2>&1
cd /d "C:\Users\marco\Developer\pokemon_go-task43" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\engine_versus.py --field mixed --pairings 2000 --crowd 2000 --pvpoke 1000 --workers 32 --seed 4343 --tag task43-confirm --baseline "samples=32" --candidates "samples=32,mid_swap_search=hit" >> runs\task43_confirm.out 2>&1 && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\realtime_trial.py --timing 30 --workers 1 --seed 3553 --settings "samples=32,mid_swap_search=hit" --save runs\task43-timing.json >> runs\task43_timing.out 2>&1 && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\realtime_trial.py --timing 30 --workers 1 --seed 3553 --settings "samples=32" --save runs\task43-timing-baseline.json >> runs\task43_timing.out 2>&1
```

Against bots no gate helps. Of the plain gates, `ready` (searching when they are about to throw) loses most against the
crowd; `both` is slightly worse head to head. Adding `switch_edge=0.05` makes every gate much worse head to head and against
the crowd, as task 35 found for keep-the-switch settings. Why `ready` loses this much was not diagnosed here. Whether the
20-turn look-ahead undervalues a swap into a charged move, for example, is an open question, not a finding of this run;
the Tinkaton diagnosis above showed horizon 20 and play-outs to the end disagreeing with the real back line known.
Defaults are unchanged. The exam on Luke's Mac decides: score all six candidates with `scripts/exam_variants.py`;
the private answers are not in this checkout, so no exam result is claimed here.

Tasks 41 and 43 merged to `main` 2026-11-05 as records (the owner's yes); no default changes. `engine_versus.py` now has one counter, `Counted`, for shield prompts and mid-matchup swaps; per-battle files keep both under `activity` (`counting: per-battle-v2`), so files from either branch need a new tag.

**Exam screen of tasks 41 and 43, 2026-11-05** (`scripts/exam_variants.py` on the owner's Mac, both players' answers, 35
positions, about 3 minutes; the printout stays with the private answers in `runs/exam/`). Picks matching the owner / the
second player / where both agree (25), against the website engine's 12 / 19 / 12:

| Setting | Picks changed | Owner | Second player | Both agree |
|---|---|---|---|---|
| `shield_margin=0.05` | 3 | **15** | **20** | **14** |
| `shield_margin=0.1`, `shield_margin=1`, `shield_toward=1` (each) | 5 | 15 | 18 | 13 |
| `mid_swap_search=ready` (also with `switch_edge=0.05`) | 3 (5) | 10 | 17 | 10 |
| `mid_swap_search=hit` (also with `switch_edge=0.05`) | 1 (3) | 13 | 19 | 12 |
| `mid_swap_search=both` (also with `switch_edge=0.05`) | 2 (4) | 11 | 18 | 11 |

`shield_margin=0.05` is the only setting better for both players: its 3 changed picks all match the owner, and it tied the
website engine against bots on the fresh seed. The larger shield settings help the owner but cost the second player one pick, and
lost against bots. No swap gate helps; `ready`, which lost most against bots, also loses most here. A screen only (few positions,
chosen where versions disagree): nothing adopted. `shield_margin=0.05` goes into exam 2 as a version, for fresh positions.

## Teams from the top 300, not only PvPoke's top 50 (2026-11-04, the owner's request; `scripts/wide_teams.py`)

The owner: good teams often use Pokémon ranked 100-300. One run, about 30 minutes on the owner's Mac with 3 workers:
`python3 scripts/wide_teams.py --pool 300 --shortlist 300 --battles 400 --finalists 20 --finals 2000` (`runs/wide-teams/run.out`,
`result.json`; the one-on-one table `runs/wide-teams/matchups.json`, 2 MB, is not in git and rebuilds in 26 s). 303 Pokémon, all
4,559,881 legal teams quick-scored against the mixed field's weights; the best 300 played 400 battles each against the mixed
field, both sides the trained bot reading the wide one-on-one table; 20 finalists then 2,000 fresh battles per lead.
**Every finalist has Mimikyu** (best: shadow Hydreigon / Mimikyu / Stunfisk 69.1% ± 2.0). Not to be trusted yet: Mimikyu is a
form-changer and no network was trained with form-changers, so the bots on both sides probably spend big moves into its Disguise.
**Without form-changers** (`scripts/wide_teams_noforms.py`, the 15 best shortlisted, 1,000 fresh battles per lead, seed 2,
`runs/wide-teams/noforms.out`): shadow Charjabug (#48) / Carbink (#47) / shadow Marowak (#82) **58.9% ± 3.0**; the owner's
Quagsire / shadow Sableye / shadow Corviknight 51.1% ± 3.1; Jellicent / Clodsire / Mandibuzz 47.2%, with Araquanid 46.0%; the rest
40-52%. One round against a bot-piloted field, so a lead, not a verdict. Next: how the bots play into Mimikyu's Disguise; a
counter check of the Charjabug team (`self_consistent_teams.py`); the owner's and KM's read.
**The owner's Disguise rule, then the same search again** (2026-11-04): while a Mimikyu's Disguise is up, both the rulebook and
the trained bot throw their cheapest ready charged move (`Planner(disguise=True)`, the default on this branch; test in
`tests/test_forms.py`). Same command with `--finals 1000`; the first run is in `runs/wide-teams/before-disguise-rule/`.
Mimikyu's lead mostly survives: 203 of the 303 shortlisted teams have it, and the best, Diggersby / Mimikyu / shadow Charjabug,
wins 66.8% ± 2.9 (the best before, 69.1% ± 2.0). Without Mimikyu the best are shadow Charjabug / Thievul / shadow Marowak
59.7% ± 3.0 and Carbink / shadow Charjabug / shadow Marowak 58.1% ± 3.1 (58.9% before); the owner's Quag / Sab / Corv 52.7%,
Jellicent / Clodsire / Mandibuzz 52.0%, with Araquanid 47.7%. Shadow Charjabug, Carbink, shadow Marowak and Stunfisk recur.
Either Mimikyu is this strong, or the bots have other blind spots with a Pokémon no network was trained with; the players' read
decides which. The rule changes `pogo/`, so it reaches the website only after a release check and the owner's yes.

**Against nine teams top players use now** (2026-11-04, the owner's list; Great League with megas allowed;
`scripts/top_player_teams.py`, output `runs/wide-teams/top_players_leads.out`). Each team plays each players' team with all
nine lead pairs, 25 battles each, both sides the trained bot with the Disguise rule, PvPoke's default moves and IVs (Mega
Sableye, absent from PvPoke's Great League rankings, gets Sableye's moves at PvPoke's listed IVs). With teams fixed the bots
play nearly the same game every time (one lead order per pairing gave 0% or 100%), so the printed ±2 is too small: there
are about 70 distinct games per team, call it ±7.

| Team | v the players' teams | v the mixed field |
|---|---|---|
| Mimikyu / Morpeko / Jumpluff (players') | 70.8% | 63.9% |
| Diggersby / Mimikyu / shadow Charjabug (our search's best) | 66.1% | 63.8% |
| Mega Sableye / Dunsparce / Corviknight (players') | 59.7% | 60.5% |
| Melmetal / Altaria / Florges (players') | 58.8% | 47.9% |
| Carbink / Mimikyu / shadow Charjabug | 58.5% | 62.1% |
| Jellicent / Clodsire / Mandibuzz | 50.5% | 48.5% |
| shadow Charjabug / Thievul / shadow Marowak | 48.0% | 62.1% |
| Quag / shadow Sab / shadow Corv (the owner's) | 43.2% | 51.2% |
| Mimikyu / Stunfisk / shadow Marowak | 39.3% | 65.6% |
| Jellicent / Clodsire / Araquanid | 35.8% | 44.6% |

The players' other five teams score 36.8-50.9% against the rest. Mimikyu is on four of the nine and on the best team, so the
simulator's Mimikyu finding matches the players. The mixed field (PvPoke's usage) does not predict this field: Mimikyu /
Stunfisk / shadow Marowak is best against it and near worst here, Melmetal / Altaria / Florges the reverse. A team search for
the current format should use teams players actually run as the field.

## Does the trained bot work on any team? (2026-11-05, the owner's request; `scripts/any_team_test.py`)

Sixty random legal teams in three groups of 20: PvPoke's top 50 (the network trained on these), ranks 51-300 (none in the
top 50), and teams with a form-changer (Mimikyu, Morpeko, Cramorant or Aegislash) beside two of the top 50. Each team
played 200 battles against the mixed field twice, piloted by the trained bot (`q.npz`, margin 0.02) and by the rulebook,
same opponents and dice (opponents: the trained bot; both pilots read the wide one-on-ones; Disguise rule on). Output in
`runs/wide-teams/any_team.out`; seed 7, about 100 s on three workers.

| Group | Trained bot | Rulebook | Trained minus rulebook | Teams where trained is better |
|---|---|---|---|---|
| Top 50 | 45.1% | 36.9% | +8.2 ± 1.6 points | 20 of 20 |
| Ranks 51-300 | 34.8% | 30.0% | +4.9 ± 1.5 | 18 of 20 |
| With a form-changer | 42.2% | 33.8% | +8.4 ± 1.6 | 18 of 20 |

The 51-300 group again with the shipped 50-Pokémon one-on-one table (as the website has it, every unknown pair 0):
-0.1 ± 1.3 points against the wide table, so the table's coverage does not matter to the trained bot. Its edge carries over
in full to form-changer teams (Aegislash teams are the weakest, -3 to +16), and about 60% of it to teams outside the top 50
(the weakest: shadow Milotic / shadow Greninja / Drapion -4). Not yet tested: the engine's search on such teams, and
whether training examples from a wider mix of teams recover the rest of the edge.


## The bot and engine for any team (task 44, 2026-11-05, Marco): **no new network ships; the engine already handles unfamiliar teams**

Built `decide.py --pool` training with optional form-changers, the wide one-on-one table and a closing top-50 check.
Added the website engine and its unseen-species pool to `any_team_test.py`, top-50 pilot teams to `engine_versus.py`,
and shared worker/table handling for the measurements.

**Part A, training.** Three workers each, `--minutes 60`, two rounds, the usual crowd; candidate 1 uses 300 Pokémon,
candidates 2 and 3 use 304 with form-changers. Candidate 2 beat candidate 1 on judge 1, so candidate 3 uses its recipe
with `--start runs/general-decide/q.npz` (the current bot pilots the first collection round). Each closing test uses
3,000 fresh battles; the rulebook scores 60.9% ± 1.7 in every cell, and each trained score below also has margin ±1.7.
Edges are paired trained-minus-rulebook points; all reported margins here are 95%. Sources: `runs/task44_train-c1.out`,
`task44_train-c2.out`, `task44_train-c3.out`; saved networks and chosen margins in `runs/task44/candidate-{1,2,3}/`.

| Candidate | Recipe | Chosen margin | Wide trained score | Wide edge | Top-50 trained score | Top-50 edge |
|---|---|---|---|---|---|---|
| 1 | `--pool 300` | 0.05 | 64.2% | +3.3 ± 1.5 | 66.1% | +5.2 ± 1.6 |
| 2 | `--pool 300 --forms` | 0.05 | 64.6% | +3.7 ± 1.5 | 66.2% | +5.3 ± 1.5 |
| 3 | candidate 2 + `--start` current q | 0.02 | 66.4% | +5.4 ± 1.8 | 67.1% | +6.2 ± 1.9 |

**Judge 1, networks alone.** Seed 8, 20 teams per group, 200 battles each, against the mixed field piloted by the current
bot; the same teams and dice for every network, wide one-on-ones for both pilots. This judge fixes the overrule margin
at 0.02 for every network, including candidates 1 and 2 whose training chose 0.05. The rulebook's unrounded group scores
are identical in all four JSON files (printed: 36.9%, 29.1%, 35.1%). `runs/task44_judge1.out` lists current, 1, 2;
`runs/task44_judge1-c3.out` lists 3. These are each network's paired edge over the rulebook, not over the current network:

| Network | Top 50 | Ranks 51-300 | With a form-changer |
|---|---|---|---|
| Current | +9.4 ± 1.7 | +2.8 ± 1.5 | +9.1 ± 1.6 |
| Candidate 1 | +5.9 ± 1.6 | +3.1 ± 1.5 | +7.5 ± 1.6 |
| Candidate 2 | +8.2 ± 1.6 | +4.2 ± 1.5 | +10.0 ± 1.6 |
| Candidate 3 | +6.9 ± 1.7 | +4.6 ± 1.5 | +9.6 ± 1.6 |

| Candidate minus current, points (means only) | Top 50 | Ranks 51-300 | With a form-changer |
|---|---|---|---|
| 1 | -3.5125 | +0.3750 | -1.6000 |
| 2 | -1.1625 | +1.4500 | +0.9375 |
| 3 | -2.4500 | +1.8250 | +0.5375 |

**Missing evidence: the candidate-minus-current per-battle margins cannot be recovered.** The files actually present
are `runs/task44/judge1-current.json` and `judge1-candidate-{1,2,3}.json`, with group scores and rounded per-team edges;
there are no per-battle arrays or `judge1-*/` directories. The script keeps battle scores in memory but writes only those
summaries. The means above are `100 * (candidate.groups[g].trained - current.groups[g].trained)` from the unrounded
JSON values, equal to the mean paired difference because the battles match. For the requested margin one needs each
`d_i = candidate_score_i - current_score_i`, then `100 * 1.96 * sd(d_i, ddof=1) / sqrt(4000)`; the covariance is absent.
Subtracting or combining the two rulebook margins cannot supply it. Thus the networks gain +0.375, +1.450 and +1.825
points on ranks 51-300, but whether any gain clears the paired margin, with no loss beyond it in the other groups,
is **not established by the saved evidence**. No candidate can be certified as passing that rule here. The current
network's edge on ranks 51-300 is +2.8 on seed 8 against +4.9 on the earlier seed 7: seeds matter at this size.
The same logs' ranks 51-300 diagnostic with the shipped table rather than the wide table gives current +1.7 ± 1.3,
candidate 1 -0.3 ± 1.3, candidate 2 -0.6 ± 1.3, candidate 3 +0.3 ± 1.3 points for each network against itself.

**Judge 2, website engine on each q against the website engine on the current q.** Mixed opposing field, top-50 pilot
teams, website settings and the existing evaluator throughout; seed 4401, 1,500 head-to-head pairings played both ways,
1,500 crowd and 750 PvPoke battles. Baseline crowd 69.8% ± 2.3, PvPoke 81.8% ± 2.7, identical in both logs.
`runs/task44_judge2.out` (1 and 2, 12 workers), `runs/task44_judge2-c3.out` (3, 20 workers). Crowd and PvPoke columns
are paired differences from baseline; head to head is a score, with 50% even.

| Candidate | Head to head | Crowd difference | PvPoke difference | Search ms, median / 99th / worst |
|---|---|---|---|---|
| 1 | 41.7% ± 1.5 | -3.3 ± 2.9 | +0.7 ± 3.5 | 141 / 812 / 1,703 |
| 2 | 42.6% ± 1.5 | -5.7 ± 2.8 | -2.7 ± 3.4 | 141 / 844 / 3,406 |
| 3 | 42.5% ± 1.5 | -4.3 ± 2.8 | -2.4 ± 3.5 | 172 / 938 / 1,859 |

**Confirmation: candidate 3, selected as best of the three overall, although all three lose on judge 2.** This is an
overall selection, not a claim that 3 won each column: 2's head-to-head point estimate is slightly higher and 1 does
better against the outside opponents. Fresh seed 4444, 2,000 pairings both ways / 2,000 crowd / 1,000 PvPoke, 32 workers
(`runs/task44_confirm.out`). Baseline crowd 72.9% ± 1.9, PvPoke 82.8% ± 2.3.

| Candidate | Head to head | Crowd score; difference | PvPoke score; difference | Search ms, median / 99th / worst |
|---|---|---|---|---|
| 3, seed 4444 | 41.1% ± 1.3 | 65.5% ± 2.1; -7.3 ± 2.4 | 82.7% ± 2.3; -0.1 ± 2.9 | 172 / 922 / 1,953 |

**No new network ships.** On top-50 teams all three engines lose about 7.5 points head to head (shortfalls from 50%:
8.3, 7.4, 7.5), beyond the margin; the fresh seed confirms the loss, at **8.9 ± 1.3 points below even**, not 7.5.
The small network-only gains outside the top 50 do not rescue that result. **Untested hypothesis, not a finding:**
the engine loses much more with these networks than they lose alone (judge 2 versus judge 1, different opponents and
comparisons, so not a controlled interaction test). One possible reason is that `runs/eval/eval.npz` was fitted to
games played with the current q; tasks 31 and 39 refit the evaluator on games from the policy being used, with task 39
also updating q. A new q may need its own evaluator before the engine can use it. No such refit was tested in task 44.

**Part B, unfamiliar teams.** Current q on both sides, engine minus trained bot, seed 4402, 10 teams per group and 100
battles each, 3 workers per run. The website's unseen pool is 50; the wide pool is the top 300 plus form-changers.
Sources: `runs/task44_engine50.out`, `runs/task44_engine300.out`, summaries under `runs/task44/engine{50,300}.*`.

| Unseen pool | Group | Engine / trained score | Engine minus trained | Searches | Median / 99th ms | Cut short | Fallback |
|---|---|---|---|---|---|---|---|
| 50 | Top 50 | 59.6% / 41.0% | +18.6 ± 3.5 | 24,592 | 125.0 / 500.0 | 6.0% | 0.1% |
| 50 | Ranks 51-300 | 54.1% / 29.4% | +24.7 ± 3.3 | 19,388 | 109.4 / 468.8 | 2.4% | 0.0% |
| 50 | With a form-changer | 59.3% / 39.9% | +19.4 ± 3.3 | 22,346 | 109.4 / 468.8 | 6.3% | 0.2% |
| 300 + forms | Top 50 | 60.2% / 41.0% | +19.2 ± 3.4 | 25,023 | 125.0 / 578.1 | 10.2% | 0.2% |
| 300 + forms | Ranks 51-300 | 52.0% / 29.4% | +22.5 ± 3.2 | 19,342 | 125.0 / 562.5 | 5.2% | 0.1% |
| 300 + forms | With a form-changer | 61.0% / 39.9% | +21.1 ± 3.3 | 22,790 | 109.4 / 531.2 | 11.1% | 0.2% |

The website engine already beats the trained bot by about 20 points in every group, including unfamiliar teams, and
on all 10 teams in each group. Its edge does not shrink on ranks 51-300. The wider pool adds nothing beyond the
reported margins: its score changes are +0.65, -2.20 and +1.65 points (unrounded JSON), all smaller than the reported
engine-minus-bot margins; a direct paired pool-change margin is not saved. It cuts more searches short in every group.
The 99th percentiles are below the brief's 800 ms threshold on this PC; browser timing was not measured.

**Time and cost.** Marco's PC, Ryzen 9 9950X3D, 16 physical cores / 32 hardware threads, 2026-11-05, one NumPy thread
per worker. Stage one (trainings 1 and 2 plus both Part B runs, 12 workers together) was 05:58-07:04; judge 1 for
current/1/2 was 07:06-07:09; training 3 was 07:11-08:17; judge 2 for 1/2 was 07:11-09:24; candidate 3's judges were
08:18-09:24; confirmation was 09:26-10:08. Use the logs' elapsed lines where available. The training logs report
30.1 minutes per collection round, not total fit/test time, so their cost uses the 66-minute clock windows.

| Job | Elapsed basis | Workers | Thread-hours | Physical-core-hour equivalents (2 threads/core) |
|---|---|---|---|---|
| Train 1 + 2 | 66 min each, clock window | 3 each | 6.60 | 3.30 |
| Part B, pool 50 | 3,423 s, log | 3 | 2.85 | 1.43 |
| Part B, pool 300 + forms | 3,929 s, log | 3 | 3.27 | 1.64 |
| Judge 1, current / 1 / 2 | 57 + 60 + 60 s, logs | 10 | 0.49 | 0.25 |
| Train 3 | 66 min, clock window | 3 | 3.30 | 1.65 |
| Judge 1, candidate 3 | 65 s, log | 10 | 0.18 | 0.09 |
| Judge 2, candidates 1 + 2 | about 132 min, last progress line | 12 | 26.40 | 13.20 |
| Judge 2, candidate 3 | about 50 min, last progress line | 20 | 16.67 | 8.33 |
| Confirmation | about 42 min, last progress line and clock window | 32 | 22.40 | 11.20 |
| Total, approximate (unrounded sum) | logs plus training windows | | 82.17 | 41.08 |

Thread-hours are elapsed hours times configured workers, an allocation estimate, not measured CPU consumption;
physical-core-hour equivalents divide that by two for this CPU's two hardware threads per core, not a claim of equal
throughput or measured physical-core usage. The engine-judge logs end with progress lines, not final elapsed totals.
In particular, candidate 3's 50-minute judge 2 progress line plus its 65-second judge 1 does not account for its full
66-minute reported window. Budgeting the whole reported windows gives about **88 thread-hours / 44 physical-core-hour
equivalents**, an upper allocation estimate; the gap cannot be assigned from these logs. Actual physical-core CPU-hours
were not recorded.

**Commands as run** (Windows `cmd.exe`; copied verbatim from the named command files, not rerun for this write-up).

`runs/task44-train-c1.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\decide.py --pool 300 --minutes 60 --workers 3 --run task44/candidate-1 >> runs\task44_train-c1.out 2>&1
```

`runs/task44-train-c2.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\decide.py --pool 300 --forms --minutes 60 --workers 3 --run task44/candidate-2 >> runs\task44_train-c2.out 2>&1
```

`runs/task44-train-c3.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\decide.py --pool 300 --forms --start runs/general-decide/q.npz --minutes 60 --workers 3 --run task44/candidate-3 >> runs\task44_train-c3.out 2>&1
```

`runs/task44-judge1.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\any_team_test.py --seed 8 --workers 10 --net runs/general-decide/q.npz --out runs/task44/judge1-current >> runs\task44_judge1.out 2>&1 && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\any_team_test.py --seed 8 --workers 10 --net runs/task44/candidate-1/q.npz --out runs/task44/judge1-candidate-1 >> runs\task44_judge1.out 2>&1 && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\any_team_test.py --seed 8 --workers 10 --net runs/task44/candidate-2/q.npz --out runs/task44/judge1-candidate-2 >> runs\task44_judge1.out 2>&1
```

`runs/task44-judge2.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\engine_versus.py --field mixed --team-pool 50 --pairings 1500 --crowd 1500 --pvpoke 750 --workers 12 --seed 4401 --tag task44-judge2 --baseline "website,q=runs/general-decide/q.npz" --candidates "website,q=runs/task44/candidate-1/q.npz" "website,q=runs/task44/candidate-2/q.npz" >> runs\task44_judge2.out 2>&1
```

`runs/task44-judge-c3.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\any_team_test.py --seed 8 --workers 10 --net runs/task44/candidate-3/q.npz --out runs/task44/judge1-candidate-3 >> runs\task44_judge1-c3.out 2>&1 && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\engine_versus.py --field mixed --team-pool 50 --pairings 1500 --crowd 1500 --pvpoke 750 --workers 20 --seed 4401 --tag task44-judge2-c3 --baseline "website,q=runs/general-decide/q.npz" --candidates "website,q=runs/task44/candidate-3/q.npz" >> runs\task44_judge2-c3.out 2>&1
```

`runs/task44-confirm.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\engine_versus.py --field mixed --team-pool 50 --pairings 2000 --crowd 2000 --pvpoke 1000 --workers 32 --seed 4444 --tag task44-confirm --baseline "website,q=runs/general-decide/q.npz" --candidates "website,q=runs/task44/candidate-3/q.npz" >> runs\task44_confirm.out 2>&1
```

`runs/task44-partb-50.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\any_team_test.py --pilot engine --engine-pool 50 --net runs/general-decide/q.npz --teams 10 --battles 100 --workers 3 --seed 4402 --out runs/task44/engine50 >> runs\task44_engine50.out 2>&1
```

`runs/task44-partb-300.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-task44" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\any_team_test.py --pilot engine --engine-pool 300 --net runs/general-decide/q.npz --teams 10 --battles 100 --workers 3 --seed 4402 --out runs/task44/engine300 >> runs\task44_engine300.out 2>&1
```

The exam was not run. This branch's `exam_variants.py` accepts answer files, `--tag`, `--variants` and `--workers`,
but no q path; its variant parser accepts numbers (and the `stay_after_replace` boolean), so `--variants q=...` cannot
load candidate 3 either. Luke can decide on this result; an exam on his Mac is only follow-up if he still wants it,
and needs q-path support first. Task 44 is only in `main`'s `docs/tasks.md`; update its state there when recording the
decision, not in this branch. PR target: `wide-teams`.

Checks: the full suite passes on Marco's PC, 289 tests with 7 skipped; PvPoke 108 of 108.
Only this status entry and `runs/task44-pr-body.md` were edited for the write-up; no measurements were rerun.

## A live team around Vigoroth, no Community Day or Elite TM moves (2026-11-05, the owner's request)

Vigoroth plus two of the 24 table Pokémon whose PvPoke movesets need no Elite TM (`eliteMoves`/`legacyMoves` in the game
master), PvPoke's moves and default IVs, the trained bot piloting. Against the mixed field (varied crowd): all 272 pairs,
each lead, 40 battles; the best 20 pairs at 300; the best 10 line-ups on 1,500 fresh battles: **Carbink / Vigoroth /
Galarian Corsola 79.7% ± 2.0, Carbink / Vigoroth / Stunfisk 79.6% ± 2.0**, then Marowak, shadow Forretress, Mandibuzz or
Jellicent with Vigoroth / Stunfisk at about 76%. Against the nine teams top players use now (as in
`scripts/top_player_teams.py`: the wide table, every lead pair, 20 battles each, trained bot both sides), five finalists:

| Team | All nine | Weakest |
|---|---|---|
| **Carbink / Vigoroth / Stunfisk** | **62.7% ± 2.4** | Snorlax / Jumpluff / shadow Quagsire 9%, Mega Sableye / Dunsparce / Corviknight 36% |
| Carbink / Vigoroth / Galarian Corsola | 56.2% ± 2.4 | Mega Sableye / Dunsparce / Corviknight 17%, Snorlax / Jumpluff / shadow Quagsire 24% |
| Marowak / Vigoroth / Stunfisk | 51.4% ± 2.4 | Snorlax / Jumpluff / shadow Quagsire 0% |
| Mandibuzz / Vigoroth / Stunfisk | 49.1% ± 2.4 | |
| Jellicent / Vigoroth / Stunfisk | 46.9% ± 2.4 | Mimikyu / Morpeko / Jumpluff 9% |

Carbink (level 50) and Galarian Corsola (47.5) need XL candy at PvPoke's IVs; Vigoroth (28.5) and Stunfisk (26) do not.
Scripts were one-off (scratchpad), built from `scripts/roster_teams.py`'s `field_results` and `top_player_teams._battles`.

**Third partner for Vigoroth / Stunfisk, by lead** (same nine teams, every lead pair, 10 battles each; 22 partners).
Best: **Snorlax** (Psywave / Body Slam / Earthquake, level 17.5) 64.4% ± 3.3 over all leads, **73% leading Snorlax**, and
that lead beats the shadow Quagsire lead of Snorlax / Jumpluff / shadow Quagsire; Carbink 63.3% (69% leading it, but 0
against the Quagsire lead); Clodsire 62.2% (66% leading Vigoroth); Jellicent 51.8% (58% leading Stunfisk); Marowak 51.9%.
The owner's worry is borne out: a Carbink or Marowak lead loses to the Quagsire lead outright. Against one Quagsire team
only, and fixed-team bot battles are nearly deterministic, so read those as win or lose, not as rates.

**Snorlax / Vigoroth / Stunfisk, weak spots** (the owner's pick, 2026-11-06; scratch scripts weak.py and cmp.py). Both
sides trained bot, the same 900 mixed-field teams for every line-up (so differences are paired):
Vigoroth lead 60.4% ± 3.2, Carbink / Vigoroth / Stunfisk 59.6%, Snorlax lead 54.8%, Stunfisk lead 54.8%, the task 40
team Jellicent / Clodsire / Araquanid 45.6%. (The 75-80% of the team screen above is against the weaker varied crowd.)
So lead Vigoroth into the general field; the Snorlax lead was best only against the nine teams. Leading Snorlax against
the nine, it loses the Morpeko, shadow Ninetales, Corviknight, Melmetal and Vigoroth leads, and goes 23% against
Snorlax / Jumpluff / shadow Quagsire (wins only the Quagsire lead). Opponents present in our field losses (score when
present, n >= 25): Rillaboom 18%, Thievul 30%, shadow Annihilape 32%, Vigoroth 39%, shadow Sableye 40%, Annihilape 42%,
Quagsire 42%, shadow Quagsire and shadow Ninetales 48%. One-on-ones: Rillaboom, Thievul and the Annihilapes beat all
three of ours; Quagsire and Hisuian Electrode beat Snorlax and Vigoroth (only Stunfisk wins); Tinkaton and Mandibuzz
beat Stunfisk.

**Wider Vigoroth screen** (2026-11-06, scratch screen.py): partners from PvPoke's top 150 with no elite / legacy moves
and no megas (98 species, 4,728 pairs); the 45 pairs with the best one-on-one coverage of the mixed field, each lead
100 battles, trained bot both sides; finals 600 fresh battles. Stunfisk / Vigoroth / Diggersby 59.7% ± 3.9, Diggersby
lead 58.9%, Vigoroth / Snorlax / Stunfisk 58.3%, Carbink / Vigoroth / Gourgeist (large) 56.9%, shadow Forretress /
Vigoroth / Diggersby 56.2%, shadow Dusknoir / Vigoroth / Stunfisk 55.6%, Carbink / Gourgeist (super) 55.6%; all within
the margins of each other. Diggersby (level 47), Carbink (50), shadow Sableye (47), Pachirisu (50) need XL candy.

**Third for Vigoroth / Jellicent** (2026-11-06, scratch third_j.py; same candidates; the 30 best thirds by coverage,
every lead 100 battles, finals 600 fresh battles, trained bot both sides): Jellicent / Vigoroth / Stunfisk 60.0% ± 3.9,
Jellicent / Vigoroth / Morgrem 58.5% (Morgrem level 49.5, XL), Carbink / Vigoroth / Jellicent 57.8% (XL), Vigoroth
lead with Morgrem 56.2%, Vigoroth lead with Stunfisk 54.8%, Jellicent / Vigoroth / Marowak 54.5% (level 31.5),
Diggersby 51.2%, shadow Sableye 48.7%, shadow Alolan Muk 48.1%, Wigglytuff 45.3%. Lead Jellicent with this core.

**Movesets for Jellicent / Vigoroth / Stunfisk** (2026-11-06, scratch moves.py; one move changed at a time, 600 battles
v the field each, same dice, paired difference): PvPoke's defaults best at 63.0% ± 3.8 (Jellicent Hex / Surf / Shadow
Ball, Vigoroth Scratch / Body Slam / Bulldoze, Stunfisk Thunder Shock / Mud Bomb / Discharge). Jellicent Ice Beam for
Shadow Ball -0.8 ± 5.0 (a wash); Vigoroth Rock Slide for Bulldoze -6.6 ± 4.9; Jellicent Ice Beam for Surf -7.9;
Vigoroth Brick Break -8.2; Stunfisk Muddy Water -9.4; Stunfisk Mud Shot -10.2; Jellicent Bubble -12.8; Vigoroth Counter
-16.7 ± 4.9 (Scratch here is 3 damage and 4 energy a turn, Counter 4 and 3). The bots' one-on-one table assumes default
moves for every Pokémon, which may count against the variants somewhat.

**Clodsire / Araquanid as a core** (2026-11-07, scratch third_core.py; as the Vigoroth / Jellicent screen, same
finals dice): best thirds shadow Houndoom (Clodsire lead) 54.4% ± 4.0 and Dunsparce (Araquanid lead) 53.8%; then
shadow Sableye 49.7%, shadow Vigoroth 49.3%, Diggersby 48.7%, Vigoroth 46.4%, Jellicent 45.3%, Snorlax 41.7%; the
reference Jellicent / Vigoroth / Stunfisk 60.0% on the same dice. Field Pokémon that beat both one-on-one (share of
field slots): Mimikyu 7.6%, shadow Quagsire 3.0%, Galarian Corsola 2.9%, Corviknight 2.8%, Jellicent 2.1%, Araquanid
1.9%, Annihilape 1.1%.

**Two partners for Clodsire** (2026-11-07, for another account; scratch screen_clod.py, as the wider Vigoroth screen):
Diggersby / Clodsire / shadow Vigoroth 57.8% ± 3.9 (Diggersby XL), shadow Houndoom / Clodsire / Aromatisse 56.4%,
Jellicent / Clodsire / Stunfisk 56.2% (all regular, no XL), Clodsire / shadow Dusknoir / Piloswine 54.8%, Clodsire /
shadow Sableye / shadow Vigoroth 54.8%; then Wigglytuff, Galarian Corsola, shadow Murkrow, Pachirisu, Gourgeist,
Carbink thirds 46-52%. All the top five within margins of each other.

**Jellicent's moves as caught** (2026-11-07, scratch moves_bb.py, same 600 battles as the moveset test): Bubble Beam
for Surf -4.8 ± 4.5 (borderline); Bubble fast with Bubble Beam -8.8 ± 5.2. A Charged TM on Bubble Beam gives Surf or
Ice Beam (Ice Beam with Shadow Ball -7.9 against defaults, so about 3 points below Bubble Beam).

**Best team per league with every Pokémon allowed** (2026-11-07, the owner's question; scratch leagues/leagues.py;
PvPoke's Ultra and Master rankings fetched 2026-11-06, not in git). Great League from the wide search above: Diggersby /
Mimikyu / shadow Charjabug (66.8% ± 2.9 v the mixed field, 66.1% v the nine players' teams), the players' Mimikyu /
Morpeko / Jumpluff 70.8% v those teams. Ultra and Master: PvPoke's top 60 (no megas; Master at level 50, 15/15/15),
one-on-ones at 0/1/2 shields, a field of random threes from the top 50 weighted toward the top, all teams prescreened
on coverage, the 40 best with each lead 100 battles, the best 8 line-ups 1,000 fresh battles, trained bot both sides
(trained on Great League only). Ultra: Melmetal / Mimikyu / Forretress 73.7% ± 2.7 (the same three with Forretress or
Mimikyu leading 73.4%, 71.9%); Blastoise / Mimikyu / Forretress 65.5%; Forretress / Tinkaton / Cramorant 65.0%. Master:
Xerneas / Keldeo (resolute) / Yveltal 72.8% ± 2.7; Xerneas / Lunala / Yveltal 70.8%; White Kyurem / Origin Palkia /
Xerneas 70.7%; Origin Palkia / Xerneas / Yveltal 69.0%. A synthetic field, not real usage; a lead, not a verdict.

**Against weak teams** (2026-11-07, the owner's question; scratch vigo/weakfoes.py): Jellicent (Bubble Beam / Shadow
Ball) / Vigoroth / Stunfisk, trained bot, against random released non-legendary species with random IVs and random legal
moves, rulebook pilots: about 1300 CP 99.7% ± 0.7, about 1500 CP 93.8% ± 2.7 (300 battles each). In the sim the bot sees
the opponents' true stats; live, the tracker reads the opponent's CP (`Foe.cp`) but builds every opponent at PvPoke's
default level and IVs for its species and assumes the usual moves until others are seen, so a 1300 CP Pokémon is
treated as full strength (cautious, not stuck). Using the read CP to set the level is a small open fix.

**Best teams from one of the owner's PvP rosters, and the best single catch** (2026-11-07; scratch roster/kim_teams.py;
names of the accounts kept out of the repo). Trained bot both sides, PvPoke moves and default IVs, 600 fresh battles per
team. Great (22 owned, mixed field): Fearow / Diggersby / Charjabug 59.4% ± 3.9, Diggersby on all eight best; adding
shadow Hydreigon 65.3%, Cramorant 62.0%, shadow Forretress 61.3%, Stunfisk 60.2%, Melmetal 60.0%. Ultra (17 owned,
random threes from PvPoke's top 50): Melmetal / Ninetales / Oinkologne 64.9% ± 3.8, Melmetal on all eight best; adding
shadow Forretress 69.8%, Tinkaton 67.6%, Forretress 66.9%, Alolan Muk 65.8%, Mimikyu 64.6%.
**Shadow against regular in PvPoke's rankings** (Great copy of 2026-10-09, Ultra 2026-11-06), largest score gains with
the shadow in the top 100: Great, Hydreigon +2.2 (#18 v #74), Steelix +2.2 (#89 v #136), Ninetales +1.7 (#3 v #13),
Dusknoir +1.1, Shelgon +1.1, Dragonair +1.0; Ultra, Hydreigon +3.5 (#92 v #179), Snorlax +1.7 (#3 v #13), Cradily +1.4,
Politoed +1.2, Milotic +0.9, Golisopod +0.8. Most other shadows score the same or lower than their regular forms.
**The catch list, extended (2026-11-08).** Each candidate from PvPoke's top 200 (Great) or top 100 (Ultra), other forms
of species already owned left out, put with its best two of the roster's Pokémon; the 35 most promising screened (100
battles per lead), the best 15 through the same 600 battles as above. Great League above the best owned team (59.4%):
shadow Hydreigon 65.3, Cramorant 62.0, shadow Forretress 61.3, shadow Greninja 61.2, Stunfisk 60.2, Melmetal 60.0;
next Walrein 58.2, Forretress 57.2, Florges 56.4. Ultra League above the best owned team (64.9%): shadow Forretress
69.8, Empoleon 67.7, Tinkaton 67.6, shadow Corviknight 67.6, Forretress 66.9, Cresselia 66.7, Registeel 66.1, Alolan
Muk 65.8, Lapras 65.8, Snorlax 65.6; shadow Snorlax 62.7, below regular here though PvPoke ranks it higher. Margins are
± 3.7-4.0, so gains under about 4 points are not clear.

## The first day of live GO Battle League battles, against the line-up odds (2026-11-08)

The phone bot (task 40, branch `task40-android`) played 24 GO Battle League battles on the owner's second account
on 2026-11-08: 15 won, 9 lost; each battle and what went wrong is in `docs/live_battles_2026-11-08.md` on that branch.
Against each opposing team as seen, the line-up odds: our team (Jellicent with Bubble Beam leading, Vigoroth,
Stunfisk) against theirs at PvPoke's default builds, two equally good varied bots, 300 battles (`pogo.lineup.win_chance`;
scratch live/odds.py). With all three of theirs seen (20 battles; Darmanitan has no Great League build), the odds add
up to 16.3 expected wins; 14 were won. Of the 6 losses, 4 were line-ups the bots win 69 to 99% (Leafeon / Dachsbun /
Aerodactyl 83, Hisuian Arcanine / Bruxish / Houndoom 99, Toxtricity / Galarian Rapidash / Jolteon 99, Gastrodon /
Mega Charizard X / Scrafty 69), each traced on the branch to the phone side (a form misread, fast taps cut, our
energy unread) or, for Dachsbun, their energy undercounted. The other 2 were close (Haunter / Galarian Stunfisk /
Melmetal 52, Alolan Raichu / Mandibuzz / Hoopa 46), and one win came at 40 (Goodra / Umbreon / Espeon). The 3 losses
with two of theirs seen came from the first night's faults, since fixed. At this rating the opponents' teams are
weak, so the gap to the odds is reading and tapping, not strategy; Bubble Beam for Surf costs about 5 ± 4.5 points
(above). Almost every team was off-meta: in 13 of the 24 all of their Pokémon seen were outside
PvPoke's top 100, and those 13 went 9 won, about the day's rate (6 of 8 with two outside). They cost the reading, not
the play: forms (Hisuian Arcanine, Galarian Stunfisk and Rapidash), a species with no ranking (Darmanitan) and fast
moves other than PvPoke's (Fire Fang counted as Snarl) are what threw the tracker's energy counts off.

Melmetal in place of one of the day's team (asked 2026-11-08; trained bot both sides, PvPoke default IVs, 1,200
battles a team against the mixed field and 1,200 against random threes from PvPoke's ranks 101 to 400, the same
opponents for every team). The day's team: 55.2% and 66.0% (± 2.8). Melmetal with Double Iron Bash (an Elite TM) and
Dynamic Punch leading in Jellicent's place: 57.1% and 73.2%, the same against the meta and 7 points better against
off-meta teams; in Stunfisk's or Vigoroth's place it is 5 to 6 points worse against the meta. Without Double Iron
Bash (Dynamic Punch and Rock Slide) it is worse in every place: 39 to 46% and 61 to 65%.
With Surf on Jellicent (Hex; Shadow Ball, Surf) and Melmetal with Double Iron Bash, every three of the four with each
lead, the same set-up: against the meta, Jellicent / Vigoroth / Stunfisk is best, 62.3% (Surf for Bubble Beam: +7);
every team with Melmetal is 46 to 57%. Against off-meta teams, Melmetal / Jellicent / Stunfisk is best, 76.4%, against
68.2% for Jellicent / Vigoroth / Stunfisk; every Melmetal team is 72 to 76%. Melmetal's second move: Dynamic Punch
beats Rock Slide by 0 to 6 points and Super Power by 5 to 7. So Melmetal / Jellicent / Stunfisk while the opponents
are off-meta, and Jellicent / Vigoroth / Stunfisk once they are not.

All the league battles to the evening of 2026-11-08, from `games/live/index.json` on main: 38 (an 11 s fragment,
20261107-174540, is the start of the next battle), 21 won and 17 lost, against 29.1 expected from the line-up odds
(± 2.3 by chance alone; our team as recorded, theirs as seen, a Pokémon not seen filled at random from PvPoke's ranks
101 to 400). 2026-11-07: 9 battles, 4 won, 6.6 expected; 2026-11-08: 29, 17 won, 22.5 expected. 7 of the 19 battles
at 80% or better were lost; 2 of the 6 under 50% were won. Training against the Team Leaders: 109 won of 112 (3
unfinished). The first league battle on the owner's own account (20261108-200541, log on `task40-android`), lost to
Talonflame / Mimikyu / Lickilicky at 78% ± 5 odds: besides the three faults fixed in 9dbeb69, both shields went in the
first 40 s on Mimikyu's Shadow Sneak. The shield override (shield a hit of 35% or more) takes the worst move they could
have with the tracker's two-fast-move margin added to their energy: counted 48, plus 16, so Play Rough (60, 67 damage
of Stunfisk's 172) looked possible. With the margin, any bait within two fast moves of the big move is shielded. Over the 39 league battles' logs: 133 shield prompts, 70 shielded,
41 of them by the override against the engine's call (both in 20261108-200541).

**Live shield calls measured (2026-11-08; the owner withdrew the 35% override: "i don't want this anymore", and asked
for the shield calls to be worked out).** The live tracker's energy error first: at 72 live shield prompts whose move
was named after, the move cost more than the tracker's upper bound 37 times (by 2 to 42 energy, mostly 10 to 20), so
their energy runs low. Simulation (scratch `shield_sim.py`): our side the trained bot (the engine's shield call is the
trained bot's; the engine does not search shields), shown their energy minus an undercount drawn from those 72;
theirs varied bots with exact information; the same opponents and dice for every policy; differences paired against
the trained bot's own call on the undercounted energy. 3,000 battles a cell, seed 1:

| Shield policy | Live team v meta | v off-meta (PvPoke 101-400) | Mixed teams both sides |
|---|---|---|---|
| The bot's own call (undercounted energy) | 67.2% | 72.6% | 54.9% |
| The same with their exact energy | +0.7 ± 1.0 | +0.0 ± 0.9 | +2.5 ± 1.0 |
| Plus the 35% override with two fast moves of margin (live until now) | -13.4 ± 1.9 | -7.3 ± 1.8 | -8.9 ± 1.9 |
| Plus the 35% override, no margin | -12.0 ± 1.9 | -6.0 ± 1.7 | -8.2 ± 1.9 |
| Plus a knock-out-only override, with margin | -9.2 ± 1.6 | -2.0 ± 1.4 | -5.5 ± 1.6 |
| Plus a knock-out-only override, no margin | -8.5 ± 1.6 | -1.7 ± 1.3 | -5.1 ± 1.6 |
| The bot's call on the estimate plus one fast move | +0.1 ± 0.8 | -0.8 ± 0.8 | +0.5 ± 0.8 |
| The bot's call on the estimate plus two fast moves | +0.5 ± 1.0 | -0.3 ± 1.0 | +0.7 ± 1.1 |
| Always shield | -21.9 ± 2.1 | -12.4 ± 2.0 | -13.3 ± 2.1 |
| Never shield (but the last Pokémon) | -52.5 ± 1.8 | -47.8 ± 1.8 | -42.3 ± 1.8 |

Fresh seed 2, 2,000 battles a cell, against varied opponents, opponents who never bait and opponents who always throw
the cheapest move: the live rule -7.1 to -11.2 against the meta and -3.4 to -7.2 off-meta; knock-out-only -4.8 to -6.3
and -1.0 to -2.5; plus two fast moves +0.1 to +1.6 and -0.4 to +1.0 (inside the margins). **Adopted: no override; the
engine's own call on the tracker's estimate,** always shielding with the last Pokémon (the bot's own rule). The
tracker's undercount costs about a point (exact energy +0.7 to +2.5), not worth a margin.

When that call shields (14,188 prompts, the live team, 1,000 battles each against the meta and off-meta): always with
the last Pokémon; with two left 49%, with three 30%. Hits that would knock us out: 51%, rising with our health (27%
under 10% of our HP, 56% at 20-30%, 72% at 40%, 80% above 70%): a nearly beaten Pokémon is not worth a shield. Hits
that would not: 14% for a hit of 20-30% of our HP, 21% at 30%, 38-48% at 40% and more, and only 17% on our first
Pokémon with both shields up. Shield counts weigh most: 56% when they have none left, 40% at one, 24% with both sides
at two.

**The spare account's 25 league battles of 2026-11-09, looked at again (the owner: "can you analyze the games?").**
Taken from the raw logs on `task40-android` and the records on `task45-live-records`. 17 won, 8 lost. The line-up
odds of 24 of them gave 15.2 expected wins, and 16 were won, so the day went as the odds said. On 11-08, 17 were won
where 22.5 were expected.

- **The losses by odds:**
  - four at 10 to 20% (bad line-up matchups);
  - two at 43%;
  - two at good odds: 013310 at 99% and 020914 at 80%.

  Two wins came at 22%.
- **The shield calls were already the engine's own:** the override came out in d156a24, before these battles. There
  were 113 prompts and 43 shields; both shields went in most battles.
- **Our throws beaten by theirs:** 27 in all.
- **Switch taps the game didn't take:** 17.
- **Stunfisk threw Discharge 41 times and Mud Bomb 22**, including Discharge into Toxtricity four times (003216) and
  into Marowak (021318). The engine on the same matchups in the simulator (scratch `stun/repro.py`) never throws
  Discharge:
  - It was asked 12 times per cell, the live engine and the trained bot alike, with and without the real-time clock.
  - The cells covered Stunfisk at 86-90% health, our energy 40, 44 and 49, and their shields 0 to 2.
  - Against Toxtricity it also covered Toxtricity's health from 20 to 100% and their energy from 20 to 80.
  - Against Toxtricity it fast-moves every time. Against Marowak it switches out every time.

  So the live throws come from the state the phone hands the engine, not from the engine's judgment. That state isn't
  logged; the next step is to log the engine's view at each charged decision and replay it.
  - Toxtricity's health bar was read jumping about: 4% at 71.4 s, then 23% at 73.0 s.
  - The `decision` rows at 34 s and 55 s took 299 and 304 ms, the 300 ms cap. The same pick, the trained bot's, comes
    out in the simulator either way.
- **Vigoroth's fast move:** the account's Vigoroth has Scratch. Counter in its place would be worse: Jellicent (Surf)
  / Vigoroth / Stunfisk, 1,500 paired battles a field, 62.2 ± 2.4% against the meta and 68.1 ± 2.4% off-meta with
  Scratch; 39.8 ± 2.5% and 55.4 ± 2.5% with Counter (scratch `stun/vig.py`).

**Is the engine going wrong? The third account's battles with logged views (2026-11-09; the owner: "check if engine
going wrong or what").** Since ed9b086 the live player logs the engine's whole view at every shield prompt and every
decision other than a fast move: 16 battles, 77 shield calls and 496 decisions. Each was replayed from the logged
view (scratch `live2/shields.py` and `live2/acts.py`). Every legal option was forced in turn, and the trained bot then
played both sides, theirs with varied habits. The dice were the same for every option. Decisions where the live
choice looked 15 points or more worse were re-played with 160 fresh play-outs per option.

- **The engine's view matches the screen.** Health in the view is within 0.5% of the bars read just before, at every
  one of 548 views. Their energy was below the cost of the move they named at 11 of 62 prompts (37 of 72 before).
- **Shield calls: the engine's are good.**
  - Flipping every call would have lost about 3 more of the 16 battles: -3.0 summed over their possible moves, -3.7
    with the move they named.
  - Of the 11 calls where the two choices differed by 20 points or more, the engine was right at 8.
  - Clear misses: Clodsire at full health took Stunfisk's first Mud Bomb unshielded (134500, a loss; 27 points); a
    shield went on Azumarill's Ice Beam on Snorlax (133757, won anyway).
  - 124247 (all 7 prompts declined) has no logged views.
- **Throws and switches.** Repeats of a decision while a throw waits count once.

  | Who chose | Episodes | Confirmed 15 points or more worse |
  |---|---|---|
  | The engine's throws | 161 | 18 |
  | The engine's switches | 61 | 11 |
  | The player's own rules | 29 | 3 |

  These are the engine's settled picks, not time pressure:
  - It finishes its 32-sample search inside the 300 ms cap.
  - With a 20 s cap it keeps the live pick at 37 of the 47 confirmed positions.
  - With 128 samples it keeps it at 34.
- **The replay judge is only roughly calibrated against real results.** Decisions it gave 0-20% were in battles
  really won 38% of the time; at 80-100%, 74% (402 decisions in 25 battles). Real opponents misplay more than the
  bots. So its flags are leads, not proof.
- **`engine_view.py` reuses one engine for a whole log.** Its state carries over, so a switch it repeats only 1 time in
  6 is picked 8 times in 8 by fresh engines. A fresh engine is wanted for each view.

**The third account's three losses of 2026-11-09 23:03–23:15 (the owner: "absolutely terrible ... check what's
going on").** Rank 7, line-up odds (our exact builds, PvPoke default builds for theirs, `win_chance` 300 battles) 89%
against Ninetales / Jumpluff / Magneton (230322), 89% against Toxicroak / Bastiodon / Umbreon (230719), 62% against
Mimikyu / Wigglytuff / Lickilicky (231134); the fourth battle, on 6e7f3d4, was won (96%).
- **`better_soon` (waiting_for_better) holds a move that already knocks them out.** 230322 at 185–194 s: Snorlax,
  last one each, held Body Slam (40 damage) for Earthquake 7 fast moves away while Ninetales had about 22 HP (17.5% of
  126); Ninetales threw twice and won. 230719 at 105 s: Thievul held Night Slash (32) for Play Rough while Toxicroak had
  about 24 HP (18.9% of 129); Mud Bomb then took our last shield. The rule tests `big >= them.hp` but never
  `now >= them.hp`, and its safety check counts only their fast moves, not the energy they gain during the wait.
- **Which of ours is out was lost** (231134 most): a replacement tap at 5 s with Snorlax at 96%, and from 162 to 194 s,
  two against one, five corrections between Clodsire and Thievul by types. 537eb1c (the prompt on two frames) and
  6e7f3d4 (which of ours fainted) came after these battles.
- **Shields on the wrong hits**, from guessed moves: no shield on Clodsire at 72% against Toxicroak's first charged
  move (the engine gave Dynamic Punch 64%, Mud Bomb 30%; it was Mud Bomb, to 9%); a shield on Snorlax at full health
  for Jumpluff's Aerial Ace; on Thievul at 95% for Bastiodon's Flamethrower; both on Clodsire at 84% and 79% for
  Lickilicky's Shadow Ball after Snorlax took two unshielded and fainted.
- **Throws beaten** four times (their charged move first): Clodsire's Earthquake at 38 s in 230719 never went off.

## The creators' shield and bait habits, from task 46's 82 records (Claude, 2026-11-20)

From the records on `task46-creator-footage` at 73d9360d (two Twitch VODs per channel, all Great League by CP;
clips that start mid-battle left out). A shield choice is any charged move thrown at a side with a shield left.
"Bait" is a throw of the cheaper of two known charged moves while the model's energy already covered the dearer one
(energy is the tracker's ledger, not read from the screen, so this column is approximate). Health is the tracker's
reading before the hit (about 75% of usable readings right on Codex's tuned checks). "Opponents" pools everyone the
three faced.

| Who (shield choices) | Shielded | First throw faced | With 2 | With last | At HP > 60% | At HP ≤ 60% | Throws the cheaper move | Bait, then shielded |
|---|---|---|---|---|---|---|---|---|
| HomeSliceHenry (63) | 51% | 7/18 | 50% | 52% | 47% | 56% | 49% | 14/24 |
| reis2occasion (66) | 42% | 10/17 | 59% | 30% | 41% | 45% | 86% | 14/34 |
| ItsAXN (173) | 34% | 14/37 | 38% | 29% | 20% | 51% | 63% | 28/69 |
| Their opponents (294) | 44% | 35/72 | 46% | 41% | 39% | 51% | 66% | – |

- ItsAXN shields least, and almost never on a healthy Pokémon (20% above 60% health against 51% below).
- Reis spends the first shield early (59% with two up, 10 of 17 first throws) and keeps the last (30%).
- Henry shields about half of everything, the most of the three, including 12 of 20 big moves.
- Bait while the big move was ready drew a shield 41–58% of the time.
- Small samples from two VODs each, and the cheaper-move share follows each team's movesets. Not yet usable for
  scoring decisions against the engine: energy and much of the health are model values, not read (see task 46).

## The engine against the creators' decisions, 29 checked battles (Claude, 2026-11-20)

`scripts/real_decisions.py --games 200 --skip-invalid-state` on the 29 creator records that pass every check on
`task46-creator-footage` at 112a9813 (Henry 6, Reis 8, ItsAXN 15); the bot is the per-decision model
(runs/general-decide/q.npz), not task 47's engine. 439 decisions, none dropped. Where the two differ, both choices are
played on 200 times by the bot against the crowd, so the judge is our own simulator, which favours our choices; the
state is the tracker's, with energy its ledger, not read.

| Decision | Number | Agree | Differ | Bot − player where they differ (95%) |
|---|---|---|---|---|
| Switch or stay | 157 | 53% | 74 | +4.7 ± 5.2 |
| Shield | 114 | 66% | 39 | −1.1 ± 5.7 |
| Throw or hold, which move | 168 | 52% | 80 | −2.2 ± 5.3 |

- Level within noise on all three, even with our own simulator as the judge. Per creator, too: no gap is outside its
  interval except Henry's shields (+3.7 ± 3.5, 9 cases).
- The bot holds where they throw in 49 cases (−2.7 ± 7.4). In four the hold costs 30+ points in its own simulator,
  three of them outright: Empoleon's Hydro Cannon on Diggersby (1.00 against 0.00), Vigoroth's Body Slam on Florges
  (0.78 / 0.00), Tinkaton's Bulldoze on Electrode (1.00 / 0.14). That is the live hold fault of 11-09 again, now in the
  model rather than the hand rule.
- They switch where the bot stays in 41 cases, the bot's way +7.1 ± 7.3; not settled.

## Shields and throws asked again on the logged live views (Claude, 2026-11-22)

Views are logged only from 2026-11-09 midday: 35 league battles of the third account (20 won). Scripts on branch
`shield-prompt-energy`: `scripts/live/shield_worth.py` (each prompt's worth of shielding against taking it, by the
searched shield head, 48 imagined battles, task 47's evaluation, blind and with the move they threw) and
`scripts/live/weaker_throws.py`.

**Shields** (83 prompts followed by a named move, not our last Pokémon):
- The bot shielded 20 (24%). The creators shield 34 to 51% (2026-11-20).
- 21 times (25%) the move thrown was not in the moveset the tracker gave them (Mega Greninja's Surf, Ninetales's
  Scorching Sands, Drifblim's Mystical Fire, Trevenant's Foul Play, Talonflame's Flame Charge).
- 14 times their energy was believed below every move they were thought to have, though the prompt shows they paid
  for one. Fixed on the branch (the call uses at least the cheapest cost); it changes 2 of 24 such calls.
- With the right moveset and energy it still took 22 hits of 40% or more of its health unshielded and shielded 7.
  The look-ahead mostly agrees: shield clearly better on 3, taking it on 7, within 0.03 on 12. The under-shielding
  is how our simulator values a shield against health, not a reading fault. Whether that holds against good
  players is open.

**Throws** (524): 24 flagged where another move hit twice as hard or knocked out; most are fine (the cheaper move
also knocks out, or a bait into shields). Counted in turns to the knock-out, 4 looked like faults, but in 3 of
them we had no shields and their charged move was paid for, so waiting a fast move risked fainting first: throwing
at once was right (Clodsire into Alolan Raichu and Heliolisk, Thievul into Morpeko). One real fault: Snorlax's Body
Slam left Thievul on 24, which Psywave takes 24 turns to finish, with Earthquake 1 turn away. Torracat on 1 HP after
Stone Edge was no fault either. So the engine's move choice is sound on these views; the knock-out wait below fixes
the one case.

**Switches:** not checked yet; staying in logs no view.

## Shields learned from the creators, and a knock-out wait, measured (Claude, 2026-11-22, overnight)

The owner: "why don't you learn from the behavior of the youtubers?" Branch `people-shields` (off
`shield-prompt-energy`): both are options, off by default.

**Shield calls copied from the creators** (`pogo/people_shield.py`, `scripts/people_shield.py`): a small network on
what a player sees at the prompt (our health, how hard their hardest and cheapest moves hit, shields and Pokémon
left on both sides), fitted on 560 decisions in 74 creator records, the creators' and their opponents', our last
Pokémon left out. Their energy is not an input: the footage does not show it.
- Copies 68% of their calls on battles kept out of the fit (never shielding: 59%). On the 254 creator decisions the
  trained bot was asked on (`real_decisions.py`), it copied 71% and the bot 63%.
- In the simulator, every way of shielding more loses (trained bot alone, 2,000 pairings both ways, 2,000 crowd,
  1,000 PvPoke; `engine_versus.py`, seeds 4402-4403):

| Shield calls | Shields per prompt | Head to head | Crowd | PvPoke |
|---|---|---|---|---|
| The bot's (shield head) | 36-40% | - | - | - |
| The creators' wherever they shield 80%+ of the time, else the bot's | 44-47% | 48.4% ± 1.0 | -4.3 ± 1.5 | -2.5 ± 2.0 |
| ... 70%+ | 46-52% | 47.6% ± 1.1 | -5.8 ± 1.8 | -3.1 ± 2.3 |
| ... 60%+ | 49-56% | 46.9% ± 1.2 | -6.7 ± 2.0 | -5.8 ± 2.6 |
| The creators' throughout | 46-53% | 44.8% ± 1.3 | -8.0 ± 2.1 | -5.7 ± 2.9 |

  As task 41 found, more shielding loses against bots. The simulator's opponents are bots, so this does not settle
  it against people; not adopted.

**Knock-out wait** (`Learner(ko_wait=True)`): with their shields down, a move that does not knock out is not thrown
when another knocks out sooner (fast moves to pay for it against those needed to finish) and we cannot faint
meanwhile. Trained bot alone: 50.4% ± 0.6 head to head, +0.0 crowd, +0.1 PvPoke: it rarely fires. On the logged live
views it changes only the Snorlax throw above. Not adopted (the owner's call).

**Their movesets.** Of 163 charged moves thrown at us in the live league battles, 50% were in the moveset the
tracker assumed (PvPoke's recommended, `data/rankings-1500.json` of 2026-10-09) and 57% in the two moves PvPoke's
simulations use most. Among the creators' opponents the recommended set holds 88%. At low ranks people run other
moves: the misses are Umbreon's Foul Play 8, Greninja's Night Slash 8, Alolan Raichu's Thunder Punch 4, and so on.
The tracker learns a move once named; before that, decisions weigh only the assumed two. Open: weigh every plausible
move (the tracker already has odds for each), and give the simulator's opponents varied movesets so that can be
measured.

**Staying in bad matchups** (the losses of 2026-11-09 morning; no views were logged then). These were mostly not
stays the engine chose: the bot switched out of its lead within seconds (Jellicent to Stunfisk at 3.5 and 4.6 s),
they switched at once to its counter (Hariyama at 10.3 s, Serperior at 9.4 s) and our 45 s switch timer kept us in.
Against grass, Stunfisk and Jellicent are both weak, so only Vigoroth answers it (Tropius came in at 163.7 s with
Vigoroth on 9%). Early lead switches, from the game records (live league battles; task 46's 84 creator records):

| | Battles | Lead switched within 12 s | Then they switched within 15 s |
|---|---|---|---|
| Our bot, live | 110 (64 won) | 46 (42%) | 15: won 5, lost 10 (not countered: 17-14) |
| The creators | 84 | 11 (13%) | 6: 3-3 |
| Their opponents | 84 | 11 (13%) | 3 |

The bot gives up its switch three times as often as good players, and good players punish it. Open: a cost on
switching while their switch is still free (the existing `switch_edge`, early in the battle only), measured in the
simulator and against the creators' switch decisions; the owner's call before adopting.


**The owner, 2026-11-22:** no to a rule keeping the lead while their switch is free ("I don't think that's good either"); unsure about the shield calls. Neither is to be built or adopted.

## Tap reliability in the live battles, and switches tapped until they show (Claude, 2026-11-22)

From the 71 league battles of 2026-11-08 to 10 with full logs: a charged tap was not taken 78 times (in 42 battles)
and a queued throw dropped 39 times (29 battles); throws that went off started a median 1.4 s after the tap (1 in 10
over 2.3 s, the longest 14 s). A switch tap was not taken 35 times (25 battles); a switch showed a median 1.5 s after
the tap (1 in 10 over 3 s, the longest 9 s). Their charged move went before ours 92 times, about 1.3 a battle (ties
included). The charged-move fix of 11-18 (tapped every 0.2 s) has not been played live yet.

Branch `switch-tap-until-seen` (off `task40-android`; the owner: "yes"): the switch's bench portrait is tapped
again every 0.2 s for up to 3 s while the switch is unconfirmed, only on fighting frames and only while the bench
strip looks as at the first tap (under 40: an ignored tap left it 17 to 31, a switch moves it 60 to 75); fast taps
stay held 1.6 s after each tap. `POGO_SPAM_SWITCH=0` turns it off; each repeat logs `switch_retap` with the strip's
difference. Unit-tested on the Mac (no OpenCV there). For the PC: replay recordings with switches through it
(`scripts/live/replay.py`) to check the threshold before playing it live.

## The live player set up on the Mac (2026-11-22)

The phones are on the owner's Mac (MacBook Pro, M4 Pro). Set up there, no phone touched: scrcpy-server v5.0.1
from the official GitHub release (733,930 bytes, SHA-256 checked against the release's digest, `764eb6f7…`) in a
folder with a link to Homebrew's adb, used as `POGO_SCRCPY_DIR`; a venv (Python 3.14) with `numpy opencv-python av
rapidocr_onnxruntime` from PyPI (286 MB). Both live in the session's scratch folder, which a reboot clears: rebuild
with the same commands. All 343 tests pass in it (the 7 skipped without OpenCV run too). OpenCV and PyAV each bundle
libavdevice, so macOS warns of duplicate camera classes at import; the player uses no camera.

Speed on saved frames at the player's 540 x 1200: `screen.read` 11 ms a frame; the top-box OCR (`screen.cue`) 106 ms
a read, against 300 to 400 ms on the PC. Waits in `play_android.py` that were set by the PC's slower reads may want
retuning once it runs here. The Moto G Stylus 5G here is 1080 x 2400, the size the reader was calibrated on; the
Galaxy S8+ (1080 x 2220) is not calibrated. Not yet run against a phone: the owner was using both.

## Ultra League from the Mac, and the minigames on it (2026-11-22)

Branch `ultra-league` (off `switch-tap-until-seen`): `--cp 2500` for play_android, train_loop and run_gbl. GameData
takes a league that its methods default to, so the engine's opponent pool, guessed movesets and builds are Ultra
League's (data/rankings-2500.json, PvPoke, 2026-11-22). The networks are still Great League's. The owner's Ultra
League party (data/team_owner_ul.json, account 'owner' party 'ultra', CPs 2496/2499/2497): Virizion, Shadow Snorlax,
Feraligatr. Button order read off the first recordings (OCR of the move names under the buttons): Virizion and Snorlax
had their two charged moves the other way round from PvPoke's listing (Sacred Sword and Earthquake are on the left),
so the first battles swiped Fighting minigames with Grass's sweep and rated Great. Feraligatr's matched.

The Moto G Stylus 2024 (the PC's phone) now runs from the owner's Mac. First Great League training battle from the
Mac: won, 4 throws all taken on the first tap, started a median 0.97 s after the tap (1.44 s on the PC, Nov 8-10).

Grass had no pattern on this phone. `scripts/live/icon_map.py` (new: the PC's scratch version was never pushed)
takes icon sightings from a battle's log and recording; `learn_type_pattern.py` on 11 Leaf Blade minigames: on 5 held
out the learnt path passes over 79% of sightings, the sweep 64%. Leaf Blade rated Excellent 6 times in 9 on the sweep,
4 in 4 with the pattern. Every minigame since (6 training battles, all won): 23 Excellent in 24 (Sacred Sword 7/7,
Hydro Cannon 6/6, Leaf Blade 4/4, Earthquake 3/3, Ice Beam 2/2, Body Slam 1/2). Types still without a pattern
learnt on this phone: Fire, Flying, Bug, Psychic, Dragon (none of our moves yet).

Ultra League team search over the owner's 32 Ultra League Pokémon (all 4,960 threes, trained bot both sides, random
threes from PvPoke's UL top 50; 30 battles each, then the top 40 with every lead at 400, then the top 10 at 3,000):
Registeel / Skeledirge / Blastoise 64%, Registeel / Shadow Walrein / Jellicent 62%, Steelix / Blastoise / Skeledirge
61%; Alolan Ninetales / Shadow Snorlax / Virizion 39%. Teams with Virizion averaged 40%, Shadow Snorlax 43%.

**First Ultra League GO Battle League game (2026-11-22, stopped by the owner).** They led Giratina (Origin); the bot
switched Virizion to Shadow Snorlax at 0.6 s; they switched to Cobalion at 5.4 s, and Snorlax stayed in against it
until it fainted at 58 s. A Body Slam retap (the 11-18 charged spam) landed on the replacement prompt's right card as
it came up and sent in Feraligatr; the bot, believing its own choice (Virizion) in, switched 0.4 s later to
"Feraligatr", the bench spot holding Virizion, so Feraligatr went straight back out. Fixed on `ultra-league`
(retaps only on fresh frames with our bar at 20% or more; no switch after a replacement until the header names who
is in). Still open: the engine chose Virizion as the replacement and wanted Feraligatr 0.4 s later, and it left
Snorlax in against Cobalion for 50 s.

**Second Ultra League set, Virizion / Shadow Snorlax / Feraligatr (2026-11-22): 2-3.** 24 of 26 minigames Excellent.
Game 5 the owner put down to Virizion's throw timing against Florges, and the log agrees: its first Leaf Blade was
paid for as a Double Kick landed (72.7 s), but a fast tap went in during the engine's 85 ms decision and started
another Double Kick (1.5 s); look_ahead had not armed (no button reading for 3 s before, and its capped answer
varies: a replay armed at the same point). The second Leaf Blade went off as paid for and lost the charged-move tie to
Florges's Disarming Voice.

**The team after: Melmetal / Blastoise / Skeledirge** (the owner's choice; Registeel needs Zap Cannon TM'd off).
Team search for the lead, 1,500 battles each with Skeledirge and Blastoise, trained bot both sides (±0.025):
Registeel (Lock On, Flash Cannon, Focus Blast) 0.63, Melmetal (Thunder Shock, Double Iron Bash, Dynamic Punch) 0.63,
Melmetal DIB / Superpower 0.61, Dynamic Punch / Rock Slide 0.57, Superpower / Rock Slide 0.53; the Virizion team
0.43. Button sides off the recordings: Melmetal DIB left, Dynamic Punch right; Blastoise Hydro Cannon left, Skull
Bash right (fast move Water Gun: the buttons rose by 6.3, 8.9, 9.4, 18.9, steps of 3); Skeledirge Shadow Ball left,
Torch Song right.

Fire pattern (`data/minigame/android/type_fire.json`) from 7 Torch Song minigames: on 3 held out it passes over 83% of
sightings, the sweep 54%. Torch Song on the sweep: 5 Excellent in 7. Since the pattern: 39 of 40 minigames Excellent
in training (one Skull Bash Great), then 33 of 33 in the league set.

**Long fast moves (Skeledirge's Incinerate, 5 turns, 2.5 s).** The owner: "do not over tap". A fast tap late in the
Incinerate that pays for a throw puts a whole Incinerate before it. Tried first and dropped: holding the taps until
near the end of each Incinerate counted from our hit seen on their bar; Incinerate steps their bar two or three times
(0.5-0.8 s apart), and one battle had no fast move for 7 s. What stands: no fast taps while the Incinerate under way
pays for a charged move (on the count when the buttons give no reading: they did on about 1 frame in 10 for
Skeledirge; hits under 1.5 s apart not counted); none while a throw decided on the count waits for the buttons; once
paid, a fast tap only after two 'fast' answers in a row (the capped search flips between them). Armed holds and
pauses need a fast tap since the last one ended: Skeledirge once stood armed for 6 s with no move under way, re-armed
every 3 s. Skeledirge's throws, time from tap to throw: before, 3 of 7 an Incinerate late (2.5-3.4 s); in the last
training battles and the league set, 1.0-1.7 s but for one (3.25 s, the flip that the two-answer rule is for).

**League set with Melmetal / Blastoise / Skeledirge: 2-3.** Lost to Skeledirge / Galarian Moltres / Feraligatr,
Skeledirge / Poliwrath / Jellicent, Talonflame / Cresselia / Venusaur. Blastoise threw Skull Bash with Hydro Cannon
paid for, at Poliwrath (Hydro Cannon resisted) and at Cresselia (78 HP, a shield: Hydro Cannon 44 for 40 energy and
a second two Water Guns later, against Skull Bash 59 for 75). The engine's trained bot (Great League) chose Skull Bash
6 of 6 on both; the search rated Hydro Cannon above it at Cresselia (0.192 to 0.175) but by less than the 0.03 edge it
needs to overrule the bot (Skull Bash also raises Blastoise's defence, which the bot may value). The owner's rule,
now in (`prefer` in the team file, `Player.owner_prefers`): Hydro Cannon whenever paid for unless not very effective
on the one out. The lasting fix is Ultra League networks.

**Later sets the same evening (Melmetal / Blastoise / Skeledirge): 1-3 (plus a matchmaking timeout the game counted
for us, 2-3 on its card), then 3-2.** Two tracking faults found in the losses and fixed on `ultra-league`:
- Our bar was credited to the Pokémon believed out while a switch was still unconfirmed: the game had Blastoise in at
  full health 2 s before the header named it, and Melmetal, at 30%, was put at 186 of 187; 48 s later the engine sent
  it in against Walrein's Earthquake. Now no bar reading for ours while a switch is under way (b81dda20).
- Their name was cut too tight (`FOE_NAME` 76-106): after Steelix switched to Blastoise the reader found no text for
  100 s, so the bot kept to Steelix, left Skeledirge in against Hydro Cannon and declined six shield prompts while
  Skeledirge and our Blastoise fainted. With 6 px above and below (70-112) the same frames read Blastoise (589dbeff).
Still open: a shadow opponent is taken for the regular form (the header shows no sign: "CP 2486 Raikou" for a Shadow
Raikou), so damage both ways is 20% off; it could be told from our hits on its bar. Shields: the trained bot spent
both on Melmetal at 58 and 45 HP against Jellicent and the back line met Shadow Raikou with none; the Ultra League
networks (task 48) are the fix to try first.

**The day's 26 Ultra League league games (2026-11-22, scratch `day_review.py` over the logs): 12-14.** Virizion /
Shadow Snorlax / Feraligatr 3-4, Melmetal / Blastoise / Skeledirge 9-10 (each with one win by the opponent leaving).
Minigames, in the sets scanned: 90 Excellent in 94. Melmetal team, 128 throws: median 1.35 s from tap to throw, 12%
over 2.2 s (the Virizion team 28%), 4 not taken. Where the logs show what lost:
- **Their charged move first when both threw: 26 times in 19 games** (9 in 7 with Virizion). Not yet split into
  charged-move-priority ties against our own lateness.
- **Fainted holding a paid charged move: 7 times in 19 games** (Melmetal 3 with Double Iron Bash, Blastoise 2 with
  Hydro Cannon, Skeledirge 2 with Shadow Ball); throw-before-fainting did not fire in time.
- **Who is out lost after a faint in most games** (`active_corrected` 1-3 a game, `fainted_unprompted` in 8 of 19):
  the game sends the last Pokémon in without a prompt and the bot notices seconds later.
- Shields: both spent in 9 of 10 losses, sometimes early (both on Melmetal at 58 and 45 HP against Jellicent).
- Against: Tinkaton 6-0, Skeledirge 3-4, Giratina (Origin) 1-3; Ampharos, Venusaur, Jellicent, Cresselia, Melmetal,
  Blastoise 0-2 each.

**Their energy at their throws, and farming down (2026-11-23, logs of 2026-11-22, branch `ultra-league` 879e2888).**
At 138 named charged moves of theirs in the Ultra League games, the top of the tracker's range was short of the move's
cost 36 times (26%), by more than one fast move 17 times, by more than two (the engine's `FOE_MARGIN`) 7 times. Guessed
and inferred fast moves were short about as often (24% and 28%). Their hits were seen almost only while the turn clock
ran (506 against 5), so the clock's stops look like real pauses; the shortfall at the throw is mostly the look before it
coming late. The 7 big misses (18 to 50 short) look like a Pokémon coming back in, or who is out being lost. What it
cost: `farm_down` (hold a paid move, finish them with fast moves) read the bottom of the range and counted their charged
move only with no shields left. Of 23 holds, in 10 they threw first, 9 of them with the move already counted in reach
and a shield up: 5 shields spent, 5 hits taken, one faint (Torch Song paid). Now it reads the top plus one fast move and
does not farm with any charged move of theirs in reach, whatever the shields (`tests/test_farm_down.py`). Not yet
played.


**Their energy: what makes the count wrong (2026-11-23, branch `ultra-league` 0b9935c4).** A replay of the tracker on
the logged looks (`scripts/live/replay_tracker.py`, under a second for a day; same count as logged at 91% of looks)
scores it at their named throws. (1) The countdown disc was taken for their throw after nearly every throw of ours (it
is up while they choose whether to shield ours): 57 of 62 countdowns had no move of theirs after, and each put their
energy at nothing. Now only with no shield of ours and no throw of ours in 18 s (`countdown_is_theirs`): short at 18
of 91 throws (was 22), by more than a fast move at 7 (was 10). (2) The turn clock matches the fight time; the rest of
the shortfall is the rhythm restarting late: a new Pokémon counts from the look that reads its name, a charged move from
the first look after it, and a hit seen resyncs to the look's turn, each a turn or two after the event. Restarting two
turns earlier and resyncing one turn earlier cut the short throws to 4 of 91, but the count's surplus at their throws
rises (median 18 to 40), and with their energy never on screen the logs cannot tell holding from overcounting: the
knobs (`Tracker.SEEN_LAG`, `RESTART_LAG`, `RESYNC`) stay at the old behaviour until there is a truth to fit them on.
(3) One big miss was who is out: Talonflame came in for Florges and was taken for Florges until its name was read 7 s
later.

**Who is out and who fainted (2026-11-23, branch `ultra-league` f5b35e63, 887e8af3).** (1) Of 575 changes of theirs in
308 logged battles, 34 reached the tracker over 2 s late: the name was read just before a charged move and handed over
only at the look after it. 25 had a throw of ours go at the newcomer (Leaf Blade meant for Swampert hit Giratina), 2 a
shield call made on the one gone. A new name of theirs now gives a look at once, is handed over at the shield prompt
(`Tracker.their_active_seen`), and drops a throw of ours still waiting to start unless ours is low. (2) The counters of
Pokémon left lag the names by a look to 10 s. A fall the tracker had already counted was taken for a faint to come, and
the next one to leave was put at 0 HP; a change of theirs followed by the counter was kept as a switch; a hit taken off
by the rules (bar unread, a shield counted late) put Pokémon at 0 that lived on. Replaying 2026-11-22's 57 battles,
Pokémon put at 0 HP that later came out with health: ours 20, now 2; theirs 21, now 1. One of these left Melmetal, alive
on 1%, off the bench at a replacement prompt, and the bot tapped for one card where there were two until the game chose.
A change of ours found with no switch tapped (our last sent in unasked) no longer starts a switch timer.

**Shields counted late (2026-11-23, branch `ultra-league` 70e246a0).** The header's shield counters lag. 341 of 342
shields of ours (2026-11-22) were not yet counted at the look that brought their move, so its whole damage came off our
health until our bar was read again; the player now tells the tracker when it shields (`Tracker.my_shield_used`). Our
throws reach the tracker as our minigame ends, before they choose to shield, and their counter fell 0.5 to 5 s later in
215 of 222 cases in November; if it falls before their bar is read, their health goes back. Replaying 2026-11-22, our
health off by over 20% of max at the first bar reading after their throws: 46 of 153, now 30. Theirs barely changed
(56 to 53 of 251): 20 of the 33 big misses were shields their bar showed before the counter (the bar then sets it right,
1 to 5 s after the throw), and 13 are our damage estimated too high (their stats are guessed).

**Their energy against the truth; health; bars; a crash (2026-11-23, branch `ultra-league` 57c0245a to c8e765ea).**
(1) Truth: the owner's recordings, players' own energy off their buttons at their throws (the cleanest, 23 throws),
show them throwing about one fast move past the cost (quartiles -2 / 10 / 22; the buttons lag a hit). The public
clips' buttons were too noisy (a third below cost), and counting their hits frame by frame too (the bar flickers 2%).
Against it the live count was not low on balance (median 18 over at their throws) but short at 18 of 91: moving the
restart timing earlier would only add to the surplus. (2) The shield prompt's call (no margin) used the count of the
last look, a median 1.7 s before, without the fast move under way or the fight since; now `their_energy_at_throw`
(short at 2 of 91 in the replay). (3) The engine's view at their throw, as its simulation adds the move under way,
was short with no margin at 8 of 91, with 1 at 1, with 2 at 0 (2 put them a median 46 over the cost): `FOE_MARGIN`
2 -> 1, at the prompt too. (4) Our health after their throws, over 20% off the next bar reading: 46 of 153 before
the shield fix, 30 after, now 17: a move named after its look now has its damage taken off or put right, a bar still
showing the health from before the hit waits for the name, and a reading far below what their fast moves could do
(a bar filling as ours comes in) waits for a second one. Their charged damage on ours, where our bar was read
before and after, came to 0.97-1.06 of the rules in 12 of 15 hits: the damage model is right. (5) The bar reader,
checked on frames of the live battles' own recordings: the phone's yellow at a third of the bar is (253, 249, ~122),
past the reader's blue limit of 120, so bars read 1 to 3% or not at all; now read (our bar on 62% of fight frames,
was 52%; theirs 56%, was 51%). (6) A dry run of the live player on a recording (`scripts/live/replay.py`) stopped
at the first correction of which of ours is out (a log field named `kind`); fixed, both dry runs complete. Not done:
shadows (their aura is not readable in the field view, and no clean hits of a shadow of theirs to check damage
against), and their health after shielded throws of ours (the shield shows only once their bar is back).

**Closing the rest before real battles (2026-11-23, branch `ultra-league` f8d39aa6 to 95cbaa37).** (1) Header counts
of Pokémon left and of shields: two readings in a row agreeing on fewer are taken at once, not when three of five do
(31 falls on four recordings seen 0.5 to 1.6 s sooner, none that did not hold). With the pale-yellow bars, after 11
throws of ours they shielded their health was known as the fight came back in 10, 0.27 s after in the 11th. (2)
Shadows of theirs from the damage of their charged moves on ours (two or more measured hits, median 1.13 or more of
the rules'; their hits on our Shadow Snorlax came to 1.16 and 1.21): replaying the day, Raikou in 185258 (1.21,
1.35), in purple flames on the recording; the live player's dry run named it raikou_shadow. (3) A counter fall
already accounted for is no faint at a change either, and our header's type icons do not bring back a fainted one:
ours wrongly at 0 HP, 2 -> 1 (the last a misread in the old log's own beliefs). Theirs, 1: Steelix for their
Blastoise for 80 s in 184812, from the name area before 589dbeff (the old area reads "Blastoise" as nothing). (4)
The throw dropped when theirs changes, on the real frames of 172555 (Luxray to Magnezone): dropped after 3 taps, 1 s,
not the 3 s of taps and the throw at Magnezone of the real battle; also once in the dry run of 185258. (5) A restart
of their count 2 turns earlier in place of `FOE_MARGIN` 1 scored the same at their throws (2 of 91 short) but made our
health worse after their throws (17 -> 21: more of their moves affordable, the wrong one guessed): kept the margin.
(6) Task 48's files merged into `ultra-league` (317abec6); its evaluation is used only with
`POGO_EVAL=runs/ul-eval/eval.npz`, the owner's choice. Dry runs of 191031, 162928 and 185258 complete.

**Our health after their charged moves, last round (2026-11-23, `ultra-league` d33a0583).** Measured against our bar
1.5 s or more after the look that brings their move (it lands a second or so after that look, its banner still up;
the first reading is often the bar from before it): over 20% off at 10 of 144, now 7 (mean 5.1% of max HP). Of the 7,
3 are fixed in code the old logs predate (the name area, the switch-bar fix b81dda20, the newcomer's bar now not
credited within 6 s of a switch tap); 4 are two of their moves affordable and none named until the next look. Taking
off the lesser meanwhile made it worse (16 of 144), so the damage waits for the name. A reading under 40% of a hit
just taken off is held 3 s as the bar from before it; at the look that brings their move the doubt allows only it (1
if we shielded). Replays at the end: their energy at their throws short at 1 of 91 (FOE_MARGIN 1, none by more than a
fast move); Pokémon wrongly at 0 HP, ours 1 and theirs 1 (both beliefs of the old logs, fixed in code since); dry runs
complete.

**What our decisions saw, and the margin (2026-11-23, `ultra-league` bfc4d60d).** Scored on the tracker's health after
each look's update, from the look that brings their move until our bar shows the hit, with the old logs' false
"their throw" after our own throws filtered as `countdown_is_theirs` now does: a decision saw our health over 20% off
after 16 of 109 throws of theirs, now 8 (3 in code the old logs predate, 2 in battles before the name area's fix):
their unnamed move's least damage is taken off at once, the named one's when named. The margin: with none, 8 of 91 of
their throws come short of the count (none by more than a fast move but one); 5 are Pokémon whose fast move was only
guessed, but counting those at the fastest likely rate leaves 6; a restart 2 turns earlier matches the margin at their
throws but makes our health worse (more moves affordable, the wrong one guessed). `FOE_MARGIN` 1 stays: it is the
engine's allowance for a fast move of timing the screen does not give.

**Their fast-move timing (2026-11-23, `ultra-league` 541a4865).** On every frame of eight recordings: the fast move
assumed was rarely why the count fell short (at 6 of the 8 throws short with no margin it already charged as fast as
any they could have; Arcanine's Fire Fang for a likely Snarl is the exception). Their hits were the trouble: the
detector on our bar (2 px falls) found 61% of those landing while our bar showed, as many of their fast moves take 1
to 2% of it. A finer one (`FineSteps`: 1 px, median of 0.23 s, held 0.07 s, timed at its first reading) finds 86%; with
its hits the count at their named throws in those battles fell short with no margin at 3 of 33, not 8, at the same
median over the cost (4 at half the frame rate). Now live for their hits; `FOE_MARGIN` stays 1 until live battles
with it show the shorts at no margin.

**Training battles on the moto g stylus (2024), 2026-11-23 (`ultra-league` a0059cd0).** Five Ultra League battles
against the Team Leaders, all won, no errors; their hits seen live as on every frame of the recording (9 and 10).
Three faults, fixed: a night arena's ground and court lines after our Double Iron Bash taken for the replacement prompt
on 2 frames (Melmetal put down as fainted, "Skeledirge" tapped; the prompt must now be up 0.3 s, real ones stayed 0.59
to 2 s); the type icons held off from Melmetal, out, for 7 s by that false faint (now only when the count of ours left
shows the faint); the newcomer's-bar check refusing Skeledirge's own bar after its switch was seen (now only while
the switch is not). The Team Leaders threw few charged moves (2 named after a prompt): too few to judge the margin.

**Ranked loss, 2026-11-23 (214336, `ultra-league` a1192d50).** Against Excadrill, Giratina and Charizard: Skeledirge
on 17 HP and then Melmetal on 67 went into Charizard with Blastoise full on the bench (the owner: "we should've just
brought in Blastoise and killed it"). Skeledirge was the engine (the Great League evaluation); the Ultra League one
from task 48, asked on the same view, sends Blastoise, and is now the default in Ultra League. Melmetal was the
tracker: Skeledirge fainted 2.6 s after our switch, and the rule for a counter lagging a change took our switch for
Melmetal's faint; at the prompt the bot tapped for one card 20 times until the game sent Melmetal in. Fixed: a switch
we tapped is never reread as a faint, and the prompt's two cards are read by name (it only comes with two to choose
from). No more ranked sets until the owner says so.

**The screen reader, 2026-11-23 (`ultra-league` 60583ae8).** Health bars over bright Pokémon (our bar over Melmetal,
read on 55% of its fight frames): the cream border is low in blue; a border's mean now counts if the bar is closed at
its right end. Through `bars_held` on every 2nd frame of three battles: our bar given out on 75% of fight frames (73%
before), theirs 79% (77%). With the pale-yellow fix earlier, both were ~62-67% on 2026-11-22's looks. The rest, on
the frames checked, are covered: our Shadow Snorlax's purple flames over its bar, move effects, words over a bar, a
Pokémon coming in, camera angles. Our energy reads on ~75%: the misses are see-through empty buttons over dark
ground (measured near-full, rejected by the names, which say not paid) and lit buttons whose icon breaks the fill
(rejected though the names say paid); paid or not stays known from the names.

**Ranked 2 and 3, 2026-11-23 (`ultra-league` da2deca6).** A win (224221) over Venusaur, Cresselia and Walrein, with
the new Ultra League evaluation (task 48's `runs/ul-eval/eval.npz`, now the default when the league is 2500), and a
loss (225724) to Talonflame, Snorlax and Walrein. Melmetal led into Talonflame and stayed in for 37 s; the engine
rated staying even. Simulated one on one from the start: Melmetal -0.04, Blastoise +0.66, Skeledirge -0.23. Snorlax
came in during our Double Iron Bash and its name was read 8 s late; its Earthquake (65) came when our count said 48
to 56 and was not shielded. Snorlax's fast move takes one turn, so a turn of error is a whole move: the margin on
their count is now at least two turns of their fast move (one move for longer ones). Replaying 2026-11-22's 91 named
throws, that left none short (one move: 1 short) at a median 42 over the cost (40). Snorlax's Earthquake stays short
under every margin tried; the count was off because the name came late.

**Ranked 4 and 5, 2026-11-23 (`ultra-league` 06500e58): the set ends 3-2.** 231238: Articuno and Politoed's player
quit at 90 s (we had three left and a shield, they two and both shields). 231509: a full win over Galarian Weezing,
Feraligatr and Virizion in 230 s; all six of their charged moves came at or over the count at the throw, four of ours
went before fainting. Galarian Weezing was named plain Weezing at two looks and two shield prompts: its two type
icons fade in one at a time, and one icon fits no form, which gave back the usual one. The reader now keeps a form
unless icons that fit a form, no fewer than before, say otherwise; a dry run of that battle read no plain Weezing.

**Skeledirge stopping its fast taps, 2026-11-23 and 24 (`ultra-league` 8ccf618f, 625b6af7, f90417eb).** The owner
noticed Skeledirge often not tapping. Its stops over 1 s with no charged move, shield or switch inside were holds of
about 3 s each, longer than an Incinerate, of two kinds. The slow pauses on the count (232848, 83 and 93 s) went
with 8ccf618f: none in the three battles since. The rest were holds armed for a throw that the move under way
would pay for, made at the very reading that showed Incinerate landing: the taps before it were the landed move's,
the hold stopped the rest, and no move was under way. In 235319, played with both earlier fixes, Skeledirge was
armed for Shadow Ball as the buttons rose 18 to 37 (read right: the recording's buttons stay at 37) and stood until
the hold ran out 2.9 s later. Over 11-22 and 11-23, 42 of Skeledirge's 143 holds were armed at a landing; most ran
out (23, against 8 that fired), where those armed mid-move mostly fired (45, against 29). A long fast move is now
armed only after a fast tap a turn after the reading last moved by half a fast move or came back from 1.5 s unread,
measured from the reading at that change, as the fill rises over several frames. Dry runs: 235319 armed 0.75 s
after the landing and has no stops left; 234155's two holds that fired live fire at the same moments in two runs;
234825's holds as live. Not yet seen in live battles. Two dry runs of 234825 stalled (no frames, then the timeout)
and a third ran through: the replay harness, not the player.

## Mega Catch Cup: Great League Edition (2026-11-24, `ultra-league` 84250acf): **3 training wins, 3 ranked wins**

The owner's party: Clodsire 1499 (lead), Thievul 1499, Snorlax 1500 (`data/team_owner_mcc.json`, party `owner/mcc`;
run with `--cp 1500 --party-key mcc`; `run_gbl.py` finds the cup's card by its "Great League" words). Moves read off
the training recordings, not the defaults: Clodsire's buttons are Stone Edge left, Earthquake right (with the defaults'
order the bot threw Earthquake each time it meant Stone Edge); Thievul's right button is Play Rough (the fills stand
1.75 to 1, so it costs 60; the default was Icy Wind), Sucker Punch (+7 a step); Snorlax Psywave (+4 a turn), Body
Slam, Earthquake. Clodsire's fast move is Poison Sting or Mud Shot (the same energy; not yet told apart).

Spark, Candela and Blanche beaten; the three ranked battles of the set won (set at 4 of 5), then stopped on the
owner's two remarks:
- **Great on charged moves.** 29 minigames: Stone Edge Excellent 9 of 14, Earthquake 3 of 4; Night Slash 8 of 8,
  Body Slam 3 of 3. The detector counted 87 to 100 icons per Stone Edge and Earthquake minigame against 32 to 55 for
  the others: probably Clodsire's brown body taken for Rock and Ground icons (not yet checked on frames).
- **Not attacking after moves.** Our taps start again 0.1 s after the minigame and about 0.3 s after the fight is
  back (114.3 s to 114.6 s on 174318); after their moves at the fight's return. The stand-stills are switches decided
  right after our own throw: the bench taps go during the attack's animation and the game ignores them, the 3 s
  re-tap window runs out in the close-up, and the switch shows only after the 5 s "not taken" and a retry (174318:
  decided 111.1 s, Snorlax in at 117.5 s). Five switches not taken in the three battles.

**Fixes (`ultra-league` 7c964bf3).**
- Graded per minigame, the Greats were mostly the swapped buttons: all 4 in training were Earthquakes swiped
  with Stone Edge's pattern or the reverse. In ranked, with the order fixed, Earthquake 3 of 3 and Stone Edge 6 of 8
  Excellent; Clodsire's body was not being chased (the stroke chases real icons and falls behind them). The rock
  pattern now keeps the 95 icons of 2026-11-09 and adds 85 learnt on today's 7 ranked Stone Edges: leaving each out
  in turn, the path passes 86% of its sightings, against 80% for the old icons alone and 79% for today's.
- Switches: the re-tap window (3 s), the "not taken" verdicts and the 5 s are counted in seconds of fight on screen,
  not on the clock; the bench strip is taken afresh when the fight is back; and a correction to the Pokémon last
  tapped for starts the switch timer from that tap (173951: a switch judged not taken had gone in, and the next was
  tapped ten times while the game's timer ran). Dry run of 174318: re-taps from 114.6 s, as the fight came back,
  against the retry at 116.5 s live. Tests 428 OK, `check_pvpoke` 108 of 108. Not yet seen live.
- **Live with the fixes, the set's last battle (181307): won, the set 4-0.** Both switches taken: 1.0 s after the tap,
  and one decided right after Body Slam's minigame in 3.8 s (three re-taps, the attack's animation included), against
  2.9 to 6.4 s and a retry before. Minigames 4 of 5 Excellent; Stone Edge Great again (6 of 9 in ranked today).
- **Stone Edge: three strokes tried, none better than chasing what is seen.** The rocks fly in from the left edge
  along five rows (y 0.22 to 0.75) at up to 0.9 of the width a second and settle a third of the way across; frames
  reach the player 0.1 to 0.2 s old. Ratings, Excellent of all:

  | Stroke | Where | Excellent |
  |---|---|---|
  | Chase the rocks seen (as before, now again) | ranked 173604 to 181307 | 6 of 9 |
  | Learnt path only (`PREDICTED_FIRST`, 8ed4e9e9) | ranked 184005, 184319 | 0 of 4 |
  | Chase, led by each rock's speed (`LEAD_TYPES`, 55d859b8) | training 184901 to 185313 | 9 of 14 |
  | Sweep the lane at x 0.12, chase past x 0.26 (`LANE`, 1a048935) | training 190053 to 190516 | 7 of 16 |

  The learnt path scored 82 to 86% of the icons' sightings passed over against 61% for the live chase, and was the
  worst live: that score does not tell the rating for Rock. A rock template (`cut_icon_template.py`) matched the
  symbol but scored as high on the status bar and the ground. All three are off; the code is kept with tests. The
  rest of the set (3 of 5, all won) waits. Next: learn from the owner's own Stone Edge swipes.
- **Stone Edge fixed: a fast oval, the owner's way (`ultra-league` 22b0fe30).** `scripts/live/watch_owner.py` records
  the screen and the owner's touches (adb getevent, read only, nothing sent). The owner's 4 Stone Edges in training,
  all Excellent, were each one touch of 7 to 9 loops of a narrow tilted oval mid-screen (fitted: centre 0.62, 0.62;
  semi-axes 0.43 and 0.12 widths; tilt 121 degrees; 0.61 to 0.88 s a loop), letting the rocks come to it, not
  chasing them. Tried in training (`train_loop.py --practise STONE_EDGE --stay`, no rating):

  | Stroke | Excellent |
  |---|---|
  | The owner's longest swipe replayed as recorded | 0 of 6 |
  | The fitted oval at the owner's pace, 0.74 s a loop | 0 of 6 |
  | The same oval at 0.3 s a loop (the owner: "do them way faster") | **11 of 11** |

  `OVALS` in play_android.py: Rock swipes the oval from the clock, the detector run only in the first 1.2 s (which
  move's minigame it is). Ranked, the set's last two battles (202109, 202156): both won, the set 5-0; minigames 6 of 6
  Excellent, Stone Edge 2 of 2. Other types still chase what they see (Night Slash Great once in 12 today).
- **Next set (203157 to 204342): 4-1.** Minigames 32 of 32 Excellent (Body Slam 13, Stone Edge 8, Night Slash 6,
  Earthquake 5); 9 switches seen, 1 not taken. Rank 11 and its rank rewards claimed before the set, on the owner's word.
- **The loss (204342: Empoleon, Beedrill, Tinkaton).** Mechanics clean (minigames all Excellent, the one switch taken);
  it was lost on move choice. Damage shares by the simulator, PvPoke default builds:
  - Lead Clodsire against Empoleon: Poison Sting does 0.8% of Empoleon a hit, Empoleon's Hydro Cannon 50% of
    Clodsire. Clodsire threw Stone Edge (27%) twice into both shields and fainted to the next throw on 32 energy;
    its Earthquake (100% of Empoleon, 72% of Tinkaton) was never thrown. The engine never asked to switch it out.
  - Snorlax against Empoleon with no shields left: Body Slam (25% of Empoleon) at 40 energy, where Earthquake (95%)
    was 25 energy, about 3 s of Psywave, away, Snorlax on 93% with 2 shields (66.5 s). Asked again on the logged
    view (`engine_view.py 20261124-204342 66.5 5`): Body Slam 5 times in 5. Snorlax threw Body Slam 4 times in the
    battle and Earthquake never, Beedrill (Ground super effective) included; it ended on 2%.
  - Thievul was left against Tinkaton, which resists all three of its moves (Night Slash 15%, Play Rough 23%), and
    lost. Not yet asked of the owner: switch the lead out of Empoleon to keep Clodsire for Tinkaton.
- **Why the engine threw Body Slam (the owner: look into it).** Its look-ahead plays each option 20 steps on and
  judges where it stops. After holding, Snorlax's Earthquake knocks Empoleon out inside the look and the position is
  judged on an imagined next matchup (worth 0.50); after Body Slam the look stops mid-fight, Empoleon on 17 HP, before
  the cost of the slower kill comes due (0.63). The trained bot alone would have held. Judged at the same game turn
  for both, 40 turns on (`judge="turn", horizon=40`, an existing setting): hold 0.66 against 0.48; played to the end:
  0.53 against 0.55.
  - On today's 84 logged throws it changes 17, with a pattern: against no shields it saves for the big move (Body
    Slam into Empoleon, Beedrill, Chimecho; Night Slash into Minior), against shields it baits with the cheap one
    (Body Slam over Earthquake into Skarmory and Abomasnow with 2 shields up).
  - Under the live 300 ms cap it is cheaper: 22 ms a decision (median; worst 51) against 55 (worst 298), every look done.
  - The exam (`scripts/exam_variants.py`, its parser now takes words and whole numbers), 36 positions: the owner's
    answer 16 against 13 for the live engine, KingMagikarp's 22 against 20, both agreeing 15 of 26 against 13.
    Task 35's simulator grid (8 samples, older build): head to head 50.2% ± 1.8, crowd +0.9 ± 2.9, PvPoke +4.2 ± 3.5.
  - `POGO_ENGINE="judge=turn,horizon=40"` runs it live (ultra-league); the default is unchanged until the owner says.
    Not measured at the live 32 samples on a fresh seed.
  - **On by default live since `ultra-league` d81dea84** (the owner: "turn it on"); `POGO_ENGINE=""` for the website's.
- **Bad leads (the owner's rule 5; the owner: "it should switch out of an empoleon lead").** At the start the engine
  kept Clodsire in against Empoleon (staying 0.53 to 0.59 against 0.46, for Earthquake's one hit) though the
  one-on-one is -0.55 (Snorlax -0.08, Thievul -0.12). `safe_swap` (`ultra-league` 55facf52): at the
  first look naming their lead, ours at -0.3 or worse in `agents.duel` and a bench Pokémon 0.3 better: switch to the
  best. On the day's 14 ranked leads it fires for Palossand and Jynx (the engine had switched at 1.6 s anyway) and
  Empoleon. Dry run of 204342: switch to Snorlax tapped at 1.7 s. Not yet seen live.
- **Next set, with both on (213313 to 214006): 1-2, stopped after 3.** The second loss (213612: Kingambit,
  Gastrodon, Palossand), the owner: "so many opportunities to win. thievul should've stayed in against the palossand.
  we could have one shot the kingambit with earthquake instead of throwing resisted stone edges". Both were the live
  player's low-health rules, not the engine (`ultra-league` 40a7c3de):
  - `save_the_low_one` switched Thievul (25%, both shields) out of a shieldless Palossand, which its Dark moves hit
    super effectively; one on one +0.06 staying, Clodsire coming in -0.04. Now it stays in when it wins from here
    (duel >= 0) or does as well as the best coming in.
  - `better_soon` threw Stone Edge (35 damage, resisted) with Clodsire on 56 HP, 55 energy and a shield, where
    Earthquake, two Poison Stings away, did 128 to Kingambit's 102: it gave up the wait because Kingambit could reach
    Foul Play meanwhile. Now, with a shield left and the bigger move a knock-out, it waits.
  - Dry run of 213612: Thievul kept in at 94.6 s; Earthquake waited for at 139.7 s. Clodsire's Stone Edge into Palossand
    at 121 s (resisted) was the engine's and is not changed.
- **The first loss (213313: Zoroark, Hawlucha, Meowscarada).** Thievul shielded Zoroark's Sludge Bomb at full health
  against a Zoroark on 14 HP (67 s); Snorlax, on 74% with the last shield, did not shield Hawlucha's Flying Press
  (super effective) at 86.9 s and was left on 1 HP; asked again, the engine does the same at both, 6 of 6 (shield
  calls, the owner's to judge). Snorlax then fainted with Body Slam paid for: the count said 40, the buttons unread
  over its white for 3.7 s, and a count-only throw wanted a fast move's margin. Fixed (`ultra-league`, after
  40a7c3de): under 10% health the count at the cost is enough. Dry run: Body Slam tapped at 92.7 s. Thievul then took
  Hawlucha to 6% and lost.
- **The set finished with the fixes (221014, 221110): both won, the set 3-2.** Minigames 8 of 8 Excellent. The new
  rules (bad lead, the low one kept in, waiting for a knock-out) did not come up in either.
- **Set 5 (223136 to 224530): 4-1.** Minigames 27 of 28 Excellent (one Body Slam Great). With the latest code in the
  last two (both won): a low one kept in ("it wins the matchup") and Earthquake waited for, in 224243. The loss
  (223752: Tinkaton, Stunfisk, Skarmory) not yet looked at.
- **Shield to win (the owner: why not shield Thievul against Trevenant?; `ultra-league` e3bcd2d6).** 223454, 33.4 s:
  Thievul on 41 HP with two shields, Trevenant on 16 of 131, Seed Bomb (45) knocking Thievul out; the engine let
  it, 6 of 6, and the answer to a Trevenant our lead only draws (+0.02) was lost. `shield_saves_the_matchup`: when
  their move knocks us out and, shielded, we win the one on one from here, shield. The 9.0 s Seed Bomb (to 50%,
  not shielding +0.65 against +0.30) and 213313's Flying Press on Snorlax are left to the engine. Dry run: shielded
  at 33.4 s (there the engine did, on a lower estimate of Trevenant's energy).
- **Set 6 (225655 to 231000), everything above on: 5-0.** Minigames 29 of 29 Excellent. `waiting_for_better`
  (Earthquake) in 3 battles, `shield_to_win` twice (Super Power, Aerial Ace), `save_the_low_one` twice; all won.
- **The day on the owner's account: 25-4 in ranked** (sets 4-0, 5-0, 4-1, 3-2, 4-1, 5-0), 13 training wins.
- **Spare account, Mega Catch Cup (2026-11-24): Jellicent / Vigoroth / Stunfisk.** Order, by simulation against the
  day's 19 full opposing teams (trained bot piloting, opponents half trained, half varied rulebook; 2,000 paired
  battles, seed 8, confirming seed 7's 400): Stunfisk lead 88.9% ± 1.4, Jellicent / Vigoroth / Stunfisk 88.7% ± 1.4,
  Jellicent / Stunfisk / Vigoroth 88.3%, Stunfisk / Vigoroth / Jellicent 84.9%, Vigoroth / Jellicent / Stunfisk
  78.8% ± 1.8, Vigoroth / Stunfisk / Jellicent 75.6%: a Vigoroth lead about 10 points worse. The owner chose the
  Jellicent lead (party 1 on the phone, `spare/main`; "stunfisk is always a nice closer, just careful with grass
  types"). The stored moves (`data/alt_team.json`) confirmed in 3 training wins (232603, 232816 with Vigoroth kept in,
  232959 with Stunfisk): Jellicent Hex (+13 a 1.5 s step), Shadow Ball left, Surf right; Vigoroth Scratch (+4 a turn),
  Bulldoze left, Body Slam right; Stunfisk Thunder Shock (or Mud Shot: the same energy), Discharge left, Mud Bomb right.
  First ranked set (233516 to 234944): **5-0**; minigames 34 of 36 Excellent (one Discharge Great, one Surf unread).
  Second set (235732 to 001016): **4-1**. The loss (000629: Dusknoir, Tinkaton, Corviknight): Stunfisk, switched in
  against Dusknoir at 2.9 s, took Shadow Punch and Dynamic Punch unshielded and fainted with Dusknoir on 36%; Vigoroth,
  last, threw Body Slam (27, resisted) into Tinkaton at 147.6 s with 44 energy where Bulldoze (69, super effective,
  55 energy) was 11 away; asked again the engine holds, 6 of 6, but the throw came from a decision searched ahead
  during the fast move (`precomputed`), 0.01 s after a held one. At 172.4 s, on 12% with 40 energy, the low-health
  rule threw Body Slam where Bulldoze would have knocked Tinkaton (58 HP) out: the wait flipped off as two of
  Tinkaton's fast moves came to Vigoroth's 18 HP (believed Rock Smash, 9 a hit: exactly lethal; left as it is).
- **`hold_for_better` (`ultra-league`, after 09d730a5).** The 147.6 s throw: the engine, asked at the position one
  Scratch on (48 energy), rated Body Slam 0.03 over holding (0.55 to 0.57 against 0.52 to 0.54), past its edge once
  Tinkaton neared Heavy Slam. The same mistake as Stone Edge into Kingambit and Body Slam into Empoleon. Now: their
  shields down, ours above 35%, a move at least twice as strong 8 turns or less away: hold (or throw it, if paid
  for). Dry run of 000629: held for Bulldoze at 147.2 and 148.2 s.
  Spare account set 3 with it (002800 to 004045): **5-0**; minigames 29 of 31 Excellent (one Great, one unread).
  Set 4 (004726 to 005854): **4-1**. The loss (Rapidash, Mega Sableye, Toedscruel): at 79.35 s Toedscruel came in and
  the engine switched Stunfisk (35%) out, rightly, but to Jellicent (49%; one on one against it -0.27) rather than
  Vigoroth (full; +0.02); 6 of 6 asked again, its search rating Jellicent 0.42 against 0.32. Jellicent fell to Seed
  Bomb, then Stunfisk (the owner: "careful with grass types"). A 3v3 call of the engine's, seen once: not changed.
  Set 5 (011003 to 012151): **4-1**. The loss (Flamigo, Kecleon, Turtonator) was on matchups and timing: Stunfisk
  switched out of Kecleon to Vigoroth as they brought in Flamigo, whose Upper Hand (super effective) took both of
  Vigoroth's shields with the switch timer running; Jellicent, last, fell to Brutal Swing with Turtonator on 26%.
  Nothing flagged by the review; not changed.
  Set 6 (012902 to 014453): **4-1**. The loss (Clefable, Charjabug, Marowak): a grind against Charjabug's X-Scissors;
  Stunfisk's Discharges into it were a bait into its shield and, at 9% health, the move in hand (Mud Bomb, 1.9 times
  as strong, 5 energy away, not a knock-out). Shield calls the engine's. Not changed.
  Set 7 (015339 to 020728): **4-1**. The loss (Corviknight, Azumarill, Tinkaton): the Jellicent lead took Payback
  unshielded (75% to 7%) and fell; Stunfisk, last, lost to Tinkaton on 33%. The flagged Body Slam into Tinkaton in
  015640 was at 6% health with Bulldoze six Scratches away: right. Not changed.
  Then the daily limit (2026-11-25, 05:18). **Spare account: 30-5 in 7 sets** (5-0, 4-1, 5-0, 4-1, 4-1, 4-1, 4-1).

## The engine's win chances in the Mega Catch Cup ranked battles (Claude, 2026-11-25)

The engine's evaluation (`runs/eval/eval.npz`, the value its searches end on) was run again on every position the
live player logged, for 62 of the 64 ranked battles (two logs hold no positions); the script is
`.session_scratch/2026-11-24_mcc/win_chances.py` on the Mac. At the start (lead against lead, full health, two
shields each) it put the battles about even: 0.54 on average for the owner account (15 wins expected of 28, won 24)
and 0.55 for the spare account (19 of 34, won 29). Over both, 55% expected and 85% ± 9 won. Battles it gave under
0.45 at the start were won 9 of 10. The evaluation is trained on simulated battles between strong players (the
trained bot against the crowd and itself), so its start values measure the team matchup against good play; the gap
above them is the low-rated opponents' play. Nine of the 53 wins fell below 0.30 at some point and came back. None of
the 9 losses was hopeless at the start (0.33 to 0.59), and each was ahead at some point (highest 0.60 to 0.77),
where the wins mostly passed 0.80.

## Mega Catch Cup on the third account (Claude, 2026-11-25): **5-5 in two sets; the losses are shields kept**

The third account (`--account third`, Clodsire, Thievul, Snorlax, `data/team_third.json` with its IVs), the same
runner and engine as the day before.
- Set 1 (094029 to 095615): **4-1**. The loss (Mega Sableye, Hisuian Electrode, Tinkaton): Thievul, 29 of 127 with
  two shields, threw Night Slash (29) into a shieldless Mega Sableye on 43 with Play Rough (68) three Sucker Punches
  away; Sableye lived on 14 and threw Foul Play first. `hold_for_better` was off for two reasons: Night Slash's
  1-in-8 attack boost (any stat chance turned the rule off) and health under 35%. Fixed (`ultra-league` f928deca):
  only a sure stat change turns it off, and under 35% it holds when ours lives through the wait (their fast moves
  in it, and a shield for a charged move of theirs that would knock it out). Replayed on the recording: it holds
  at 87.8 s. The later Night Slash taps that "were not taken" came while Sableye's own move had the game paused.
- Set 2 (101143 to 102840): **1-4**. In the four losses six of ours fainted to a charged move with both shields up
  (Snorlax on 79 to Malamar's Superpower, Clodsire on 40 to Foul Play with Malamar on 13, Clodsire on 37 to Mega
  Sableye, Snorlax on 34 to Jellicent's Surf, Clodsire on 82 to Tinkaton's Gigaton Hammer, Thievul on 56 to Fly);
  the shields went later on the last one, once on Thievul at 12 health. The engine, asked 6 times on three of
  those prompts (`engine_view.py`), said no shield every time: its call, not a misread. Over all 90 Mega Catch Cup
  battles since 2026-11-24 this happened 9 times in 14 losses and 9 times in 76 wins. The owner's guidance
  (2026-10-11) is that letting a lethal move through with a shield in hand depends on the other matchups, so no
  blanket rule was added; asked the owner.
- The engine's start odds (`win_chances.py`) were 0.54 to 0.70 in set 1 and 0.50 to 0.62 in set 2.
- The owner, after set 2: "i think overall we just need the engine to be better about shield choices", and the rule
  left to me. **Both shields up and a charged move paid for that knocks ours out: the creators' call**
  (`players_shield`, `pogo/people_shield.py` from `people-shields`, the network fitted on 560 creator decisions; it
  shields 17 of the 19 such hits the engine let through on 2026-11-24/25). Everything else stays the engine's. Not
  measurable against bots (shielding more loses there); watched live.
- **Taps during their charged move** (the owner: "you forgot to tap again on thievul vs fisk", "you overtapped on a
  move with the snorlax"): 19 of 168 switch taps on the two days were not taken, 7 of them just after their move
  (6 of 7 on the 25th). 103647, 133.5 s: Thievul to Clodsire tapped as Galarian Stunfisk threw; the re-taps ran out
  in the move's animation and none went once the fight was back. 105943, 26.7 s: Body Slam tapped 0.7 s after the
  prompt for Vigoroth's Bulldoze, not taken, the count put under its cost, and 3 s of fast taps on 13 HP once the
  fight was back. Fixed (`ultra-league` 490e0b60, f0acf67c): a switch under way waits out their move and its re-tap
  window starts afresh (one more try after the 5 s verdict too); no charged tap for 6 s after a prompt (310 prompts:
  the first fast move landed 8.6 s after a shielded one at the median, 8.7 s unshielded), 3.5 s after their
  countdown, 2 s after their move's name; a tap not taken then, or with the button showing it paid for, keeps the
  count. Dry runs on both recordings: the switch re-tapped from 138.3 s, Body Slam held through Bulldoze and went
  a second earlier. `runs/live/override.json` (not in git) takes the owner's shield call for one of ours mid-battle.
- Set 3 (103647 to 110221): **4-1**; the last won in 8 s (Malamar's player left). Set 4 (111814 to 112955 and one
  more): 2-2 before its last battle; 112139 never became a battle (the runner counted it). In set 4 21 throws waited
  out their move, 6 of 6 switches went. No clear bot error in its losses (Umbreon, Tinkaton, Altaria; Gourgeist,
  Alolan Golem, Wigglytuff).
- **Earthquake Great** (the owner: "you just got a great charge on earthquake vs azumarill"): the day's ratings off the
  recordings (`grade_each.py`): Earthquake Excellent 11, Great 4 (one a mid-stroke switch to Body Slam's sweep);
  Body Slam 32 and 2, Stone Edge 27 and 1, Night Slash 29 and 0. Ground's icons come up in place for 0.7 s along a
  band (0.64 to 0.77 of the height): a fast flat oval over it (centre 0.52, 0.715; semi-axes 0.42 and 0.08 widths;
  0.3 s a loop) went **Excellent 14 of 14** in four team-leader battles (all won); made the default (48e6ccc0).
- Set 4's last battle (115431, Azumarill, Skeledirge, Bisharp): lost; Thievul's Night Slash into Bisharp one fast move
  short of Play Rough was the low-health rule declining to wait with no shields left, Dark Pulse (44) able to knock
  Thievul (43) out by our high estimate of their energy: not changed. **Set 4: 2-3.**
- Set 5 (120101 to 121525): **3-2**. 120101: a close endgame, Dunsparce on 4 HP throwing first while fast taps were
  held for a Stone Edge not yet paid for (the arming hold), not changed. 120840 (won): "Aron" read off "Lucario used
  Aura Sphere!" made a fourth of theirs and the engine failed on 42 decisions over 70 s; fixed in the tracker (a fourth
  species is a misreading; 1801d1ea; dry run: no errors). 121525 (the owner: "we had a move and we just sat there and
  let the hydreigon kill us"): Hydreigon's shielded Brutal Swing played out for 9 s after the prompt ("BLOCKED!" at
  188 s); the turn clock ran on the header and bars, our count went 39 to 67, Play Rough was tapped on the count at
  185 s, and the buttons hidden with their bar alone were taken for our minigame (the 2026-11-22 rule for moves with
  no Get Ready!): 5.6 s of swiping nothing, no tap when the fight came back, and Hydreigon threw first. Fixed
  (7a6d8f04): for 15 s after their move no charged tap on the count alone and no minigame from hidden buttons; dry
  run: Night Slash tapped on the buttons' word from 187.3 s.
- Then the daily limit (2026-11-25, 12:40 PT). **Third account: 14-11 in 5 sets** (4-1, 1-4, 4-1, 2-3, 3-2). The owner
  asked for the losses split by cause: of 10 looked at, 5 the engine's (shields kept, 4 in set 2), 3 ours (rules,
  tapping, timing), 2 no clear error; the issues the owner saw while watching were all ours (taps, counting, reading,
  the Earthquake stroke).

## Next season on PvPoke, and the third account's catch list (Claude, 2026-11-25)

PvPoke previews next season ("Daydream Destinations", branch `preview-december-2026`, served at
pvpoke.com/daydream-destinations/). Move changes: Rock Slide 70 power / 40 energy (was 75/45), Mud Bomb 75/50 (was
65/45), Dig 45 energy, Brutal Swing and Cross Chop 60, Heat Wave 85, the three Storms 70, Triple Axel 40 energy,
Psystrike 50 energy, Synchronoise 65/40, Rock Throw 4 energy a hit (was 5); new moves include Mystical Fire for
Clefable. In PvPoke's Great League ranks: Dunsparce 20 to 5, Vigoroth 26 to 8, Marowak 24 to 14, Galarian Stunfisk
89 to 16, Clefable 90 to 18, shadow Machamp 172 to 33; Clodsire 16 to 22, Thievul 18 to 25, Ninetales 14 to 34,
Carbink 32 to 125. Ultra: Clefable 36 to 6, Alolan Muk 37 to 12, Ampharos 50 to 20, shadow Greninja 125 to 25,
Typhlosion 209 to 36; Melmetal 12 to 28, shadow Snorlax 3 to 15. **The bot's `data/gamemaster.json` needs this
update when the season starts** (not done; check_pvpoke's 108 expected results would change with it).

The third account's storage was read off the phone (the owner's AutoGrind cleanup panel, read-only inspection, then
Cancel; and a storage search per family for its PvP names, candy and XL candy). The catch list against next
season's top 40 in each league is in the owner's own workbook (sheet "Next season"), not in the repo. The read-only
inspection lists only the Pokémon that are not favourites (123 of 289), so the favourites' IVs come from their names.

**Teams for next season from the third account's keepers** (2026-11-25; scratch `.session_scratch/2026-11-25_kim/
next_teams.py`): next season's moves and ranks (PvPoke preview), the trained bot both sides, against random threes
from PvPoke's next-season meta group (47 Pokémon each league, with its movesets); every three screened (48 battles),
the best 20 x 3 leads (240), the best 6 line-ups on a fresh seed (2,000, ± 2.2), then 600 against threes that include
Clefable at a random place. Great: the current Clodsire / Thievul / Snorlax **47.6%** (47% with Clefable); Clodsire /
Snorlax / Vigoroth **62.7%** (64%), the best without Elite TMs; Clodsire / Vigoroth / Corviknight (Air Cutter, Iron
Head) 65.2% (73%); Corviknight / Annihilape / Altaria (Rage Fist, Moonblast) 65.5% but **38% against teams with
Clefable** (the owner's objection; each of the three loses Clefable one on one). Ultra: Ampharos / Tinkaton /
Clefable 65.6% (63%) without Elite TMs; the account's Tinkaton has Gigaton Hammer (the owner): Tinkaton / Clefable /
Ampharos 69.2% ± 2.0 (65%), Clefable leading 69.1%, Ampharos leading 67.8%; Melmetal (Double Iron Bash) / Clefable / Ampharos
66.3%. Clefable is in all the best Ultra teams (Mystical Fire comes as a normal TM; level 47.5 needs about 199 XL,
the account has 163). A first run against random threes from the top 50 put Clefable in too few teams; a check
that always led with the forced Clefable read 71% for the Altaria team (fixed: shuffled). PvPoke default IVs except
the three built Great League ones; the opponents are a field, not usage.

## Marco's lab engines on the owner's exam, and at the live shield prompts (Claude, 2026-11-25)

**Exam 1** (`lab-best` 71bfdc6d, `scripts/exam_variants.py` with the owner's and the friend's answers, Marco's
command, one worker; 36 positions replayed, 26 where both players agree; output kept on the Mac). Share of each
player's answer played (owner / friend / where both agree): website engine 56% / 47% / 54%; trained bot 58 / 58 /
65; rulebook 67 / 56 / 69; tree + fix_stay 58 / 50 / 58; tree + both fixes, depth 3 47 / 53 / 54; that +
shield_mix=0, finish_safe 56 / 61 / 65; **the best engine P (that + population q) 53 / 50 / 54**. With 26 agreed
positions the margin is about ± 19 points: **the exam cannot tell the lab engines from today's engine**; none is
clearly closer to the two players. Today's website engine picks differently from the exam's key at 10 of 36
positions (it has changed since the exam was made). The simulated gains (+5 to +10 points against bots and
imitations of people) are not visible here; the exam is too small to show or rule them out.

**The live shield prompts** (`.session_scratch/2026-11-25_kim/marco_shields.py`, run from `lab-best`): every prompt in the
2026-11-24/25 logs where a shield was kept, shields were in hand and their paid-for move could knock ours out (35),
asked 3 times each. The website engine keeps the shield at all 35 (as live). P shields at about 5 of 35: every time
at Jellicent v Toedscruel, Clodsire v Tinkaton's Gigaton Hammer (set 2) and Snorlax v Galarian Stunfisk, some of the
time at 3 more. So P would have let most of the same hits through; the creators' shield call (`players_shield`)
stays useful with either engine. The other live losses (taps, counting, reading) are the phone code's.

**Marco's engines on the creator exam, and in dry runs on the phone's recordings** (Claude, 2026-11-25). The owner
thinks the exam is not the best benchmark and suggested the creators' videos. Marco's creator exam
(`scripts/lab/creator_exam.py`, 657 decisions from task 46's 29 creator records, cached crowd values): share of the
creators' choices made, ± 3.8: website engine 43.6%, trained bot 53.0%, tree + fix_stay 43.7, tree + both fixes,
depth 3 44.3, + shield_mix=0, finish_safe 43.7, **P 44.0**. By kind (website / P / bot): switch 46.9 / 49.7 / 55.4,
shield 68.4 / 64.0 / 68.4, throw 41.5 / about 43 / 57.1, hold 30.0 / about 31 / 39.9. No lab engine plays more like
the creators than today's engine; the trained bot does (as on the exam). Dry runs (local branch `lab-live-trial`:
ultra-league with lab-best and a `POGO_LAB` switch building P at the live player's 300 ms limit; not pushed): set 2's
four losses (101143, 101538, 101912, 102840) replayed with P and with today's engine. No errors with either; P's
decisions at the 99th percentile 305-310 ms (today's 188-298); P asked to switch 9, 3, 4, 2 times (today's 2, 1, 4, 2)
and shielded 2 of 8 prompts in 101143 where today's player shielded 5 (both with the creators' call). A replay
follows the recording, so outcomes are not compared. Not proposed for ranked play: no gain against people's choices,
more switching (the phone code's weakest part), at its time limit.

**Pull request #18** (game record; tracker charged-move damage when the bar is unread): its tracker fix is already
on `ultra-league` (3bdadad6, 2026-11-04, refined since: health floored at 1, the least hit while the move is
unnamed); only `scripts/recording/game_record.py` is not.

**Marco's engine P on the phone** (Claude, 2026-11-26; the owner: "try marco's engine in team leader training, and
then if it's fine, do it in real games"). `POGO_LAB=P` on `ultra-league` (2e98a9c3, opt-in; unset, today's engine
plays; the log's start row says `engine: lab:P`). Dry run first on 20261125-121525: no errors, slowest decision 299 ms,
2 switch asks (today's engine also 2). **Team Leader training, third account, Clodsire / Thievul / Snorlax:** 3 of 3
won, 14 of 14 minigames Excellent, no errors; 6 of 371 decisions over the 300 ms cap (slowest 323 ms). **Mega Catch
Cup set, same team: 1-4** (logs 20261126-170435 to 171853, eba7a6fa). Mechanics clean: no errors, 31 of 32
minigames Excellent (one rating unread), every switch taken (one confirmed after 5.6 s with a re-tap, the engine asking
again every half second meanwhile), 2 of 1,311 decisions over 300 ms (305 ms). Losses: Crobat / Minior / Azumarill,
Kingambit / Marowak / Wigglytuff, Excadrill / shadow Gyarados / Tinkaton, Galarian Stunfisk / Turtonator / Lapras; win
against Clefable / Jellicent / Kingambit. Of the "weak throw" flags, all but one were throws before fainting or with the
stronger move not paid for (`set_review.py` does not check energy). The one judgement call: Clodsire threw Stone Edge
(31) into Excadrill on 38 HP, two turns before Earthquake (178) was paid for (171528, 117 s). Yesterday the same team
with today's engine went 14-11. One set of five cannot tell the engines apart (a margin of about ± 35 points).

**The four losses, looked at** (timelines from the logs; both engines asked again 6 times at every shield prompt,
`.session_scratch/2026-11-26_lab/ask_both.py`). Three of the four began with Clodsire led into a Ground or Steel lead
(Marowak, Excadrill, Galarian Stunfisk), switched out at once. **170435, the phone's:** Snorlax on 36 HP with Body Slam
paid for and the engine's win chance at 0.70 wanted to throw before fainting from 123 s; the player held the tap while
Minior's Power Gems played (four in 30 s, `throw_waits`) and did not tap in the gaps either. Its one tap, at 150 s,
came during another Power Gem and was dropped; Snorlax fainted with the move unthrown (win chance 0.25). Either engine
would have lost it the same way; why no tap went in the gaps is not yet found. **171147, shields:** both shields went
on hits that were not dangerous, Icy Wind into Clodsire on 168 of 213 (both engines shield there, 6 of 6) and Swift
into a full Thievul. At the Swift neither engine shields when asked again (0 of 6 each), and no rule fired (header: two
left), so the live engine's own call, from state carried over in the battle. Kingambit's Iron Head then took Thievul
unshielded, and Kingambit won on 19 HP. **171528, P's own:** Twister into Thievul on 66 HP unshielded (today's engine
shields 6 of 6, P 0 of 6), and Stone Edge (31) into Excadrill on 38 HP two turns before Earthquake (today's engine waits
6 of 6, P throws 3 of 6); Excadrill lived and finished Clodsire with Scorching Sands. **171853, mostly the matchups:**
Turtonator's two Brutal Swings took Snorlax unshielded (both engines agree); Thievul shielded Rock Slide on 48 HP (both
agree) and again on 38 HP (neither engine shields when asked again, 0 of 6); at the end Clodsire had only Stone Edge
(19, resisted twice) against Galarian Stunfisk. Every other shield call matched what both engines say.

**The held throw, fixed** (Claude, 2026-11-26, `ultra-league` 0ad7b343; the owner: "Yes, fix it"). Two gates held
Snorlax's Body Slam in 170435. (1) Within `THEIR_MOVE_DOUBT_S` (15 s) of their charged move only a fresh reading or
name (under 0.35 / 0.6 s old) counts as paid, and a paid button flashes, so neither came in the gaps between Minior's
moves although the name had shown at 123.2 s. Now what the names showed paid for is kept per Pokémon until it throws
(`note_paid`, `paid_floor_now`; dropped when a reading or three frames in a throw say less). (2) The pauses after
their moves (prompt 6 s, countdown 3.5 s, name 2 s) covered nearly all of 123-150 s; one began at 122.4 s with the
fight on screen (the frames at 122.4 and 122.9 s show Body Slam lit and named, the buttons gone only at 124.2 s with
"Attack incoming!"). Now a throw with ours under 35% and the move known paid for goes as soon as both buttons are drawn
(`throw_fight_back`). Replayed on 170435 with P: Body Slam tapped at 122.9, 136.9 and 142.3 s (live: only at 150 s);
a replay follows the recording, so whether the game took them is not shown. Replayed on 20261125-121525 with today's
engine: the new rule never fires, no errors, switch asks and swipes as before. Tests: 573 pass (5 new in
`tests/test_paid_floor.py`), PvPoke 108 of 108. Not yet found: what started the pause at 122.4 s.

**What would have won the four losses** (Claude, 2026-11-26; the owner: "keep working ... until you know what you
could've done to win those games. what were the probability of those matchups in sims?"). Scripts in
`.session_scratch/2026-11-26_lab/` (not in git): `matchups.py`, `whatif.py`, `diag_replay*.py`.
*The matchups* (`pogo.lineup.win_chance`, our real builds against each team as the log saw it, its lead first, the
trained bot on both sides with habits varied, 400 battles): Crobat / Minior / Azumarill **97.2% ± 1.6** (lost),
Clefable / Jellicent / Kingambit 83.4 ± 3.6 (won), Marowak / Kingambit / Wigglytuff 30.5 ± 4.5, Excadrill / shadow
Gyarados / Tinkaton **4.2 ± 2.0**, Galarian Stunfisk / Turtonator / Lapras 59.4 ± 4.8.
*Each turning point* (`whatif.py`: from the logged position, every option played to the end, 100-300 times, the same
dice and habits for each option, the bot on both sides after it; "real" = their actual team, which is hindsight;
"cup" = their unseen ones drawn from the 45 species met twice or more in our 94 Mega Catch Cup battles). Caveat: the
opponents are bots, and bots do not bait as people do, so shield results lean against shielding (status, 2026-11-22).
- 170435 (97%): 84-95% until 46 s; their Crobat shielded Clodsire's Stone Edge and Clodsire fainted: 42% at 65 s.
  Body Slam into Crobat on 56 HP at 78 s (P's call) **23%; fast moves 54% (-31 ± 10)**; switching to Thievul (today's
  engine, 6 of 6) 31%. The shield on Power Gem at 109 s costs 80 points if Azumarill is known to be last, nothing
  against an unknown cup third (90 vs 86%): a fair call then. From 123 s every play-out was lost, Body Slam or not:
  the held throw (fixed above) was real but did not lose this one (the evaluation network's 0.70 there was wrong).
- 171147 (30%): the live calls were the play-outs' best or level (lead switch, Icy Wind shielded +8 ± 7, switch to
  Thievul at 116 s +34 ± 12, Swift shielded +12 ± 13); lost by 140 s. Mostly the matchup.
- 171528 (4%): the first decision. Clodsire out to **Snorlax 60%** against the cup field, Thievul (as played) 49%
  (real team: 63 vs 5%); against the open top 50 the engines imagine, 39 vs 30%. Both engines switch to Thievul (today's
  5 of 6). Twister on Thievul at 24 s: not shielding (as played) 42%, shielding 26%. Lost by 117 s.
- 171853 (59%): lead switch to Snorlax fair without hindsight (cup 61% vs stay 55%; real team: stay 63 vs 41%). Not
  shielding Brutal Swing twice: right (+56, +44). **Rock Slide on Thievul (48 of 127) shielded at 110 s: 12%; not
  shielding 56% (-44 ± 7, all three of theirs known)**; both engines shield there 6 of 6. Lost by 134 s.
*Two things to change, both to measure first:* (1) the engines imagine unseen opponents from the open Great League
top 50 (`gd.meta(50)`), not the cup's field (Minior, Toxtricity, Tinkaton, Turtonator, Wigglytuff are cup regulars);
(2) shielding a moderate hit on a Pokémon at about a third of its health with both shields up (171853 110 s); the
owner's call. *The unexplained shields:* replaying 171853, P itself shielded at 134.4 s, and fresh P engines shield
there 2 times in 6 on the replayed view (on the live log's view, 0 of 30): P's shield is a search (`shield_mix=0`),
noisy and sensitive to small changes in the view. 171147's at 118.9 s did not recur in the replay. Neither changed the
result (both 0-43% either way). Every shield prompt now logs the engine's own call and the last-Pokémon rule's inputs
(`ultra-league` 531863bd).

**The engines with the Mega Catch Cup's field: no measurable gain** (Claude, 2026-11-26, `ultra-league` cdb727fb and
99bf311d; the owner: "Yes, do it"). The engines imagine the opponents' unseen Pokémon from the open Great League top 50,
which holds 25% of the 275 opponent appearances in our 94 cup battles; PvPoke's "Catch Cup" is a different cup (its top
50 holds 23%: no Toxtricity, Minior, Lucario or Kingambit), so the field comes from our own logs:
`scripts/live/cup_field.py` (species met, real teams met with weights, the moves seen; Minior and the Megas have no
default moves), opt-in with `POGO_FIELD` for both engines (pool; teams through `Engine._teams`).
`scripts/cup_versus.py`: today's live engine (no time cap) with our third-account team against the third account's 25
real teams of 2026-11-25/26 (held out: the field from the owner's and spare's 64 battles,
`data/fields/mega_catch_cup_owner_spare.json`), the trained bot with varied habits on their side, 40 seeds each, all
arms on the same seeds (1000 paired opponent-seeds, seed 4911, `runs/cup-field/mcc-1.json`): open top 50 **79.8% ±
2.5**; cup pool 80.7 ± 2.4 (**+0.9 ± 2.4** paired); cup pool and real teams 78.1 ± 2.6 (**-1.7 ± 2.4**). Neither beats
the open pool beyond the margin: not adopted, the default unchanged (nothing to confirm on a fresh seed). Per team the
differences are noise (± 10-20 each); against the Excadrill team the pool did worse (-40 ± 18), although with the field
the live player, replayed on 171528, opened with the switch to Snorlax that the play-outs favoured. Also seen: with
today's engine on our side these teams are 82-100% in simulation (bot opponents, which the engine imagines exactly,
so flattered), against 4-97% bot against bot (`pogo.lineup.win_chance`, above). Not tried: the rulebook's own prior for
an unseen last Pokémon (`agents._sweeper_field`, the open top 50 too).

**Fix found in the dry run:** the paid-energy memory (0ad7b343) put 65.0 into the tracker's count and the engine's
searches failed ("'float' object cannot be interpreted as an integer"), four times in one replay; kept whole since
cdb727fb (test added). No live battle has run on 0ad7b343.

**Shield search at today's settings: not adopted** (Claude, 2026-11-26; the owner, asked whether to shield a moderate
hit on a Pokémon at a third of its health with both shields up: "idk that's up to you to decide. shouldn't the engine
be able to analyze the rest of the battle and decide?"). Task 25 measured it in October at the old settings (4 imagined
battles, 20 turns): no gain. Again at today's live settings (`website,judge=turn,horizon=40`, 32 battles, 40 turns),
candidate `+heads=throw+swap+mid_swap+replace+shield`, `engine_versus.py --tag shields-now --pairings 600 --crowd 600
--people 600 --pvpoke 0 --workers 3 --seed 5101` (41 min, `runs/engine_versus/shields-now.json`): head to head **53.5%
± 2.3**; against the crowd **-1.6 ± 2.8** points; against the people-like opponent **-1.6 ± 2.8**; search 40 ms median,
99th percentile 229. The creator exam's 114 shield decisions (`scripts/lab/creator_exam.py --kinds shield`): both agree
with the creators 68.4% ± 8.6 (they choose alike 82.5%); by play-outs, shield search minus today's **-0.8 ± 2.6** points
(people-like) and **-1.1 ± 2.7** (crowd). Only the head to head favours it, and that is the flattering test (each side
imagines the other as the bot it is); every test against other opponents leans the other way. Not adopted, not taken to a
fresh seed. It would not have changed 171853's Rock Slide call either: asked there, it shields 6 of 6, where the
play-outs to the end with varied bots say not shielding wins 56% to 12% (the search judges 40 turns on with the learned
evaluation). So the engine can look at the rest of the battle for shields, but its look is only as good as the opponents
it imagines and the evaluation it ends on; against people that has not beaten the trained bot's quick call. Untried:
the same with `opponents=people` inside the imagined battles.

## Ultra League networks (task 48, 2026-11-22–23, Marco): **evaluation alone passes on the fresh seed; the new bot adds no measurable gain**

Ran the brief from `origin/main:docs/tasks.md` on branch `task48-ul-networks`, based on `ultra-league`.
Everything used `POGO_LEAGUE=2500`, including the shipped Great League networks used as the baseline, and
`OMP_NUM_THREADS=1`. **Difference from the brief:** 30 workers instead of 14, at Marco's direction on
November 22 at 9:25 pm to run at full power at once. The fixed 120-minute collection budget therefore requested
60 worker-thread-hours, not the brief's 28 core-hours; the actual example counts are below. All score margins
are 95%; crowd differences are paired points on the same battles, as printed, not subtraction of rounded scores.

**Step 1, the trained bot** (`runs/task48_decide.out`). Started collection with the shipped
`runs/general-decide/q.npz`, random threes from the Ultra League top 50; half the varied rulebook opponents
also used the shipped learned decisions. All collected examples were retained, including task 20's `mid_swap`
head. Minutes are the log's collection/save time per round, before fitting and margin selection.

| Round | Battles | Minutes | Shield examples | Throw | Swap | Replace | Mid-swap | Total examples |
|---|---|---|---|---|---|---|---|---|
| 1 | 77,011 | 40.3 | 578,934 | 205,405 | 348,740 | 72,271 | 1,442,875 | 2,648,225 |
| 2 | 77,452 | 40.6 | 590,023 | 207,192 | 357,063 | 72,504 | 1,307,577 | 2,534,359 |
| 3 | 71,644 | 40.8 | 562,274 | 199,303 | 327,028 | 67,370 | 1,397,697 | 2,553,672 |
| Total | 226,107 | 121.7 | 1,731,231 | 611,900 | 1,032,831 | 212,145 | 4,148,149 | 7,736,256 |

The margin choice uses 1,000 separate validation battles per setting each round. Cells are trained-minus-rulebook
points against the training crowd. **0.02 won each round** and is saved in `runs/ul-decide/margin.txt`.

| Round | Margin 0.02 | Margin 0.05 | Margin 0.10 | Chosen margin |
|---|---|---|---|---|
| 1 | +10.5 ± 3.4 | +7.8 ± 3.1 | +2.2 ± 2.3 | 0.02 |
| 2 | +10.3 ± 3.1 | +6.3 ± 2.8 | +0.5 ± 2.1 | 0.02 |
| 3 | +9.8 ± 3.4 | +9.0 ± 3.0 | +4.0 ± 2.2 | 0.02 |

Closing tests, 3,000 fresh battles each, trained bot and rulebook on the same teams and opponents:

| Opponents | New trained bot | Rulebook | Paired difference |
|---|---|---|---|
| Training crowd, half with shipped learned decisions | 63.9% ± 1.7 | 53.8% ± 1.8 | +10.2 ± 1.9 points |
| Old crowd, rulebook variations only (fixed yardstick) | 67.8% ± 1.7 | 58.8% ± 1.8 | +9.0 ± 1.9 points |

These establish the new bot's edge over the rulebook, not over the shipped trained bot.

**Step 2, the evaluation** (`runs/task48_eval.out`, `runs/ul-eval/report.json`). Requested 40,000
battles played by the new bot against itself and the varied rulebook; the log reports 875,678 positions from
40,019 battles in 0.9 min. The report's `battles: 40000` is the requested count; its total elapsed time,
including both fits, is 1.6 min. Held back 4,001 whole battles, 87,550 positions. The narrow model was fitted on
the same training positions; this is a bench-input comparison, not a comparison with the shipped evaluation.

| Picks the eventual winner | Early | Middle | Late | All | Off by, on average |
|---|---|---|---|---|---|
| Wide, with bench inputs (`eval.npz`) | 65.5% | 77.5% | 88.4% | 75.7% | 0.178 |
| Narrow, same positions (`eval-narrow.npz`) | 64.2% | 73.6% | 84.4% | 72.8% | 0.193 |
| Wide, one of theirs up and off the field | 69.6% | 77.0% | 86.9% | 77.6% | 0.170 |
| Narrow, one of theirs up and off the field | 67.2% | 71.6% | 80.5% | 72.8% | 0.195 |
| Material count | 56.5% | 68.4% | 78.7% | 66.5% | 0.260 |

The off-field subset has 50,676 held-out positions. Calibration, briefly: positions rated 0.6–0.7 won 76%
of 13,319, and those rated 0.7–0.8 won 93% of 11,695. Their mean outcomes were 0.651 and 0.749 respectively:
the evaluation predicts decisiveness, not a literal win probability.

**Step 3, website engine screen** (`runs/task48_versus.out`, `runs/engine_versus/ul-nets.json`).
Seed 4801, standard field in Ultra League, 1,500 head-to-head pairings played both ways (3,000 battles) per
candidate and 1,500 crowd battles per setting; no PvPoke battles. “New bot” is `runs/ul-decide/q.npz`;
“new evaluation” is `runs/ul-eval/eval.npz`. Baseline is `website` with both shipped networks.

| Setting | Head to head against baseline | Crowd | Crowd points on baseline | Search ms, median / 99th / worst |
|---|---|---|---|---|
| Shipped networks (baseline) | — | 77.6% ± 2.1 | — | — |
| New bot + new evaluation | 50.5% ± 1.5 | 76.3% ± 2.1 | -1.3 ± 2.5 | 188 / 1,078 / 2,156 |
| New bot only | 48.1% ± 1.5 | 74.3% ± 2.2 | -3.3 ± 2.6 | 172 / 1,062 / 2,062 |
| New evaluation only | 50.5% ± 1.4 | 77.0% ± 2.1 | -0.7 ± 2.1 | 141 / 688 / 2,109 |

Each activity cell is **swaps / mid-matchup searches / all searches / search seconds per battle**. The swap
counter counts voluntary switches after turn zero, excluding replacements; the mid-matchup search counter
counts the `mid_swap` head. Head-to-head baseline activity depends on the candidate it faces.

| Setting | Head to head, candidate | Head to head, baseline | Crowd |
|---|---|---|---|
| Shipped networks (baseline) | — | — | 1.825 / 0.000 / 29.33 / 5.971 |
| New bot + new evaluation | 2.737 / 7.485 / 36.50 / 7.742 | 2.305 / 0.000 / 27.76 / 4.935 | 2.391 / 11.475 / 41.93 / 10.869 |
| New bot only | 2.700 / 6.368 / 35.08 / 7.081 | 2.457 / 0.000 / 27.75 / 4.810 | 2.413 / 10.221 / 40.17 / 10.212 |
| New evaluation only | 2.248 / 0.000 / 27.58 / 4.810 | 2.074 / 0.000 / 27.14 / 4.769 | 1.797 / 0.000 / 29.78 / 5.888 |

**Step 4 confirmed the new evaluation alone**, `website,eval=runs/ul-eval/eval.npz`, as the best of the
screen: it tied the full pair's head-to-head score against the baseline at the printed 50.5%, did better
against the crowd and cost less to search. The candidates were not played directly against each other.
Fresh seed 4802, 2,000 pairings both ways (4,000 battles), 1,000 crowd battles, no PvPoke
(`runs/task48_confirm.out`, `runs/engine_versus/ul-nets-confirm.json`).

| Setting, seed 4802 | Head to head against baseline | Crowd | Crowd points on baseline | Search ms, median / 99th / worst |
|---|---|---|---|---|
| Shipped networks (baseline) | — | 75.3% ± 2.7 | — | — |
| New evaluation only | 51.5% ± 1.2 | 77.0% ± 2.6 | +1.6 ± 2.5 | 141 / 672 / 1,531 |

Head to head, candidate/baseline search seconds per battle were 4.823/4.766; against the crowd, 5.814/5.887.
Mid-matchup searches stayed at zero. Candidate/baseline swaps per battle were 2.248/2.065 head to head and
1.782/1.795 against the crowd.

**Diagnostic, remove the new bot's mid-matchup head.** The new bot has task 20's `mid_swap` head; the shipped
bot has none. That makes the website engine search mid-matchup swaps with the new bot, as the screen's counters
show, even though task 43 found such searches lose against bots. `runs/ul-decide/q-no-midswap.npz` is
`q.npz` with only that head removed; every other head's arrays are identical (checked). Played it with the
new evaluation on step 3's seed 4801 and the same 1,500 pairings both ways / 1,500 crowd battles
(`runs/task48_nomid.out`, `runs/engine_versus/ul-nets-nomid.json`). This is a diagnostic on reused
battles, not another fresh-seed confirmation.

| Setting, seed 4801 | Head to head against baseline | Crowd | Crowd points on baseline | Search ms, median / 99th / worst |
|---|---|---|---|---|
| Shipped networks (baseline) | — | 77.6% ± 2.1 | — | — |
| New bot without `mid_swap` + new evaluation | 51.1% ± 1.5 | 77.5% ± 2.1 | -0.1 ± 2.4 | 141 / 703 / 1,938 |

Mid-matchup searches fell to zero. Candidate/baseline swaps per battle were 2.181/2.064 head to head and
1.825/1.825 against the crowd; all searches were 28.99/27.50 and 30.50/29.33 respectively, taking 5.396/4.964
and 6.273/5.946 search seconds per battle. Against the new evaluation alone's 50.5% on these same baseline
battles, 51.1% establishes no added gain. Paired differences computed from the saved JSON battle scores
(diagnostic minus evaluation alone) are +0.6 ± 1.8 points head to head against the baseline and +0.5 ± 2.4
against the crowd. This does not measure a direct contest between those candidates.

**What it means.** The brief's rule is above 50% head to head beyond the margin, and no worse against the
crowd beyond the margin, confirmed on a fresh seed. **The new evaluation alone passes on seed 4802**
(51.5 ± 1.2 head to head; crowd +1.6 ± 2.5), though its screen result, 50.5 ± 1.4, did not clear the margin:
the gain is small. The new trained bot adds nothing measurable once its `mid_swap` head is out; with that
head in, the new bot alone loses beyond the margin both head to head (48.1 ± 1.5) and against the crowd
(-3.3 ± 2.6). The Mac setting to try is **`POGO_LEAGUE=2500 POGO_EVAL=runs/ul-eval/eval.npz` with the shipped
`runs/general-decide/q.npz`** (leave `POGO_Q` unset or pointing to that shipped file), rather than the
brief's new `POGO_Q` + `POGO_EVAL` pair. **The owner decides whether to adopt it.** These are simulator
results, not a measurement in live games.

**Cost, Marco's Ryzen 9 9950X3D, 16 physical cores / 32 hardware threads, 30 workers.** Steps 1–3 ran about
9:28 pm November 22 to 1:12 am November 23: 224 min, **112.0 worker-thread-hours / 59.7 physical-core-hours**.
Step 4 and the diagnostic ran about 1:14–2:11 am: 57 min, **28.5 worker-thread-hours / 15.2 physical-core-hours**.
Together, excluding the gap: about 281 min, **140.5 worker-thread-hours / 74.9 physical-core-hours**.

Costs are elapsed hours × 30 configured worker threads or × 16 physical cores: capacity estimates, not measured
CPU utilisation (fitting and serial work do not keep every worker busy). Within those totals, step 1's logged
rounds sum to 121.7 min, **60.85 thread-hours / 32.45 physical-core-hours**, including collection/save overhead.
Step 3 logged 5,180.7 s (**43.17 / 23.03**); step 4, 1,722.9 s (**14.36 / 7.66**); the diagnostic, 1,696.1 s
(**14.13 / 7.54**), in the same units. Step 2's report records 1.6 min including fitting; a separate total elapsed
time for step 1 including fitting, margin choice and closing tests is not logged. These component costs overlap
the batch totals and must not be added to them.

**Commands as run** (Windows `cmd`; `runs/task48-steps123.cmd`, then `runs/task48-step4.cmd`).
The first script skips steps 1 and 2 when their `.done` markers exist; both scripts stop on errors.
Shared setup and the executed Python commands:

```cmd
cd /d "C:\Users\marco\Developer\pokemon_go-task48"
set "POGO_LEAGUE=2500"
set "OMP_NUM_THREADS=1"
set "PY=C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe"
"%PY%" -X utf8 -u scripts\decide.py --start runs/general-decide/q.npz --opponents runs/general-decide/q.npz --minutes 120 --rounds 3 --workers 30 --run ul-decide >> runs\task48_decide.out 2>&1
"%PY%" -X utf8 -u scripts\train_eval.py --wide --battles 40000 --workers 30 --q runs/ul-decide/q.npz --out runs/ul-eval/eval.npz >> runs\task48_eval.out 2>&1
"%PY%" -X utf8 -u scripts\engine_versus.py --tag ul-nets --baseline website --candidates "website,q=runs/ul-decide/q.npz,eval=runs/ul-eval/eval.npz" "website,q=runs/ul-decide/q.npz" "website,eval=runs/ul-eval/eval.npz" --pairings 1500 --crowd 1500 --pvpoke 0 --workers 30 --seed 4801 >> runs\task48_versus.out 2>&1
"%PY%" -X utf8 -u scripts\engine_versus.py --tag ul-nets-confirm --baseline website --candidates "website,eval=runs/ul-eval/eval.npz" --pairings 2000 --crowd 1000 --pvpoke 0 --workers 30 --seed 4802 >> runs\task48_confirm.out 2>&1
"%PY%" -X utf8 -u scripts\engine_versus.py --tag ul-nets-nomid --baseline website --candidates "website,q=runs/ul-decide/q-no-midswap.npz,eval=runs/ul-eval/eval.npz" --pairings 1500 --crowd 1500 --pvpoke 0 --workers 30 --seed 4801 >> runs\task48_nomid.out 2>&1
```

## The live league battles stored for later analysis (task 45, 2026-11-08, Claude on the owner's PC)

Every GO Battle League battle the bot has played on the phone (38, and an 11 s fragment) is now stored in
`games/live/` on `main` with everything a later analysis needs:

- **The raw log beside each record:** `games/live/<STAMP>/log.jsonl`. The 34 that were in `runs/live/` were moved there,
  and the 5 that were only on `task40-android` were copied in. `scripts/live/live_record.py` writes new ones there.
  Training logs stay in `runs/live/`.
- **Records are now version 2 of the live-log variant** (`variant_version: 2`; `docs/game_record.md`, now on `main`
  with a section on the variant). New fields:
  - **Result:** one of win, loss, draw, fragment. 20261107-174540 is a fragment of 20261107-174643, and
    20261108-012546 is a loss.
  - **UTC start:** from the epoch, or from the log's name for the first battles of 2026-11-07, which logged no epoch.
  - **Account and team keys:** `spare`, `owner`; trainer names stay out.
  - **League and season, as read on screen:**
    - The runner's logs give the league for 33 battles.
    - The season (Twilight Trails) was read on screen on 2026-11-07 at 17:39 and on 2026-11-08 at 21:49, so it is
      known for 35 battles. For the 4 before the first sighting it is null.
    - For the 5 battles started by hand, the league is null.
  - **The bot's commit and whether its tree was dirty:** null before tonight.
  - **Rank and rating before and after:** null before tonight. Rating shows only from rank 20, and both accounts are
    below it.
  - **Our level and IVs, from `games/live/our_teams.json`:** null until the owner gives them.
- **What went wrong is in one place,** `games/live/notes.json`:
  - `index.json`'s `went_wrong` and the table in `docs/live_battles_2026-11-08.md` are made from it
    (`scripts/live/battle_tables.py`, `--check`). The table now has the day's 5 evening battles too.
  - Two of its rows keep the true opposing team, which the tracker had wrong: Galarian Stunfisk, and Darmanitan.
- **Line-up odds** are in `index.json` (`scripts/live/odds.py`, kept in `games/live/odds.json`), by the method in
  the task. A Mega has no PvPoke Great League build, so it is built with its base form's ranked moves.

  | League battles | Expected wins | Won | At 80% or better | Under 50% |
  |---|---|---|---|---|
  | 38 | 30.0 | 21 | 21, of which 8 lost | 5, of which 2 won |

  The scratch run of the same 38 earlier today gave 29.1.
- **`tests/test_live_records.py`** checks each league record:
  - its version, result, teams, log beside it and UTC start;
  - its commit, for battles from 2026-11-09 on;
  - that no trainer name appears in the files;
  - that `index.json` lists exactly the folders, with `went_wrong` from the notes;
  - that the tables are up to date.

  The level and IV check skips, saying why, until `our_teams.json` has them.
- **The bot's side** (`task40-android`): `play_android.py` writes into the log's start row
  - the commit,
  - whether the code or data it runs on had uncommitted changes,
  - the account and team keys,
  - the league, season and standing it was given.

  `run_gbl.py` reads the league card's CURRENT SEASON section on its first visit: it scrolls down, reads, and
  scrolls back. That gives the rank in the badge (read as 15 on the owner's account), the season's wins and
  battles, and the rating where shown. It passes them to the next battle, and appends them to the battle before as
  its `standing_after`. It also no longer logs the matchmaking screen's text, which shows the opponent's trainer
  name, and it strips our trainer names from what it logs.

## The live battles stored again, to 2026-11-26 (Claude, 2026-11-27)

The owner: "are we still storing all the games correctly?", then "Yes, build them". Every phone battle's raw log was
safe (all on `ultra-league`, pushed), but the records had stopped: `main` held them to 2026-11-08, and task 45's
branch (`task45-live-records`, records to 2026-11-10) was never merged. Now on `main`:
- **Task 45 merged** (records version 2: each league battle's raw log beside its record, `notes.json` the one place
  for what went wrong, `tests/test_live_records.py`). Conflicts only in `status.md` and `tasks.md`, both sides kept.
- **The 266 logs missing from `main`** copied from `ultra-league` byte for byte (the 187 already here were
  identical), and every record built: **447 records** (222 before), 240 league battles with their logs beside them,
  training logs in `runs/live/`. New league records: 2026-11-22 27 (Ultra League), 11-23 9, 11-24 35, 11-25 54,
  11-26 5. The 2026-11-22 battle 143551, stopped by the owner at 90 s, was a loss: the league card read 76 of 118 won
  before 143239 (a win) and 77 of 120 after the two.
- **Notes** for that battle and the four losses of 2026-11-26 (from the analyses above). The other losses since
  2026-11-22 have no notes yet; their analyses are in this file.
- The 112 older training records left as they were (the owner's rule for task 45); the 45 older league records
  gained only `version_error: null`.
- **One command a day from now on:** `python3 scripts/live/live_record.py --from ../ultra-league/runs/live` (in a
  checkout of `main`) copies in the new logs, builds the records and keeps each league log once, beside its record
  (test added).

Not done yet: line-up odds for the league battles after 2026-11-10 (`nice python3 scripts/live/odds.py`, once the
engine test is off the CPU). The rating per battle is patchy: the runner reads the league card only at a set's start,
so 28 of the 200 logs since 2026-11-22 have it.

## Playing every option to the end, with people-like imagined opponents: not adopted (Claude, 2026-11-27)

The owner, after the 1-4 Mega Catch Cup set: "i want some engie or something that could've beat the opponents that it
had good matchups against". At the ten turning points of that set where full play-outs found a clear best call
(`.session_scratch/2026-11-26_lab/turning.py`, each engine asked 6 times), today's engine made the play-outs' call 32
times in 60, Marco's P 48, and judging every option at the battle's end instead of 40 turns on (`judge=end`, shield head
on) 47; with people-like imagined opponents (`opponents=people`) **51**, the only one right at all three calls that lost
the good matchups (fast moves at 78 s in 170435, the Snorlax lead in 171528, no shield on Rock Slide at 110 s in 171853).
At 16 imagined battles it was still right at 49 and takes 0.2 s a decision. Those spots were chosen, so on fresh battles
(`engine_versus.py --tag end-people --baseline "website,judge=turn,horizon=40" --pairings 300 --crowd 300 --people 300
--pvpoke 0 --workers 3 --seed 5207`, 76 min, `runs/engine_versus-end-people.out` on `ultra-league`):

| Candidate (16 imagined battles, shield head on) | Head to head | Crowd (points) | People-like (points) | Search median / 99th pct |
|---|---|---|---|---|
| `judge=end,opponents=people` | **42.6% ± 3.2** | -1.0 ± 6.0 | +0.5 ± 5.5 | 79 / 609 ms |
| `judge=end` | 52.2% ± 3.3 | -3.0 ± 5.8 | -2.5 ± 5.5 | 89 / 910 ms |

Neither beats today's engine: the first loses head to head beyond the margin and is level elsewhere (the people-like
result flatters it, as it imagines that opponent); the second is level head to head and leans worse against the others.
Not adopted; nothing to confirm on a fresh seed. Getting a few hand-picked moments right was tuning to five games. The
lesson for task 51: score candidates on fresh battles from the start, and use the turning points only to explain.
`POGO_ENGINE` now takes `heads` joined by "+" (`ultra-league` 3945d750, test added), so a candidate can be tried on
the phone when one passes.

## The battle page, with a review of every league battle for both sides (Claude, 2026-11-27)

The owner: "we should have multiple components: 1) updating the engine 2) list of all the teams we've fought (lower
ranks should have lower priority) 3) performance ratings for both us and our opponent after each battle ... put a lot of
this on my personal site as an unlisted page", "relatively simple and bland". **solaceonx.github.io/bot-battles-7924a775.html**
(not linked from the site, `noindex`; the site's repo is public), built by `scripts/live/battle_page.py` from the records:
1. The engine: the live record by engine version (from each battle's commit and start row) and the changes tested
   (`data/engine_history.json`, kept by hand).
2. Teams and Pokémon met, per league, weighted by our rank then (rank 20 and up 1, below rank / 20, not read: the
   account's last reading, none yet 0.5).
3. A review of each battle for both sides (`scripts/live/battle_review.py` on `ultra-league`, written as
   `games/live/<STAMP>/review.json`): every throw, shield and voluntary switch either side made played to the end
   against the other choices (24 play-outs each, the trained bot on both sides with varied habits, both teams as known
   at the end), win chance given up counted beyond the 95% margin, a chess site's accuracy curve. 237 of 239 league
   battles reviewed (5 s each). Mean accuracy, ours / theirs: Great League Mega Edition 95.1 / 93.0 (103 battles), Mega
   Catch Cup 92.7 / 91.6 (94), Ultra League 94.9 / 93.4 (35); blunders a battle 0.15 / 0.14, 0.68 / 0.53, 0.54 / 0.49.
   It finds the calls the play-outs found by hand (170435: Body Slam at 78 s gave up 35; 171853: the Rock Slide shield
   at 110 s gave up 50). Not scored yet: holding energy and replacements; no estimated rating until rated battles can
   calibrate it. The bot judges both sides, so the scores lean towards play like its own.

## The spare account's day in the Mega Catch Cup: 16-14 in 30, and what to fix (Claude, 2026-11-27)

The owner: "play all the battles on this account ... jellicent vigoroth ufisk, you pick the order. after each battle,
see what went wrong. take notes on how to improve the engine ... score them and put them on the site". `ultra-league`
3945d750 and later, today's engine (`judge=turn,horizon=40`), Jellicent / Vigoroth / Stunfisk with Jellicent leading
(the lead orders against the cup's real teams, bot against bot, 30 battles each over 234 team-leads: Jellicent lead
76.8%, Stunfisk 76.0 / 75.5, Vigoroth 74.9: the lead does not matter much). **Team Leader calibration first: 3-0,
14 of 15 minigames Excellent.** Then six sets from rank 16 to 18: **1-4, 4-1, 4-1, 2-3, 2-3, 3-2 = 16-14.** Every
battle reviewed for both sides and its line-up odds computed (`games/live/<STAMP>/review.json`, `games/live/odds.json`,
the battle page); notes per battle in the owner's `.session_scratch/2026-11-27_spare/notes.md`.
- **Below the line-ups:** 15 of 30 wins counted with odds against 17.6 expected (two equal bots, `odds.py`); our
  review accuracy 91.6, theirs 89.4. On 2026-11-25 (rank 14) the same team went 24 of 29.
- **Rewards:** collected after each set on the owner's word; the encounters (Inkay, Honedge, Beldum) with one Ultra
  Ball each (the account had no plain Poké Balls; the owner: "Use Ultra Balls").

**What to fix, in order** (measured where it says so):
1. ~~Who is out, wrong for long stretches~~ **Not a fault: corrected the same day (below).** The "late corrections"
   were measured from the last switch, not from when the belief went wrong; replayed with POGO_DEBUG_ACTIVE=1, none of
   13 battles had the belief wrong for 1 s or more (the 092340 loss included: Stunfisk did come in at 23 s).
2. **Throws a fast move late** (the owner: "the stunfisk is throwing after 3 moves every time"; "against drifblim
   its optimal to throw after 1, 4, 7": the simulator agrees, a charged move lands their fast move in progress at
   once). In the simulator (`late_throw.py`, scratch; our team the bot against the cup's 60 commonest real teams, same
   dice): every throw one fast move late **-31.0 ± 2.9 points** (80.1% to 49.2%, 1200 paired), two late -43.2 ± 3.0,
   both sides late -1.5 ± 3.3. Live the throw goes out 0.8 to 0.95 fast moves after the decision on average (the
   queued fast tap), and Stunfisk's energy reading stuck near 33 while the count was 42 or more delayed decisions by
   two more. `look_ahead`, built for this on 2026-11-08, armed 110 times against 1,050 refusals (11-25 and today),
   most for "no reading". Tried on branch `arm-on-count` (not kept): the count stands in for short fast moves too when
   the buttons were read within 1.5 s; replayed on 021006 it armed 1 time against 2 and refused 10 against 14, and its
   arms started from the stuck 33 and expired. Next: why Stunfisk's buttons read 33, then arm from a trusted energy. **This is the first thing to fix.**
3. **Their charged move first** 3.7 times a battle against 1.4 on 11-25: our three have low attack and lose every
   tie on charged-move priority; better timing (point 2) avoids some ties.
4. **Switches need re-tapping** 6.9 times a battle against 3.4.
5. **The opening switch out of Jellicent:** to Vigoroth 8 times (3 won), to Stunfisk 4 (2 won), stayed 18 (11 won);
   their answer to Vigoroth was a Fighting type three times (Lucario, Hitmontop, Pangoro), and the reviews put the
   switch below staying in four battles. The switch rate is the same as on 11-25 (6 of 29), so this is a question for
   the owner's judgement, not a measured fault.
6. **Stunfisk's Mud Bomb** chosen where the play-outs preferred Discharge or fast moves four times (-21 to -29).
7. **The runner:** a wait longer than the player's 90 s for matchmaking counted as a battle: fixed (`run_gbl`, a
   no-battle result does not count; the fight is picked up when it shows). Starting the player by hand while the
   runner's may still be alive put two players on one battle (022134 marked a fragment of 022137): do not.

**The creators' accuracy** (the owner: "if you finish all 25 or 30 battles, go ahead and try to analyze the creator
battles too, to see their accuracy"). `scripts/lab/creator_accuracy.py` (on `ultra-league`; result
`data/creator_accuracy.json`, section 4 of the battle page): the creator exam's 657 checked decisions (task 46's
records), every legal choice already played to the end 100 times in its cache, scored as the battle page scores us
(the chess-site curve on win share given up against the best choice; under 10 points counts as none):

| Judged against | The creators | HomeSliceHenry | ItsAXN | reis2occasion | Website engine | Trained bot |
|---|---|---|---|---|---|---|
| people-like opponents | **83.3 ± 2.4** | 86.2 | 82.7 | 82.3 | 89.7 ± 1.8 | 86.9 ± 2.1 |
| the bot crowd | 83.7 ± 2.4 | 82.6 | 84.6 | 82.7 | 90.6 ± 1.9 | 87.1 ± 2.2 |

The creators' weakest kind is throws (about 80), their best shields (88 to 92). The judge is our simulator continued
by our bot, which favours bot-like choices, so the engines' higher numbers say the creators often choose what our bot
would not, not that the engines play better: by results against people the creators are far stronger (task 50's
reason for an opponent model fitted to strong players). Not comparable with the live reviews (24 play-outs there,
hindsight teams).

**Correction: who is out was never wrong for long** (Claude, 2026-11-27; the owner: "Yes, fix it"). Before fixing
it I replayed the failed battle (092340) with `POGO_DEBUG_ACTIVE=1` (`ultra-league` c03beff0: logs what the
who-is-out checks see, off by default): from 23.6 s the header read "Stunfisk", the type icons electric / ground and the
names under the buttons Discharge / Mud Bomb, so Stunfisk had come in as tapped and the player knew it; at 66.9 s
Stunfisk fainted with no prompt seen (Jellicent, the last, came in by itself) and the player said so at 68.9 s. Then
12 more of the day's battles with the corrections that came longest after a switch: `scripts/live/wrong_belief.py`
(the screen's evidence against the player's belief, spans of 1 s or more) finds **none in any of the 13**. The "0.67
corrections a battle, median 37 s late" above measured the time since the last switch or replacement, which is long
whenever the last one of ours comes in without a prompt after a faint. The doubled throw-before-fainting attempts and
faints without a prompt are real counts but did not cost a wrong Pokémon. Nothing was changed for it. The 092340
loss to Mightyena: Vigoroth fainted at 22.7 s, its Body Slam tapped about 9 s and thrown only at 15.9 s.

**Araquanid for the third account's Mega Catch Cup team** (Claude, 2026-11-27; the owner: "i have built a rank 1
araquanid. should we swap that in in place of one of the three?"). Eligible if caught in the Twilight Trails season (the
cup's rule, through 2026-12-01). Rank 1 for Great League with a level-50 cap: level 35, IVs 0/10/15, CP 1500; PvPoke's
default moves (Infestation / Water Pulse / Mirror Coat) as the owner's are not known. Scratch
`.session_scratch/2026-11-27_spare/teams.py`: each team with each lead (the other two in party order) against the
cup's real teams (`data/fields/mega_catch_cup.json`, each of theirs leading, weight split), the trained bot both
sides with varied habits, 20 battles per team-lead (234): **Clodsire / Snorlax / Araquanid 81.2%** best, Araquanid or
Snorlax leading 79.4 / 79.2; for Snorlax 76.4 (Clodsire / Thievul / Araquanid); the current Clodsire / Thievul / Snorlax
75.4; without Clodsire 68 to 71. **Confirmed on a fresh seed** (6202, 60 battles per team-lead): Clodsire / Snorlax /
Araquanid **80.8% ± 0.5** against 75.9% ± 0.5, **+4.9 ± 0.8** (an unpaired margin, wider than the paired truth).
Bot against bot on the field we met, so it says the line-up is better, not by how much against people.

## The third account with Araquanid: 4-5, and what stopped the taps (Claude, 2026-11-27)

The owner: "let's do this team now Clodsire / Snorlax / Araquanid ... the phone is ready to go". Araquanid read off its
page (Infestation / Mirror Coat / Water Pulse, CP 1500, 140 HP: the rank-1 build), swapped into Thievul's place on the
cup's party screen (Clodsire / Araquanid / Snorlax, `data/team_third_araquanid.json`, party `araquanid`). Team Leader
check skipped (the training party still holds Thievul). **Set 1 3-2, set 2 1-3** (and one empty matchmaking wait), then
stopped on the owner's word ("stop battling, go back and look at the battles, and figure out what's happening").
Minigames 10 of 10 Excellent in the first two battles, Mirror Coat (Psychic, on Fairy's swipe) and Water Pulse included.

**What the owner saw, and why:**
- 112647, "why throw body slam into the kinggambit at the end of the game?? we had an earthquake": the instant the
  switch to Snorlax showed (195.59 s), `throw_before_fainting` read Clodsire's bar (12%, the frame before) and threw
  Snorlax's Body Slam into Kingambit (their last, 85 HP, no shields); Snorlax had 84 HP and about 60 energy, Earthquake
  (65) a fast move away. Not the engine (it had chosen the switch): the player's low-health rule.
- "you stopped tapping when it was araquanid vs. the gourgeist" (113244): Araquanid on 19% with 69 energy wanted
  Mirror Coat from 76 s; Gourgeist's back-to-back Seed Bombs kept the throw in the pauses after their moves
  (`throw_waits` up to 4.9 s), its one tap at 80 s was beaten, and it fainted at 95 s with the move unthrown and no fast
  moves for most of it. "you stopped tapping again in snorlax vs gastrodon" (113626, won): Body Slam tapped at 152 s
  was not taken, and the player waited 4 s with no fast taps.

**Measured over the logs** (`.session_scratch/2026-11-27_third/faults.py`, `stalls.py`):

| | Battles | Paid move held at low health over 3 s | Fainted holding it | Low throw within 1 s of a switch | Charged taps not taken | Seconds without fast taps around them |
|---|---|---|---|---|---|---|
| 2026-11-22/23 | 82 | 0.06 a battle | 1 | 0.07 | | |
| 2026-11-24/25 | 82-92 | 0.25 | 1 | 0.20 | 0.62 | 1.8 |
| 2026-11-27 (both accounts) | 39-43 | **0.93** | **6** | 0.26 | **1.92** | **5.2** |

Today was the first live day of 0ad7b343 (2026-11-26: a move the names showed paid for stays paid until we throw; a
paid tap waits 4 s for the throw instead of about 2.3 s; low throws go past the pause after their move): more taps on a
belief of "paid" that the game does not take, each one stopping the fast taps for longer. **Fixed on `ultra-league`
(9a9720ec):** all three off by default (`POGO_PAID_FLOOR=1` turns them back on), the player of 2026-11-25; and the
low-health rules (throw before fainting, throw before theirs with no shields) act only once the one out has been out
1 s and the view is of it (`settled_out`; `hp_now` reads only its own bar; `tests/test_settled_out.py`). Full tests pass,
PvPoke 108 of 108; replays of 112647 and 113244 clean (no Body Slam at 195.6 s). **Not yet measured live:** next, Team
Leader battles, checking charged taps not taken and the seconds without fast taps against the table. Not fixed: one
switch re-tapped for about 20 s (113244, 166-185 s, to Clodsire on 7 HP, not taken). This also changes the reading of
the spare account's 16-14 above: it carries a player fault the battle reviews cannot see (they score decisions, not taps
that never went in).

**The fix checked on the phone** (Claude, 2026-11-27; the owner: "ok do team leader battles to check it. you may do
actual battles if you feel confident"). `ultra-league` 9a9720ec, third account, Clodsire / Araquanid / Snorlax. Team
Leaders 4-0, no errors, no charged tap not taken; but training never showed the fault (0 not taken in its 23 battles
of 11-24/25/27), so the test is ranked: the last battle of set 2 and set 3, **6 battles, 4-2** (set 3 3-2). Per battle,
against the table above:

| | Battles | Charged taps not taken | Seconds without fast taps around them |
|---|---|---|---|
| 2026-11-24/25 ranked | 89 | 0.58 | 1.8 |
| 2026-11-27 before the fix | 46 | 1.83 | 5.1 |
| **2026-11-27 after the fix** | 6 | **0.67** | **2.0** |

Back to the old level (six battles: a small sample, but the earlier gap was three-fold). What is left is the player of
2026-11-25: a throw on the count alone waits out THEIR_MOVE_DOUBT_S (15 s) after their charged move unless a reading or
a name says paid, while fast-tapping (130547: Araquanid on 23% with 53 counted for Water Pulse, from 137 s; it did not
freeze). The two losses: 124932 (93.5% bot against bot) on `farm_down`: Araquanid on 24 HP with Mirror Coat paid kept
fast-moving to finish Quagsire on 17 HP, counting on our one shield against its ready move, and Stone Edge went in with
the prompt not answered (logged `their_charged_unprompted`); 125313 (60.2%) on matchups. Fix next: `farm_down` must not
rely on a shield the prompt may not give us; then the count-only wait; then the late throws.

**The Quagsire loss was the tracker forgetting a move, not farming down** (Claude, 2026-11-27; the owner, asked to
fix "finishing a low enemy instead of throwing": "Yes, fix it"). 124932: farming Quagsire (17 HP) down with fast moves,
Mirror Coat paid and one shield up, is sound play; the shield was the plan. But at the 88.3 s prompt the player
believed Quagsire's moves were Drain Punch and Aqua Tail, both resisted by Araquanid, so it did not shield; it was Stone
Edge (super effective on Bug), 23 of 24 HP. Why: at the 38.8 s prompt the energy count (48 to 54) afforded only Aqua
Tail (35), so the tracker put that throw down to Aqua Tail; the screen then named Stone Edge (55), already in the
guessed build, and nothing corrected the attribution; when Drain Punch was learned at 67.6 s, `_learn_move` kept the
"used" Aqua Tail and dropped Stone Edge. **Fixed on `ultra-league` (07ff7371):** a named move is a move seen and
overrules the count's attribution (`Foe.attributed`), so a learned move replaces a guess; `tests/test_seen_moves.py`
(fails on the old code). Replayed on 124932: at 88.3 s the player knows Drain Punch and Stone Edge and **shields**.
How often: over 252 battles since 2026-11-22, a named move later missing from their moveset in 5, and a shield prompt
answered in that state twice (this one, and 112303 against Lokix, Trailblaze, where the fixed player still does not
shield). Rare, but it decided a 93.5% battle. Full tests pass, PvPoke 108 of 108. Not yet played live. Not changed:
the energy the count took off for the wrongly attributed move (20 short here) is not put right when the name comes.

**Set 4 with both fixes: 4-1** (Claude, 2026-11-27; `ultra-league` 07ff7371; the owner: "Yes, play a set"). Third
account, Clodsire / Araquanid / Snorlax. Wins against Tinkaton / Toxapex / Marowak (63.7% bot against bot), Ferrothorn /
Cramorant / Toxtricity (93.5%, they left), Steelix / Palossand / Throh (99.0%), Primarina / Clodsire / Vigoroth (87.2%);
loss to Walrein / Pinsir / Greninja (77.2%). Taps: 1.00 not taken a battle, 1.4 s a battle without fast taps around
them (11-24/25: 0.58, 1.8), all 5 of them in the loss, where their seven charged moves in 168 s cut tapped throws off;
no named move dropped. The loss's deciding call: Araquanid on 21% did not shield Walrein's Water Pulse at 95.9 s
(the review: shield 79%, no shield 33%). The account today with Araquanid: **12-8** (sets 3-2, 2-3, 3-2, 4-1).


## Mega Catch Cup set finale (2026-11-28, Gerald)

Won battle 20261128-104247 with Clodsire, Araquanid and Snorlax
against Cramorant, Shadow Quagsire and Machamp. The set finished
3–2 and the runner stopped after the authorized finale.

No field or charged-button taps landed in the four logged incoming
charged-move windows. Quagsire's Sludge Bomb went ahead of the
prepared Water Pulse at 38.9 s. Water Pulse then started from the
queue at 49.231 s and used its minigame without another charge tap.
Machamp's Cross Chop at 97.327 s was shielded.

One transition still leaked taps. The post-minigame watchdog
expired at 55.564 s. The footage shows 13 field taps before both
buttons returned at 57.768 s. The first was at 55.741 s and the
last at 57.622 s. The incoming watchdog was still active when the
queued move started, and the handoff to the bot's own animation
retained its original timeout.
