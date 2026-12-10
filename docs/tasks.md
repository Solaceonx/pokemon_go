# Tasks

Five tasks, each complete on its own. Read `AGENTS.md` first (setup, rules, how to claim a task), then `docs/status.md`
for every result so far. To take a task or a part of one, put your name after it here and push that before starting.

Rewritten 2026-12-09 (the owner: "our tasks are actually pretty messy... condense them into a few separate, complete
tasks"). The old list, tasks 1 to 61 with every brief and command as they were, is in `docs/tasks_archive.md`;
"Where the old tasks went" at the end says which new task took each open one over.

## The goal, and where we stand (2026-12-09)

**The goal (the owner, 2026-11-27): #1 in the world** in GO Battle League. Rated play starts at rank 21; holding the
top means winning about two battles in three against the best players over a season, at 25 battles a day.

**The live bot.** `scripts/live/run_gbl.py` and `scripts/live/play_android.py` on branch **`ultra-league`** play GO
Battle League sets on Android phones over USB (scrcpy), on the accounts the owner chooses, with the owner's say-so for
every session (`docs/live_runbook.md` there). It reads the screen, swipes every charged-move minigame, and decides with
**today's engine**: the rulebook (`pogo/agents.py`), a trained network on top (`runs/general-decide/q.npz`), and a
search that imagines both sides as that same bot and judges with a learned evaluation (`pogo/engine.py`,
`pogo/realtime.py`, `runs/eval/eval.npz`).

**What holds us back, in the owner's words and our numbers.**
- *It plays as if people play like it.* Everything the engine knows came from copies of itself. It beats bots 80 to
  100% in simulation, but live we win 10 to 17 points under the line-ups' odds, and on the owner's exam it agrees least
  (36%; the plain rulebook 67%). People swap right after their own charged move 30% of the time, shield again after
  shielding 37%, keep a near-dead Pokémon to soak a move. The owner: no more hand rules for each mistake ("eventually we
  should just end up with an engine that can do all of this"): learn it from people instead.
- *It misreads the game.* About 15 hand-written screen tests, each patched after a loss. Fixed in December: their
  countdown found before 98% of their charged moves (was 25%); their health after our charged move wrong at 6% of looks
  (was 42%: shielded hits counted as landed). Still: their bar unread at about 40% of decisions, their charged move
  unnamed about 20% of the time, their energy count short at about 9% of their throws.
- *We cannot tell what is better.* Simulation against bots says one thing, live another; the exams are small and score
  agreement with one person, not winning (the owner, 2026-12-09: "i dont think the exams are that good of a bench").

**Who works on what.**
- **The owner**: plays and watches sets, answers strategy questions, decides what goes live, what is downloaded and
  what is shared. A former top player; their calls are in `docs/status.md`, "Strategy guidance from the project owner".
- **Brandon** (a DGX Spark: 128 GB of memory shared with its GPU, 20 cores) **and his agent**: the big work, start to
  finish: the learned screen reader (task 62) and behavior cloning, from the streams to the engines (task 63); also the
  strong judge (task 64) if he has cores to spare. His agent chooses its own methods within each task's fixed points.
- **Claude on the owner's Mac**: the live player and everything on the phones, the honest scoring (held-out battles stay
  on the Mac), wiring Brandon's models into the live player, dry runs, the bench (task 64). The Mac stays light: `nice`,
  one job at a time, nothing left running.
- **Marco** (a 16-core PC): ready-to-run engine measurements (task 63, "Jobs ready to run") when he has time.
- **Henry**: the author of **ManGo**, an engine built outside this project (a real-time POMCP planner,
  [Jovenstriker/mango-pomdp](https://github.com/Jovenstriker/mango-pomdp), MIT). It plays on the phone through an adapter
  on branch `mango-phone-integration` and is the second benchmark (tasks 63 and 64).

**The order.** Task 63 (behavior cloning) is the main line. Task 62's reader helps it read the streams but need not come
first (see 63, "Your call"). Task 64 runs alongside from the start: nothing is adopted without it. Tasks 65 (teams) and
66 (live play) go on all the time.

## The tasks

| # | Task | Who | Needs |
|---|---|---|---|
| **62** | **Read the game right:** one learned screen reader for every reading, proven against what the game itself confirms; the hand-written tests kept as fallback | **Brandon**, start to finish; Claude scores it on the held-out battles and wires it in | Brandon's Spark; 412 recordings (26.8 GB) and their logs; numpy weights back |
| **63** | **Behavior cloning, start to finish:** records of how strong people play (streams, creators' videos, our live battles), a clone of them, and the engines built from it (the clone with search, the clone improved by self-play, a model of the people at our rank) | **Brandon**, start to finish; Claude exports our live battles, scores, wires in and plays; Marco's jobs ready to run | Downloads as it needs (under 200 GB on his disk); the Spark's GPU and cores; numpy weights back; 0.3 s a decision on the Mac |
| **64** | **One honest bench:** live wins above the line-up's odds, a simulation that must first reproduce our live results, exact endgames, a stronger judge; the owner's flagged plays as a blunder check | Claude (bench, live tracking); Brandon (the strong judge, optional) | The live logs and records; CPU for play-outs |
| **65** | **Team choice and roster:** the rated field per league and cup, a picker over the owner's rosters, a power-up list | Anyone (Claude or Marco) | Hours of CPU; the owner's rosters (read only) |
| **66** | **Live play without mechanics errors:** sets on the owner's accounts, a review after every set, errors per set to zero; Team GO Rocket grunts as a side task | Claude with the owner present; the owner's other agent for Rocket | The owner's Mac and phones |

**Before Brandon starts** (the owner): send him the 412 recordings and logs (the held-out 109 stay on the Mac), give him
access to the repository, and tell Marco that the stream data moved to Brandon. On his own machine his agent may use any
tools, frameworks and models it likes, and may download what it needs (the owner, 2026-12-09); it keeps under 200 GB of
his 3 TB.

---

## 62. Read the game right — for Brandon, start to finish (the owner, 2026-12-05; rewritten 2026-12-09)

**The goal.** One reader that tells the live player what is on screen, right, every frame: the screen state, both
health bars, our energy, their charged move and its name, shields, Pokémon left, names. Every decision starts from that
picture; when it is wrong the best engine plays the wrong move (a shielded hit counted as landed: their health wrong at
42% of the looks after our charged move until 2026-12-08). The owner asked for one general fix, not one more patch.

**What is there now** (on `ultra-league`; numbers on held-out battles, `docs/status.md`):
- The readers: `pogo/android_screen.py` (header, both health bars, the energy fill, button rims, names under the
  buttons, shield and replace prompts, Get Ready, type icons), `pogo/screen_readers.py` (the countdown ring, a fight /
  not-fight linear reader), RapidOCR for text (their name, banners, the result screen; 0.3 to 0.5 s a read). The
  tracker (`pogo/tracker.py`) turns readings into the picture the engine sees.
- The audits: `scripts/live/screen_audit.py` (countdown, both energy counts against what the game proves),
  `scripts/live/health_audit.py` (health: the tracker replayed over the logs against the bar settled later),
  `scripts/live/screen_frames.py`, `screen_fill.py` (decoded samples; not in git).
- Today: countdown found before 98.0% of their charged moves (0.01 false alarms a minute); our energy within one fast
  move of the fill 95.1% offline, 91% inside the live player; their energy short at 8.7% of their throws; their health
  off by 10 points or more at 6.2% of the looks where our controls come back after our charged move (held out 8.6%);
  plain fighting about 2%; their bar unread at about 40% of decisions; their charged move named about 80% of the time.

**The data.** 521 recorded live battles (`battle-STAMP.h264` and `.times`, one line per frame in epoch seconds; 540 x
1200, about 26 frames a second) and their logs `runs/live/STAMP.jsonl` (branch `ultra-league`). A frame's log time is its
`.times` value minus the log's `"start"` row `epoch` (the recording starts about 20 s before the log). **Brandon gets 412
(26.8 GB)**; the 109 whose stamp's digits sum to a multiple of 5 stay on the owner's Mac, held out: Claude scores the
reader on them there. The recordings show the owner's trainer names: private, deleted when the work is done.

**What the game itself proves** (use these to check any labels and readings; no hand labels needed): a banner "X used
Y!" (that side had at least the move's cost when it began; the seconds before were its charge-up); our minigame (our
energy was at least its cost); the shield prompt, the replace prompt, the result screen; a health bar only falls within
one Pokémon's time out, each step a hit of the size the damage formula gives (`pogo/battle.py` `damage`, our team
exact); "BLOCKED!" with their shield counter falling within 5 s; the end screen's list of their Pokémon (`"end"` row
`foes`).

**Fixed points** (not up to the agent):
- At play time the reader is standard library plus numpy, **under 15 ms a frame for everything on one core of the
  owner's Mac**; it comes back as code in `pogo/screen_readers.py` (or beside it) and weights in `.npz` (a few MB).
- No cloud service sees the frames (trainer names): anything that looks at them runs on Brandon's machine.
- The held-out 109 are scored only by Claude on the Mac; Brandon keeps his own held-out fifth of the 412 for his checks.
- No frames, videos, labels or trainer names in git. Results, with what did not help, in `docs/status.md`.

**Your call** (Brandon's agent; the owner wants it to have a lot of freedom; any tools, models and downloads on his
machine, under 200 GB): how to get labels (we expect a large open-weights vision-language model run locally to
label frames, checked against the proofs above, but use whatever works); which frames; the model (one network or one
per reading, crops or whole frame); the framework and training recipe; the order of readings. A way that worked for us:
check a sample by eye on a contact sheet where labels and proofs disagree (task 59 found its bug this way).

**Optional, later: sound.** Every fast move that lands makes a sound, whatever is on screen (the GoNote app counts the
opponent's fast moves this way). Needs the game's sound effects on (the owner sets it), scrcpy audio (Android 11 or
later) and new recordings with sound; the owner decides.

**Done when** (scored by Claude on the held-out battles, against today's numbers above): countdown 98% or more with no
more false alarms; our energy within a fast move 95% or more inside the live player; their health off at under 5% of
the looks after our charged move and unread at under 10% of fighting looks; their charged move named 95% or more;
"BLOCKED!" within 0.5 s at 95% or more; their name right at 99%; under 15 ms a frame; tests and `check_pvpoke.py` (108 of
108) pass. Then Claude wires it in behind `POGO_READER=learned` (off by default, the old tests as fallback), dry-runs three
held-out recordings (`scripts/live/replay.py`), and the owner decides when it plays.

---

## 63. Behavior cloning, start to finish — for Brandon (the owner, 2026-12-03; rewritten 2026-12-09)

**The goal.** Engines that play the way strong people do, then better: learned from how people really play, not from
copies of our bot and not from hand rules. Today's engine learned only from itself: it beats bots 80 to 100%, but live we
win 10 to 17 points under the line-ups' odds; our reinforcement learning from scratch stalled (37% against the engine at
best). Game AIs that reached the top learned from human games first and improved from there. The owner wants several
engines in the end ("eventually we should end up with a few different engines") and to choose which plays where.

**The engines to end up with** (beside today's, judged by task 64):
- **E0, today's engine:** the baseline, unchanged.
- **E1, the clone:** a policy for every decision (throw now or wait and which move; shield; swap and to whom;
  replacement) that gives strong players' actual choices high probability, aware of the battle so far.
- **E2, the clone with search:** E1 as instinct, a value judgement, a small search, within the time limit.
- **E3, the clone improved by self-play:** from E1/E2, never from scratch, against a mix of opponents (clones at
  several ratings, P, today's engine, its own earlier versions), kept near human play so it does not learn to beat only
  itself.
- **P, the people at our rank:** E1 fitted on our live opponents. Not to play with: the opponent the others imagine and
  train against, and task 64's simulated opponent.
- **M, ManGo (Henry's engine), the second benchmark** (the owner, 2026-12-10). Built outside this project, so it does not
  share our bot's habits. Never trained or tuned against: only played against, in simulation and live. What is there:
  the adapter `scripts/live/mango_engine.py` (`MangoEngine.act(view)`, `.shield(view, foe_energy)`, Great League 1500 only,
  falls back to E0 where it cannot represent a position) and the pinned ManGo version with its two patches in
  `handoff/mango/README.md`, both on branch `mango-phone-integration`; `POGO_MANGO` selects it in the live player. Henry's
  own measurement (his `NOTES.md`, 200 battles in his simulator): ManGo at real-time pacing against our live engine
  +4.5 ± 4.1 points, about level. Live on 2026-12-09 (third account, Clodsire / Rillaboom / Clefable): 11-6 in 17
  battles. **First job here:** a `mango` spec in `scripts/engine_versus.py` through the adapter, then E0 against ManGo
  over 2,000 pairings both ways in our simulator (its search is heavy: the Spark's cores), so every later engine gets
  a row "against ManGo" on task 64's bench.

**The data, best first.**
1. **Top players' streams:** Twitch VODs and YouTube uploads of Doonebug97, ItsAXN, HomeSliceHenry, Reis2Occasion and
   thepokemango (the owner's choice); the official Pokémon GO channels (championship broadcasts, if they can be read).
   Twitch keeps VODs 14 to 60 days: those from before the 2026-12-01 move changes go first.
2. **Creators' videos:** old task 46's pipeline (`docs/full_vod_extraction.md`, `scripts/recording/vod.py`,
   `scripts/lab/creator_*.py`): 84 videos read, 29 passing every check, 657 decisions, records under `games/creators/`.
3. **Our live battles** (Claude exports them): `games/live/` and `runs/live/` on `ultra-league`, about 1,100 logged
   battles; the opponents' decisions are people at our rank (for P). A view of each decision rebuilds with
   `scripts/live/engine_view.py` `LoggedView` as `scripts/live/battle_review.py` does.
4. **The owner's website games:** `runs/people/owner_games.jsonl` on branch `task42-export` (538 decisions); never fit
   on its `held_out` decisions (they are the owner's exam).

**What is there now.** Branch `task55-learn`: `scripts/lab/fit_policy.py creators` (a small numpy model per decision
kind, one creator held out at a time): on the 84 creator records it picks the creators' choice 72% against the trained
bot's 64% on shields, 60% against 52% on throws, 67% against 59% on swaps, and still gains 2 to 3 points every time the
data doubles. As a light anchor on the trained bot (piKL, lam 0.02) it agrees with the owner's exam more (69% against
60%) at equal strength; as the engine's imagined opponent it was worse (too few records). Also `pogo/lab/policy.py`,
`pogo/lab/people.py`, the exact endgame solver (`pogo/endgame.py`, `scripts/solve_corpus.py` on branch `task42-fit`), the
simulator (`pogo/battle.py`, PvPoke-exact: `scripts/check_pvpoke.py`), `scripts/engine_versus.py`.

**Fixed points** (the only things not up to the agent):
- **Under 200 GB on Brandon's disk at any time** (he has 3 TB). Download what it needs, no need to ask (the owner,
  2026-12-09); the footage is the streamers' and is for this research only: never republished or shared.
- Every extracted battle is checked against what the game proves (task 62's list), and results say how many passed:
  a clone is only as good as its records.
- At play time on the owner's Mac: standard library plus numpy, **0.3 s a decision** at most; models come back as
  numpy weights (`.npz`) with a numpy forward pass. Claude wires them into `play_android.py` behind `POGO_ENGINE` and
  dry-runs them; live sets only with the owner, on Claude's side.
- Judged by task 64's bench, never by battles against itself or against the opponents it trained on (that is how
  `matching` looked best in simulation and ranked last with both human players). Results with 95% margins, what did not
  help included, in `docs/status.md`.
- No video, frames or trainer names in git (channel names as source labels are fine). The reserved official sample
  (old task 17) is for testing only.

**Your call** (Brandon's agent; the owner wants it to have a lot of freedom): which sources and how many battles; the
order of everything; how to read the streams (task 62's reader, a vision model directly, the old pipeline, or a mix);
what to keep on disk; the models (per-decision networks, a sequence model of the battle, one model conditioned on
rating, anything else); tools, frameworks and training recipes; how to build E2 and E3 (expert iteration, PPO, another
search) or whether a different set of engines makes more sense; what to skip when it does not pay. If a better plan
shows up, follow it and write down why in `docs/status.md`.

**What the owner asked for along the way** (do them, the how is yours): both trainers' **ratings** read at the pairing
screen into each battle; the **opponent's rating** used (as an input, a weight, and in results by rating band: a top player
against a weak opponent plays loosely); each battle read with its **season's move data** (new season on `ultra-league`
since 2026-12-01, the old in `tests/data/season_2026_10`, `POGO_DATA`); the battle stretches of the phone area kept small
(about 10 fps, reduced resolution) so a better reader can re-read them later, the full VODs deleted.

**Checkpoints** (tell the owner at each, with a `docs/status.md` entry): (1) a pilot of records, one VOD per source:
battles found, the share passing every check (aim 70% or more), decisions per battle, ratings read, GB kept; (2) the first
clone: agreement with held-out players' decisions against the trained bot, by decision kind and rating band; (3) each
engine's row on task 64's bench, then a live trial on the account the owner chooses.

**Jobs ready to run on today's engine** (Marco's PC, when he has time; on `ultra-league`; each writes its table in
`docs/status.md`, no gain included; nothing goes live without the owner and a dry run):
- *People-like opponents in the search* (old task 51):
  `python3 scripts/engine_versus.py --tag people-1205 --field mixed --seed 120501 --workers 14 --baseline "samples=32,judge=turn,horizon=40" --candidates "samples=32,judge=turn,horizon=40,opponents=people" "samples=32,judge=turn,horizon=40,opponents=mix,matching=1" --pairings 2000 --crowd 2000 --people 2000 --pvpoke 1000`
  and the timing: `python3 scripts/realtime_trial.py --timing 200 --workers 1 --samples 32 --horizon 40 --settings "judge=turn,opponents=people" --seed 120502 --save runs/people-timing-1205.json`
  (read the crowd and PvPoke columns: never judge `matching` against the opponent it imagines).
- *A play-out check before every switch* (old task 54, built, off by default):
  `python3 scripts/engine_versus.py --tag swap-check --baseline "website,judge=turn,horizon=40" --candidates "website,judge=turn,horizon=40,swap_check=0.10" "website,judge=turn,horizon=40,swap_check=0.20" --pairings 2000 --crowd 2000 --people 1000 --pvpoke 0 --workers 14 --seed 5401`,
  the best one only confirmed on `--seed 5402`.
- *Ultra League networks* (old task 48: both networks were trained on Great League only): the four commands in
  `docs/tasks_archive.md`, task 48 (`POGO_LEAGUE=2500`, about 5 hours on 14 workers).

**Done when:** E1, P, E2 and E3 each have a row on task 64's bench, with what did not help in `docs/status.md`, and the
owner has chosen which engine plays which account or league. Weights stay small; no examples or videos in git.

---

## 64. One honest bench — Claude; the strong judge for Brandon if he has cores (the owner, 2026-12-09)

**Why.** Many changes looked good in simulation and did nothing live, because they were judged against bots or against
the opponent they imagined. The exams are small (5 to 40 positions, margins of 10 to 15 points), score agreement with
one person rather than winning, count a position where the choice barely matters as much as a decisive one, and some
were built on a wrong picture (old task 59). The owner: they are not a good bench.

**The bench** (`scripts/lab/bench.py`, one command, a table out), in order of weight:
1. **Live, the final word.** Wins above the line-up's odds: each battle's expected result from the two teams (as the
   live records already compute it) subtracted from the result, in alternate sets against E0 on the accounts the owner
   chooses, with the 95% margin. Roughly: a 10-point difference shows in about 150 battles an engine (a few days on three
   accounts), 5 points in about 600 (two to three weeks). A line per day in `docs/status.md`: rating before and after,
   record, above-odds score.
2. **Simulation checked against live first.** Our real teams against the opponent teams of our live battles, their side
   played by P (task 63), fitted on battles it is not scored on. Before it may rank engines it must reproduce what
   happened on held-out live battles: E0's win rate per line-up within a few points of the live one (today the
   simulation says we should win 10 to 17 points more than we do: the gap a good P must close), and the same order as
   live for every variant with enough live battles. Then "beats E0 by 3 points with its margin" earns a live trial.
3. **Exact where it can be.** Value given up against the solver in endgames (two or fewer a side), on real positions
   from live and stream battles, with health and moves as the screen showed them.
4. **Against ManGo** (Henry's engine, task 63): head to head in our simulator over 2,000 pairings both ways, with the
   margin, and live in alternate sets scored above the line-up's odds. A strong engine from outside the project; never
   trained or tuned against.
5. **How human it plays** (E1 and P only): agreement with thousands of held-out strong players' decisions, by rating
   band. It says how human, not how strong.
6. **The owner's blunder check.** `data/exam/flagged.json` and `scripts/lab/flagged_exam.py` (branch `task58-flagged`):
   every play the owner called wrong, with their answer; an engine should not repeat one. Not a score. Being added: 25
   plays from 2026-12-01 to 03 sent to the owner (answers for 1 to 5 so far; `.session_scratch/2026-12-05_exam/`).
   The owner's and KingMagikarp's exams stay as checks of the same kind.

**Zero-turn switches after charged attacks** (Brandon, to do; [issue #25](https://github.com/Solaceonx/pokemon_go/issues/25)).
Fix the simulator before using it to score charge-and-switch decisions. At the end of a charged attack sequence,
give each eligible side a switch-or-stay choice. The swap starts the normal cooldown and the incoming Pokémon can
act on the first normal turn back. Cover both sides switching, cooldowns, forced replacements, battle-ending moves,
and back-to-back charged attacks. Replay recorded pivots, then compare search decisions in paired offline battles
before trying the change live.

**The strong judge** (Brandon, any time, if he has cores to spare; otherwise Claude in small batches).
`scripts/live/battle_review.py` plays each option of every decision to the end (24 play-outs an option) and calls
mistakes; on the owner's first list it was wrong on three of four shields and judged two of 25 positions from wrong
health. Re-review every league battle since 2026-11-22 with 10 to 20 times the play-outs, health from the screen where it
was read (`health_audit.py`'s settled reading) and their moves as the battle's end showed them; store
`review_strong.json` beside each `review.json`; report how many calls change and how often each agrees with the owner's
answers, shields apart. Its values feed the bench's per-decision column and task 63's labels.

**Rules for every measurement** (unchanged since October): a score with its 95% margin on battles not used for tuning;
if several settings were tried, rerun the chosen one on a fresh `--seed`; never judge an engine against the opponent it
imagines or trained on; write every result in `docs/status.md`, no gain included.

**Done when:** `bench.py` prints all six rows for E0; the simulation passes its check against live; each new engine
from task 63 gets its row before any live set.

---

## 65. Team choice and roster — open (the owner, 2026-11-27; rewritten 2026-12-09)

**Why.** At the top the team is half the game: in one set (2026-11-26) the same team's matchups ran from 4% to 97%. Teams
are picked by hand, and the engines imagine the open Great League top 50 even in cups.

**Build.**
- *The field:* what rated players run, per league and cup, from our ranked logs (`scripts/live/cup_field.py` on
  `ultra-league`) and task 63's records, weighted toward high ranks; PvPoke's rankings where we have too few battles.
- *A picker:* every team the owner's rosters can field (`scripts/roster_teams.py`; `data/owner_roster.json`), scored
  with the best engine so far against that field (`scripts/cup_versus.py`), on battles not used to pick it. Old lessons:
  the opposing list must be self-consistent (a best line-up far above 50% means the opposition is wrong; the script warns
  above 65%); realistic but not overfit (`--field mixed`, and never lose on `--field standard`).
- *A list for the owner:* which Pokémon to power up, Elite TM or catch next, by points gained. The rosters are the
  owner's: read them, never change anything in the game.

**Done when:** for the next cup and for open Great and Ultra League, the picked team beats the team now played beyond the
margin on battles not used to choose it, and the owner has the list.

---

## 66. Live play without mechanics errors — Claude with the owner, ongoing (the owner, 2026-11-27; rewritten 2026-12-09)

**Why.** Live sets are the only real yardstick (task 64) and the source of our opponents' decisions (task 63). At the top
one mechanics error a set (a held throw, a dropped tap, a misread) loses a battle.

**How.** Everything is in `docs/live_runbook.md` on `ultra-league` (set-up, commands, the after-set review, the owner's
rules). On the accounts the owner chooses, with the owner's say-so for every session. Before any set on changed code:
tests pass, a dry run on a recording (`scripts/live/replay.py`), and the tap-rate check. After each set: the runbook's
review (`scripts/live/set_review.py`, `battle_review.py`), mechanics errors counted by kind, each loss's deciding call
sent to task 64's blunder check if the owner calls it.

**The owner's rules, always.** No tap on a live account without the owner's say-so. Never the shop, items, power-up,
evolve, TMs, transfer, trade, gifts, friends, settings, sign-in or passwords; never paid upgrades or Premium rewards;
never change game settings. Ask the owner to reorder parties. No trainer or account names in git. Strategy changes need
the owner's OK; reading fixes are judged by task 62's audits.

**Team GO Rocket grunts** (for the owner's other agent; the brief with what carries over and what is new is old task 49
in `docs/tasks_archive.md`). The fight carries over; new: a runner from the grunt's first words to the rewards, their
shadow Pokémon's stats (from the CP shown, or a simple rule: ask the owner), and after the fight never Purify, no Poké
Ball throws without the owner's say-so.

**Done when:** ongoing; the goal is no mechanics error in 25 battles, and the daily line of task 64.

---

## Where the old tasks went

| Old | Now |
|---|---|
| 57 (screen reading, done), 59 (health, done), 60 (learned reader), 3, 24 (live speed) | **62** |
| 55, 56, 46, 45 (done), 50, 42, 51, 54, 48, 47 (done), 5, 8, 10, 15, 16, 17, 22, 23 | **63** |
| 61 (strong judge), 58 (flagged plays), 53 (daily numbers), 26 (done) | **64** |
| 52, 21, 32 | **65** |
| 53 (sets), 40 (Android loop, done), 49 (Rocket), 7 (stats from CP, for Rocket), 13 (superseded) | **66** |
| 1, 2 to 4, 6, 9, 11, 12, 14, 18 to 20, 25, 27 to 31, 33 to 35, 39, 41, 43, 44 | Done or stopped; results in `docs/status.md`, briefs in `docs/tasks_archive.md` |

The old "How to" guides (testing a strategy rule, training the learned layer, choosing a team) are in
`docs/tasks_archive.md` too, unchanged.
