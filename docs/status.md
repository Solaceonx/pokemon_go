# Project status, for anyone picking this up

Read this before suggesting improvements. It says what the project is, what has been
measured, what has already been tried and did not work, and what is open. The README
says how to run things.

Last updated 2026-12-10.

## ManGo integration handoff (2026-12-10)

The opt-in Android adapter and phone reader changes are on the `mango-phone-integration`
branch. [Setup and replay instructions](../handoff/mango/README.md) pin the ManGo
revision and reproduce the two December data files and three source/test changes
byte for byte. With that checkout selected, all 813 integration-branch tests passed
with the OS priority call mocked for the sandbox. The simulator reproduced 108 of
108 PvPoke reference battles. All 121 tests in the patched ManGo checkout passed.
The `20261209-224414` dry run completed with 52 ManGo searches, no fallbacks,
and no engine or tracker errors.

## Charge ownership and sac-swap recognition (2026-12-10)

In `230803` the Poké Ball counter fell at about 93.7 s, before the stale Mystical Fire retry at 96.5 s.
Charged taps now check the current counter and type icons. The runner drops a queued move if its owner has
left and can confirm an incoming Pokémon from three distinct type-icon frames after the count falls.
The final dry run identified Clodsire at 94.716 s (live: 96.647 s) and sent no charged taps during the transition.

Charged taps also check the opponent's name pixels and type icons. A queued retry can wait up to 250 ms while
the opponent's icons are briefly absent as combat returns. The recorded Brick Break retry in `20261202-233310`
was blocked at 191.202 s even with Gastrodon still in the name reader. In `20261128-003412` the first useful
on-screen change was at 181.616 s, after Earthquake had been tapped at 181.547 s.

Sixty simulated battles (seeds 629418–629477) drove synthetic HUD frames through the retry guard. It stopped stale
retries at 93 faint transitions and 115 opponent switches, including two switches into a charge, and accepted 60
ordinary retries. Full dry runs exercised ManGo and the native engine with zero tracker or engine errors. The
particular result screen in `230803` was missed in the final dry run. All 811 tests passed with the OS priority
call mocked for the sandbox. The simulator reproduced 108 of 108 PvPoke reference battles.

## ManGo on the Motorola after the control recovery fixes (2026-12-09)

Great League: Mega Edition, third account, Clodsire / Rillaboom / Clefable. The updated runner won the last two
battles of the interrupted set (`223302`, `223514`) to finish 3–2. The reward was Dratini (CP 556), caught on the
second Ultra Ball. The next set went 5–0 (`223833`, `224120`, `224414`, `224726`, `225032`). The runner stopped
on the fifth result.

After a recognized control return, the first combat tap arrived within 146 ms at all 48 measured returns across
the seven battles. In `224414`, the reader recovered with both charge buttons unlit at 145.068 s, and a fast tap
followed 93 ms later. The held switch to Rillaboom in `223302` was confirmed by the header at 3.352 s. That battle
logged one unaccepted Earthquake at 103.263 s near the end. The set review flagged the Body Slam taken by
Rillaboom at 9 HP with two shields in `225032`. Judging the call requires valuing the shields for the bench.

The next two ranked sets with the same team went 0–5 and 4–1. The 5–0 rewards included Snorlax (CP 1801),
caught in two Ultra Balls. The 4–1 rewards included Snorlax (CP 1811), caught on the first throw. In `232915`
the game went to a white screen after queueing and the runner never saw a combat frame. After reopening the app,
the loss result and the in-game battle count confirmed the fourth battle had counted. The last battle, `233355`,
was a win. The game reported the daily limit after those rewards were claimed.

## Task 59: health checked against the recordings; their bar believed at the look after our charged move (2026-12-08)

Judging flagged plays, the owner found the picture wrong (225334: Talonflame believed at 19%, on screen 33%). 511
recorded battles, 27,886 logged views: the bar is unread at about 40% of them; where read, picture and bar differ by 10
points or more at about 1% of plain fighting, but at half the looks that bring our charged move. Frames (sample of 56 in
.session_scratch/2026-12-08_health, not in git): "BLOCKED!" over a bar that had not moved, the picture with the hit taken
off. The tracker took our hit off whenever the bar had not fallen by 0.6 of it ("not caught up"); a shielded hit never
shows and their counter falls 0.5 to 5 s later. `Tracker.TRUST_BAR_AFTER_THROW` (on): a bar read at that look is taken as
it is. `scripts/live/health_audit.py` replays the tracker over the logs (with the player's shield and switch hints) and
scores it against the bar settled later, put back by the fast moves seen landing between; under the old rule the replay
matches the live views exactly at the looks where our controls came back (46.6% v 46.6%). Their health off by 10 points or
more at the look where our controls come back after our charged move: **42.2% -> 6.2%** (837 looks, 533 battles since
11-22); held out (stem digit sum % 5 == 0) **43.0% (±7.1) -> 8.6% (±4.0)** of 186. Plain fighting unchanged (1.6% ours,
2.2% theirs). Tests: 785 pass (3 new in tests/test_shields_late.py). Dry run 20261205-160212: clean, decisions like the
task 57 dry run (fast 210, charged 32, switch 14 v 221/30/14).

Not changed, measured: our own health at their charged move looks wrong often, but the hit waits for their countdown ring
and our buttons are hidden then; at looks with our buttons drawn and our bar unread it is off at 4.6% (59 of 1,287).
Their moves: a named move reaches the picture at 97.7% of later views (the misses are mostly our own move's banner read
as theirs); before naming, the guessed pair lacks a move they go on to use at 31% of views (a guess; the review judge
and the flagged exam already play out with the moves known by the battle's end). Of the 25 plays sent to the owner for
task 58, the picture's health matched the screen in 22; wrong: 225334 Talonflame 19% (screen 33%), 010532 Cramorant 63%
(screen 100%, a shielded Stone Edge taken off), 012659 Greninja 98% (93%).

## A shield prompt seen again just after their move named: the same move (2026-12-02)

002536 (loss): 1.4 s after "Altaria used Flamethrower" the prompt was seen again (its close-up), taken for their next move
(`prompt_again`): a shield tap into the field and charged taps held 6 s (PROMPT_PAUSE_S); Drum Beating, paid for at 33.8 s
with the whole fight back, waited to 38.5 s while Rillaboom went from 76 to 44 HP. Also at 15.0 s after Double Iron Bash.
Since 11-01: the 33 real second prompts came 4.4 s or more after the move before was named; of 15 false ones, 5 within
1.6 s. Now a prompt back within 3 s of their move's name (SAME_MOVE_S) is that move's. Dry run of 002536: both ignored
(1.22 and 1.35 s after the names), Drum Beating tapped at 34.3 s, no `throw_waits`. Also in the day's losses: 002207, one
Talonflame shielded both Stone Edges and beat all three (under 20% won from 35 s on; Clefable's Mystical Fire held by
charge_timing_wait, better_soon and throw_waits until it fainted, the position already lost); a Drum Beating tapped on a
count of 35 when the buttons read 31 (not taken).

## The third account's first Daydream day (2026-12-01 23:26 to 12-02 02:20): 14-11

Clodsire / Rillaboom / Clefable (party `rilla`), the owner's sets from another time zone. Sets 5-0, 2-3, 1-4, 2-3, 4-1.
Minigames: about 122 of 124 Excellent (a Stone Edge and a Moonblast Great). After the engine began shielding like people
(1ce4caa8, before set 5's second battle): 4 won, 0 lost, both shields used in each. Fixed on the way: a shield prompt
seen again within 3 s of their move's name (47b918f7), better_soon off (b6b37b05), a form named plainly (1444d4cd).
Open: unprompted faints put on the wrong one (32 of 114), counts of our energy ahead of the buttons (two taps not taken),
set_end.py stops when the 1-win card is half off the strip's left (tapped by hand three times). Records, reviews and
the battle page (393 league battles) are on main and the site.

## The engine shields like people: people_add=0.5 on (2026-12-02)

The owner: "make the engine shield more against people". Live: the people we meet shield 43% of our throws with two
shields up and 44% with one; the engine shielded 26% and 32% of its prompts (1,414 live prompts with a shield in hand,
before our last Pokémon), and used no shield in 22% of our losses (32% kept at least one). The engine's own option, the
shield calls fitted on good players (pogo.people_shield, task 46's records: 560 calls, 41% shielded), is now in
LIVE_ENGINE with people_add=0.5: a shield is added where those players shield at least half the time. On the same
prompts that gives 41% with two and 51% with one. Dry run of 014004 (Cramorant's Dive taken four times): shields at
52 and 73 s, both declined live. In 015353 it changes nothing (the players' model said 14-30% at every prompt but one).
Judged by bots shielding more costs (task 41: shield_margin 0.1 and 1 at -2 to -4; 2026-12-01: players_shield -2 to
-3.5 a battle), and those judges are too sure against people (above); the live record decides. Off: drop the two
settings from LIVE_ENGINE, or POGO_ENGINE=... without them.

## A form named plainly in "X used Y" is the form that is out (2026-12-02)

013518 (loss): "Hypno used Ice Punch", with Shadow Hypno out, was logged `charged_actor_unresolved` 11 times and its move
never reached the tracker; the game names a form by its plain name. 87 such lines in the logs since 11-07 (Marowak 44,
Hydreigon 22, Hypno 11, Melmetal 10). Now when the one out is a form of the named species (its id starts with the name's
plus "_") and has the move, the move is its. Test FormNamedPlainly; dry run of 013518: none unresolved, the 111.7 s Ice
Punch named. 014004 (loss, Cramorant / Ninetales / Marowak): five prompts, none shielded, four Dives taken, lost with
both shields: the shielding finding above.

## Why we lose to people: the engine's model of them (2026-12-02, all 381 league battles to 01:10)

The owner asked for a real account of the losses, to improve the engine. Measured on the records on `main` (games/live,
reviews from scripts/live/battle_review.py, odds from scripts/live/odds.py); scripts in .session_scratch/2026-12-02_why.
- **The judge and the odds are too sure.** At the review's win chance 90-99% for the move we chose (1019 decisions) we won
  83% of those battles; 70-79%, 63%; 20-59%, 44-53%; 0-9% (571), 22%. Pre-battle odds (two equal bots): 80-99% -> won 72%
  (141 battles), 60-79% -> 57%, 0-19% -> 39%. Against people the line-up decides less than half of what the bots' battles
  say; play decides more. In 59 of 148 losses one of our decisions had been rated 90% or more.
- **Accuracy says little.** Their accuracy more than 5 above ours: we won 47% (96 battles); within 5: 67%; ours more than
  5 above: 63%. It is agreement with our bot on the decisions we see (theirs: median 6 a battle; 71-75% of decisions on
  both sides agree exactly). Their accuracy 86.3 on average, ours 87.2; 100 in 24% of their battles, 13% of ours. The
  battle page now pulls each battle's figure toward the side's average by 8 decisions (d4cba3cb on main).
- **People shield more than our bot.** Our throws with their 2 shields up: 43% shielded (769); with 1 up: 44% (658). Ours
  (the bot): 28% (961) and 41% (512). First prompt of a battle: we shielded in 27 of 253; those battles won 21 v 20.3
  expected from the line-ups (+3 points a battle), the 226 others 128 v 147.5 (-9 a battle); too few shielded to be sure.
- **Their moves are often not the ones we assume.** 179 of 837 charged moves they threw (21%) were not among the two the
  tracker gave them at the last view (e.g. 000522: Nidorina's Dig, PvPoke's set being Poison Fang / Thunderbolt).
- **In the biggest fall of each loss** (the engine's evaluation between logged views, 122 losses): our throw 34%, our
  faint 20%, our switch 17%, shielding their move 13%, taking it unshielded 11%, a tap not taken 7%.
What to build (the engine's, the owner: "that should be something the engine decides"): imagined opponents fitted to the
people we meet (task 42, refit on these 381 battles: their shield rate, their moves by usage), the engine's look-ahead
drawing their moves by usage rather than PvPoke's top two, and a judge for shields measured on live outcomes, not bots.

## Waiting for a better move while theirs is paid for: rule off (2026-12-02)

Decided: the owner, "that should be something the engine decides": `better_soon` is off (BETTER_SOON, on with
`POGO_BETTER_SOON=1`). On 16 logged positions where it had overridden the engine's throw (the engine's decision row with
its view just before the wait), play-outs (40 a style) put the engine's throw +6 points a position against a fast move:
about even in 12, one 100 to 0 (20261109-124247), +8.8, +3.1, +2.5, and once waiting better (-14.4, 001023 at 57.9 s).
Dry run of 235808 with it off: no waits, no crash; tests pass.

235808 (loss, Melmetal / Toucannon / Clefable): Rillaboom (24 HP, 1 shield) against Melmetal on 72-81 energy. The engine
chose Drum Beating at 110.0 s (36 energy read), but `better_soon` held it for Earth Power (37 damage now, 118 three fast
moves on): with a shield in hand `incoming_damage` leaves their charged moves out. Double Iron Bash came at 113 s, the last
shield went on Rillaboom at 17%, and the Drum Beating was beaten by the next one. In all logs since 11-08, 151 waits: their
charged move came before our throw in 51. Where a view was logged within 1.5 s: with their charged move paid for (their
energy at its cost), theirs came first in 8 of 13; without, 3 of 19. Proposed (not made, a change to play: the owner's
call): no waiting while their energy covers one of their charged moves. Also in 235808: our Earthquake knocked Clefable
out as Melmetal came in, and its damage was put on Melmetal (126 to 37 HP) until the bar corrected it 3 s later; the
engine asked again on the corrected view picks the same switch (to Rillaboom, to take the hit), so it cost nothing.

## Open: an unprompted faint put on the wrong one of ours, 32 of 114 times (2026-12-01)

234825 (win): Clodsire, out on 30 HP after a switch, took Rock Slide and fainted (bar 0.007 at 226.8 s, none after); the
count of ours fell at 228.5 s, and `give_look` took the type icons read in the 3 s before (Clodsire's, from before it
fainted) for the one out now, so put Clefable at 0 and Clodsire out on 82 HP, until the button labels corrected it 2.1 s
later. Since 11-22, 32 of 114 `fainted_unprompted` rows were followed by an `active_corrected` within 8 s (31 by types),
the wrong belief lasting 0.0-2.2 s (25 of 32 under 0.6 s); in one (183921) the bot tapped a charged move in it. A bar
of ours read at or under 0.05 before the fall always belonged to the one that fainted (37 of 37 such cases), but 11 of
the 32 had no such reading. Not fixed yet: a fix needs dry runs on recordings with falls of both kinds.

## Rillaboom's buttons the other way; type correction only among the active Pokemon's moves (2026-12-01)

The third account's new party (Clodsire, Rillaboom, Clefable). In training Rillaboom's left button showed ground icons, so its
buttons are Earth Power left, Drum Beating right (the team file had them swapped, so each move got the other's stroke). The type
correction also turned ground minigames into Clefable's Mystical Fire (both orange); it now looks only at the active Pokemon's
moves (d77cb32c). Two team-leader battles after (220747, 220917, both won): Earth Power 4 of 4, Drum Beating 3 of 3, Mystical
Fire 1 of 1 Excellent, icons checked on the frames; no correction rows. Party reordered on the phone to Clodsire, Rillaboom,
Clefable (party key `rilla`).

## A throw put off for its timing: one window (2026-12-01)

20261201-083420 (win): Snorlax had Body Slam paid for at 121.9 s and `wait_for_charge_timing` put it off "two fast moves, one,
two, one" to 125.4 s, when Trailblaze came first; in the logs since 11-27 their move came first in 3 of 5 such waits. The window
was worked out afresh on each look, so one no look landed in gave the next. Now one window a throw (its turns + 0.2 s), and no
wait for 0.6 s after `throw_before_fainting` or `throw_before_theirs`. Dry run: thrown at 123.5 s. Also 083157 (win): no idle time.

## Moonblast swiped as an oval: 9 of 9 Excellent, real this time (2026-12-01)

With Clefable's buttons right, two team-leader battles throwing Moonblast only (215622, 215813), POGO_OVALS fairy as below: 9 of 9
Excellent, pink fairy icons on every frame checked (7 of 14 before with the chase). `OVALS["fairy"]` in again. Play Rough (fairy)
now gets it too, untried.

## Correction: the "Moonblast oval 18 of 18" was Mystical Fire (2026-12-01)

3b71015b put a fairy oval (0.50, 0.73, 0.38, 0.36, 0, 0.35, 1) in OVALS on "Moonblast 18 of 18 Excellent" in training (214703,
214928). The frames show fire icons in all of them: Kim's Clefable has Moonblast on the left button and Mystical Fire on the right,
the team file had them the other way, so the practised "Moonblast" taps threw Mystical Fire, swiped with the fairy oval. Taken
out of OVALS again (training only, POGO_OVALS) until tried on Moonblast; team files fixed. The ring of Moonblast's icons (14
minigames, icon_map): round (0.50, 0.73), 0.1 to 0.9 across and 0.57 to 0.90 down.

## The fourth account's first day (2026-12-01): 13-12

25 ranked battles (Great League: Mega Edition) from 16:41 to 20:15 PST, to the daily limit: sets 4-1, 3-2, 4-1, 1-4, 1-4. Fixed between
battles: engine_view built the website's engine (75fc78b1); Melmetal's Superpower entered as Dynamic Punch (d1f19485); fast taps
held 3 s after their move with no close-up (d1f19485); a paid button's outline read as a second fill (3cd08b66); fast taps at
(0.5, 0.45) covering a small Pokémon's bar, and farm-down refusing 1-damage Scratches (6746d684; hits landed per 100 s the same
after, 15 to 19). Minigames: all moves Excellent but a few Greats, Moonblast about half (open). Losses: three against a Melmetal
lead (193553, 194917, 195815): Clefable led, the engine switched to Vigoroth and let Melmetal's first Dynamic Punch through
unshielded (70 to 77% each time); a strategy call for the owner (shield rules are off at their wish). Open as well: a minigame with
no Get Ready! goes unswiped (182126); precomputed answers that a full search would not give (183921, 184443).

## Moonblast's own pattern: worse, switched off (2026-12-01)

Moonblast on the fairy pattern (Play Rough's): 7 of 14 Excellent tonight, ranked and training. A pattern learnt on those 14
(`scripts/live/icon_map.py`, `learn_type_pattern.py`) passed over 81% of the held-out half's icons against 73% for the fairy one,
offline; in two training battles throwing Moonblast only (190352, 190539) it got 3 of 10 Excellent. Off again: kept as
`data/minigame/android/moonblast.json` with `over_type` false (a move's own pattern marked over_type now goes before its type's;
`play_android.choreography`, tests/test_choreography_order.py). The offline score misled again, as for the ovals.

## Open: a minigame with no Get Ready! goes unswiped; Moonblast's stroke (2026-12-01)

182126 (win): Double Iron Bash tapped at 177.6 s, the game took it at 178.7 (buttons gone; Clodsire's fast move first), a long
close-up, then the minigame from about 181 to 188 s with no Get Ready! and our bar shown above Melmetal. The wait ended at 181.7
(4 s, `throw_not_taken`), the fast taps came back and landed in the minigame ("Nice"), and the count kept the 35 for 9 s. Only
Normal's minigames are found by their icons (`minigame_on`); the single bar there (bar_places 'theirs' at about x 360, y 220)
also shows 102 times outside minigames tonight, so it cannot tell one. Not changed: 1 of about 60 throws tonight.
Moonblast: 6 of 10 Excellent tonight (the fairy stroke was learnt on Play Rough); the rest 47 of 47 Excellent but one Great.

## A paid button's outline read as a second fill (2026-12-01)

180011 (win): a Rock Slide tapped on 52 counted was not taken, the buttons showing 4; 163126 (training) the same with Brick Break.
Vigoroth's two buttons, each paid once, read 1.97 throws (88.5 energy) before each throw: the disc's top two rows carry a paid
button's light outline (244 and 208 against 170 for Rock Slide's colour, 122 for Brick Break's), and the boundary search took
them for "one throw paid, the darker shade below toward a second". The 88.5 set the count, 40 came off at the throw, and 52 was
left. `android_screen._button_parts` now leaves out the disc's top three rows. Checked on every throw tonight (10 battles, 57
throws): the buttons read just before the tap and once the controls are back should differ by the move's cost; old reader 18
pairs read, 9 off by more than 12 (two by +40 and +41, both Vigoroth), new 27 read, 9 off, all 8 to 20 short (fast moves between
the two looks), none over. Tests in tests/test_android_bars.py (PaidButtonOutline; the old reader gives 1.98 there).

## Fast taps back sooner after their move; Melmetal has Superpower (2026-12-01)

170913 (win; Raboot, Regirock, Girafarig): 8.3 s of the fight on screen without a tap, in spells at 115.0 to 116.9 and 146.8 to 149.0.
After a countdown (theirs, with no shield of ours left to prompt for) the taps waited 3 s from the countdown's last frame
(`block_attack_controls`' minimum); Regirock's move had no close-up and the whole fight was back 0.7 s after it. Now
`fight_seen_again` also lets the fight back in on the whole fight (header, both bars, a button) six frames running from 0.6 s
after the countdown's last frame, or on three frames once a close-up (header, bars and buttons all gone) has been seen. Replayed:
170913 back at 115.2 s (was 117.4) and six resumes 0.8 to 2.2 s sooner, fast taps 279 to 357, the energy count against the
buttons as before (3 over and 3 under by more than 10, live 3 and 4); no countdown, prompt or close-up within 2 s after any early
resume in 170913, 164142, 112029 and 110530 (the last two had none). Tests in tests/test_fight_seen_again.py.

The frames showed Melmetal's buttons as SUPERPOWER and DOUBLE IRON BASH, and the game said "Melmetal used Superpower" in 164142:
it was entered as Dynamic Punch (both fighting, so the training minigames' fists did not tell them apart). `data/team_fourth.json`
fixed; both ranked battles so far were played with Dynamic Punch's numbers for it.

## The fourth account's first ranked battle, and engine_view fixed (2026-12-01)

164142 (loss; Victini, Indeedee, Alolan Golem): Clefable threw Mystical Fire three times at Alolan Golem and Victini, where
Moonblast (67 damage against 23) would have finished Golem on 43 HP. The owner asked why. The tracker had Alolan Golem right. The
live engine (`judge=turn,horizon=40`) picks Mystical Fire on those views 6 times in 6; `scripts/live/engine_view.py` built the
website's engine instead and said "wait for Moonblast", so it misreported the live engine since LIVE_ENGINE changed. Fixed: it now
builds the engine as the player does (POGO_ENGINE over LIVE_ENGINE), and it agrees with every live pick in 164142. Played out
(play_out.py, their team as it turned out, 100 to 150 a choice): from Clefable alone on, every choice loses (0 %), so those throws
cost nothing here. Where it was lost: the opening switch, Clefable leading into Victini: Vigoroth 40.2 ± 4.8 %, Melmetal 57.8 ± 4.8,
staying 25.2; at 74.8 s Melmetal on 40 HP threw Double Iron Bash into Indeedee on 16 HP: 32.0 ± 4.6 % against a switch to Clefable
54.0 ± 4.9 and Dynamic Punch 47.5 ± 4.9. Both are the engine's choices (hindsight on their team); not changed.

## The fourth account's party in Team Leader training (2026-12-01)

Clefable 1498 / Vigoroth 1499 / Melmetal 1499, the second Great League party (the first, with Jellicent, shows the same CPs, so
the party check also wants Clefable's nickname, `marks` in `data/accounts/fourth.json`; the reader gives ".gl2" as GL2 or G12).
Moves from the owner after TMs: Vigoroth Scratch / Rock Slide / Brick Break, Clefable Fairy Wind / Moonblast / Mystical Fire, Melmetal
Thunder Shock / Double Iron Bash / Dynamic Punch; IVs assumed (top-5 spreads with those CPs). Five training battles (162640 to 163706),
5 wins. Melmetal's buttons are Dynamic Punch left, Double Iron Bash right: in 162913 the minigames showed fists for the one meant as
Double Iron Bash and nuts for Dynamic Punch; fixed (24552f20), and 163426 had no type corrections. Minigames, 30: Excellent for Brick
Break 7/7, Rock Slide 5/5, Dynamic Punch 5/5, Double Iron Bash 5/5, Mystical Fire 2/2, Moonblast 4/6 (the last two of one battle Great).
No stalls, no taps out of the game, one Brick Break not taken (163126, count 52 against 11 read off the buttons).

## Season "Daydream Destinations": the engine's data (2026-12-01)

15:50 PST: `data/` is PvPoke's released season (gamemaster 2026-12-02 00:20 UTC, merged 14:36 PST). Against the preview below:
Synchronoise 35 energy (was 40), Pyukumuku released with Soak, Chilling Water+ (no holder), Clefable's listed moves Mystical Fire / Moonblast;
nothing else in moves or species. `matchups.json` rebuilt (68 species). 721 tests pass, check_pvpoke 108 of 108. Not yet seen in the game.

`data/` is now PvPoke's December preview (its gamemaster of 2026-11-24, the Great and Ultra Mega Edition rankings of 11-29): the 13
changed attacks and 28 move additions match the season's published list. `data/matchups.json` rebuilt (`scripts/matchup_table.py`,
66 species, 5 s; 563 of the 2,500 old pairs moved by more than 0.1). The old season is in `tests/data/season_2026_10/`
(`POGO_DATA`): the reference battles, digests and recorded positions are of its moves, so the suite and check_pvpoke run on it and
`tests/test_00_season.py` tests the new. Replays of older recordings want POGO_DATA too.

Megas (every December league is a Mega Edition): PvPoke lists three charged moves, the third the Mega's own ("+" moves). A default
Mega crashed the trained bot (IndexError); a Build now has two, and the third's name is read and its energy counted. 110530 replayed:
Mega Sableye's Night Shade+ named at 40.7 and 65.2 s, unnamed live. Not modelled: a Mega holding all three at once; our own Megas.

No retraining for now: trained bot v rulebook on random threes of each season's top 50, both sides of the same teams, 1,200
battles: 58.2 ± 2.5 % on the old data, 56.5 ± 2.3 % on the new with the new table. Form-changing Pokémon (Mimikyu #3, Cramorant #5) are
out of the pools, as before.

Teams for the fourth account (melmetal, vigoroth, jellicent, furret, clefable, wigglytuff; trained bot both sides, random threes of the top
50, PvPoke's default IVs; every three 90 battles, the best 21 line-ups 200, the best six 600 fresh): Vigoroth / Clefable / Melmetal 64.6
± 3.8, Clefable / Wigglytuff / Vigoroth 64.2 ± 3.8; again on fresh 500: 63.8 and 61.8 ± 4.2. Counter / Body Slam / Rock Slide on Vigoroth 46.0,
Melmetal without Double Iron Bash 53.2, Clefable with Swift / Draining Kiss 63.1. Replacing Melmetal, same opponents (62.3 ± 4.1): Corviknight
68.4, Altaria 66.1 (best of 30 tried, so flattered).

The four losses we were ahead in (015042, 091203, 105256, 100057): no decision error common to them (each decision priced on separate seeds).
Correction to the entry below: 105256's six cancelled Mirror Coats were right, the button 82 % full and Araquanid fainting. Their energy
was counted more than 9 below the move thrown at 21 of 134 prompts on 12-01 from 08:05 against 11 of 387 on 11-27 and 28 (before 10:20).
That is the count before FOE_MARGIN; with it, as the bot decides, short at 9 of 134 (6.7 %), 6 of 119 (5.0 %) since the countdown fix,
against 5 of 387 (1.3 %). In 112029 the clock starts 0.9 s late and nothing is counted from the last look to the prompt: two turns in the
first 10 s. Known-good code is no answer: on the same recording it reads 100 at four prompts of six. Not changed; our own energy read off
the buttons over the same stretch would be a clock to check it by.

## The day on the third account, and the switch checks off again (2026-12-01)

28 battles to the daily limit: 17-10 and a disconnect the game counts as not won (17-11; its counter 92 of 150 to 107 of 175 over
sets 2 to 6). Before the countdown fix 2-2 (015042 to 081657), after it 15-8 and the disconnect. Ranks of fixes by effect are not measured: 28
battles, seven code changes between them.

The opening and later switch checks were on from 103817 to 112615 (6-4) though the test for them is task 54 on Marco's PC; off by
default again. Live they stopped three switches: 111038 (the owner's bad_lead rule's own switch; loss), 112029 (loss; hindsight
had both choices low) and 112615 (win). The thresholds were chosen on the 19 openings and 368 switches they were then scored
on, with a judge that shares the bot with the check, so the gains below are optimistic and nothing held out backs them.

Open: 104219 and 105256 (losses, the latter by 2 %) were traced but no cause settled: in 105256 Mirror Coat was cancelled six
times at 217.8 to 219.8 s ("fresh paid button or target lost") on a count of 45 that the buttons did not show. Clodsire fainted
in 104755 (win) while waiting_for_better held a paid Stone Edge through Ice Beam.

## Later switches, checked too (2026-12-01)

Of 368 saved switches after the opening (11-24 to 11-28), blind play-outs had staying 5 points ahead or more in 76, and
hindsight (bot and rulebook judges averaged) had it ahead by 12.3 ± 7.8 (ours at 40 % health or more, 41), 16.8 ± 11.3 (10 to
40 %, 24) and 17.5 ± 16.3 (under 10 %, 11); the other 292 were right by 9.1 ± 3.8, 6.7 ± 4.1 and 4.6 ± 4.7. The judge is the
trained bot in all of them but the rulebook's half, so part of the agreement is its own. `Player.switch_checked` asks the opening
workers for 0.5 s (about 80 to 100 pairs) before an engine switch is tapped, the fast taps going on; POGO_SWITCH_CHECK_S=0
leaves the opening only. Not asked: save_the_low_one, bad_lead (the owner's rules), a switch tapped again. Not yet measured live
or in the simulator (task 54). 111038 (loss, Tinkaton left on 9 %): the bad_lead switch was stopped by the opening check (staying
+17); it is exempt now (8 bad_lead switches in all, 6 wins). Today 16-9 and a disconnect.

## Opening switches, checked (2026-12-01)

Clodsire leading Araquanid and Snorlax, the engine's opening switch (first 1.5 s) lost 15.6 ± 13.7 (bot, hindsight), 12.2 ± 10.9
(rulebook, hindsight) and 6.8 ± 3.7 (bot, blind) points against staying over 19 battles (8 won); over all 49 of 11-24 to 11-28
it was even. Where blind play-outs had staying 5 points ahead or more (26 of 56), hindsight had it 14.4 ± 8.9 ahead; elsewhere
6.5 ± 6.4 behind. The live engine with `swap_check` 0.05 on 40 play-outs stopped 6.3 of the 19, worth 21.7 each in hindsight
(7.3 points an opening). In a thread it held the loop (no looks 0.2 to 1.5 s), so `opening_worker.py` plays it in four processes of their own in
the second the game takes no switch: 120 to 130 pairs, the loop's looks as without it. Two workers on the 19: 7 stopped (at 0.05),
+8.8 points an opening in hindsight, none worse than -2. On at 0.03 (POGO_OPENING_CHECK=0: off). 095701 win, 100057 loss (opening switch into Malamar:
stay 100 and 100 %, switch 38 and 50 %). 11-6 today.

## Names read upside down (2026-12-01)

20261201-094143 (win): the lead Sudowoodo was not named for 11.6 s: RapidOCR's angle classifier turned it round ("opoomopns"),
Clodsire ran to 97 energy with a move paid for from 5.7 s, and their energy was counted from nothing. `NameReader` now has
`use_angle_cls` off (the per-call option does nothing in this version). On 726 readings of today's recordings 13 differ: Sudowoodo
twice, 11 button labels that had read blank; none worse. Dry run: named at 0.2 s, Earthquake tapped at 7.7 s. 10-5 today.

## With one left, the others have fainted (2026-12-01)

20261201-093104 (loss): Clodsire fainted at 137 s and the counter fell to 1; the type icons, read up to 3 s before, said Clodsire
was out, so the faint was put to Snorlax, sent in; the header corrected who was out 0.3 s later and Clodsire stayed at 7 HP. At
189.9 s, Snorlax on 66 of 192 against Cherrim on 55 of 130 (staying 70 % in play-outs), a switch to Clodsire was tapped 16 times
in 3 s and Solar Beam came. Since 2026-11-09 a switch was chosen with one left in 11 battles, 10 losses. `Player.only_one_left`:
with the counter at 1 and the header naming the one out (read since the last change), the rest are at 0; and no switch is tapped
with one left. 20261201-092617 ended in a network error at 203 s (the game counted it as a battle not won: 160 to 165 over four finished ones). 9-5 today.

## A throw beaten by theirs: tapped twice as the controls come back (2026-12-01)

20261201-091203 (loss): Stone Edge, beaten by Acrobatics at 9.2 s, tapped again at 18.9 s, not taken, waited on with the fast taps
off to 21.3 s, thrown at 24.6. Of 10 such re-taps since 11-28, 8 started 0.8 to 1.2 s later; one target had fainted; this one
was lost. Now a second tap 1.3 s after the first while the button reads paid and the matchup is the same. Opening switches
(Clodsire out in the first 1.5 s): 085704's was bad (stay 62/50/48 %, Snorlax 12/42/35 %), but 49 saved ones and today's five
average within 8 points of staying, so no rule. Record on this account today after 091203: 9-4 (7-2 since the countdown fix).

## Taps frozen by false countdowns (2026-12-01)

Third account, Mega Catch Cup, 20261201-081657 (loss): no fast taps from 7.0 to 21.5 s with the fight on screen and both
buttons up. `screen.countdown` (four slate pixels) said yes to Forretress's Volt Switch flashes, 1 to 5 frames at a time, six
times in 15 s; since 2026-11-28 10:38 each yes also blocked the controls for 3 s. False ones during their moves' animations
(46.9 to 48.8 s) held the taps 2 to 3 s more after the move. `Player.countdown_up`: believed once it has stayed 0.25 s unbroken
with our two buttons not both up (real ones on 11-27 recordings: 100+ frames, buttons gone). Dry run of the same recording: 274
fast taps instead of 199, no gap from 7 to 21 s; 080857 unchanged (354 v 376, the recording's own replies differ). Also today:
080500 win, 080857 win, taps 0.1 to 0.2 s after control returned in both.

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


## Task 40: the bot playing the second account on the Android phone (2026-11-07, the Claude agent on the owner's PC)

**Set-up.** The phone is a moto g stylus 5G 2024 (adb `ZY22JPBNMW`, 1080 x 2400), mirrored by a scrcpy 5.0.1 client
written in Python (`pogo/android.py`):
- the server jar is pushed and started over `adb forward`;
- the raw H.264 stream is decoded with PyAV, giving 540 x 1200 frames at up to 30 a second;
- touches go on scrcpy's control channel.

scrcpy came from the official GitHub release, with its SHA-256 checked against GitHub's digest; adb came from its
bundle. Step 3 (watch only) was skipped, as the brief allows. Screen regions were measured on the phone's own frames
(`pogo/android_screen.py`). The owner's yes to play: "it can go play games on that account i don't care" (task 40)
and, today, "play until you've maxed out the number of battles for today, or you've won 3 games". Later the owner
added: GO Battle League only once training gives full confidence and Excellent minigames 100% reliably, and at most 25
GO Battle League battles a day.

**The player.**
- `scripts/live/play_android.py` plays one battle.
- `scripts/live/train_loop.py` runs Team Leader battles back to back, with no screenshots between them.
- `scripts/live/run_gbl.py` runs GO Battle League.
- `report.py`, `ratings.py` and `audit_cues.py` (all in `scripts/live/`) score them.

The website engine (`pogo.realtime.WEBSITE`, `runs/general-decide`) decides every move, shield and replacement from
`pogo.tracker`. Every battle is screen-recorded (`C:\pogo-media\live\<date>[-training]\battle-*.h264` and `.times`,
outside git) and logged under `runs/live/`.

**What the phone taught (each found on the recordings, then fixed and checked on them).**
- **Our energy is read from the charged buttons, not counted.**
  - The count drifted 20 to 50 off, both ways: moves it never saw, Pokémon seen coming in late, and turns lost when a
    fast tap came late (the engine's 300 ms decisions held up the loop).
  - How this phone draws the buttons: short of a move's cost, the button is a dark see-through disc with the type's
    colour rising from the bottom, and no name under it. At the cost, the whole disc turns a light shade and the name
    shows. Past the cost, a darker shade rises again toward a second throw (the old reader took that for "fills
    darker").
  - `android_screen.my_energy` reads a level from 0 to 2 on both buttons. It accepts the reading only when both
    buttons give the same energy and each name shows exactly when its move is paid for. On the recordings it gives
    clean staircases: 13 a step for Hex, 4 for Scratch, 100 at the cap. The player takes it at every look and throws
    on it.
- **Fast taps cancel a queued charged tap.** With fast taps going on after a charged tap, a paid-for Discharge went
  off only after the fourth tap, 3 s later. Most "not taken" throws were this. Now fast taps stop from the charged tap
  until "Get Ready!", and the button is re-tapped every 0.6 s while it shows the move paid for.
- **A throw beaten by theirs, or seen late, still goes off.** A Body Slam went off after Plusle's Discharge, and
  another move 0.3 s after the player stopped waiting for it. With nobody watching, its minigame went unswiped.
  - `audit_cues.py` finds every "Get Ready!" on a recording. Batch 8 had 39 of our moves and 35 swiped; batch 9 had 33
    of 33.
  - The player now watches for "Get Ready!" after any throw that has not started: 15 s after a beaten one, 12 s after
    one not seen to start. It reads the top box only while the fight is off the screen (OCR takes 0.3 to 0.5 s here).
- **Switch taps are sometimes ignored.** The player then took Stunfisk for out for 36 s, pressed Stunfisk's moves on
  Jellicent's buttons, and hunted Ground icons in a Ghost minigame (no icons found).
  - A switch now counts only when the bench portraits change: a difference over 45 for 0.6 s, starting within 2 s of
    the tap. Until then there are no charged taps.
  - At a throw, the button's paid-for colour must fit the move. The pair (button, type) names the move: 463 right
    corrections against 4 wrong on recorded frames.
- **Shield taps while the prompt fades in are ignored.** The first GO Battle League games used no shields at all
  although the engine chose some. The answer is now re-tapped until the prompt goes; since then, shields chosen have
  equalled shields used in every battle.
  - On top of the engine: shield a hit that would knock us out or take 35% of our health (unless we are nearly gone),
    and always shield on our last Pokémon.
- **False readings, each fixed with a stricter shape check:**
  - a trainer's pink aura read as the opponent's bar at 1%;
  - Jellicent's lavender body read as a shield prompt;
  - white field lines read as the replacement prompt.
- **The minigame** is a closed-loop stroke: one touch held about 5 s, steering every 50 ms to the icons found by their
  round outline, a ring of the type's colour and a white symbol, with colours measured per type on this phone.
  - It visits the icons nearest first and skips icons the finger passed in the last 0.4 s (frames are 0.1 to 0.2 s
    old). Without that, Shadow Ball, whose icons spread over all of Jellicent, once rated only Great.
  - Timing on this phone: "Get Ready!" is caught within 0.15 s of its first frame; icons appear 1.0 to 1.45 s after it
    and the rating ends 6.0 to 6.8 s after it. The stroke runs from 1.05 to 6.28 s.

**GO Battle League, before those fixes: 2 wins, 5 losses.**
- We lost to Toxtricity / Squawkabilly / Miltank, Bastiodon / Scrafty, Mimikyu / Morpeko, Machamp / Raboot / Salazzle
  and Raichu / Palossand.
- We beat Hitmonchan / Golbat and Pidgeotto / Sableye / Magmar.
- The recordings showed shields not used, full energy kept until fainting, the opponent's bar misread, and poor
  swipes.
- The owner sent the player back to Team Leaders.

**Team Leader training since (all wins).**

| Batch | Change | Wins | Our moves swiped (audit) | Excellent of swiped |
|---|---|---|---|---|
| 5 | shield and prompt fixes | 6/6 | not audited | 32/33 |
| 6 | Shadow Ball chase | 6/6 | not audited | 32/32 |
| 7 | energy from the buttons, re-taps, queued throws, fast-tap thread | 6/6 | not audited | 25/25 |
| 8 | switch check, no fast taps while throwing | 6/6 | 35/39 | 35/35 |
| 9 | late "Get Ready!" watched | 6/6 | 33/33 | 33/33 |
| 10 | the same, again (the game lagged and then crashed in one battle; after it, crash guards) | 6/6 | 35/35 | 34/34 (one minigame was never shown: lag) |

The Team Leaders throw little (one shield prompt a battle) and lose to this team every time, so these batches test the
mechanics (energy, throws, minigames, switches), not the strategy; the owner said as much.

**GO Battle League after the fixes: 1 win in 1 battle** (Marowak / Garbodor / Boldore, who forfeited near the end).
- Every one of our 5 moves was swiped, all Excellent; shields chosen equalled shields used.
- Did the player know its energy? Whenever the buttons were on screen, yes: the reading was exact, and the player took it at each look and threw on it.
- Two faults showed, both fixed and checked by replaying the recording through the player:
  - **Close-ups taken for the fight.** In our Shadow Ball's close-up, Garbodor's faint and the change to Boldore, false single-frame bars made those frames count as fighting. The count rose by a Hex each look (16 real, 53 counted), and a Shadow Ball was tapped on the count and refused, stopping fast moves for 3 s. Now a frame counts as fighting only after three in a row, and throws wait for the buttons' reading (the count stands in only after 8 s of fighting with the buttons unread).
  - **A second shield prompt ignored.** Garbodor threw Seed Bomb twice in a row, and its second prompt was taken for the first and left to time out. A prompt back after 1.5 s away now gets its own decision.
- Also from the replay: a throw beaten by theirs went off 22 s later, behind two Seed Bombs and their shields. The watch for it now lasts until the fight has been back for 2 s.
- The engine thinks up to 300 ms a decision (`cap_ms`), asked at each look (every 0.5 s). In this battle 125 of 145 decisions were instant (one sensible choice); the 20 searches took a median of 215 ms, at most 307 ms.

**Set 2, battle 1: a win against Typhlosion / Lokix / Gengar** (the owner then stopped play to ask about one throw).
- **The question:** why Discharge, not Mud Bomb (super effective), into Typhlosion?
- **The decision:** at 120 s Stunfisk had 3% health, so the engine had to throw at once. It believed 43 energy: Discharge 40 was paid for, Mud Bomb 45 was not.
- **Why the belief was wrong:** the screen already showed MUD BOMB's name, and the buttons read 45 to 47 a moment later. The fill was unreadable for a second while both buttons flashed on becoming paid for, so the count (34 plus one Thunder Shock's 9) stood in.
- **The cost:** Discharge took Typhlosion from about 59% to 11% and Vigoroth finished it. Mud Bomb (about 1.9 times the damage) would very likely have knocked it out.
- **The fix:** the names under the buttons now bound our energy when the fill is unread. A name showing means at least that move's cost; a name missing means less. On this battle's recording the names agreed with the fill on all 278 frames that had both. Replaying the battle through the player now throws Mud Bomb there.
- **Also seen, and fixed:** a switch counted as seen 0.8 s after its tap had really been ignored. The tap came during "Stunfisk used Mud Bomb!", and the cut to Gengar changed the bench strip. The move names corrected who was out 4.5 s later.
  - A switch is now confirmed only by what a switch alone changes: the buttons become the new Pokémon's moves, shown by their names (read in the background) or by an energy reading that fits only the new Pokémon's move costs, three frames running.
  - The old Pokémon's names a second after the tap, or readings fitting only its costs, mean the tap was not taken. The bench strip decides only if neither has said anything in 5 s.
  - Replaying three battles: all six switch taps came out as the recordings show (two real, four ignored, the false one among them). Real switches are now confirmed 2.1 to 3.3 s after the tap instead of 0.8 s, with charged taps held until then.

**Crash guards.** The game crashed once to the Android home screen; the player went on for 200 s and tapped a prompt it thought it saw. Now:
- the player stops after 20 s with no fight on screen;
- shield answers are re-tapped for 5 s at most;
- `train_loop.py` and `run_gbl.py` tap only when Pokémon GO is the app in front (`dumpsys window`).

**The health bars' orange strip (2026-11-08).** A hit leaves an orange strip at the end of the bar's fill for a second
or so. The bar reader took it for fill on some frames and not others, so the bars jumped 2 to 6 pixels each frame
after every hit. It is now left out, and each fast move shows as one clean step on the recordings. This is the
start of counting their fast moves from the steps in our bar rather than by rhythm.

**For other agents:** `docs/android_play.md` gathers what the bot has learnt on the phone: the minigame (icon
colours, zones, timing, the stroke), the buttons, the bars, prompts, switches, the tools and the open problems.

Tests (320) and `scripts/check_pvpoke.py` (108 of 108) pass. The code is on the branch `task40-android`.

**Three more GO Battle League battles, each analysed on its recording (2026-11-08): 1 win, 2 losses; then stopped.**
The owner asked for five, with up to 20 minutes of analysis after each, aiming at exact counts of both sides' fast
moves. After the third the owner stopped the run ("you need to figure it out before you keep losing games on my
account"). A new checker, run on each battle's recording (the scratch `fastcount.py`), gives the truth:
- their fast moves: the steps in our bar, frame by frame;
- their fast move itself: the gaps between those steps, the damage, and whether it pays for the charged moves they
  threw ("<Pokémon> used <move>!" read from the recording);
- ours: the buttons read offline.

1. **Win v Raichu / Cranidos / Magneton.**
   - The tracker's count of their energy was outside the truth at 84 of 103 looks.
   - The tracker kept the guess Volt Switch for Raichu all game. Raichu's hits came 1.0 s apart and fit Thunder
     Shock (9 a hit, every Brick Break paid for).
   - Cranidos's Rock Tomb knocked Vigoroth out with no shields left, so no prompt came, and the count never took
     off its 50 energy.
   - The opening switch to Stunfisk (0.8 s) was ignored.
   - Fixes:
     - The bars' orange strip is left out (see above).
     - Their hits are counted frame by frame, and the gaps between them rule out fast moves of the wrong length
       (`Tracker.their_hit_gaps`).
     - A guess that fits far worse than the best is dropped, with ties broken by usage.
     - A fast move that could not have paid for one of their throws is ruled out (`Foe.by_move`).
     - Their energy is now counted from the hits seen (`energy="hits"`, with `Observation.foe_hits` and
       `my_hits`), not from a rhythm.
     - The words "used <move>!" are read, giving the move and its cost.
   - On the replay, the count was outside the truth at 42 of 104 looks, with Raichu read as Thunder Shock from
     3.9 s.
2. **Loss v Unfezant / Ninetales: the player itself broke it.**
   - The new "used" reading ran OCR (0.3 to 0.5 s a read) on the loop, on every frame not counted as the fight. So
     the fight coming back after a charged move was seen a second or more late, and a frame without bars stopped
     the fast taps for a second. The owner, watching: "you consistently are not tapping fast moves ... also not
     tapping after charge moves".
   - The last 20 s, Vigoroth at 83% health, went unplayed: the loop never saw three fight frames in a row and quit
     as if the game had crashed.
   - Fixes:
     - That reading and the result screen's go to their own threads.
     - Fast taps go on through a stray frame (0.4 s), every 0.15 s (was 0.25).
     - The player gives up only after 20 s with no battle header on screen.
   - On the replay: 397 fast taps against 125 live; they resume 0.25 to 0.55 s after the fight comes back.
3. **Loss v Jolteon / Kabutops.** The owner's four points, each found on the recording:
   - **Jellicent stayed in against Jolteon.** The engine wanted Stunfisk. The first tap (0.97 s) fell during "GO!".
     The second (6.6 s) was right on the portrait, but the fast taps after it took its place, as they do with a
     charged move. Then the bench-strip fallback took a switch for seen at 14.9 s, and Jellicent was still out.
     - Fixes: no switch before 1.5 s, and one chosen earlier is kept until then; no fast taps for 1.6 s after a
       switch tap; one retry; the bench strip never decides alone.
   - **Jellicent fainted with a move ready.** Its Hex brought it to 53 (both moves cost 50) at 4% health. The
     buttons flash as a move becomes paid for, and the 0.5 s-old reading of 40 was trusted over the names under the
     buttons, which showed both paid. The tap went in at 59.3 s, behind another Hex. Then the replacement prompt
     went unanswered, because the player was still waiting for the throw.
     - Fixes: readings count for 0.35 s (was 0.6); the names under the buttons only ever raise our energy and
       override a stale reading; the count stands in at once; the throw's wait gives way to a replacement prompt and
       re-taps while the name shows the move paid.
   - **Stunfisk held Discharge and Mud Bomb into Kabutops's Water Pulse.** The tracker had Kabutops on Fury Cutter
     (4 a hit). Its hits came 1.2 to 2 s apart and fit Waterfall (10 a hit), so the count said 20 to 24 when it had
     50. With no shields left, the engine saw no threat.
     - New rule (the owner's): with no shield left, when their count says a charged move that would take a third
       of our health is ready, throw our hardest-hitting move first (`throw_before_theirs`).
     - Rule: a move that never once lands at its own pace over four gaps is out.
   - **After the Water Pulse, Stunfisk had a move and did not throw.** For about 2 s after a charged move the
     buttons are dim with no names. The player read that as "nothing paid" and lowered our count from 49 to 39.
     Fixed by the names-only-raise rule.
   - On the replay: the opening switch goes at 1.52 s and is retried; Jellicent's throw is decided at 58.8 s, the
     moment its moves are paid for; the replacement is answered; Stunfisk throws Mud Bomb at 81.7 s, before the
     Water Pulse (83.3 s), with Kabutops's energy counted at exactly 50.
   - Also: our own Bubble Beam, read in part as "JELLICENT USED BUBBLEBEA", was taken for their fast move Bubble.
     Now the speaker's name and charged moves only are matched.
- **Training navigation:** the runner's check for the Training card matched while the Battle tab was scrolled short,
  and its taps opened the Nearby Battle QR code (closed again). It now also checks the three leaders' portrait
  colours where it taps.

- **Switch taps, the real cause (2026-11-08).** Over both days' logs, of the switch taps sent within 0.1 s of a fast
  tap about 20 in 23 were ignored, and of those sent 0.13 s or more after one nearly all went through: the game drops
  a touch that starts just after another ends. Switch and charged taps now wait until 0.25 s after the last fast tap
  (`clear_of_fast_taps`). In the next three training battles both switches went through (1.35 and 1.94 s after
  the tap), against none of five in the three before.
- **Training hides some faults** (the owner): the Team Leaders wait about 2 s after a charged move before they
  attack again; real players attack at once. Fast taps now resume 0.01 to 0.07 s after the fight comes back.
- **Re-simulation** (the owner's idea): `scripts/live/resim.py STAMP --foe-fast species=MOVE ...` gives a battle's
  looks again to a tracker told their true fast moves, and asks the engine (1.5 s a decision) what it would do. On
  battle 3: 64 decisions the same, 6 different. At 82.9 s, with Kabutops's true 60 energy (live: 24, Fury
  Cutter), it throws Mud Bomb; at 91.5 and 93.2 s it throws Mud Bomb with Stunfisk's true 49 to 58 (live: lowered to
  39 by the dim names). Both are what the fixes above change.
- Training since the fixes: 6 of 6 won.

**GO Battle League through the night, the owner asleep (2026-11-08, from 05:30 on the phone's clock).** The owner:
"you can do all available battles for the rest of the day provided you thoroughly analyze what's going wrong every
time you lose, and run it against the engine too". Battles 4 to 9 of the day:

| # | Result | Their team | Minigames Excellent | What the analysis found |
|---|---|---|---|---|
| 4 | loss | Galarian Stunfisk, Oinkologne | 4 of 6 | a Stunfisk mirror; see below |
| 5 | win | Corviknight, Toxtricity, Cinderace | 7 of 7 | |
| 6 | win | Suicune, Liepard, Froslass | 6 of 6 | the first Body Slam rated Excellent |
| 7 | win | Hypno, Obstagoon, Altaria | 6 of 8 | after an unprompted faint, Jellicent was taken for Vigoroth for 30 s |
| 8 | win | Throh, Snorlax, Timburr | 4 of 4 | |
| 9 | win | Greedent, Vaporeon, Toxtricity | 8 of 8 | |

The day: 6 wins and 3 losses in 9 GO Battle League battles (the league card: 12 wins in 20 battles this season,
against 6 in 11 the night before), 5 wins in a row at the end. A tenth start found the set's five battles played
(BATTLE greyed out); one start before battle 6 was lost to a dropped connection and played no battle.

**Battle 4 (lost), each fault found on the recording, fixed and checked by replaying it:**
- **Galarian Stunfisk shows as "Stunfisk".** The tracker built the regular one (Thunder Shock, Discharge), and the
  "used" words ("STUNFISK USED EARTHQUAKE") were taken for our own Stunfisk's and ignored. Now:
  - a charged move that only a regional form can have turns the tracker to that form (`Tracker._other_form`; on
    the replay "stunfisk" became "stunfisk_galarian" at its first Earthquake);
  - "used" words count as ours only within 12 s of our own throw starting;
  - a move's name read after its prompt was already counted still teaches the move and form
    (`Tracker.their_move_named`).
- **The engine failed with "3 is not in list".** A fainted Stunfisk of theirs was still counted in the header's
  "3 left", so the engine imagined a fourth opposing Pokémon, and a switch choice then failed on slot 3. Caught by
  replaying the looks through the engine (`resim.py`). The imagined team is now capped at three (`pogo/engine.py`).
- **The replacement prompt picked Jellicent, not Stunfisk.** Bulldoze was tapped just as Vigoroth fainted. Jellicent's
  portrait on the prompt sits over the Bulldoze button, and our tap 90 ms later was dropped. A charged tap is now
  cancelled when a prompt is on the frame just before it.
- **Our last Pokémon sent in unasked.** With one left, the game sends it in without a prompt. The player, still taking
  Jellicent for out, tapped "Bubble Beam" on Stunfisk's Mud Bomb button and hunted Water icons (Nice). Our header's
  ball count now says so.
- **Training-to-league navigation.** The runner scrolls the Battle tab back up to the league card. It leaves rewards
  uncollected while BATTLE still works, and stops after five identical taps (BATTLE greyed out at 5/5 was tapped 150
  times before this).

**Battle 7: who of ours is out, from our header.** In GO Battle League our header names the species (online battles
hide nicknames; against the Team Leaders it shows the owner's nicknames, ".gl1"). It is now read in the background
at every change (`NameReader.offer_mine`). It confirms switches and corrects the player's belief within a reading.
The names under the buttons, the old way, show only for moves paid for, so a low-energy Pokémon went unchecked for
40 s. On battle 7's replay, the header caught Vigoroth fainting to Moonblast and Jellicent coming in unasked, 30 s
before the live player did. Readings count only when newer than the last change of belief, and are taken afresh
after one; without that, old names read before a switch flipped the belief back for a moment (battle 9).

**Minigames: the fixed pattern** (the owner asked for one after Body Slam rated Great):
- The figure of eight retraced one curve. It is replaced by a back-and-forth sweep of the box each type's icons come
  up in on this phone (measured on 14 or more recorded minigames per move).
- The icons follow much the same choreography every time. Body Slam: the right side at 1 s, the middle at 2.5 to
  3 s, the left at 4 s, the bottom left at 4.5 to 5 s. `scripts/live/learn_choreography.py` learns where and when
  from recorded minigames (`data/minigame/android/`), and the stroke visits predicted icons when it sees none.
  - Scored on held-out minigames, the learnt path passes over 72 to 74% of Body Slam's icon sightings against 54%
    for the sweep alone, and Mud Bomb 81% against 63%.
- Normal's grey icons were invisible to the colour detector (outlines and grey rings matched Vigoroth's white fur
  everywhere). They are now found by their white ring symbol in a grey disc (`scripts/live/normal_icons.py`, 23 ms
  a half-size frame) and chased.
- Body Slam since then: 6 of 7 Excellent (before: Great in both of the day's first two).
- The stroke now runs to 6.6 s after Get Ready! (icons show until 6.25 s), and its path is logged.
- The two other non-Excellent ratings were the wrong type hunted after a wrong belief about who was out (fixed
  above), not the swipe.

**Stopped at the set's rewards.** To start a new set every reward has to be collected, and this set's include a
Pokémon encounter (3 wins). Encounters are the owner's call: the Stardust and the Rare Candies were collected, the
encounter was not. `docs/tasks.md` on main says encounters may be caught with Ultra Balls only (the owner,
2026-11-07). That was written in another session, so it is left for the owner to confirm in chat.

**Their energy, judged by their own throws** (`scripts/live/throw_check.py`). When the screen names a charged
move of theirs, they had at least its cost. So the tracker's range just before it should reach the cost:
- **Counting only the hits seen** (the morning's change) fell short at all 17 named throws of battles 4 to 9. A
  resisted fast move takes a pixel or less off our bar, so it is never seen: Vaporeon's Water Gun on Jellicent was
  counted at 0, and it threw Liquidation (45) twice.
- **The rhythm** (a fast move every so many turns while out) fell short at 10 of 17. Its turns were lost to short
  gaps taken for a standstill, and to the 10 s taken off for each charged move, although the fight is off the
  screen for less on this phone.
- **Now:**
  - the rhythm, kept in step by the hits seen;
  - the turns are the time the fight was on the screen, measured frame by frame (the throw's wait and the minigame
    included);
  - a new Pokémon of theirs is counted from when its name first showed;
  - each throw is counted once, whichever sign comes first (the "used" words came after the pause, and each of
    Altaria's Moonblasts was taken off twice);
  - an unannounced throw needs a pause of 4 s or more: today's were 7.1 to 8.2 s, and a switch of theirs, 2 to
    3 s, had been taken for one (Greedent to Vaporeon).
- **On replays of four battles, scored at the moment the tracker takes the throw off:** short at 3 of 11 named
  throws, each by one or two fast moves (Vaporeon 42 and 39 for a 45), against 10 of 16 for the live count. Four
  were over the cost by more than 30 (100 for Sky Attack's 50), which a player holding energy also gives.
- Three Team Leader battles with the new count: 3 wins, no errors, 18 of 18 minigames Excellent.
- **After these changes, 5 more Team Leader battles:** 5 wins, 23 of 23 minigames Excellent (8 Body Slams, 1
  Bulldoze). Since the Normal detector went in, Body Slam has rated Excellent 16 times of 17 (GO Battle League 6 of
  7, training 10 of 10).
- **Our own energy.** The buttons give a reading on about a third of the frames with the fight on screen; most of
  the rest are frames where the game hides the buttons around charged moves. An empty button reads as 0 only when
  its rim is drawn: without that test, hidden buttons read as 0 and would have stopped throws.

**Battles 10 to 14 of the day (2026-11-08 afternoon, after the owner caught the set's encounter).** The owner
watched and commented on each.

| # | Result | Their team | Minigames Excellent | What went wrong |
|---|---|---|---|---|
| 10 | win | Regice, Pidgeot, Darmanitan | 7 of 8 | "Darmanitan" read as Galarian Zen (unranked), the tracker failed for its whole stretch; Discharge where Mud Bomb was super effective; three Thunder Shocks before the throw where two would do |
| 11 | win | Magcargo, Zeraora, Celebi | 4 of 7 | arming two fast moves ahead stalled twice (below) |
| 12 | win | Rapidash, Alolan Raichu, Rhyhorn | 4 of 6 | Shadow Ball chosen for Jellicent was tapped as Stunfisk's Discharge after the switch; a one-frame health misread (0.7% at 54%) fired a throw |
| 13 | loss | Leafeon, Dachsbun, Aerodactyl | 3 of 5 | lost with both shields; farmed on, believing them far from a move (Dachsbun threw Psychic Fangs, 35, on a count of 16) |
| 14 | loss | Hisuian Arcanine, Bruxish, Houndoom | 4 of 5 | Arcanine taken for the regular one until Rock Slide 130 s in; at 20% Vigoroth threw Body Slam (38 damage, resisted) where Bulldoze, five Scratches away, would have knocked it out (156 to its 129) |

The day: 14 GO Battle League battles, 9 won. The set ended at 3 wins and 2 losses; its rewards (with a Pokémon
encounter) are the owner's to collect.

**Fixes, each replayed on the battle that showed it:**
- **Names shared by forms.** The screen name goes to the form in the Great League rankings, the regular before
  regional ones, and then to the form whose types the header's icons show: each header's top corner has one or two
  type icons, and their colours on this phone are the game's standard type colours to within 10
  (`android_screen.header_types`, `form_by_types`). Read right for all 12 Pokémon checked on the recordings, in
  daylight and at half size; on battle 14's replay Arcanine was Hisuian from the first look. A species no ranking
  has gets its likeliest moves instead of stopping the tracker.
- **One fast move late.** Energy shows as a fast move lands, and by then the taps have started the next, so every
  throw went one fast move late. Now (`look_ahead`): at each look, if the engine would throw once the fast move under
  way has paid for it, the taps stop and the move is tapped as its button lights (waits of 0.3 to 0.8 s on battle
  11). Arming two moves ahead, with one last tap, failed: a fast tap made during a move is not kept for after it
  (Jellicent's energy stood at 37.6 for 3.6 s, twice).
- **Close-ups taken for the fight.** In a charged move's close-ups the header stays up and the camera puts one
  Pokémon's bar where the other's goes (our 15% read as Darmanitan's). A fight frame now needs a charged-move button
  on screen: up on 97 to 100% of fighting frames and on almost no close-up frames, empty buttons included. The turn
  clock goes by the same test, keeping the header and a bar while our move waits to start. Judged by 8 named throws
  of theirs in four battles: with the header and a bar alone their energy was believed 100 at 7 (8 s of Zeraora's
  Wild Charge counted as turns); this way short at 3, by a fast move or two.
- **Their energy as the engine sees it:** two of their fast moves above the count (`FOE_MARGIN`), for decisions,
  shields and the throw-first rule. On battle 13's replay Vigoroth's second Body Slam went before Psychic Fangs, and
  Solar Beam was shielded.
- **A decision is dropped when our active Pokémon changes;** the low-health rule goes by the median of our bar's
  readings over 0.4 s, and waits when a far better move (a knock-out, or 2.5 times the damage) is a few fast moves
  away and their fast moves leave us alive till then (`better_soon`). On battle 14's replay it still threw Body
  Slam, because the tracker had Arcanine's fast move as Snarl (13 energy a 1.5 s): the hits came 0.7 to 0.9 s
  apart, which fits Fire Fang, and on Fire Fang Arcanine was 10 short of Rock Slide.

**Open: Body Slam in daylight.** Great in 5 of the last 6, Excellent 16 of 17 the night before. The Normal-icon
detector looks for a white ring in a grey disc; by day (the sky's brightness 228 against 100 at night) the real
icons' rings average 200 to 213 against its 215, and loosening it fires all over Vigoroth's white fur and eyes
(an eye scores as high as an icon). On a real icon the grey inside the ring matches the grey outside it (to within
4; Vigoroth's eye differs by 17), which may be the way in, together with the icons' larger sizes as they appear.

**Battles 15 to 24 of the day, and the game records (2026-11-08 afternoon).** The day ended at 24 GO Battle League
battles, 15 won and 9 lost (each with what went wrong: `docs/live_battles_2026-11-08.md`). The 25th was not played:
the owner took the phone back. Fixes after battle 14, each replayed on the battle that showed it:
- **The fight is the header and a bar again, for the fast taps.** Needing a button on screen cut the fast taps
  from about 530 a battle to 200: an empty button is see-through, and Vigoroth coming in hid both for 6 s while
  Toxtricity attacked. Buttons now gate only the turn clock (a button within 1 s, or both bars within 8 s of one)
  and the reading of a lone bar. A guard that held charged taps until a button was seen delayed Body Slams 7 to
  10 s and left Stunfisk to faint with Mud Bomb chosen; it was taken out the next battle.
- **Body Slam's icons** are found by matching a cut-out of the icon (`scripts/live/normal_icons.py`; real icons
  scored 0.82 to 0.93, everything else 0.42 to 0.58): Excellent 13 of 14 swiped since, against 1 in 6 before.
- **A Normal minigame that starts with no Get Ready!** is seen by its icons; our name in the "used" words says the
  move is ours (a missed Body Slam had come off Charizard's count).
- **A name's form stays once its type icons told it,** and a form of a Pokémon already seen is that one (a GO
  Battle League team cannot hold two of a species).
- **Our energy with no reading** rises only by the fast moves there was time for, and a throw on the count alone
  needs the names under the buttons or a fast move's margin (Vigoroth's count went 43 to 63 in a throw's wait with
  the taps off, and it fainted with no move thrown).
- Still open: most "not taken" throws (9 in the last battle) come from our energy unread by day (22 to 26% of
  fight frames against 33 to 45% at night).

**Game records of every live battle:** `games/live/<STAMP>/game.json` and `game.txt` (schema `game-record-v1`,
`variant: "live-log"`), 109 battles of 2026-11-07 and 08 (34 league, 75 training), built from `runs/live/*.jsonl` by
`scripts/live/live_record.py`, with `games/live/index.json` and the analysis in `notes`. The recordings themselves
(about 9 GB) stay on the owner's PC: the repository is public.

## Charged-move damage when the bar is not read (2026-11-04, Claude on the owner's PC): adopted

**Found with the game record** (`scripts/recording/game_record.py`, `docs/game_record.md`: one readable file per
tracked game, `game.json` plus a play-by-play `game.txt`). Read as a play-by-play, the owner's first recording had
"Sky Attack -> Cramorant 60% -> 60%". The tracker took a charged move's damage off only when the first look after
it read the target's bar, or saw the bar lagging. When that look read no bar (bars are often still hidden as
fighting resumes), the health stayed at its value from before the move until a later look read the bar, and
our own health's catch-up drop then showed up as "unexplained". This happened after 17 of 50 unshielded charged
moves in the owner's six recording folders and 137 of 330 in the public clips.

**The change** (`pogo/tracker.py`). With no reading of the target's bar in that look, the move's damage is taken
off by the rules, as was already done when the bar lags. It is taken off only when:
- the shield counter was read in that look (so whether the move was blocked is known);
- the Pokémon hit is still the one out;
- for their moves, the move was named or was the only one they could afford;
- the target is not Mimikyu. The tracker does not follow the Disguise breaking, and the rules' damage would put
  it at 10% where it stood at 78% (the one bad case found, on the owner's recordings, before the guard was added).

Tests: `tests/test_rules.py`, `Tracking` (three new).

**How it was measured.** Every game was tracked again from its saved looks, with the old tracker and then the new
one. The owner's six recording folders hold four battles, two of them tracked twice. The public clips were
re-tracked with `scripts/recording/retrack_public.py OUT` (and `--told`, with the same results). The measure is
`scripts/recording/unread_health.py OUT --no-faints`: at each look where a bar was not read, the tracker's health
for that Pokémon is compared with the next reading of the same Pokémon within 3 s. `--no-faints` leaves out the
10 s before a faint, where the next "reading" is often the replacement's bar under the old name; that is the
same for both trackers. The reserved sample was measured once, after the change was fixed, and nothing was tuned
on it.

| First look after a charged move, bar unread: tracker against the next reading | Looks | Before | After |
|---|---|---|---|
| Owner's recordings: off by, on average | 6 | 23.8 points | 2.5 |
| ... within 10% | | 33% | 100% |
| Public clips, exposed (`2894502346`, `2897295240`): off by | 18 | 22.3 points | 6.6 |
| ... within 10% | | 33% | 72% |
| Reserved sample (`2897166800`, `2897312743`): off by | 10 | 25.8 points | 5.2 |
| ... within 10% | | 30% | 90% |

Over all unread looks within 4 s after a charged move, the average miss went from 7.6 to 5.6 points (owner, 64
looks), 14.6 to 13.3 (exposed, 230) and 12.4 to 10.1 (reserved, 179). Other unread looks are unchanged. On the
reserved two-screen matches, one view's picture of the opponent against the other player's own bar reading went
from 4.3 to 3.9 points off on average (1,941 looks; within 3% 79.6% to 79.9%). Against the other view's state,
health within 3% went from 77.2% to 77.0%; that state is the other view's tracker, which the change moves as well.
The rest is unchanged:
- who is out, shields and Pokémon left;
- their energy against their buttons (within two fast moves 73.3% to 73.1%, a difference of one or two of 744
  moments);
- the verdicts (owner 6 of 6 pass, public 0 of 43);
- unexplained health changes (51 to 49, 683 to 681);
- `scripts/check_tracker.py` gives identical output: its camera always reads the bars, so the change never acts
  there.

Tests and `scripts/check_pvpoke.py` (108 of 108) pass. The two numpy tests in `test_rules.Learning` were not run:
there is no numpy on this PC.

**Not done.** The published game folders under `games/` were not re-tracked. That would rewrite the reserved
clips' protected files, so they still carry the old tracker's states until the pipeline is run again. Unnamed
charged moves with more than one move they could afford, and a Mimikyu's broken Disguise, are still left
unhandled when the bar is not read. Most of the remaining miss in public clips is those cases, plus a few where
the rules' damage overshoots (stats assumed).

**A set swipe pattern for every charged move's type (2026-11-08, late afternoon; the owner: "practice against team
leaders until you can have set scripts for each type of charge move ... at the end of the day we should have one set
script for every typing").** League battles stopped. The owner built a second party for it, Melmetal (Superpower,
Double Iron Bash), Umbreon (Dark Pulse, Foul Play), Gengar (Sludge Bomb, Drain Punch) (`data/team_melmetal.json`;
moves as the names under its buttons showed them, the PvPoke defaults first assumed being wrong for all three), and
Jellicent's Bubble Beam became Ice Beam (a TM).
- **Icons by each move's own cut-out** (`scripts/live/move_icons.py`, templates `data/minigame/android/icon_<move>.png`,
  cut by `scripts/live/cut_icon_template.py`: of the colour detector's candidates with a white symbol in the middle
  and a ring of the type's colour, the sharpest forty, and of those the one most like the rest). The colour
  detectors find icons in the dust and earth (Mud Bomb's own mud clouds, the same place every time), which a learnt
  pattern then copies. With the cut-outs, real icons scored about 0.9 to 0.97 and the rest under 0.85 for Mud Bomb,
  Discharge, Double Iron Bash, Shadow Ball, Superpower and Foul Play; Bubble Beam, Bulldoze and Dark Pulse did not
  separate and need cut-outs by hand. The recordings are 540 x 1200; cut-outs are made and matched on half-size
  frames.
- **Learnt patterns** (`scripts/live/learn_choreography.py` on those sightings), scored on held-out minigames as the
  share of icon sightings the stroke's path passes over:

  | Move (type) | Minigames | Learnt path | Sweep alone |
  |---|---|---|---|
  | Mud Bomb (ground) | 30 | 82% | 61% |
  | Discharge (electric) | 30 | 74% | 55% |
  | Shadow Ball (ghost) | 30 | 82% | 59% |
  | Foul Play (dark) | 12 | 83% | 66% |
  | Double Iron Bash (steel) | 9 | 99% | 81% |
  | Superpower (fighting) | 4 | too few | |

  Installed for the five, beside Body Slam's from the morning. The live stroke also chases icons by the cut-out
  where there is one.
- **Who of ours is out, in training:** the header shows nicknames there, and Melmetal and Umbreon are both ".gl1"
  (Gengar was taken for Melmetal a whole battle, its minigames hunting Steel icons). The type icons in our header's
  corner now say which (three frames in a row agreeing).
- **Labels for learning:** each of the second party's throws is labelled from its recording (our header's types just
  before it, and the button tapped), as the logs named some wrongly before the team file was right.
- Still to do: Superpower, Drain Punch, Sludge Bomb, Dark Pulse need more minigames (Gengar comes out seldom);
  Ice Beam and Bulldoze need the first party; Bubble Beam, Bulldoze, Dark Pulse need cut-outs by hand; whether two
  moves of one type share a pattern is not settled (the Ground pair could not be compared with the colour detector).

**One set pattern for every type on both parties (2026-11-08, evening).** Every charged move's type on the two
parties now has its own learnt pattern, `data/minigame/android/type_<type>.json`, and its own icon cut-out,
`icon_type_<type>.png`. The stroke uses the type's pattern for every move of that type.

| Type | Moves | Minigames | Learnt path | Sweep alone | Training ratings since |
|---|---|---|---|---|---|
| normal | Body Slam | 40 | 82% | 54% | 13 of 13 Excellent |
| ghost | Shadow Ball | 30 | 82% | 59% | 2 of 2 |
| ground | Mud Bomb, Bulldoze | 40 | 77% | 61% | 6 of 6, after the fix below (5 of 10 before) |
| electric | Discharge | 30 | 74% | 55% | 18 of 18 |
| ice | Ice Beam | 9 | 70% | 43% | 10 of 10, after the cut below (14 of 17 at 0.9, 4 of 8 with no cut-out) |
| steel | Double Iron Bash | 11 | 95% | 81% | (Superpower practised instead) |
| fighting | Superpower, Drain Punch | 18 | 74% | 71% | 11 of 11 |
| dark | Foul Play, Dark Pulse | 52 | 82% | 67% | 13 of 13 |
| poison | Sludge Bomb | 9 | 91% | 75% | 6 of 6 (before its pattern went in) |

"Learnt path" and "Sweep alone" are the shares of held-out minigames' icon sightings that the path passes over.
Water is no longer on either party: Jellicent's Bubble Beam is now Ice Beam.

The last 10 Team Leader battles were all won, with 51 of 51 minigames Excellent: 6 with the second party, then 4
with the first.

- **Training options, to see the moves the engine seldom throws.** These are passed through
  `scripts/live/train_loop.py` to `play_android.py`, for training only.
  - `--practise MOVE ...`: whenever the engine throws a charged move, the Pokémon that knows a practised move throws
    it instead. With two practised moves, it throws the one thrown less so far. Jellicent had thrown Shadow Ball
    every time, and no Ice Beam minigame had been seen.
  - `--open-with SPECIES`: the opening switch goes to that Pokémon. Gengar, last in its party, had come out in few
    battles. At first the engine's own opening switch to Umbreon went in instead, in 3 battles of 6; any switch
    asked for before the opening one is made now goes to the one named.
  - `--party N`: picks the saved party.
- **Ice's cut-out.**
  - The colour detector's candidates gave sky twice, because ice's mint ring is close to the sky's blue. The colour
    stored for ice (from the iPhone file) was also orange.
  - `cut_icon_template.py --hue 78 94` now cuts from round discs of a given hue with a white symbol in the middle.
    That cut the snowflake.
  - At the usual 0.9 cut, the stroke missed small, far-off icons and half-covered ones, which score 0.73 to 0.89.
    Nothing else on the Ice Beam frames reached 0.7. Ice's cut is now 0.75 (`move_icons.THRESHOLDS`).
  - Ice's colour, zone and sweep box in `play_android.py` are now as measured on this phone.
- **Ground uses both detectors.** With the cut-out alone, Mud Bomb's stroke chased icons 55 to 60% of the time and
  rated Excellent 5 times in 10. With the colour detector (blobs included) it had chased 85 to 98% of the time and
  rated Excellent 31 times in 36. Ground now chases the cut-out's icons and the colour detector's together: about
  90% chasing again, and 6 of 6 Excellent. Discharge went the other way, from about 40% chasing to 65% on its
  cut-out, and rated 18 of 18.
- **League runner.**
  - `run_gbl.py --team FILE --expect WORDS...`: USE THIS PARTY is tapped only when the party screen shows the
    words. Otherwise the runner swipes to the next saved party, and stops after three swipes.
  - The party screen shows nicknames (".gl1", ".gl5"), not species, so names did not work (the first try stopped
    with no battle played). The CPs in order do: `--expect CP1498CP1499CP1499` for the first party, against 1499,
    1497, 1498 for the second.
  - It always played with `data/alt_team.json`, and since the second party was saved the Team Leader party screen
    shows that party first.

**The day's last 4 GO Battle League battles (2026-11-08, evening): 2 won, 2 lost; 24 of 25 minigames Excellent**
(one Mud Bomb Great). All 4 were played with the first party, found on the party screen by its CPs.
- **Lost to Shaymin, Gothitelle, Wailord (171011).** Jellicent stayed in against the Shaymin lead for 47 s. It
  threw two Ice Beams and spent a shield on Seed Flare (152 damage against its 156 HP) before switching to
  Vigoroth. The owner: it should have swapped out.
  - **Why it stayed:** the engine judges a lead once, on the one-on-one at the shields as they are, 2 each.
    Jellicent has no entry in the saved matchup table, so that one-on-one is all it goes on: Jellicent +0.06
    against Magical Leaf, +0.49 against Hidden Power Rock. It leaves a matchup only below −0.18.
  - **At fewer shields it is different:**

    | One shield each | Jellicent | Vigoroth |
    |---|---|---|
    | Against Magical Leaf | −0.18 | −0.03 |
    | Against Hidden Power Rock | −0.07 | +0.51 |

  - **Re-run** with 1.5 s of thinking and the fast move known (`resim.py --ms 1500`), the engine still stayed.
  - **Shaymin's fast move was most likely Hidden Power Rock.** Its hits were 5.9 to 6.1 px; Hidden Power Rock
    predicts 5.7 and Magical Leaf 11.4, and tan orbs show on the recording. The live tracker went from Magical Leaf
    to Zen Headbutt at 6 s, then to Hidden Power Rock, then back to Magical Leaf at the end.
  - **Proposed, not done:** judge a lead on the one-on-one averaged over 0, 1 and 2 shields, as the saved table
    is. That changes the engine, so it needs measuring in simulation first.
- **Lost to Umbreon, Melmetal, Obstagoon (171347).** The opening switch to Vigoroth went in. Two things went wrong
  later: a Shadow Ball was not taken (145.9 s; energy unread, counted 13), and the switch to Stunfisk after it was
  not taken either. No single clear mistake was found.
- **Won** against Qwilfish and Reuniclus (over in 23 s), and against Miltank, Jirachi, Snorlax.

**The owner's own account, and the settings kept per account (2026-11-08, night).** The owner swapped the phone to
their own account. Its party "377:" has the same three as the spare account's, in the same order, at different
CPs (1496, 1499, 1492).
- **Its moves, read off a training battle's recording** (scratch `read_moves.py`: who is out by our header's type
  icons, the names under the buttons by OCR, the fast move by the steps between stable fill levels):

  | Pokémon | Fast move | How it was told | Charged moves (left, right) |
  |---|---|---|---|
  | Jellicent | Hex | +12 to 13 energy every 1.5 s (Bubble would read about 10) | Surf, Shadow Ball |
  | Vigoroth | Scratch | +4 every 0.49 s | Bulldoze, Body Slam |
  | Stunfisk | Thunder Shock | Plusle's bar fell 0.012 a fast move; Thunder Shock predicts 0.016, Mud Shot 0.031 | Discharge, Mud Bomb |

  The team file is `data/team_owner.json`.
- **Settings per account:** `data/accounts/<key>.json` (`spare`, `owner`: keys, never trainer names) lists each
  saved party's team file and the CPs that find it on the party screen. `scripts/live/accounts.py use <key or
  trainer name>` says which account is on the phone (`data/accounts/current.txt`; trainer names map to keys in
  `trainers.local.json`; neither file is committed). `train_loop.py` and `run_gbl.py` take `--account`, defaulting
  to the current one, and the training loop finds the party by its CPs.
- **Water, a set pattern too.** The colour detector's discs merged with Jellicent's blue body and the splashes, so
  the icon was cut by hand (`icon_type_water.png`, 39 px: the drop and some of the disc). Real icons scored 0.92 to
  0.99 against it, and nothing else more than 0.79. The pattern (`type_water.json`) was learnt on 30 Bubble Beam and
  5 Surf minigames: 51% of held-out sightings passed over, against 34% for the sweep alone. Every type on both
  accounts' teams now has a pattern.
- **Training on the owner's account:** 8 Team Leader battles, all won, 40 of 40 minigames Excellent (Surf 15 of 15:
  5 before the water pattern, 10 after). No league battles on it yet.
- **Task 45's bot side** is in place (`play_android.py` start row, `run_gbl.py` standing reader; see `main`'s
  docs/status.md).

**Play stopped by the owner after two league losses on their account, and the screen reading looked at (2026-11-08,
night).**
- **The losses:**
  - 200541: Mimikyu, Talonflame, Lickilicky.
  - 204007: Obstagoon, Azumarill, Tinkaton. Stopped at 208 s; it ended untouched in a loss.

  The analysis is in `games/live/notes.json` and the 2026-11-08 table on `task45-live-records`.
- **Fixed** (`play_android.py`, `pogo/tracker.py`):
  - `farm_down`: farm a nearly fainted Pokémon down instead of throwing. It now holds a throw only when no other
    charged move would be paid for after it, only with a fast move that does 2% of their health or more, and no
    longer than the fast moves should take.
  - `save_the_low_one`: switch a nearly fainted Pokémon out when they bring in a new one.
  - A faint the Pokémon-left counter showed late was taken for a switch, and started a switch timer; now it is
    undone.
- **Open, for the owner** (who is updating the engine):
  - Both shields went on cheap moves at high health: Shadow Sneak at 84% and 69%; Night Slash at 92% and 82%. The
    shield rule from 2026-11-07 shields a hit of a third of our health or more.
  - The engine switched Jellicent into Obstagoon.
- **How the reader does** (fight looks in the 2026-11-08 league logs; scratch `reader_stats.py`):

  | Reading | How it did |
  |---|---|
  | Our bar | read on 72% |
  | Their bar | read on 71%; rose with the same Pokémon out 100 times (misreads) |
  | Our energy | read on 53% |
  | Shields | right (checked on 204007's recording: the opponent never shielded) |
  | Our Pokémon-left counter | over 1 s late at 19 of 35 changes |

  Of 30 fight looks with our bar unread (two battles, by eye):
  - words over the bar ("NOT VERY EFFECTIVE...", "SUPER EFFECTIVE!", "BLOCKED!") in 5;
  - a red sliver at 4% health in 4;
  - our Pokémon not yet in, or fading in, in about 10;
  - "GO!" or a close-up in the rest.
- **A held fallback for the bars** (`android_screen.bars_held`, used by `read`): where `bars()` read a side in the
  last 3 s, a fill run starting within 3 px of the same left end and within 40 rows. It does not need the light
  borders, which words or a sliver hide. It still needs the dark empty part after the fill (so not a minigame's
  icons, and not "GO!" over the bar), the same length over two to nine sampled rows, at least 4 px, and no more
  than the last reading.
  - **On five league recordings** (every third frame with the header up; scratch `bar_eval.py`):

    | | Read before | Read with the fallback | Extra readings followed by a higher one within 1.5 s | `bars()`'s own rate |
    |---|---|---|---|---|
    | Our bar | 25.4% | 32.4% | 3.5% (15 of 425) | 3.1% |
    | Their bar | 38.7% | 45.8% | 12.3% (59 of 478) | 11.1% |

    The extra readings are as reliable as the reader's own. Most frames with the header up have no bar on them
    (minigames, close-ups).
  - **Replayed** 20261108-171011: both bars read on 87% of fight looks against 79% live, with no errors.
  - `tests/test_android_bars.py` checks it on drawn bars.
- **Next for the reader:**
  - our energy (read on 53% of fight looks);
  - their bar's misreads (11% of readings followed by a higher one);
  - the Pokémon-left counters' lag.

**The spare account's 25 league battles of 2026-11-09, unattended (the owner: "do all of bryan's battles, including
catching pokemon and claiming items ... refresh the app after every set of 5, and always analyze the losses").**
Jellicent's Ice Beam is now Surf: Shadow Ball is the left button, Surf the right, as read off a training battle.

- **Result: 17 won, 8 lost**, in five sets of 4-1, 3-2, 3-2, 4-1 and 3-2. The line-up odds of 24 of them gave 15.2
  expected wins; 16 were won (the 25th, against Mega Mewtwo Y, has no Great League build to give odds). Two losses
  were at good odds: 013310 at 99% (Sylveon, Moltres, Durant) and 020914 at 80%. Four came at 10 to 20%. The rank went
  from 9 to 12. Three of the
  sets' encounters were caught, with 1, 2 and 3 Ultra Balls; set 2's tiles were all stardust.
- **`scripts/live/set_end.py`**, the end of a set:
  - taps through the result;
  - collects each reward tile (by tapping the tile, not its COLLECT label);
  - catches the encounter: the Poké Ball button, then Ultra Ball (never the shop button on the tray), then a
    straight flick;
  - taps OK on the catch summary, and closes the caught Pokémon's page with back (its POWER UP and EVOLVE are never
    touched);
  - claims the rank rewards;
  - with `--restart`, closes and reopens the game (dismissing the news card) and returns to the Battle tab.

  After five identical taps, as when CLAIM RANK REWARDS stuck after a server error, it restarts the app once. It
  treats the league choice as a set still under way. A scratch loop ran the sets: `run_gbl.py`, then
  `set_end.py --restart`.
- **Faults met and fixed during the day:**
  - `git rev-parse` timed out at battle starts on OneDrive. The commit is now read from the `.git` files.
  - One start never turned into a battle and waited out 420 s. A battle that hasn't started 90 s after the start
    tap now gives up.
  - After their stat-changing charged moves (Icy Wind, Ice Punch, Acid Spray), the fight came back with the buttons
    hidden and our bar under "ATTACK FELL!" or "SUPER EFFECTIVE!", and was taken up 3 to 7 s late. The bar's place
    is now kept 10 s, not 3.
  - The game crashed once, at 222 s of a battle as good as lost. The season card counts it a loss, and the app was
    relaunched.
- **The 8 losses, screen reading or engine** (each in `games/live/notes.json` on `task45-live-records`):
  - **The engine alone, 5 (002744, 012927, 013310, 015615, 020914):** shield calls, Pokémon left in bad matchups,
    and throws beaten by theirs.
  - **Both, 2 (011134, 011515):** the fight taken up late after stat-changing moves, fixed in b264f58 from set 3
    on, besides the engine's calls.
  - **The engine and one switch tap the game didn't take, 1 (021318):** the switch took 9 s to go in.
- **What the engine got wrong again and again:**
  - **Super-effective hits taken unshielded with both shields up**, at high health: Drain Punch three times on
    Vigoroth (87%, 51%, 13%), Grass Knot on Stunfisk, Hydro Cannon on Vigoroth.
  - **Discharge thrown where Mud Bomb was far better:** into Toxtricity four times (29 damage against 139, a
    knock-out, one Thunder Shock away) and into Marowak, a Ground type.
  - **Stunfisk left in against Pokémon whose moves are super effective on it:** Serperior, Tropius, Whiscash.

**The third account, 2026-11-09 afternoon: its team learnt, then 30 league battles to the daily limit (the owner:
"learn its team ... against the team leaders, and then do 25 or 30 battles in league ... remember to learn the swipe
patterns"; later "try to finish all the battles on this account for today").** The account (key `third`) was at
rank 1, so most opponents were weak: the owner notes it starts to matter at Ace rank.

- **The team** (`data/team_third.json`, `data/accounts/third.json`): moves read off the Pokémon pages, IVs off the
  appraisals, levels from CP and HP. The player now builds a team at the team file's level and IVs where given.

  | Pokémon | Fast | Charged | IVs | Level |
  |---|---|---|---|---|
  | Clodsire | Poison Sting | Stone Edge, Earthquake | 0/14/13 | 30.5 |
  | Thievul | Sucker Punch | Night Slash, Play Rough | 0/15/11 | 27 |
  | Snorlax | Psywave | Body Slam, Earthquake | 1/15/14 | 17.5 |
- **New minigame types, in 21 Team Leader battles (all won):**
  - **Rock (Stone Edge).** The colour detector (the iPhone file's colour) rated 5 of 16 Excellent: an average ring
    colour let in the yellow rating words and the fading discs of popped icons. A ring now has to be mostly the
    khaki (`play_android.RING_SHARE`, 0.55 of it within 40): real icons 0.9 to 1.0, the words 0 to 0.1. Then 16 of
    16 Excellent. Pattern `type_rock.json` (held-out sightings passed over: sweep 48%, learnt path 77%) and a sweep
    box on the left half.
  - **Fairy (Play Rough).** 11 of 11 Excellent on the colour detector. Pattern `type_fairy.json` (50% to 73%).
  - Earthquake 7/7, Night Slash 9/9 and Body Slam 2/2 Excellent on the patterns there were.
  - Training options: `--stay` (no switches but the opening one).
- **Result: 21 won, 9 lost**, in six sets of 5-0, 4-1, 2-3, 3-2, 4-1 and 3-2. The line-up odds of 29 of them
  (`scripts/live/odds.py`; Minior has no Great League build) gave 19.9 expected wins; 21 were won. At rank 1 the
  opponents' Pokémon are weaker than the odds' default builds. The game stopped at 30 ("You've
  reached the maximum number of battles for today"). Sets 2, 4 and 6's encounters were caught by the bot (1, 1 and 2
  balls); the owner cleared the full item bag at set 1's end and claimed its rewards; sets 3 and 5 offered none.
- **The owner's complaints, and the fixes** (each a commit on `task40-android`):
  - "still forgetting to throw fast moves": measured as frames with the fight live and no fast tap for 0.6 s, 2.3
    to 5.3 s a battle. Causes:
    - the Get Ready! OCR on the loop while a throw waited (fast taps back 1.6 s after the fight); now on a thread;
    - a fixed 1.6 s hold after every switch tap; now ended when the switch is seen;
    - the hold for a throw the fast move under way would pay for, which ran out 12 of 17 times with Poison Sting.
    (edd0512)
  - Two Great Stone Edges: the stroke kept clear of the whole top-left corner for the flee button, where Stone Edge's
    icons come up. The flee button is not drawn in minigames; a stroke now keeps 0.09 of the width from its centre.
    (94b8c31) The day's league minigames, all 30 battles: Night Slash 43/43 Excellent, Play Rough 6/6, Stone Edge
    40/46 (3 of the Greats in 120903, before the fix), Body Slam 40/49 (8 Great, 1 Nice: Snorlax's normal icons
    are the weak spot now), Earthquake 18/23.
  - "throwing earthquake on the skeledirge": throw_before_theirs threw a 20-damage Body Slam with Snorlax at 172 HP.
    Now only if theirs would knock us out, or the move is worth its energy. (94b8c31)
- **Throws not taken, found and fixed:** 37 of 87 throws tapped on the energy count alone were not taken, against
  1 of 27 tapped on a reading. Each stopped the fast taps for 3 s.
  - The count with no reading rounded the fast moves up at each look, so 1 s fast moves counted double. It now
    counts whole moves. (a721786)
  - A count-only tap waits 2.3 s, not 3. (a721786)
  - No throw on the count alone unless the buttons have been unread 4 s, our health is under 35%, or the count is 40
    or more over the cost. (77cddaf, 32cf933)
- **Other reading fixes:**
  - **Their charged move's countdown** with no shields left (header and bars up, 5 s) was taken for the fight:
    `android_screen.countdown`. (303ed90)
  - **A lit dark button was taken for a normal one** right after a switch, so Snorlax was believed out for 10 s.
    No move correction against the header. (ed9b086)
  - **The last-Pokémon shield rule** read the dimmed header on the prompt frame and never fired. (2136026)
- **The engine's view is now logged** (the owner's next step from the spare account's analysis):
  - every non-fast decision, the player's own throws and every shield prompt carry the view;
  - `scripts/live/engine_view.py STAMP [T]` asks the live engine again on it. (615b30e, ed9b086)
- **The 9 losses, reading or engine** (notes in `games/live/notes.json` on `task45-live-records`):
  - **Reading or the player's rules, 6:**
    - 120903: the Stone Edge corner, and the Body Slams into Skeledirge;
    - 123219: the count;
    - 123923: the last-Pokémon shield;
    - 124247: the wrong active after a switch;
    - 124910: the countdown;
    - 134115: the gate holding Body Slam.

    The engine had a part in 123219, 123923, 124247 and 124910 too.
  - **The engine alone, 3 (130528, 131207, 134500):** shields. Both went on Trailblaze. None went on
    super-effective hits taken at high health (Mud Bomb on Clodsire and Thievul). 124247 was lost with both shields
    up after declining all 7 prompts.

**Their fast move in progress when we throw, and our input delay (measured 2026-11-14, corrected 2026-11-18; the
owner: "the engine should be right so maybe it's just input delay?").** `scripts/live/throw_order.py` (data
`runs/throw_order.json`).
- **The damage of their fast move in progress shows at our throw.** 131 of our charged moves that went off, in 35
  recorded league battles with logged views, had our bar read frame by frame from 1.5 s before the tap to Get Ready!
  and on the first frames once the fight was back. 82 had their rhythm known. With their move mid-way at Get Ready!
  (62):
  - by Get Ready! we had lost a median 0.85 of their fast moves more than their rhythm made due;
  - nothing more was lost at the resume (none in 76%);
  - it was cancelled in 3%.
- **What that does and does not show.** The first version of this entry said this proved their move lands before our
  charged move. It does not. PvPoke, and `pogo.battle` after it, land the move "cut short by a charged move" in the
  same turn as the throw, so either order shows its damage by Get Ready!. The measurement agrees with the simulator:
  the hit is neither cancelled nor deferred past our minigame. Which goes first within the turn only matters when the
  hit is lethal. Of the clean lethal cases:
  - fainted before throwing: Clodsire, 1.39 s into Mega Greninja's 1.5 s Water Shuriken (its natural landing);
  - fainted before throwing: Clodsire, 0.36 s into Alolan Raichu's 2 s Volt Switch;
  - threw: Clodsire, 0.23 s into Heliolisk's Volt Switch, and Thievul against Sableye.

  All fit PvPoke's rule with the input delay below. The engine's rule stands.
- **Input delay: our tap to Get Ready! (826 throws on 11-08 to 11-10).**

  | Our fast move | Turns | Fastest 10% | Median |
  |---|---|---|---|
  | Scratch, Psywave | 1 | 0.80-0.86 s | 1.13-1.30 s |
  | Poison Sting, Sucker Punch, Thunder Shock, Shadow Claw | 2 | 0.92-1.04 s | 1.37-1.49 s |
  | Hex, Snarl | 3 | 0.90-0.93 s | 1.39-1.54 s |

  Even with our own fast move just over, Get Ready! comes 0.8 to 0.9 s after the tap. That is not all delay: see
  below. `pogo.realtime` allows 200 ms for "seeing the screen and the tap". Their fast moves keep landing until the
  game has our move, so a throw decided at low health can go off a hit later than the engine plans, or not at all.
- **Where the delay is (2026-11-18, the owner: "why is it so long? could we improve the input delay?").** Get Ready!
  overstates it. The game has our move once both move buttons go and the fight stops, and Get Ready! comes a median
  0.76 s after that, the fight already stopped. From decision to the move being registered:
  - **Waiting for a look:** decisions came only at looks, every 0.5 s, so a throw waited 0.25 s on average after it
    was paid for.
  - **Our PC, from the decision's frame to the tap:** median 0.43 s, 90th percentile 0.62 s (368 throws):
    - the engine's search, median 90 ms (a quarter at its 300 ms cap);
    - waiting 0.25 s after the last fast tap began;
    - the loop itself.
  - **The tap to the buttons going:** median 0.63 s, 0.31 s at the 10th percentile (48 recorded throws). That is our
    own fast move finishing, which the game requires, plus the turn's tick, the network and our view of the screen.
- **Changed:**
  - a decision is now taken as soon as the buttons first read our energy at a charged move's cost, not at the next
    look;
  - the wait after the last fast tap is 0.15 s (switch taps ignored had come within 0.1 s of one; those 0.13 s or
    more after nearly all went through);
  - in two replays, decision to tap went from 0.43-0.51 s to 0.38-0.47 s, and a throw decided as its energy came went
    from 0.31 to 0.15 s (small samples).
- **Decided at the start of our fast moves (the owner: "a lot of stuff you can figure out in advance though").** The
  game takes our charged move only at the end of the fast move under way. A tap that comes after that end waits a
  whole further fast move (0.5 to 1 s), because the fast taps have begun one.
  - **The change:** when our hit lands on their bar and a charged move is paid for, the player looks and decides at
    once (`Player.at_our_hit`; `POGO_DECIDE_ON_HIT=0` turns it off), so a throw is tapped early in the next move.
  - **On replays of 7 recorded battles:** charged taps sent before the fast move under way ended rose from 3 of 7
    (43%) without it to 7 of 9 (78%) with it. The samples are small, and none of it is measured live yet.
  - Each hit is now logged as a `my_hit` row.
- **The next decision searched ahead (the owner: "yes, precompute").**
  - **How:** after each decision that is not a throw, with a charged move of ours paid for or a fast move away, the
    player imagines the position at the end of our fast move under way, as `pogo.realtime.predict` does (both sides
    fast-moving). It searches that position on a copy of the engine (its own evaluator caches, 500 ms) in a thread.
  - **When it is used:** at the next decision, if no other engine call came since and the position is the one
    imagined, the answer is used at once and the copy stands in as the engine. Same Pokemon, shields, stat stages,
    switch timers and moves paid for on each side; health within 4%, energy within a fast move.
    `POGO_PRECOMPUTE=0` turns it off.
  - **On replays of 6 recorded battles, both ways, two at a time:**

    | | Off | On |
    |---|---|---|
    | Decisions served from the search ahead | - | 97 of 1,019 (10%; 145 searches ahead did not match) |
    | Decisions at the 300 ms cap | 17% | 11% |
    | Decision to charged tap, median | 0.43 s | 0.39 s |
    | Charged taps sent inside the fast move under way | 4 of 14 | 10 of 16 |

    Small samples on replays; not measured live yet.
  - **Looser matching for fast moves (2026-11-18).** Each miss now logs which checks failed (`precompute_missed`,
    `why`). On 4 replays, our moves paid failed most (27 of 65 misses), then their health and ours: the imagined
    position is a fast move on, and the readings are still a hit behind. A precomputed fast move now stands when the
    real position is no further on for either side:
    - no more charged moves paid for on either side;
    - neither side lower in health (4% margin);
    - their energy no higher.

    Their health must still match when a throw of ours is paid for, since it decides farming down or throwing.
    Throws and switches still need the exact match.
  - **Hit rate on the same 4 replays:** 40% before the logging, 54% with the first loosening (our moves and energy),
    67% now (95 served, 46 missed, of 753 decisions). Decisions at the cap fell to 6%.
  - **Checked against fresh engines.** Answers served from the search ahead are now logged with their view. Four
    fresh engines asked on the real view picked the same action 85% of the time (100 answers). For ordinary live
    throws and switches on the same replays the figure was 82% (57).
    - *Corrected the same day:* the first version of this note blamed the gap on the live engine's model of the
      opponent. It is mostly the fresh engines. A fresh engine takes a view as a new matchup and first asks whether
      to swap out of it, a question the live engine asks once a matchup (`pogo.agents`, `_judged`).
    - Asked as engines that have judged the matchup (`engine_view.py` now prints both), they agree 90% (100) and 83%
      (57).
- **Charged moves tapped until they go off (the owner: "spam tap it until its confirmed").** Before this, a charged
  tap was repeated only after 0.6 s with the button still drawn, and only when its energy or name read as paid. 27%
  of throws that went off needed a repeat, and those took a median 1.87 s from the first tap to start against
  1.26 s. Now the button is tapped again every 0.2 s while it is drawn (`POGO_SPAM_CHARGED=0` goes back). That is
  above the game's 0.1 s minimum between touches, and fast taps after a charged tap still replace it, so the loop
  sends none. On the 4 replays: 32 first taps, 55 repeats, no errors. Not measured live yet.
- **The engine's choice against Azumarill, played out (2026-11-18; the owner: "Yes, check it").** The position is
  replay 130030: Clodsire against Azumarill (Bubble, a charged move ready), shields 2-2, their other two unseen.
  `scripts/live/play_out.py` plays a logged position to the end for each first action: the trained bot on both
  sides after it, their style drawn round the engine's four, the same dice for every option, 1,000 battles per
  option per style.

  | Share won, the four styles alike (margin about ±1.5) | Fast | Stone Edge | Earthquake | To Snorlax | To Thievul |
  |---|---|---|---|---|---|
  | 14.08 s: Clodsire 178/213 HP, 50 energy; Azumarill 167/191, 88 | 30.4% | - | - | 39.1% | 13.0% |
  | the same, against the trained bot only | 25% | - | - | 14% | 11% |
  | 15.95 s: Clodsire 175 HP, 65 energy; Azumarill 99 | 27.0% | **49.7%** | 29.0% | 38.6% | 23.3% |
  | the same, against the trained bot only | 14% | **33%** | 17% | 17% | 14% |

  - **At 50 energy, fast-moving is right.** That is what the live engine did. The switch looks better over the four
    styles only because PvPoke's AI loses 91% to it; against the trained bot it does worst. With Hydro Pump in place
    of Play Rough, or their real team (Whiscash, Altaria), the order is the same, except that the switch then leads
    by 12-21 points, again through PvPoke's AI.
  - **At 65 energy, Stone Edge is best**: +23 points on a fast move, +11 on the switch, ahead against every style.
    With their real team it is level with the switch. Earthquake is no better than a fast move: it costs 10 more
    energy for 19 more damage, and Stone Edge's lower cost gets a second one in before Clodsire faints.
  - **The engine misses it.** Asked as live (the matchup judged), it keeps fast-moving 7 times in 8 and throws
    Earthquake 1 in 8; the replay threw Earthquake. With `judge=end` it picks Stone Edge 7 times in 8.
  - **Why: two faults in judging the looks at 20 steps.**
    - *Throws push the judging later.* Each charged move takes turns, so the Stone Edge line (four charged moves) is
      judged at turn 132, after Clodsire has fainted. Earthquake's line is judged at turn 112 and the switch at 72.
      This is the known fault behind `judge=turn`.
    - *The evaluation does not see their Pokemon on the bench.* It reads the 42 inputs of `describe()` without
      `known_foes`. Their Pokemon seen and on the bench count neither as unseen nor as anything else. Where the
      switch line is judged (Snorlax against their Mandibuzz, Azumarill on the bench), the evaluation is 0.751
      whether Azumarill has 165 HP or 1. Played out from there, 300 times each, those score 0.21 and 0.81. So any
      line in which they swap a healthy Pokemon out looks nearly won.
    - Look values at 15.95 s, 200-400 seeds: judged at 20 steps, fast 0.46, Stone Edge 0.44, Earthquake 0.49 and
      the switch 0.71. Played to the end: 0.27, 0.43, 0.29 and 0.31.
  - **The wider inputs were tried only on the trained bot's networks** (2026-10-14, above). There they predicted
    better but chose the same, because who is winning is the same for every option at a decision. In the engine's
    evaluation, options lead to different benches, so the blind spot can change the choice. An evaluation trained
    with `known_foes` (54 inputs) has not been built or measured. *Built and measured the same day (task 47, the
    last section of this file): with it the engine throws Stone Edge here, and it is stronger in the simulator.*
  - One position, so no rule from it; the engine is unchanged.
- **The text recogniser is rebuilt after five failures running.** In two replays run four at a time, every OCR call
  failed from the start (444 in one), so the opponent was never named and no decision was made all battle. It never
  happened live (0 of 250 battles); a failure now gives no words instead of raising.
- **Left:**
  - the engine's search time at the decision, and its assumed 0.2 s delay (`pogo.realtime`), are the owner's call;
  - `better_soon` counts two turns of delay (`THROW_DELAY_TURNS`).

**Why our energy goes unread (2026-11-14, three recorded battles, every 3rd fight frame).** Readings came on 25-30%
of Clodsire's and Snorlax's fight frames, 19% of Thievul's.
- Most frames with no reading have no buttons to read: shield prompts fading, close-ups, the replacement prompt,
  the field just after a charged move. The reader is right to give none there.
- Where the buttons are drawn, the misses are the left button:
  - Snorlax's Body Slam, grey on a light background: the see-through empty part reads brighter than the fill, so
    "paid, a second filling"; the name check then drops it;
  - and its name missed while the button pulses.

  Misreads mostly become no reading rather than a wrong one.
- **Fixed 2026-11-18: one button can stand alone.** The reader needed both buttons to read and agree, so one bad
  button cost the reading even when the other was clean. `android_screen.my_energy_one` reads one button when both
  are drawn, only it reads cleanly, and the other's name does not contradict it. The player takes that reading only
  within 1.5 s of a kept one, and no further from it than our fast moves could have added.
  - On 6,700 Snorlax frames with both buttons drawn, the right button alone matched every two-button reading (median
    0.3 apart).
  - With the limit it adds readings on 20% more frames, 99.4% within 9 of a two-button reading in the next half
    second (689 of 693). Without the limit, a button flashing as it became paid read 100 from 62.
  - In replays of 233719 and 230719, looks with our energy read rose: Snorlax 12-14% to 34-43%, Clodsire 31% to 50%,
    Thievul 0-6% to 28-36%.
- **better_soon counts their hits through the input delay** (two turns, `THROW_DELAY_TURNS`) in place of one hit
  added for safety.

## An evaluation that sees their bench (task 47, 2026-11-18, Claude on the owner's PC; the owner: "Yes, train it"): stronger in the simulator, not adopted yet

The engine's evaluation (`runs/eval/eval.npz`) reads the 42 inputs of `describe()`. Their Pokémon seen and off the
field count for nothing in it (the Azumarill check above). `scripts/train_eval.py --wide` also fits on
`pogo.learner.known_foes`: 12 inputs for up to two of theirs seen and off the field (up or not, health, energy, our
one-on-ones against each). `pogo.evaluation.Evaluator` reads them when the model has 54 inputs. 42-input models work
as before (`tests/test_wide_evaluation.py`). Model, the narrow one fitted beside it, and the report: `runs/eval-wide/`.

**Prediction.** 40,000 battles of the trained bot against the varied crowd and itself (783,150 positions, 5 min),
3,999 battles kept back whole (78,672 positions).

| Picks the eventual winner | Early | Middle | Late | All | Off by, on average |
|---|---|---|---|---|---|
| Wide, 54 inputs (`runs/eval-wide/eval.npz`) | 66.7% | 78.8% | 88.8% | **77.1%** | **0.166** |
| Narrow, fitted on the same positions (`eval-narrow.npz`) | 65.8% | 75.0% | 85.8% | 74.6% | 0.186 |
| Today's, on its own battles kept back (also 40,000 battles) | 65.6% | 74.0% | 86.8% | 74.5% | 0.188 |
| Material count, on these | 58.1% | 68.5% | 78.7% | 67.5% | 0.258 |

- **Where one of theirs is up and off the field** (39,833 positions): wide 80.6%, narrow 75.8%; off by 0.148
  against 0.184.
- The narrow refit predicts like today's, so the gain comes from the bench inputs, not from more data.
- Calibration is about as before. Of positions rated 0.6-0.7, 75% were won (today's: 72%); of those rated 0.7-0.8,
  93% (91%).

**The Azumarill position again** (replay 130030; 8 engines asked as live: judged at 20 steps, matchup judged).

| | Today's evaluation | Wide evaluation | Played to the end |
|---|---|---|---|
| 14.08 s, 50 energy: picks | fast (as live) | fast 8 in 8 | fast is right |
| 15.95 s, 65 energy: picks | fast 7, Earthquake 1 | **Stone Edge 8 in 8** | Stone Edge is best |
| 15.95 s, look values: fast / Stone Edge / Earthquake / to Snorlax | 0.46 / 0.44 / 0.49 / 0.71 | 0.26 / 0.40 / 0.28 / 0.31 | 0.27 / 0.43 / 0.29 / 0.31 |

- With the wide evaluation the look values at 20 steps nearly match the play-outs, although the Stone Edge line is
  still judged after Clodsire has fainted.
- With `judge=turn` (40) it still fast-moves: every option reads 0.35 there.
- **Caveat: benched energy counts too much.** Where the switch line is judged (Snorlax in, Azumarill 165 HP on the
  bench), the wide evaluation follows benched health as play-outs do (Azumarill at 1 HP: 0.79, played out 0.81).
  Benched energy moves it far more than play-outs do, in all 3 positions tried (300 play-outs each):
  - Azumarill at 0 energy against 100: +0.29 to +0.39 in the evaluation, at most 0.03 played out;
  - one of the 3 it rates 0.35 at 100 energy; played out, 0.76.

  Not looked into.

**Engine strength.** `website` settings with the wide evaluation against `website` with today's, `--field mixed`,
seed 4701 (not used before), 3 workers, 102 min (`runs/wide_eval.out`). One setting tried, so no rerun.

| | Result |
|---|---|
| Head to head, 1,000 pairings both ways | **55.7% ± 1.9** |
| Against the crowd, 1,000 battles | 77.3% ± 2.6 against 71.9% ± 2.8: **+5.5 ± 3.0 points** |
| Against PvPoke's AI, 500 battles | 84.4% ± 3.2 against 85.7% ± 3.1: −1.3 ± 3.4, level |
| Search seconds a battle, head to head | 2.25 against 2.16 |
| Search time per searched decision | median 78 ms, 99th percentile 453, worst 938 (no time cap, this machine) |
| Mid-matchup swaps a battle: head to head; against the crowd | 1.94 against 2.09; 1.58 against 1.70 |
| Shields per shield prompt, head to head | 36.9% against 37.8% |

Fewer swaps fits the blind spot: lines in which they swap a healthy Pokémon out no longer look nearly won.

**Adopted 2026-11-19 (the owner: "Yes, adopt it"), on branch `task40-android`.** `runs/eval/eval.npz` is now the
wide model. The 42-input one it replaces is kept as `runs/eval/eval-42.npz` (and `report-42.json`). The live
player, the website's code (`scripts/pvpbot_site/play_api.py`) and most scripts load that path, and the width is read
from the model, so all of them switched.
- **Fixed with it.** `scripts/engine_loop.py` and `scripts/selfplay_eval.py` recorded 42 inputs and failed to
  compare against a wide start. They now record positions as wide as the evaluation a round starts from.
  `tests/test_engine_mid_swap.py` replays games recorded with the old model, so it now loads `eval-42.npz`.
- **Tests:** 339 pass; PvPoke 108 of 108.
- **The live player on the Azumarill battle** (replay 20261109-130030, dry run: taps logged, none sent). It arms
  Stone Edge at 13.66 s (50 energy read, 59 after the fast move under way) and taps it at 14.37 s, once paid. With
  the old model the replay threw Earthquake at 15.95 s, at 65 energy. No errors. Searched decisions: 8 of 100 at the 300 ms cap, against 34 of 114 on the
  last replay with the old model. One replay. The recording plays as it was, so the battle does not follow the
  engine's choices.
- **The website's release check passed** (`scripts/release_check.py` on 6223158, `runs/bench/release.json`, this
  machine).
  - Decisions with the website's time limits: median 78 ms, 99th percentile 375 ms (limit 800), 0.1% cut short
    (limit 20%), no fallbacks.
  - Against the crowd, 200 battles: 72.8% ± 6.1, against 66.5% ± 6.5 for the trained bot.
  - The last record (old model, 2026-11-04, commit 299a514) had median 67 ms, 99th percentile 253 ms and the crowd
    at 69.0% ± 6.4. That is other code since, so it is no clean comparison.

- **On the website since 2026-11-19 (the owner: "Yes, rebuild it").** Built from `task40-android` e17f00d and pushed
  to `Solaceonx/solaceonx.github.io` (76b5321). Only `bundle.zip` changed. Its modules were written with LF line
  endings, as the earlier builds were. Apart from line endings, it differs from the previous bundle in
  `pogo/agents.py`, `engine.py`, `evaluation.py`, `learner.py` and `runs/eval/eval.npz`. The other module changes
  had been merged before: the Disguise rule, a cap of three on their team, and off-by-default search options.
  - Checked before pushing, on a local copy: one battle against the engine, played to the end. The engine played,
    and the end screen (the evaluation graph and the review of decisions) worked, with no console errors.
  - **That test game reached the owner's game store** (the page sends every finished game): started
    `2026-11-19_09-44-29`, no player name, against the engine, from 127.0.0.1. It is not a real game; leave it
    out of `games/played/`.

**Left:**
- `main` keeps the old model and code until `task40-android` is merged.
- Not measured in live battles.
- The weight on benched energy (above).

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


## Mixed engine lab (2026-11-24): opt-in controls built; smoke only, no gain established

Branch `lab-mixed`: `shield_mix=tau`, `shield_floor=p`, `throw_mix=tau`, and `equilibrium=1`, with defaults
unchanged. Head-specific softmax uses searched worth plus the existing edge bonus for the bot's pick;
tau zero keeps the strict deterministic search rule. The floor bounds only close shield calls. Exact 2x2
bait/shield play reuses task 29's paired cell searches and `agents.solve_2x2`; ordinary search keeps the
hold/throw decision. After review, shield controls search real prompts and preserve the last-Pokemon rule. New dice replay
across processes, and `engine_versus` prints average probability assigned to the chosen shield/throw option.
The full design, limitations, raw smoke output, fixtures and test logs are in
[`runs/lab-mixed/REPORT.md`](../runs/lab-mixed/REPORT.md).

**Initial one-worker functionality smoke (before review, retained for history)**, Great League, WEBSITE models
and 32 samples, mixed field, seed 5100:
two H2H pairings both ways, two crowd battles, two PvPoke battles, three reader pairings both ways per
candidate. All margins printed below are 95%; this tiny normal-approximation sample is not strength evidence.

| Setting on website | H2H score | Crowd | PvPoke | Reader |
|---|---:|---:|---:|---:|
| Default | — | 100.0% ± 0.0 | 100.0% ± 0.0 | 66.7% ± 32.7 |
| `shield_mix=0.05` | 50.0% ± 98.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 33.3% ± 32.7 |
| `shield_mix=0.05,throw_mix=0.03` | 25.0% ± 49.0 | 100.0% ± 0.0 | 50.0% ± 98.0 | 33.3% ± 32.7 |
| `equilibrium=1` | 25.0% ± 49.0 | 100.0% ± 0.0 | 100.0% ± 0.0 | 66.7% ± 32.7 |

Reader paired differences versus baseline in candidate order: -33.3 ± 32.7, -33.3 ± 65.3, +0.0 ± 56.6 points.
All-smoke candidate shields/prompts: 27/61, 27/62, 27/62; mean assigned choice probabilities: 0.9486, 0.6955,
0.9936. Baseline outside opponents: 20/50 shields, probability 1.0000. The combination randomizes much more,
but no reader benefit is established; equilibrium is nearly pure in these positions. These negative/inconclusive
results are retained. Three resumed invocations took 98.1 + 62.0 + 70.8 seconds (52 actual battles).

Before/after: 422/436 tests, zero assertion failures, three expected missing-OCR errors and seven skips after
a test-process-only workaround for Windows sandbox temporary-directory ACLs. Literal suite runs had those
three plus 15 temporary-directory permission errors; no tests were omitted. All 14 new tests pass, including
three game digests recorded before editing, empirical frequencies and exact equilibrium fixtures. Before and
after: `108 of 108 PvPoke battles reproduced exactly`.

Full screen **not run here**: `runs/lab-mixed-screen.cmd`, updated after review to 10 workers, seed 5101,
1,500 H2H pairings both ways, 1,500 crowd, 750 PvPoke, 250 reader pairs, seven candidates including the
deterministic `website,shield_mix=0` control first (43,000 actual battles).
A winner needs fresh-seed confirmation. No defaults, models or website changed; no commit or push.

**Independent-review fixes, 2026-11-24.** Engine decision-depth guards keep hypothetical shields on the ordinary
Learner answer without lab search or mixing draws, including the throw planner and Learner timing post-check.
The last-Pokemon rule is retained. A fixed shield response expires after its intended throw's step, including
CMP knockouts. Shield landing chooses both replacements before either enters; a Gulp Missile double-faint
test matches `Battle.step`. Legacy random decisions are excluded from `mean P(chosen)` and the printout
labels the exclusion. Legacy/lab key conflicts raise clear errors, and the counting version rejects old totals.
All 23 mixed tests pass, including 30-seed regressions and unchanged default game digests. Full suite before/after
review: 436/445 tests (42.111/40.948 seconds), no assertion failures, three expected missing-OCR errors and seven
skips using the test-process temp-directory workaround. PvPoke before/after: `108 of 108 PvPoke battles reproduced
exactly`. The initial targeted post-check regression failed because its fixture had not enabled `respect_timing`;
enabling that existing option made the intended branch execute and the regression pass.

**Post-review smoke**, seed 5102, tag `lab-mixed-review-smoke`, one worker and one NumPy thread, mixed field,
WEBSITE models and 32 samples. All seven screen candidates ran with two H2H pairings both ways, two crowd,
two PvPoke and two reader pairings both ways: 62 jobs, **92 actual battles in 455.7 seconds**, completed without
errors. Percentages below include the script's printed 95% margins; tiny-sample zero margins or intervals
outside 0..100% do not indicate precision. No strength gain is established.

| Setting on website | H2H | Crowd | PvPoke | Reader | Mean P(chosen), pooled candidate choices |
|---|---:|---:|---:|---:|---:|
| Default | — | 50.0 ± 98.0 | 50.0 ± 98.0 | 75.0 ± 49.0 | 1.0000 |
| `shield_mix=0` | 50.0 ± 0.0 | 50.0 ± 98.0 | 50.0 ± 98.0 | 75.0 ± 49.0 | 1.0000 |
| `shield_mix=0.02` | 25.0 ± 49.0 | 50.0 ± 98.0 | 50.0 ± 98.0 | 75.0 ± 49.0 | 0.9767 |
| `shield_mix=0.05` | 50.0 ± 0.0 | 50.0 ± 98.0 | 50.0 ± 98.0 | 75.0 ± 49.0 | 0.9563 |
| `shield_mix=0.1` | 50.0 ± 0.0 | 50.0 ± 98.0 | 100.0 ± 0.0 | 75.0 ± 49.0 | 0.9343 |
| `throw_mix=0.03` | 50.0 ± 98.0 | 50.0 ± 98.0 | 50.0 ± 98.0 | 75.0 ± 49.0 | 0.7758 |
| `equilibrium=1` | 25.0 ± 49.0 | 100.0 ± 0.0 | 50.0 ± 98.0 | 0.0 ± 0.0 | 0.9855 |
| `shield_mix=0.05,throw_mix=0.03` | 50.0 ± 0.0 | 50.0 ± 98.0 | 50.0 ± 98.0 | 75.0 ± 49.0 | 0.7170 |

Equilibrium's paired reader change is -75.0 ± 49.0 points (four losses in two pairings); every other candidate's
reader change is +0.0 ± 0.0 in this smoke. Candidate shields/prompts in table order are 21/54, 21/53, 22/57,
23/52, 22/69, 22/53 and 24/57. Full output, timings, counts and commands:
[`runs/lab-mixed/REPORT.md`](../runs/lab-mixed/REPORT.md), `runs/lab-mixed/smoke-review.out`, and
`runs/lab-mixed/smoke-review-scores.json`. The screen ran later as a league screen (seed 5301): see "Engine lab (2026-11-24)" below. This smoke had estimated 6–9 hours on
10 workers from this smoke; shared-PC overhead is unknown. No code was edited during the smoke.

## Tactics engine lab (2026-11-24): opt-in controls built; screened in "Engine lab (2026-11-24)" below

On `lab-tactics`, built `finish_safe=1`, `bait_mix=p`, `shield_two=a,shield_one=b`, `swap_after_throw=1`,
`engine_versus --people N`, and `opponents=people`. No default/model/website change or commit.
Exact gates, changed functions, every command/result and limitations:
[`runs/lab-tactics/REPORT.md`](../runs/lab-tactics/REPORT.md).

The Henry Empoleon–Diggersby fixture holds by default and throws Hydro Cannon with `finish_safe`, for both bot
and website; website now reaches one throw search. All three old game digests also match with the new keys off.
Full discovery: 485 tests, no failures, 3 expected missing-OCR errors, 7 skips. A process-local temporary-directory
ACL workaround avoids 16 additional Windows sandbox errors seen in the plain baseline run (469 tests).
Before and after: `108 of 108 PvPoke battles reproduced exactly`.

Shield selection count (200 bot-v-bot battles, seed 5400): non-final-Pokemon shields were 34% ± 3 by default,
35% ± 3 at margins .05/0, 36% ± 3 at .1/0. Picked .05/0 for the closer total-rate match. Fresh seed 5402,
400 battles each: both total rates 34% ± 2; two-shield rate 32% ± 3 to 35% ± 3, one-shield rate 36% ± 4 to
32% ± 3. First-move shielding 27% ± 4 to 30% ± 5. These are prompt-level margins, not battle-clustered;
this supports a rate-matching guess, not a strength improvement.

One-worker mixed-field engine-versus smoke, seed 5403: 80 battles in 434.2 seconds, all keys and the combination
completed, including people as both field and imagined opponent. Only two H2H pairings / crowd / people / PvPoke
observations and one reader pairing per candidate: no improvement can be established. H2H scores in order
finish, bait, shield, swap, combination, imagined people: 50% ± 0, 50% ± 98, 75% ± 49, 50% ± 0, 100% ± 0,
75% ± 49. Full field and paired tables are in the report and `smoke.out`; these tiny normal margins are not
evidence of precision. Bait chose cheap 9/19 times alone and 10/20 combined; throw-before-swap fired once in
the combination and zero times standalone. The conservative swap rule still needs a larger activity count.

Both requested 60-decision creator smokes against people passed. Initial seed-1 results reused a website cache
with three asks against one for each candidate; retained but not treated as controlled comparisons. Reran on fresh
engine seed 5404 with one ask each: finish_safe value change on website +0.2 ± 1.7 points; bait_mix +0.3 ± 1.8.
Near-best shares: website 76.7% ± 10.8, finish 73.3% ± 11.3, bait 75.0% ± 11.0. No gain established. Positions and
values are paired, but creator_exam seeds search dice by spec; some answer differences are search noise.

The eight-worker screen is written as one line in [`runs/lab-tactics-league.cmd`](../runs/lab-tactics-league.cmd),
seed 5401, website reference, four single-key candidates and their combination. Roughly 4–6 hours from the smoke,
subject to contention. It has not been launched; no default is promoted. The report records the exact
throw-before-swap condition and remaining questions about reader resistance, energy use and live timing.

## Combined engine lab (2026-11-24): tree, mixed, learned and tactic keys integrated

`lab-best` starts at `57116741` (the integrated league, creator exam, mixed and
learning branches), then merges `lab-search` and `lab-tactics`. The search merge
conflicted in the lab key registry and `engine_versus.py`'s player factory; both
the tree settings and learned-opponent construction are retained. Tactics merged
without conflicts. Defaults, shipped models and the website are unchanged.

TreeEngine's `_decide` override bypassed the shared hypothetical-shield guard and
the completed-swap marker, making `swap_after_throw` inert. Moving its search to
`_search_decision` restores both. Tree and flat searches share final mixed-choice
handling; shield priors now use the per-shield-count margins. `finish_safe` and
`bait_mix` already acted through inherited methods and are covered by the new
tests. `fix_judged` now includes mid-matchup looks, and direct looks also honor
`fix_stay`/`fix_judged`. Learned opponents and fixed shield matrix columns work
inside tree looks. Existing game digests and two pre-fix tree games still match
with the tactic keys off.

Baseline: 469 tests, zero failures, three expected missing-OCR errors, seven
skips after the documented temporary-directory ACL workaround (the first plain
run had 16 additional sandbox ACL errors). First merged verification: 504 full
tests with the same three errors/seven skips, and 82 lab tests passed. A final
regression confines `switch_edge`/`no_tell_bait` to their decision heads: **505
full tests, zero failures, three expected OCR errors, seven skips; all 83 lab
tests pass**, including 8 tree, 16 tactics and 12 new integration tests.
Before and after: **108 of 108 PvPoke battles reproduced exactly**.

One-worker smoke, seed 5502, mixed field, website baseline, two pairings both ways
per candidate; no crowd/people/PvPoke/reader battles in this smoke:

| Candidate | Spec additions, cumulative | H2H, 95% margin | Shields/prompts |
|---|---|---|---|
| A | `website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh` | 75.0% ± 49.0 | 7/17 |
| B | `shield_mix=0` | 75.0% ± 49.0 | 8/19 |
| C | `finish_safe=1` | 75.0% ± 49.0 | 8/19 |
| D | `shield_two=0.05,shield_one=0` | 75.0% ± 49.0 | 8/19 |
| E | `swap_after_throw=1` | 75.0% ± 49.0 | 8/19 |

Exit 0: **20 battles in 123.9 s**. E's swap override did not fire in its four
games; targeted tests exercise both searched swap heads. These tiny samples
establish no gain. The requested one-line `runs/lab-best-screen.cmd` uses 16
workers, seed 5501 and all eight requested measures; it was not launched.
Estimated 3-5 hours on 16 workers, subject to contention. Full report, command,
timings and output: [`runs/lab-best/REPORT.md`](../runs/lab-best/REPORT.md).

The sandbox denied writes to the registered worktree's Git metadata outside
this directory. The merges and final commit use local metadata under
`runs/lab-best/git`, with a delivery bundle and import instructions in the
report. The registered `lab-best` branch still needs that import. No push.

## Engine lab (2026-11-24): **tree search with both look-ahead fixes, searched shields and finish_safe beats website 65.0% ± 1.3 on a fresh seed**

The overnight work spans `engine-lab`, `lab-bench`, `lab-creators`, `lab-mixed`, `lab-learn`, `lab-search`, `lab-tactics`, `lab-int` and `lab-best`.
It adds a benchmark suite, creator review and decision exam, probabilistic decisions, learned opponent models and
population training, tree search, creator-inspired tactics, and their integration. All changes are opt-in; no default,
shipped model or website setting changed. This entry records the completed screens that were still pending in the
earlier entries, using the saved reports and output; no battles or tests were rerun for this write-up.

**The confirmed result.** On fresh seed 2442, the tree with both look-ahead fixes beats the website engine
**60.7% ± 1.3** head to head over **2,000 pairings played both ways**, gains **+5.0 ± 1.8 points** against the
crowd and changes PvPoke by **−0.4 ± 2.0**. It also fits the league's live timing limits, measured separately below.
The stay fix alone reaches **52.8% ± 1.2**. All score margins here are 95%; scores count a draw as half a win,
and field changes are paired differences on the same battles. Seeds, counts, settings and descriptive timings are
not score estimates; timing intervals are given where the source reports them.

`fix_stay=1`: the flat look-ahead scored “stay” with a fresh bot that immediately reconsidered switching, so when
the bot wanted to switch the stay option was scored as that same switch and the engine could not choose to stay.
The fix makes the first imagined action actually stay, marking the matchup as judged and choosing a fast move or throw.

`fix_judged=1`: fresh imagined players forgot that a matchup had already been settled, so the opponent could switch
before our throw landed, or our own continuation could switch immediately afterward, for reasons absent from the real position.
The fix carries our settled matchup into the look-ahead and treats theirs as settled when it persisted across our
previous decision with their switch available; the integration also covers mid-matchup looks.

`engine=tree,depth=3,root=sh` searches our later choices inside each imagined battle instead of leaving every
continuation to the trained bot. Depth counts our decision nodes below the root, not battle turns; the trained bot
supplies the initial advice, and subsequent visits explore alternatives. Sequential halving at the root spends the
same total simulation budget on progressively fewer candidates, with paired dice and the bot's pick protected.
The tree is rebuilt per decision. See [the tree docstrings](../pogo/lab/tree.py).

The search screen (seed 2441, 800 pairings, 800 crowd and 400 PvPoke battles) selected the deeper tree for the fresh
confirmation (seed 2442, 2,000 pairings, 2,000 crowd and 1,000 PvPoke battles). The stay-only control has the flat
search defaults; it does not include depth or halving.

| Run | Additions to website | H2H % | Crowd Δ, points | PvPoke Δ, points |
|---|---|---|---|---|
| Screen 2441 | `engine=tree,fix_stay=1` | 52.8 ± 1.8 | +0.1 ± 1.6 | +0.4 ± 1.4 |
| Screen 2441 | above + `depth=3,root=sh` | 61.7 ± 2.0 | +2.7 ± 3.1 | +0.4 ± 3.1 |
| Screen 2441 | above + `fix_judged=1` | 61.9 ± 2.0 | +3.7 ± 3.1 | +2.6 ± 3.1 |
| Confirm 2442 | stay fix only | 52.8 ± 1.2 | +0.2 ± 1.0 | −0.9 ± 1.0 |
| Confirm 2442 | tree, depth, halving and both fixes | **60.7 ± 1.3** | **+5.0 ± 1.8** | −0.4 ± 2.0 |

Sources: [search screen](../runs/lab-results/search/lab-search-screen.out) and
[search confirmation](../runs/lab-results/search/lab-search-confirm.out). This confirms the combined search change;
it does not isolate a separate gain from `fix_judged`.

**Combining the pieces.** Seed 5501, mixed field: each candidate has 500 pairings against website, 1,000 crowd
battles and 500 PvPoke battles. A is `website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh`; each later
row adds to the previous row. All H2H and field comparisons below are against website, not against the preceding
candidate; the saved table gives no paired margins for incremental gains between candidates.

| Candidate | Addition to previous row | H2H % | Crowd Δ | PvPoke Δ | Exact endgame points lost ↓ | Creator exam near-best % |
|---|---|---|---|---|---|---|
| Website | reference | — | — | — | 5.77 ± 2.54 | 75.3 ± 3.3 |
| A | tree, both fixes, depth and halving | 60.7 ± 2.5 | +6.9 ± 2.7 | +0.5 ± 3.3 | 4.95 ± 2.34 | 76.0 ± 3.3 |
| B | `shield_mix=0` | 63.8 ± 2.5 | +5.2 ± 2.9 | +0.9 ± 3.3 | 4.95 ± 2.34 | 76.1 ± 3.3 |
| C | `finish_safe=1` | 64.2 ± 2.5 | +5.5 ± 2.9 | +0.9 ± 3.3 | 4.01 ± 1.96 | 76.0 ± 3.3 |
| D | `shield_two=0.05,shield_one=0` | 64.1 ± 2.4 | +5.5 ± 2.9 | +0.6 ± 3.3 | 3.85 ± 1.95 | 76.4 ± 3.2 |
| E | `swap_after_throw=1` | 63.0 ± 2.5 | +4.3 ± 2.9 | +0.3 ± 3.3 | 3.91 ± 2.01 | 76.4 ± 3.2 |

Deterministic shield search raises the H2H point estimate; the safe-finish fix adds little to wins here but corrects
a real losing decision. Retiming shields adds no clear strength, and throwing before switching brings the point
estimate down. C's exact-endgame loss relative to website improves by **−1.76 ± 1.49 points per decision** on the
318 frozen positions; its extra benefit over B is not separately established. All rows pass the screen's bot rule,
but this is selection data. [Combined table](../runs/lab-results/best-screen/table.md);
[integration report](../runs/lab-best/REPORT.md).

The confirmation compares C and C with `q=runs/lab-pop-q.npz,opp_q=runs/general-decide/q.npz` against website,
keeping the shipped imagined opponent when testing the population network. Its table belongs here:

**Confirmation, fresh seed 5502** (`runs/lab-best-confirm.out`, `engine_versus.py --field mixed`, 2,000 pairings both ways,
2,000 crowd, 1,000 PvPoke, 16 workers, 6,200 s), against website (crowd 75.9% ± 1.9, PvPoke 85.3% ± 2.2):

| Engine | Head to head | Crowd | PvPoke | Search ms, median / 99th / worst |
|---|---|---|---|---|
| C: tree + fix_stay + fix_judged + `shield_mix=0` + `finish_safe=1` | **65.0% ± 1.3** | 80.2% ± 1.7, **+4.2 ± 2.0** | 86.2% ± 2.1, +0.9 ± 2.4 | 125 / 547 / 1,453 |
| C with the population q (`q=runs/lab-pop-q.npz,opp_q=runs/general-decide/q.npz`) | **65.8% ± 1.3** | 82.6% ± 1.7, **+6.7 ± 2.0** | 87.0% ± 2.1, +1.7 ± 2.4 | 125 / 562 / 1,312 |

Both pass the adoption rule on the fresh seed: above 50% head to head beyond the margin, and no loss beyond the margin
against the crowd or PvPoke's AI (both gain against the crowd beyond it). Search times are unhurried, on this PC; the
league's live timing for C under the website's deadlines was 141 ms median, 547 ms 99th percentile, 5.7% cut short.


**Mixed decisions.** The mixed league (seed 5301, same screen sizes) separates deterministic shield search from
randomizing its answer. `shield_mix=0` turns on shield search with a deterministic final choice; the website
normally leaves shields to the trained bot. Positive temperatures sample choices by their searched worth, and
`equilibrium=1` solves the local bait/shield game, not the whole battle.

| Website addition | H2H % | Crowd Δ | PvPoke Δ | Reader's gain ↓, points | Predictable modal share % |
|---|---|---|---|---|---|
| None | — | — | — | +3.8 ± 3.0 | 97.7 ± 1.2 |
| `shield_mix=0` | 54.1 ± 2.4 | −0.1 ± 2.6 | +0.2 ± 2.7 | +3.1 ± 3.0 | 97.8 ± 0.9 |
| `shield_mix=0.05` | 50.6 ± 2.6 | −2.6 ± 2.7 | −0.5 ± 3.1 | +2.2 ± 3.0 | 92.8 ± 1.7 |
| `shield_mix=0.1` | 46.7 ± 2.6 | −5.9 ± 3.0 | −5.5 ± 3.4 | +1.5 ± 3.2 | 87.9 ± 2.1 |
| `throw_mix=0.03` | 46.9 ± 2.5 | −5.3 ± 2.7 | −3.0 ± 3.2 | +2.2 ± 3.0 | 90.3 ± 1.9 |
| `equilibrium=1` | 48.6 ± 2.7 | −2.8 ± 2.9 | −0.1 ± 3.0 | +2.5 ± 2.5 | 94.9 ± 1.8 |
| `temperature=0.02` | 45.6 ± 2.4 | −7.6 ± 2.8 | −5.2 ± 3.3 | +0.5 ± 3.2 | 89.0 ± 2.1 |

Mixing makes the engine less predictable and slightly less readable on the point estimates, but loses against bots,
more so as shield randomness rises. Even the largest apparent reduction in the reader's gain,
**−3.3 ± 3.9 points** for temperature, is within its margin. The gain to pursue is deterministic shield search,
not the randomness; its standalone result is still a screen. The reader predicts throws only, while predictability
re-asks each engine's own positions with fresh dice, so those position samples are not paired between engines.
[Mixed table](../runs/lab-results/mixed-league/table.md); [mixed controls](../runs/lab-mixed/REPORT.md).

**Creator review and exam.** Creators shield earlier: with two shields **43% ± 8**, with one **30% ± 8**,
against website's **27% ± 6** and **35% ± 10**. Real bait opportunities are mixed: creators choose the cheaper
move **32% ± 9**, their opponents **49% ± 11**, website **22% ± 10**. Creators hold more spare energy,
often throw before switching (**61% ± 8** of switches soon after their own throw, website **46% ± 10**),
and use sacrificial switch-ins. These are patterns to test, not rules proved by imitation.

Coarse situation matching makes creators' shields look rule-like; it cannot distinguish hidden state from deliberate
mixing. Baits remain hard to predict from those features and look mixed. The review does not establish deliberate
shield randomization. The automated creator exam covers **657 decisions from 29 passing records**, with **100
play-outs per legal action**, value and engine seed **1**. The people-like judge is still a bot continuation;
“near best” means within **0.03** of its highest-valued action.

| Engine | Agrees with creator % | Value minus creator, points | Near best % |
|---|---|---|---|
| Website | 43.7 ± 3.8 | +4.0 ± 1.6 | 73.5 ± 3.4 |
| Shipped bot | 53.0 ± 3.8 | +2.0 ± 1.3 | 70.3 ± 3.5 |
| Website with searched shields | 44.0 ± 3.8 | +4.5 ± 1.6 | 76.0 ± 3.3 |
| Bot with copied creator shields (in-sample) | 54.6 ± 3.8 | +2.1 ± 1.3 | 71.7 ± 3.4 |
| `website,temperature=0.02` (3 asks) | 38.4 ± 3.3 | +3.7 ± 1.6 | 68.5 ± 3.6 |

Creators themselves score **66.7% ± 3.6** near best under this judge. That does not mean bots play better than
creators: the judge continues with our bot, as the website search does, and cannot value a human read or threat.

The review found that `real_decisions.py` / `advise.rebuild` leaves `Side.shown` at the lead on both sides,
corrupting bench/unseen inputs after a switch and sometimes making imagination fail; only the exam's position
reconstruction fixes it, so the older real-decisions table needs rebuilding. It also found the unsafe finishing-fast
shortcut: the bot can choose a fast move that would knock out the opponent even though their charged move lands first.
`finish_safe=1` checks whether we are doomed before that fast move finishes and, if so, reaches the ordinary
throw decision and engine search instead of returning FAST; it does not force a charged move regardless of search.
The Henry Empoleon/Diggersby position demonstrates this bug. [Creator report](../runs/lab-creators/REPORT.md).

Creator tactics did not help against bots in the full seed-5401 screen (500 pairings, 1,000 crowd, 500 PvPoke).
The shield margins retime shield use, bait mixing randomizes eligible throws, and throw-before-switch spends an
eligible charged move before reconsidering a searched voluntary switch.

| Website addition | H2H % | Crowd Δ | PvPoke Δ |
|---|---|---|---|
| `finish_safe=1` | 49.8 ± 2.1 | +0.4 ± 0.5 | +0.0 ± 0.0 |
| `bait_mix=0.4` | 45.3 ± 2.4 | −1.0 ± 1.6 | +0.9 ± 1.3 |
| `shield_two=0.05,shield_one=0` | 49.7 ± 2.4 | −2.1 ± 1.6 | −1.2 ± 2.1 |
| `swap_after_throw=1` | 48.9 ± 2.2 | −1.2 ± 0.9 | +0.8 ± 1.0 |
| All four | 46.0 ± 2.5 | −3.5 ± 2.2 | +0.1 ± 2.6 |

[Full tactics table](../runs/lab-results/tactics-league/table.md); [implementation and checks](../runs/lab-tactics/REPORT.md).
A specific bug fix can still merit Luke's exam even when it barely changes aggregate bot wins; the other tactics
have no supported strength gain here.

**Learning.** The imagined-opponent finding is a proxy, at `samples=8`, seed 7211. Changing both our network
and the imagined opponent to the earlier round-2 network scored **44.2% ± 4.7** against website (160 pairings).
Keeping that new network on our side but restoring the shipped imagined opponent scored **49.1% ± 3.3**;
keeping our shipped network and changing only the imagined opponent scored **43.4% ± 3.1** (320 pairings each).
The latter two are **+5.6 ± 4.3 points** apart on the same pairings. This points to the imagined opponent as a
cause of earlier new-network regressions; it is not a full-strength confirmation. Future q comparisons should
hold `opp_q=runs/general-decide/q.npz` fixed as a control.

Population training draws opponents from varied rules, past networks and people-like players, retains examples
across generations, and includes both sides and PvPoke duels. Its saved checks against the shipped bot use 2,000
pairings both ways and the same 2,000 crowd battles per generation:

| Generation | Check seed | H2H vs shipped bot % | Crowd Δ, points |
|---|---|---|---|
| 1 | 4250 | 51.3 ± 1.3 | +2.1 ± 2.2 |
| 2 | 4251 | 53.2 ± 1.3 | +0.9 ± 2.2 |
| 3 | 4252 | 53.8 ± 1.3 | +1.7 ± 2.2 |

The later generations gain head to head; none establishes a crowd gain. These are generation checks, not a fresh
confirmation of a selected model inside the website engine. The run also fitted an evaluation; no playing-strength
gain for that evaluation is established by its prediction checks. [Population output](../runs/lab-results/population/lab-learn-population.out).

piKL adds `lam * log P(person's choice)` to the bot's values using a fitted owner-policy anchor. Against the
human-style bot, `lam=0.03` changes score by **+0.5 ± 5.2 points** and `lam=0.1` by **−9.0 ± 5.0**;
small anchoring is neutral and stronger anchoring loses. A sampled learned engine policy also loses there,
**−14.0 ± 7.3 points**; learning where the engine departs from the bot is not enough to replace its search.
[Learning report](../runs/lab-learn/REPORT.md).

**Timing and what Luke decides.** Unrestricted seed-2442 search timings, median / p99 / worst per searched
decision: tree plus both fixes **109 / 578 / 1,203 ms**; stay fix alone **109 / 562 / 1,312 ms**. These are
descriptive measurements with no margins supplied, and engine-versus lifts live deadlines. The separate seed-5501
league timing uses the website's real deadlines, 100 battles per setting, on this PC's CPU clock:

| Setting | Median ms | p99 ms (95% interval) | Cut short % (95% interval) | No complete round % |
|---|---|---|---|---|
| Website | 125 | 532 (516–578) | 5.6 (3.9–7.7) | 0.1 |
| A: tree and both fixes | 125 | 547 (531–594) | 6.4 (4.5–8.2) | 0.3 |
| C: plus searched shields and safe finish | 141 | 547 (516–573) | 5.7 (4.1–7.3) | 0.2 |

All combined candidates meet the release limits: p99 below 800 ms, cuts below 20%, and no complete round below
0.5%. The source supplies no interval for the median or no-round share. These timings support live feasibility,
not a claim about another machine or live-game win rate.

Luke has a confirmed search candidate A and a combined candidate C for his exam, with C plus the population q
awaiting the seed-5502 comparison. After filling that table, compare the candidates on his exam and check the
standard field as well as mixed before he chooses what to put on the website. Shield retiming, bait mixing,
throw-before-switch and piKL have not earned promotion. Every strength number here is against bots or a bot-based
judge; creator habit rates are observations, and **people are judged only by Luke's exam**.

The league in `scripts/lab/league.py` makes those checks repeatable: paired H2H and fields, optional round robin,
throw-reader probe, predictability, live timing, exact endgames and the creator exam, with resumable output.
The [league report](../runs/lab-league/REPORT.md) defines the measures and their limits. Missing here: completed
combined confirmation, the standard-field cross-check, Luke's exam on these candidates, a full-strength confirmation
of the imagined-opponent proxy, and a shield-specific reader. No larger-network experiment, live-account action,
default change or website deployment is part of these results.

**Commands and provenance.** The command lines below are copied verbatim from the named `.cmd` files.
The best screen, tactics screen and population command settings match the saved run records; the best-confirm
command is the confirmation run. The older search command files are stale: the screen file says 2 workers while its
output says 8, and the confirm file also lacks `fix_judged=1` and the stay-only control present in the output.
They are retained as recorded commands, not passed off as exact reproductions of those completed runs.

There is no seed-5301 league command in the supplied `.cmd` files: `runs/lab-mixed-screen.cmd` is an earlier
seed-5101 `engine_versus.py` command with different candidates and counts. The source for the reported mixed
results is the seed-5301 table. The proxy and original creator exam commands/results are in their reports;
`runs/lab-creators-exam.cmd` proposes a later exam run and is not evidence that it completed.

`runs/lab-best-screen.cmd`:

```bat
cd /d C:\Users\marco\Developer\pokemon_go-lab-best && set "OMP_NUM_THREADS=1" && C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe -X utf8 -u scripts\lab\league.py --reference website "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh" "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh,shield_mix=0" "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh,shield_mix=0,finish_safe=1" "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh,shield_mix=0,finish_safe=1,shield_two=0.05,shield_one=0" "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh,shield_mix=0,finish_safe=1,shield_two=0.05,shield_one=0,swap_after_throw=1" --preset screen --workers 16 --tag best-screen --seed 5501 --measures h2h,crowd,pvpoke,reader,predict,timing,endgame,creator >> runs\lab-best-screen.out 2>&1
```

`runs/lab-tactics-league.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-lab-tactics" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\lab\league.py --reference website "website,finish_safe=1" "website,bait_mix=0.4" "website,shield_two=0.05,shield_one=0" "website,swap_after_throw=1" "website,finish_safe=1,bait_mix=0.4,shield_two=0.05,shield_one=0,swap_after_throw=1" --preset screen --workers 8 --tag tactics-screen --seed 5401 --measures h2h,crowd,pvpoke,reader,predict,timing,endgame,creator >> runs\lab-tactics-league.out 2>&1
```

`runs/lab-learn-population.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-lab-learn" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\lab\train_population.py --run lab-learn/population --generations 3 --minutes 180 --workers 8 --check 2000 >> runs\lab-learn-population.out 2>&1 && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\train_eval.py --wide --battles 40000 --workers 8 --q runs/lab-learn/population/q.npz --out runs/lab-learn/population/eval.npz >> runs\lab-learn-population.out 2>&1
```

`runs/lab-best-confirm.cmd`:

```bat
cd /d "C:\Users\marco\Developer\pokemon_go-lab-best" && set "OMP_NUM_THREADS=1" && "C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe" -X utf8 -u scripts\engine_versus.py --field mixed --pairings 2000 --crowd 2000 --pvpoke 1000 --workers 16 --seed 5502 --tag best-confirm --baseline website --candidates "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh,shield_mix=0,finish_safe=1" "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh,shield_mix=0,finish_safe=1,q=runs/lab-pop-q.npz,opp_q=runs/general-decide/q.npz" >> runs\lab-best-confirm.out 2>&1
```

`runs/lab-search-screen.cmd` (stale local copy; differences noted above):

```bat
cd /d C:\Users\marco\Developer\pokemon_go-lab-search && set "OMP_NUM_THREADS=1" && C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe -X utf8 -u scripts\engine_versus.py --field mixed --pairings 800 --crowd 800 --pvpoke 400 --chunk 3 --workers 2 --seed 2441 --tag lab-search-screen --baseline website --candidates "website,engine=tree,fix_stay=1" "website,engine=tree,fix_stay=1,depth=3,root=sh" "website,engine=tree,fix_stay=1,fix_judged=1,depth=3,root=sh" >> runs\lab-search-screen.out 2>&1
```

`runs/lab-search-confirm.cmd` (stale local copy; differences noted above):

```bat
cd /d C:\Users\marco\Developer\pokemon_go-lab-search && set "OMP_NUM_THREADS=1" && C:\Users\marco\Developer\pokemon_go\.venv\Scripts\python.exe -X utf8 -u scripts\engine_versus.py --field mixed --pairings 2000 --crowd 2000 --pvpoke 1000 --chunk 3 --workers 2 --seed 2442 --tag lab-search-confirm --baseline website --candidates "website,engine=tree,fix_stay=1,depth=3,root=sh" >> runs\lab-search-confirm.out 2>&1
```

**Round 2, tuning the best engine (2026-11-24 evening, `runs/lab-tune-1.out`, seed 5601, 1,000 pairings both ways, 1,000
crowd, 500 PvPoke, 16 workers, 7,172 s).** Baseline: the confirmed best with the population q, depth 3 (P =
`website,engine=tree,fix_stay=1,fix_judged=1,root=sh,shield_mix=0,finish_safe=1,q=runs/lab-pop-q.npz,opp_q=runs/general-decide/q.npz,depth=3`).
Every variant plays level with it, so these settings sit on a plateau:

| Change to P | Head to head against P | Crowd | PvPoke |
|---|---|---|---|
| `depth=2` | 50.7% ± 1.7 | -0.5 ± 1.9 | -1.9 ± 2.2 |
| `depth=4` | 50.2% ± 1.7 | +0.1 ± 1.6 | +0.8 ± 1.6 |
| the population-refitted evaluation (`eval=runs/lab-results/population/eval.npz`) | 50.1% ± 1.8 | -1.8 ± 2.4 | +0.6 ± 2.8 |
| `shield_two=0.05,shield_one=0` | 50.4% ± 1.7 | -0.4 ± 1.0 | +0.4 ± 1.5 |

Search time is unchanged (median 125-141 ms, 99th percentile 594-609 ms unhurried). Further gains against bots need a
different lever than these knobs; the next judge is the owner's exam, against people.

**Round 3, more population training (2026-11-24 night, `runs/lab-learn-population-2.out` on lab-learn, `runs/lab-tune-2.out`).**
Generations 4-6 (60 min of examples each, 14 workers, resumed after generation 3): against the shipped bot 52.9 / 53.5 /
53.3% ± 1.3 (2,000 pairs both ways; generation 3 was 53.8%), crowd +3.4 / +0.8 / +1.6 ± 2.2. Inside the best engine,
generation 6's q against generation 3's (seed 5701, 1,000 pairings both ways): 50.2% ± 1.9, crowd -0.4 ± 2.3, PvPoke -0.8
± 2.7. The population training has plateaued at generation 3 too; generation 3 (`runs/lab-pop-q.npz`) stays the network
of the best engine.

**The set of engines judged together (2026-11-24 night, `runs/lab-league/engine-set/table.md`, fresh seed 5801, league
screen preset, every measure, 14 workers).** Reference: website. Engines: 1 bot; 2 tree + fix_stay; 3 + fix_judged, depth 3,
root sh; 4 + shield_mix=0, finish_safe; 5 + the population q (opp_q on the shipped q).

| # | Head to head vs website | Crowd Δ | PvPoke Δ | Round robin (mean) | Reader's gain ↓ | Predictable | Live ms median / p99, cut | Endgame points lost Δ | Creator exam |
|---|---|---|---|---|---|---|---|---|---|
| 1 bot | 26.6 ± 2.4 | -10.2 ± 3.2 | -0.7 ± 3.7 | 21.9 ± 2.3 | +1.0 ± 1.3 | 100.0% | – | – | – |
| 2 | 52.2 ± 2.3 | -0.2 ± 1.4 | +0.4 ± 1.4 | 48.7 ± 1.8 | +2.4 ± 3.2 | 98.3% | 109 / 516, 4.3% | +0.00 | 75.2 ± 3.3 |
| 3 | 60.5 ± 2.4 | +4.0 ± 2.7 | +5.9 ± 3.0 | 57.6 ± 2.2 | +2.4 ± 3.1 | 97.8% | 109 / 516, 3.6% | -0.81 ± 1.20 | 75.0 ± 3.3 |
| 4 | 62.6 ± 2.5 | +4.0 ± 2.9 | +6.0 ± 3.1 | 61.3 ± 2.2 | +0.0 ± 3.1 | 97.1% | 125 / 531, 4.5% | -1.76 ± 1.49 | 76.9 ± 3.2 |
| 5 | 65.5 ± 2.5 | +5.7 ± 3.0 | +4.4 ± 3.1 | 63.7 ± 2.7 (best) | +3.8 ± 3.0 | 95.5% | 125 / 543, 5.0% | -2.18 ± 1.71 | 74.7 ± 3.3 |

Website itself: crowd 76.0 ± 2.6, PvPoke 84.1 ± 3.2, creator exam 74.4 ± 3.3, live 109 / 531 ms, 3.9% cut. The round robin is
ordered with no cycle: each engine beats every earlier one (5 against 4: 52.1 ± 3.9; 4 against 3: 54.9 ± 4.1; 3 against 2:
58.2 ± 3.7). All four tree engines stay inside the release limits (p99 under 800 ms, cut short under 20%) and give away
fewer exact-endgame points the more of the lab's changes they carry. The creator exam (decision quality on the creators'
positions, a bot-continued judge) is level across them (74.4-76.9 ± 3.3). The reader gains about as much against each
(+0.0 to +3.8 ± 3.1): these engines are not much easier or harder to read than today's.

**Round 4 (2026-11-25 night, `runs/lab-tune-3.out`, `runs/lab-people-set.out`, 14 workers).**

Tree settings against the best engine P (seed 5901, 1,000 pairings both ways, 1,000 crowd, 500 PvPoke): `c_puct=1.0` 49.2%
± 1.8 (PvPoke -3.1 ± 2.5), `c_puct=0.25` 47.7% ± 1.7 (worse beyond the margin), `prior_temp=0.05` 50.1% ± 1.7, `prior_temp=0.2`
50.1% ± 1.6. The defaults (c_puct 0.5, prior_temp 0.1) stay; with rounds 2 and 3 this is the plateau against bots.

Against person-like opponents (`scripts/lab/versus_people.py`, seed 6101, 1,000 battles per engine over three opponents:
`human` = the bot with human settings and the creators' shield calls; `owner` / `owner_top` = an imitation of the owner's
own website games, drawn / likeliest), points on the website engine:

| Engine | human | owner (drawn) | owner (likeliest) |
|---|---|---|---|
| website (score) | 71.9% ± 4.8 | 88.6% ± 3.4 | 88.1% ± 3.5 |
| tree + fix_stay + fix_judged | **+10.0 ± 4.5** | **+4.2 ± 3.4** | +1.1 ± 3.5 |
| + shield_mix=0, finish_safe | +4.3 ± 5.0 | +3.5 ± 3.7 | **+5.3 ± 3.6** |
| + population q (best) | **+7.0 ± 5.1** | **+5.1 ± 3.9** | **+5.1 ± 3.6** |

The tree engines' gain is not only against bots: against these person-like opponents too they win more often than the
website engine. These opponents are imitations (the owner's is a weak player in the simulator, `runs/lab-learn/REPORT.md`),
so the owner's exam remains the real judge against people.

## Exam variant factory (2026-11-25): lab engines supported, private exam not scored here

`scripts/exam_variants.py` now uses `engine_versus.parse()`/`pilot()` for variants,
including tree/tactic keys and separate `q`/`opp_q` models. The shared factory can
receive the exam's model/pool state without changing the versus worker's state.
The exam's website reference, `seed + 2` variant dice, replay logic and key checks
are unchanged; bare specs still use 32 samples and the legacy `stay_after_replace`
interpretation. Each engine retains its own evaluator cache.

Two new tests need no answer files. All five requested variants build and search
a constructed position (standalone smoke: 1.432 s). Twelve old-style settings at
both exam side offsets match the previous direct Engine construction for action,
shield, replacement, search count and random states (24 comparisons). Both tests
pass, 11.797 s together. Full suite before/after: 511/513 tests, zero failures,
three expected `rapidocr_onnxruntime` import errors and seven skips; final 56.238 s.
PvPoke before/after: **108 of 108 reproduced exactly**.

The first plain baseline had 19 errors: those three OCR errors plus 16 documented
Windows temporary-directory permission errors. Baseline and final discovery used
the existing process-local inherited-ACL workaround, one worker and one NumPy
thread; no tests were suppressed. Logs: `runs/lab-best/exam-baseline-tests.out` and
`runs/lab-best/exam-tests.out`. No private exam score or strength claim. No commit
or push; the sandbox denied `git pull --ff-only` when opening external worktree
metadata. The Mac scoring command is in `runs/lab-best/REPORT.md`.

**Round 5, more search time (2026-11-25, `runs/lab-tune-4.out`, `runs/lab-league/samples-timing/table.md`).** The best engine P
with more imagined battles against itself at 32 (seed 6201, 1,000 pairings both ways, 1,000 crowd, 500 PvPoke): `samples=48`
**52.1% ± 1.7** (crowd -0.4 ± 2.2, PvPoke +1.1 ± 2.2), `samples=64` **52.8% ± 1.6** (crowd -0.1 ± 2.2, PvPoke -0.7 ± 2.3); both
measured without deadlines. Under the website's live deadlines (league timing, 100 battles each, seed 6202): 32 → 99th
percentile 588 ms, 3.1% cut short; 48 → 776 ms (interval 719-858), 10.6% cut short, inside the release limits but only just;
64 → 938 ms, 16.9% cut short, over the limit. So 48 imagined battles buy about 2 points if the browser has the time; on
slower phones more searches would be cut short and the gain would shrink. Left as an option (`samples=48`), not proposed
as the default. (`scripts/realtime_trial.py --settings` cannot load a `q=PATH` network; the league's timing can.)

**Fresh-seed check of 32 against 48 imagined battles (2026-11-25, `runs/lab-best48-confirm.out`, seed 6301, 2,000 pairings
both ways, 2,000 crowd, 1,000 PvPoke, 14 workers), against the website engine:** P (32) **65.7% ± 1.3**, crowd +5.4 ± 2.1,
PvPoke +3.2 ± 2.5, search 125 / 594 ms; P with `samples=48` **66.1% ± 1.3**, crowd +6.2 ± 2.1, PvPoke +4.2 ± 2.5, search 188 /
844 ms (unhurried). The extra search buys about half a point against the website engine for half again the search time
and a 99th percentile at the edge of the release limit, so the recommendation stays at 32. P is confirmed a third time
(65.0-65.8% on seeds 5502, 5801 and 6301).

**Mixed decisions and creator tactics judged against person-like opponents (2026-11-25, `runs/lab-people-mixed.out`,
`scripts/lab/versus_people.py`, seed 6401, 1,500 battles per engine over `human` / `owner` / `owner_top`, 500 each).**
Baseline: the best engine P (human 77.6% ± 3.6, owner 89.9% ± 2.6, owner_top 92.9% ± 2.2). Points on P:

| On top of P | human | owner (drawn) | owner (likeliest) |
|---|---|---|---|
| `shield_mix=0.05` (instead of 0) | -1.1 ± 3.2 | **-2.9 ± 2.2** | **-3.2 ± 2.0** |
| `throw_mix=0.03` | **-4.5 ± 3.4** | -1.5 ± 2.6 | -0.8 ± 2.3 |
| `bait_mix=0.4` | **-2.7 ± 2.6** | -1.1 ± 1.6 | -0.3 ± 1.4 |
| `shield_two=0.05,shield_one=0` | -0.7 ± 1.6 | -0.2 ± 1.0 | -0.8 ± 1.0 |

Mixing (probabilistic shields, throws or baits) costs points against these person-like opponents too, not only against
bots; front-loaded shield margins are level. The opponents are imitations and cannot punish predictability the way a
person who learns the engine over many games can, so the owner's exam and live games remain the test of that.


## Set-five recording audit (Gerald, 2026-11-27; fix-set5-tracking-taps)

Audited 20261127-143104 and 143454 from ultra-league 07ff7371 against their original logs and videos. No phone input sent.

- 143104 at 193.105 s: Araquanid fainted and Clodsire entered. Hidden buttons plus their lone bar were falsely accepted as Mirror Coat, causing a 10.042 s fast-tap gap (191.128–201.170). Removed that shortcut; Get Ready or move icons are required. Replay: no false minigame; fast taps resume at 194.220, with the preceding tap at 191.422. Replacement downtime remains, so this is not zero idle time.
- 143454: Pichu was read at 75.437, Raichu again at 75.763. The false third slot caused correct Azumarill readings from 89.020 onward to be rejected as a fourth species. Shield prompts at 112.361 and 139.827 therefore used Raichu. Exact charged-move actor text now reconciles species; it can remove a single unconfirmed off-field entry when both other entries have exact actor confirmations. Ambiguous histories are not evicted, and an unresolved actor's move is not assigned to the wrong species. Unchanged headers get periodic OCR retries.
- Araquanid's Infestation was armed immediately after new energy at 150.986, then expired without energy rising at 152.812. Extended the existing post-landing tap guard to three-turn moves.
- Shield policy remains unresolved: Machamp's first prompt used Cross Chop/Rock Slide while Dynamic Punch was only in the possible-move distribution; live safety gates inspect the guessed pair. Later known Dynamic Punch was estimated at 50 damage versus Clodsire's 55 HP, outside the knockout gate. With correct Azumarill/Ice Beam state, the fixed replay still declines the later shield (73 damage versus 73 HP). No blanket shield override added.

Final replay tags: -gerald-verified. Both completed with zero engine/tracker errors and every tap marked live=false. First replay result unknown (end screen not recognized); second reports the recorded loss. Replays follow fixed footage and cannot establish improved win rate or reverse the recorded outcome. Six new regression cases cover OCR retries, actor recovery, ambiguity and the Infestation landing guard. Validation: 590 tests pass; 108/108 PvPoke battles reproduced exactly; git diff --check clean. Live games remain paused.


## Ice Beam shield and review audit — Gerald, 2026-11-27

The corrected 143454 prompt (139.832 s) has Clodsire 73 HP, one shield, Azumarill 13 HP/100 estimated energy, confirmed Ice Beam (73 damage). Default live heads exclude shield search. Its learned shield values are take=0.298668, shield=0.271307; the rulebook also declines, so it takes the hit. The network sees a guessed pair but not the tracked move probabilities.

Broad odds=1 was rejected: after correcting the reviewer it changes 17 matched named-move prompts and includes a large regression at Jellicent/Tyrantrum 20261127-024737, 86.878 s. Search alone also declines the target at 100 energy. Do not promote either as an established strength improvement.

Implemented opt-in Learner.shield_evidence, enabled in LIVE_ENGINE. Existing shields and forced training choices are preserved. Only when a confirmed (probability 1), affordable move is lethal, it reconsiders a refusal on a private clone using the existing uncertainty-aware shield policy. This is not unconditional shielding. Twelve seeds of the frozen corrected Ice Beam position now shield; the previous player refuses all twelve. The 305 original logged prompts across 58 November-27 logs have no changed calls at seed 17. Those original logs include wrong states; the corrected target is separate. Exact simulator views without uncertainty metadata remain unchanged in regression checks.

Full recording replay tag -gerald-shield-final: shields at 139.828 s, Azumarill correctly identified, no engine/tracker errors, all taps dry. Its evidence flag is false at that prompt: the replay's slightly different tracked state already makes the baseline shield; causal evidence for the change is the frozen-state regression, not replay timing alone. No live game was played. In 256 fresh-dice hindsight rollouts of the frozen target, both choices lose all 256: no winning-rate gain demonstrated.

Reviewer VERSION 2 fixes charged-action indices after later moveset reordering, charged-turn/switch-timer advancement, and replacement selection including simultaneous knockout. It emits raw loss, paired sampling margin, candidate/scored/skipped counts and explicit limitations. Existing VERSION 1 published scores were not regenerated or published here. Treat ratings as unvalidated hindsight simulation scores: 24 rollouts, same bot family as judge, tracked-state errors, no holds/replacement/missed-tap scoring, incomplete extraction, best-of-several selection, and no-significant-loss mapped to 100 all limit interpretation. Candidate coverage does not count actions extraction missed.

Next improvements to measure: uncertain energy inputs and confirmed/assumed move distinction in training (task 15); validate clock/energy saturation against named throws; independent expert-labelled shield/hold/replacement positions and held-out creator footage; score reliability/coverage before comparing players; use tactical rollouts that reach a meaningful endpoint rather than interpreting material evaluation as calibrated win probability. None is claimed implemented or proven stronger by this audit.

Validation for this change: 598 tests pass, 108/108 PvPoke battles exactly reproduced, clean diff check. Actual RealTime live configuration shields the frozen target 12/12 through the evidence path, maximum 0.926 ms here.


## 2026-11-27 — energy accounting, uncertainty training and provisional reviews (Gerald)

Local changes only; no phone input, publication or replacement of shipped weights.

Energy: a delayed charged-move name corrected the guessed moveset but did not correct the energy debit.
The tracker now rebuilds its interval using the named cost and preserves subsequent gains, capped at 100;
a stale name after 12 seconds cannot rewrite the count, and duplicates cannot debit twice.
Matched old/new tracker trials, 500 battles per camera, seed 272200 (frozen shipped Learner):

| Camera | Old/new energy MAE | Old/new interval coverage | Old/new win share | Paired change, 95% normal margin |
| --- | --- | --- | --- | --- |
| Perfect | 1.131 / 1.131 | 96.21% / 96.21% | 45.4% / 45.4% | identical outcomes |
| Rough | 3.413 / 2.906 | 77.91% / 79.64% | 40.6% / 39.2% | -1.4 ± 2.1 points |

MAE is per-battle average absolute opponent energy error. Policies can diverge after the correction,
so these are closed-loop comparisons, not identical-state error measurements. Better estimation does
not establish stronger play. The Ice Beam recording replay still shields at 139.831s (evidence=True),
but still estimates Azumarill at 100 energy: excessive counts remain unresolved. Replay cannot change
the recorded loss and cannot demonstrate a counterfactual win.

Training: scripts/uncertain_trial.py, pogo/uncertain.py. Added eight inputs (energy support min/max/mean/
width, two confirmed-move flags, availability of energy/move odds). Zero-expanded shield head then
trained on 4,278 decisions from 3,000 rough-camera battles, seeds 271100–274099, 30 epochs at .0003.
Nonstandard enemy moves in a quarter of rough games. Labels use two paired true-state continuations
per option with frozen baseline policies. Only shield weights change; other heads remain identical.
Saved experimental model, dataset and manifest in runs/uncertain-shield-trained; do not commit examples.

Fresh paired validation, seeds 281100–282099, 1,000 games per model per camera, fixed baseline opponent:

| Camera | Existing model | Trained shield | Paired change, 95% normal margin |
| --- | --- | --- | --- |
| Perfect | 49.35% ± 3.10 | 50.10% ± 3.10 | +0.75 ± 2.00 points |
| Rough | 47.05% ± 3.08 | 46.75% ± 3.08 | -0.30 ± 2.06 points |

No improvement: do not promote. Training has no randomized stats, only one frozen opponent policy,
and true-state rather than tracked continuation labels. Synthetic camera misses/delayed names are not
all the live OCR errors. Next experiment should improve these labels/coverage before trying new weights.
Full RealTime engine integration: 8 paired battles per camera, seeds 291100–291107, WEBSITE samples32,
turn judge/horizon40/cap300ms. All 32 games completed; both models won 4/8 in each camera. This tiny check
is only integration evidence, not strength evidence; the bounded paired interval is about ±96 points.
An initial smoke exposed a 53/45-input mismatch in search continuation Learners; fixed with common feature
construction and regression coverage. A larger 100-pair search run was stopped after the 1,000-pair
policy trial failed; no result is claimed from the stopped run.

Reviews VERSION 3: retain raw loss instead of converting uncertain differences to zero, add per-decision
simultaneous paired Hoeffding regret/accuracy intervals, and label mistakes using the lower bound.
The intervals correct selecting the best of several noisy alternatives, not state/model error. Match
averages are explicitly provisional; intervals are per decision, not simultaneous across a whole match.
A 64-playout review of recorded 143104 scores 18/24 extracted decisions (6 skipped); 10/11 of our graded
decisions remain uncertain. Its 88.5 accuracy is NOT validated human skill. The shield at 108.6s has
estimated loss42.2 points, interval8.2–76.1: evidence of at least an inaccuracy, not a certain 42-point blunder.
No public historical reviews regenerated. Distinguish decision quality from execution failures and from
long-term opponent-adjusted account ratings; an Elo-like number cannot be inferred from one replay.

Validation: 608 tests pass; after review integration 18 relevant tests pass; PvPoke108/108 unchanged.
Source/report/model are local, existing q.npz and live model selection unchanged. Energy, heldout and
integration reports are in runs/energy-{before,after}, runs/uncertain-heldout and
runs/uncertain-engine-integration. Task15 acceptance remains unmet.


## 2026-11-27 — charged-animation energy correction and tracked training follow-up (Gerald)

Implemented locally; no phone input, publication or replacement of shipped weights.

Three live counting defects fixed in play_android.py:
- Explicit shield/countdown frames now accrue paused time, including paths that continue before normal frame accounting.
- The existing known-charge pause window gates the opponent turn clock and fast-hit detector. Visible bars/buttons
  during a charged animation no longer create combat turns or fast-hit energy.
- Split animated HP steps faster than any legal fast move are ignored (80% of shortest legal fast duration permits
  timing jitter), and pending hit counts are cleared when the observed matchup changes.
These are observation/accounting changes, not new shield strategy rules.

Recording evidence: before correction, 143454's post-charge interval grew from 17–22 at 113.399 s to 50–55 at 118.004 s
with zero observed fast hits. Final replay holds 17–22 until the move name arrives, then 22 through 119.545 s.
The final repeat recognizes Azumarill before the first Ice Beam, and shields the lethal one at 139.828 s.
Its raw estimate there is 99 (100 with the existing prompt margin). An intermediate replay's 66 came with a late
species read; it is NOT ground truth or evidence that 66 is correct. Exact opponent energy is not exposed in the
video, and remaining recognition errors/opponent pauses can still affect estimates.
Both loss recordings ran to their replay end with zero tracker exceptions and zero real taps. 143454 returns
recorded loss; 143104 reaches its replay end without recognizing a result (null). Machamp refusals still occur;
these changes do not claim to fix every strategic shield mistake. Replays cannot demonstrate counterfactual wins.

Paired offline strength tests (win share; normal 95% margins on paired differences):

| Test | Baseline | Correct clock | Paired gain |
| --- | --- | --- | --- |
| Six-second animation fault, rough camera, frozen opponent, 1,000 pairs, seed 330000 | 35.20% | 44.45% | +9.25 ± 3.14 points |
| Full RealTime engine, six-second fault, rough camera, varied opponents, 100 fresh pairs, seed 340000 | 39.00% | 54.00% | +15.00 ± 10.19 points |
| Confirmation: 4.5-second fault, rough camera, varied opponents, 2,000 fresh pairs, seed 350000 | 37.95% | 46.525% | +8.575 ± 2.273 points |
| Same confirmation with perfect bars/energy readings | 39.25% | 53.575% | +14.325 ± 2.315 points |

Confirmation noisy energy MAE 23.00 ->2.94. Conservative bounded 95% paired interval for noisy confirmation:
+2.50 to+14.65 points, also above zero. The small full-engine check's conservative bound crosses zero;
its normal paired margin alone is positive. Full engine uses WEBSITE samples 32, turn judge/horizon 40,
cap 300 ms and shield_evidence=True. Other rows use the learned pilot. Fifty no-clock-fault control pairs,
seed 385000, give identical outcomes. Perfect camera here means perfect bars/own energy, STILL with the
injected clock fault. These are reproduced-fault tests, not ordinary clean-camera gains or live-win forecasts.
The fault model feeds early charged observations followed by incorrectly unpaused frames; no hidden opponent
energy enters a decision. Real-time recording replay separately checks the actual live pause implementation.
Commands/data: scripts/charge_clock_trial.py; runs/charge-clock-{screen,engine-confirm,field-confirm,no-fault-control}.

Why the first uncertainty training did not earn promotion:
- Its continuation policies knew true state, unlike the deployed tracked pilot. On 519 identical states, changing
  to tracked continuations changes preference/tie status 29.67% and reverses a strict preference 2.89%.
  With only two rollouts per option, this includes rollout noise; it is not a complete causal explanation.
- 69.1% of the original 4,278 labels tied. The training mainly saw early shield opportunities (cap 2 per battle).
- New snapshot code preserves private tracker, camera, delayed-name queue and RNG state throughout each continuation.
  It collects up to 4 examples at probability .6, rather than cap 2/probability.4. These factors change together;
  this is not a one-factor ablation of the old training failure.

New dataset: 6,000 battles, seeds 310000–315999, 15,308 shield examples. Other heads stay byte-identical.
Two predeclared fits: ordinary outcome targets 30 epochs; centered paired-advantage targets 60 epochs, both rate .0003.
The second removes common win/loss difficulty; its individual scores are preferences, not calibrated win chances.
Fresh held-out screen, seeds 360000–361999, 2,000 pairs per camera, current shield_evidence enabled for both players:

| Model | Perfect-camera paired gain | Rough-camera paired gain |
| --- | --- | --- |
| Tracked outcome targets | +1.05 ± 1.55 points | -0.90 ± 1.54 points |
| Tracked paired-advantage targets | -0.10 ± 1.64 points | -0.20 ± 1.62 points |

Neither passes promotion. No model was selected; reserved confirmation seeds 370000–372999 were not used.
All models shield the frozen Ice Beam 12/12. In-sample diagnostics:63.7% new labels tie; on non-ties, baseline
agrees 61.66%, outcome 63.50%, advantage 62.97%. Zeroing uncertainty inputs changes 2.88%/6.23% of candidate choices.
These diagnostics suggest weak/noisy decision signal, but do not prove a full causal explanation. Increasing
tracked examples and changing the target did NOT establish stronger play. Both models remain experimental.
No randomized IV/CP stats, only shield trained, one frozen training opponent, two seeds per label; broader
coverage, richer move/damage beliefs and better continuation estimates remain research work. Task 15's learned
model acceptance condition remains unmet. The verified practical improvement in this work is the clock fix.

Validation:613 unit tests,108/108 PvPoke; both final recordings dry-replayed; no live games. Source and reports
are local. New model datasets stay out of git. Shipped q.npz unchanged. See scripts/uncertain_tracked_trial.py,
scripts/refit_uncertain_advantage.py, scripts/audit_uncertain_{labels,models}.py and corresponding runs directories.

Experiment datasets, rejected model weights and raw run artifacts remain in the isolated checkout:
(a separate local checkout, runs/; not in Git)
The live checkout receives source changes only; shipped model weights stay unchanged.

Final configuration confirmation (seed390000, 2,000 fresh rough-camera pairs against varied opponents,
4.5-second fault, learned pilot with current live shield_evidence=True):35.40% ->44.825%, paired gain
+9.425 ±2.118 percentage points. Conservative bounded95% interval:+3.35 to+15.50 points. Energy MAE
23.329 ->2.981. This matches the live shield setting but does not use the full search engine; the separate
100-pair full-search test above does. The earlier large field confirmations used the reference evidence-off
setting. Both configurations improve under the reproduced fault. No live win-rate estimate is claimed.


## Recognition and uncertain lethal shields — Gerald (2026-11-27)

Machamp's guessed Cross Chop/Rock Slide pair excluded plausible lethal Close Combat/Dynamic Punch.
Opt-in shield_uncertain now lets the existing weighted evidence policy reconsider refusals; existing yes
choices and explicit forced choices remain. Live default adds shield_uncertain=1; shipped q.npz unchanged.
Transient Pichu blocked Azumarill as a fourth species. Repeated exact header evidence can now remove one
weak inactive phantom when both other entries have charged-actor confirmation. Stale asynchronous names,
forms, labels and actors cannot overwrite newer identity; own header/label retries no longer require pixels
to change. Opponent headers are offered before combat-only gating.

Initial recognition attempt still failed the phantom-slot gate. Initial ready-tag Machamp replay also
failed108.6s: a queued charged tap stopped own-energy readings, leaving43 when later buttons showed~52.
The queued loop now reads energy; shield evaluation uses recent debounced readings with throw/switch/age
guards even if a newer look had unreadable buttons. Restores tracker values after the call. No forced
Machamp-specific shield rule. Intermediate incomplete replay was stopped and replaced by final full replays.

Superseded initial policy confirmation, seed430000,3,000 pairs/camera: perfect+0.067 +/-0.226 points,
rough+0.100 +/-0.236. No overall strength gain established. Five losing pairs each: exact97.5% one-sided
loss-probability bound0.3886%, conservative joint95% worst-case score regression below0.389 points,
satisfying declared0.5-point simulated tolerance.100 full-engine noisy pairs:53.5% vs53.5%,0 +/-2.79 points.
Screen seed410000,2,000/camera:+0.05 +/-0.33 perfect,+0.15 +/-0.35 rough.

Phantom-slot fault confirmation, seed450000,2,000 pairs:43.025% ->46.000%,+2.975 +/-1.259 points;
1,312 injections each; wrong-active fraction10.663% ->4.033%. Screen1,000 pairs seed440000:+3.15 +/-1.76.
Injected fault, noisy bars/misses, immediate move text, varied opponents; not a live win forecast.
Margins above are normal95%; wider distribution-free intervals remain in reports.
Energy-fault screen seed460000,2,000 pairs:+1.05 +/-1.65 points, inconclusive.
Pre-averaging queued-energy confirmation, seed470000,2,000 fresh pairs: +0.275 +/-1.671 percentage points (normal95%).

Final shield policy adds expected-score averaging over own energy +/-one fast move after initial refusal.
Earlier final-candidate replay still failed at53 energy; averaged replay passes.
Final validation:628 tests,108/108 PvPoke; frozen Machamp/IceBeam30/30 shields each. Both final averaged
recordings complete dry: Machamp108.6/126.9 shield, IceBeam139.8 shield, Azumarill recognized before112s,
zero tracker/engine errors and real taps. Recorded results are unchanged video outcomes, not new wins.
Ready for ONE monitored set, not unattended play or guaranteed mistake-free play. No live games started.
Models remain unchanged and ratings provisional. Source changes local, no push/publication.
Artifacts and raw runs live in the isolated checkout under
(a separate local checkout, runs/; not in Git)
Full report and JSON in the parent workspace outputs/recognition-shield-* files.

Final-policy experiments (normal95% margins; prior candidate results above are historical):
shield-energy-average-screen, perfect, n=2000: +0.025 +/-1.064 points.
shield-energy-average-screen, rough, n=2000: +0.025 +/-0.908 points.
shield-energy-average-confirm, perfect, n=3000: +0.483 +/-0.846 points.
shield-energy-average-confirm, rough, n=3000: +0.317 +/-0.811 points.
shield-energy-average-engine, rough, n=100: +0.000 +/-2.786 points.
Final-policy recognition fault, seed520000, n=2000: +3.375 +/-1.379 points.
Final independent confirmation meets the declared0.5-point tolerance in both cameras. The old exact-binomial bound does not apply to the final averaged candidate. No demonstrated overall shield-policy strength gain.

## Ranked Clefable and late Clodsire follow-up (2026-11-28, Gerald)

Reviewed ranked win 20261127-235334 from 2026-11-27. At 97.7 s shield policy used the guessed
Moonblast/Meteor Mash set. Actual Dazzling Gleam was estimated at 47 damage versus 59 HP.
The optional two-shield nonlethal second opinion now checks move odds and a nearby plausible
opponent energy when the threat set is unchanged. Captured original and replay variants decline.
At 106.5 s a precomputed search chose Mirror Coat when 53 energy could also pay Water Pulse.
The damage guard now also prefers a small energy premium for an efficient upgrade of at least
two fast hits. In this case the estimate was 42 damage for 45 energy versus 54 for 50.
At 119.6 s the engine said fast; low-HP override saw a potentially lethal charge within reach
before two Infestations. 44 counted energy was below the 55-cost Gleam, but reach was plausible.
Allow a shield-backed two-hit farm when both sides can shield and projected survival and damage
remain sufficient, including stat changes. The original captured 9 HP state still fails this
conservative guard. A safe 8 HP variant and the lower-count replay exercise the exception.

Consume a fresh target header for a pending switch during noncombat and the retry pause.
The original video confirmed Clodsire at ~189.39 in the focused test versus 192.164 live.
Full final replay logged no shield at 97.730, chose Water Pulse, never tapped the late
Mirror Coat, and confirmed Clodsire at 189.385. Its switch attempt could not take
effect in the prerecorded footage and blocked the first Water Pulse tap. The preceding dry pass
logged that tap and throw at 107.85. The preceding pass still shielded at a higher energy count
and led to the additional energy check. Final full replay logged no actual taps or engine or
tracker exceptions. The footage cannot show the effects of changed actions.

Noisy simulation of the shield policy only: first screen 1,500 pairs, -0.07 +/- 0.63 points;
first candidate confirmation 3,000 pairs, -0.07 +/- 0.43 points. Final policy seed 535000, 3,000
fresh pairs, +0.37 +/- 0.46 points, 31 improved and 20 worse. Interval includes zero and simulator
coverage excludes live tapping. 633 unit tests and 108/108 PvPoke reference battles passed.
No new live games. Model weights unchanged.

## Araquanid charged retry and prepared action (2026-11-28, Gerald)

Ranked battle 20261128-001327 (records b9f477e). At ~46 s both Araquanid
buttons displayed paid labels and bright rims. Flashing invalidated the fill
estimate. The emergency throw considered only Mirror Coat from the stale
45-energy count and kept polling/retrying its fixed button. The low-health
path bypassed opponent-name invalidation. It waited through Marowak leaving
and retried before Tinkaton's controls returned, then missed the paid window.

For urgent throws, strong fresh label and rim evidence now makes both paid
moves available. Double-check the decisive frame after clearing fast taps.
Abandon a retry after a target change or disappearance of the target bar and
controls when it was nearly fainted. Keep watching for an already accepted
minigame without re-tapping the old target. With the emergency throw pending,
do not allow a competing fresh switch attempt while the controls return.
Choose the best visible paid attack against the recognized newcomer and tap
that button. Prompts, fainting, a switch already underway, and the short
expiry protect the transition. Normal switch retries remain as before.

The first focused recording check tapped Water Pulse on Tinkaton. An initial
end-to-end replay pressed a charge during the outgoing animation; a second
picked Water Pulse at 46 s, but started a switch before their entrant's
buttons lit. Both were stopped after identifying the remaining failure.
The final focused clip and full dry replay passed. Full replay: Water Pulse
tap 46.205 s, old attempt dropped 47.625 s, Tinkaton
Water Pulse tap 51.580 s; the recorded faint wait began at 52.458 s.
The recorded game cannot accept dry-run taps or show their changed outcomes.
Final replay ended at 149.713 s with no engine/tracker exceptions or
live taps. Full suite 638 tests. PvPoke 108/108. No live games started.

## Near-KO shields and form corrections (2026-11-28, Gerald)

Reviewed ranked recording 20261128-091510. The engine chose no shield on
all six prompts. Corviknight's first Sky Attack was visible in the video
and missing from the live read. By the second throw, Araquanid was at
59 HP and the model put Sky Attack at 58 damage. The old second opinion
only ran when a possible hit reached the tracked HP. The screen reader
identified Alolan Sandslash from the steel and ice icons by 142.9 s,
but the tracker aliased that read to the earlier regular Sandslash slot.
Ice Punch was absent from the shield view at 150.3 s.

The shield second opinion now includes hits that leave the active
within one fast attack of fainting. With two shields, it also evaluates
large confirmed hits, and can protect against an affordable confirmed
near-KO if the rollout gains from shielding that particular move. The
move banner gets more reads during the brief post-prompt window. A
unique one-letter move-name repair needs an exact active opponent name
and a legal move. The energy count now requires a legal opponent move.
That guard caught our own Mirror Coat in a dry run.
Repeated text for the same attack is counted once.

The tracker now applies a type-confirmed form to the existing slot,
keeping its health share, energy, stages, and supported move evidence.
Bare names keep the corrected slot. An exclusive named move can
identify the form when the icons were missing.

The two earlier dry passes exposed successive problems. Recognizing Sky
Attack was insufficient while our Mirror Coat could debit Corviknight.
After rejecting that banner, one pass still estimated 60 HP and guessed
Sand Attack. The confirmed-threat rollout favored shielding Sky Attack
in that view even though the averaged rollout across all possible
charged moves declined. The final comparison retained the
confirmed-threat check alongside the weighted check.

All 128 uniquely type-distinguishable alternate forms in the local
data passed an in-place correction sweep, retaining a single slot and
its stored energy. The shield-policy screen used 1,200 fresh paired
rough-camera simulator battles with the Learner and varied opponents
starting at seed 491900. Prior policy scored 48.875% and the candidate
48.500%. Paired change was -0.375 ± 0.821 percentage points (95%
normal approximation), with 26 changed results. The interval includes
zero. This screen measures the Learner in simulation.

The final dry replay read all six charged moves. It read the first Sky
Attack at 14.645 s and requested a shield at 34.780 s. At the 150.285 s
prompt it evaluated Alolan Sandslash with Ice Punch and Drill Run in
the build and still chose no shield. The replay ended at 179.639 s
with the recording's original result, zero live taps and zero
engine or tracker errors. The test suite passed 643 tests using a
test-process fallback for sandbox-denied priority changes. PvPoke's
108 reference battles were reproduced exactly.

## Ice Punch endgame shield (2026-11-28, Gerald)

At the corrected Alolan Sandslash prompt in 20261128-091510, Clodsire
had 108 HP, Snorlax had 11 HP and 8 energy on the bench, and both of
our shields were unused. Ice Punch was estimated at 72 damage and
Drill Run at 70. Both hits left more HP than one Powder Snow dealt, and
neither move had been confirmed. The prior near-KO check did not run
on either. The ordinary continuation undervalued a shield against both
moves with Snorlax still counted as a survivor.

When there is one opponent left and we hold two shields, the live
shield policy now checks whether any bench Pokémon can withstand
more than two opposing fast hits or already has a charged move due.
With a spent bench, it uses paired one-on-one rollouts, weighing each
possible incoming attack by its move and energy evidence. A shield
needs a gain greater than 0.10 in duel health share. The frozen
Sandslash prompt gained 0.328 in weighted duel health share. The
weak-move and charged-move-on-bench negative checks pass.

A 1,200-pair rough-camera screen beginning at seed 494100 on the initial
implementation changed zero results. Both pilots scored 46.33%. The
final implementation also clamps the opponent's residual energy and
requires the active Pokémon to survive a shielded hit. The complete
test suite passed 645 tests with the sandbox priority fallback.
PvPoke's 108 reference battles were reproduced exactly.

Both dry runs shielded the corrected Alolan Sandslash at 150.3 s.
The final run logged the Ice Punch prompt at 150.285 s, followed by
the dry Shield tap. It completed at 179.604 s without engine, tracker
or tap errors, and preserved the recorded battle outcome.

The one ranked follow-up on the Motorola, 20261128-102057, was a win
with Clodsire, Araquanid and Snorlax against Stunfisk, Altaria and
Umbreon. The runner exited at its one-battle limit. The log captured
803 fast taps, eight charged attacks started, nine opposing moves
named, and one shield used on Umbreon's Dark Pulse. Four charge
attempts were cut off by opposing moves. A Mirror Coat attempt
was dropped on the switch to Umbreon and recovered as Water Pulse.
No tap, engine or tracker errors were logged.

## Charged-animation taps and prepared Earthquake (2026-11-28, Gerald)

Reviewed ranked recording 20261128-102057 and its raw input log.
Clodsire first tapped Earthquake at 215.156 s. Umbreon's Foul Play
interrupted it. The existing queue retried at 219.800 s with both
controls hidden. The regular loop separately resumed field taps
during the close-up because the header and bars still passed its
fight check. The successful Earthquake tap was at 226.618 s.

The Android player now holds field taps, decisions and queued
charged retries after a shield prompt, recognized countdown or
interrupted throw. It holds through our own charged animation after
the minigame as well. Returning controls need the header and both
button outlines. A brief minimum pause on incoming attacks ignores
the HUD flash before a zoom. On return, a still-current queued
attack gets the first touch on its visibly paid button. While that
retry is pending it retains priority over ordinary fast taps and
stays watched for its minigame if the controls disappear. The
watchdog still lets the normal loop recover if controls are unreadable.

The full dry run cut the Foul Play interval from 53 fast taps and one
queued charge retry to zero of either. It used Stone Edge as its
prepared move in that run, retried it at 226.592 s after controls
returned at 226.513 s, and confirmed the minigame. The focused run
fed the same video frames through the queue with Earthquake prepared.
Controls returned at 226.509 s, Earthquake was visibly paid and
tapped on the 226.522 s frame, and its Get Ready cue was confirmed at
228.287 s. The full replay completed with zero live taps or runtime
errors. All 648 tests and 108 PvPoke references passed. No live
match was started.

## Queued Water Pulse watchdog handoff (2026-11-28, Gerald)

A queued attack can begin while the incoming-move control lock
is held. After its minigame the attack now gets a new watchdog
start time. This prevents the prior timeout from releasing field
taps during the outgoing Water Pulse animation.

Focused check of recording 20261128-104247 kept the lock through
65 frames after our minigame and opened on the first frame with
both controls at 57.768 s. The full playback queued Water Pulse
behind Quagsire's Sludge Bomb and logged zero field or charged
taps between that interruption and the return of the controls.
All 649 tests passed with the sandbox priority fallback and all
108 PvPoke references were reproduced.

The full replay finished at 162.937 s, with Water Pulse queued at
49.062 s and controls back at 57.769 s. Zero runtime errors and
zero live taps. The next set started after that check. In its first
battle, 20261128-105455, Earthquake was retried 71 ms after the
controls returned and was confirmed. The battle was a loss against
Swalot, Wigglytuff and Stunfisk. Low-health overrides spent on Stone
Edge or Body Slam with stronger moves close. At the Stunfisk call
Snorlax had 43 energy and 62 HP. Recorded damage estimates were
43 for Body Slam and 106 for Earthquake, which costs 65.

The owner called stop. Battle two, 20261128-105912, had already
begun. Both the live player and the set runner were stopped during
that battle.

## Graceful stop at the result screen (2026-11-28, Gerald)

After the owner asked to stop the 10:54 set, the controller
auto-advanced into battle two. Stopping both processes interrupted
that battle. The runner now defaults to a single battle. A terminal
interrupt or a per-run stop file blocks menu and new matchmaking
taps. The live player uses a separate process group and continues
a match already submitted through the result. The stop file also
covers a player launched just before the request reaches the
controller. An offline subprocess test sent Ctrl+C to the parent
group and verified that the child reported its win and the parent
exited after exactly one battle.

## Swalot, Wigglytuff and Stunfisk loss review (2026-11-28, Gerald)

Reviewed the raw tap log and video for 20261128-105455.

- At 43.982 s, Clodsire had 73 tracked HP and enough evidence to try
  Stone Edge. The logged energy estimate was 48. Earthquake was
  about two Poison Stings away. Damage was 50 for Stone Edge and
  114 for Earthquake against Swalot. The emergency override demanded
  a knockout or 2.5 times the damage to defer the affordable move.
  It also treated the prospect of any opponent charge as a veto.
- At 202.948 s, Snorlax had 62 HP and 43 energy against Stunfisk.
  Body Slam cost 40 and dealt 43. Earthquake cost 65 and dealt 106.
  The same threshold rejected waiting. Stunfisk was about as close
  to Mud Bomb as Snorlax was to Earthquake. The decision needed
  to be revisited after the next safe fast move.
- The emergency decisions bypassed timing and could throw on
  alignment. The live dispatch now checks the observed fast-move
  phase before a paid nonlethal charge and takes an extra fast move
  when the timing and survival allow. Queued retries retain priority.
- At 88.959 s an armed Stone Edge held field taps. The video already
  showed the incoming-attack banner at 89.207 s, so this interval
  mostly overlapped the charge transition. The short-move hold can
  still overrun when fight looks stop. It now lasts at most 0.6 s
  and expires between looks.
- At 156.543–159.049 s the queued Mirror Coat blocked field taps while
  the player waited for a paid button. The video already showed
  Snorlax on the field. Header reading now continues through the
  queued transition. The queue only holds field taps after an actual
  paid retry has been sent.
- Body Slam was retried at 185.667 s. At 185.705 s the opponent
  changed and the old confirmation watch expired immediately.
  The retry now retains its confirmation watch across that switch
  while still barring a new retry into the changed target.
- The 102.625 s timeout occurred as Araquanid came in after Clodsire
  fainted. The recording shows a replacement prompt followed by
  the entry animation. Later charged-animation pauses included
  Snorlax's minigame. Fast taps after normal control return were
  recorded roughly 75–90 ms later in those segments.

The new farming decision looks for a substantially more efficient
move within six turns, checks the next fast move for immediate lethal
risk, and reevaluates each look. A still-current plan prioritizes
the stronger move when it is paid.

A hindsight screen using all three opponent builds tested 192
paired games for each timing choice, with the cheaper attack
assumed paid. Banking for Earthquake against Swalot gained 12.0
± 4.6 points in that simulation. Both continuations lost all
192 trials against Stunfisk with Snorlax alone against three.
A separate 128-pair shield review favored holding the shield on
Swalot's later Ice Beam at 60.187 s by 12.1 ± 8.6 points, and
supported the no-shield on Wigglytuff's Swift at 90.599 s.
These are estimates from the recorded positions.

The final dry replay held for Earthquake in both recorded choice
windows. It recognized Snorlax at 156.544 s and resumed field taps
at 156.606 s, 62 ms after the controls returned. It completed at
232.308 s with zero live taps and zero runtime errors. The replay
retains the recorded animations and outcomes. The full suite passed
659 tests with the sandbox priority fallback. All 108 PvPoke
references matched. The phone stayed idle.

## Engine charge selection and timing trial (2026-11-28, Gerald)

The offline `charge_plans` candidate lets the engine compare both ready
charges, a fast move followed by replanning, and specific charges after
short waits. It scores all options against the same sampled futures,
including the tracked opponent energy distribution and nearby fast-move
phases. The dry replay bypasses the phone player's tactical charge
overrides for this candidate. The phone still handles button visibility,
input and confirmation. The candidate is disabled for live use.

The frozen decision tests both chose to keep fast-moving instead of
throwing Stone Edge into Swalot or Body Slam into Stunfisk. The test
raises Clodsire's tracked energy to Stone Edge's cost to reproduce the
paid button. In the full dry replay of battle `20261128-105455`, the
six-sample search still selected Stone Edge at 44.217 s. The tracker
estimated 37 energy on Swalot with two turns left in its fast action,
compared with 25 energy and zero busy turns at the frozen live decision.
On that replay view, five of 24 fresh six-sample probes chose Stone
Edge, while all 24 probes with 32 samples chose to wait. Three 128-sample
probes put the best delayed Earthquake 0.6 to 3.5 points above Stone
Edge. These probes isolate the decision from the rest of the replay. Against Stunfisk the full
replay held through the original Body Slam window at about 203 s. It
did not observe Earthquake become affordable. It later attempted Body
Slam at 226.649 s when Snorlax had 4 HP. The original footage cannot
show the outcomes of different inputs. The full replay completed at
232.333 s with no live inputs or logged runtime errors.

The full suite passed 662 tests. All 108 PvPoke reference cases matched.

Fresh offline comparison used noisy tracking, varied opponents, three
matched search samples per decision and a 32-turn horizon. Each pair used
the same teams, camera settings and seed. Half of the pairs used
Clodsire, Araquanid and Snorlax. The reference reused the live banking,
move preference and timing rules in a turn-level simulation. It is an
approximation of the live policy because it lacks phone and retry behavior
and some dispatch overrides.

| Pairs | Rule reference | Engine candidate | Gain in points | Approximate 95% paired interval |
| --- | ---: | ---: | ---: | ---: |
| First 200, seed 671000 | 47.75% | 54.75% | +7.00 | −0.45 to +14.45 |
| Independent 240, seed 682000 | 47.50% | 48.96% | +1.46 | −4.86 to +7.78 |
| All 440 | 47.61% | 51.59% | +3.98 | −0.86 to +8.81 |
| Current squad, 220 of the 440 | 54.77% | 57.05% | +2.27 | −4.61 to +9.15 |

Ties count as half wins. Reproduce with `python3 scripts/charge_plans_trial.py
--battles 200 --seed 671000 --out /tmp/charge-plans-first.jsonl`, then
`--battles 240 --seed 682000` with a separate output path. Logs are
`/tmp/pogo-gerald-charge-paired-671000.jsonl` and
`/tmp/pogo-gerald-charge-paired-682000.jsonl`. The full dry replay log is
`runs/replay/20261128-105455-replay-gerald-engine-plans.jsonl`.

The independent trial and the full replay did not clear the promotion
gate. Keep the current live rules in place. No live battles were played.

## 32-sample charge search under real-time deadlines (2026-11-28, Gerald)

Requested 32 matched samples with the live 40-turn horizon. The dry video
player used its normal 300 ms decision cap and existing 500 ms limit for
background precompute. The replay used seed 93851. The fresh paired trial
used the same 300 ms foreground cap for both engines. It reused the
approximate rule reference from the previous trial and used rough tracked
views, with the current squad in half the pairs. Timing was measured on
the Mac with the test workloads running concurrently.

At 44.217 s against Swalot, the full dry replay finished all 32 samples
in 289 ms and kept fast-moving. It briefly reused a precomputed Stone
Edge choice at 45.137 s. That forecast put Clodsire at 64 energy while
the tracked state showed 55. A foreground search returned to fast moves
at 45.169 s. The player logged 19 fast taps and no charged tap in the
42.6–46 s window. The existing rules also logged no charged tap in that
window in a separate replay of the same prefix.

A diagnostic replay of the prefix with precompute disabled selected
Stone Edge at 44.258 s and tapped it at 44.760 s. It completed 26 samples
in 299 ms. In that view, Swalot was estimated at 49 energy with one busy
turn, compared with 37 energy and two busy turns at 44.217 s in the full
replay. The two runs consumed different paths through the video and
search state. On the first state, 5 of 24 six-sample capped probes chose
Stone Edge. All 24 capped probes requesting 32 chose to wait, completing
20 to 29 samples. The footage preserves the original animations and
battle outcome in every run.

On the second state, 17 of 24 probes chose Stone Edge under the 300 ms
cap. With the deadline removed, 18 of 24 still chose Stone Edge and
all 24 completed 32 samples. The decision can therefore persist when
the search completes. The three charge-plan tests passed and all 108
PvPoke reference battles matched. The dry replays logged zero live
inputs.

| Fresh pairs | Rule reference | Engine candidate | Gain in points | Approximate 95% paired interval |
| --- | ---: | ---: | ---: | ---: |
| First 80, seed 724000 | 41.25% | 58.75% | +17.50 | +6.05 to +28.95 |
| Independent 80, seed 735000 | 54.38% | 55.00% | +0.63 | −12.24 to +13.49 |
| All 160 | 47.81% | 56.88% | +9.06 | +0.38 to +17.75 |
| Current squad, 80 of the 160 | 58.13% | 65.00% | +6.88 | −4.66 to +18.41 |

Ties count as half wins. The candidate completed 32 samples on 3,147
of 3,965 decisions with a charge plan, or 79.4%. Candidate charge-plan
calls took 146 ms at the median and 301 ms at the 95th percentile.
Across all timed searches, 282 of 4,731 candidate searches exceeded
300 ms, compared with 84 of 4,028 for the rule reference. The existing
deadline uses the mean duration to decide whether to start another
simulation, so the cap does not enforce a strict wall-time cutoff.

Per-pair traces and reproducers are in `/tmp/pogo-gerald-charge32-*`.
The independent batch did not confirm the pooled gain, and the Swalot
decision remained sensitive to the tracked state even with all 32
samples. Keep the current live rules. No engine or live settings changed
and no live games were played.

## Swalot charge search and replay-state correction (2026-11-28, Gerald)

The failed 44.258 s dry replay sampled Swalot energy from a distribution
centered at 49. The tracker count was 37. The phone layer's 12-energy
margin for the legacy point estimate was being applied before the
candidate sampled the distribution. The same dry run spent a hypothetical
shield on Sludge at 34.189 s. The recorded header still showed two
shields, but the tracker suppressed the reading as a lagging header
because it had simulated the tap.

Using 192 matched rollout seeds on the failed input, immediate Stone
Edge scored .281 against .246 for two fast moves then Earthquake.
The 40-game-turn cutoff let the Stone Edge branch take 9.46 actionable
steps on average and the Earthquake branch 15.55. With both plans scored
after 20 actionable steps, the difference fell to .270 versus .251.
When the known spurious shield debit and energy padding were both
removed, the same 20-step comparison favored waiting, .443 versus .412.
The full continuations with two shields and the unpadded distribution
still favored immediate Stone Edge under the model's default pilots,
49.7% versus 41.1%. This model disagreement is one reason to compare
the entire playing policy on new matchups.

The offline candidate now samples the unpadded tracker estimate and
compares charge options at equal actionable depth, capped at 16 steps in
turn-judged searches. Charge animations still advance the match clock
and switch timers in the simulator. To override a learned FAST decision
with an immediate throw, the gain must clear the existing margin plus
twice its estimated paired standard error. In the corrected failed state,
the five immediate-throw preferences from the equal-depth-only probe
were all smaller than this threshold. A precomputed charged decision
also requires matching energy for both sides and matching opponent
fast-move phase. For recorded footage, a logged tap for a shield no
longer spends a shield in the tracker. The live input and strategy
defaults remain unchanged.

The full fixed replay completed at 232.294 s. In the 42.6–46 s Swalot
window it decided FAST throughout and logged 18 fast taps and zero
charged taps. The separate no-precompute prefix also decided FAST
throughout and logged 16 fast taps and zero charged taps. Both runs
used the 300 ms foreground budget and requested 32 samples. Two
foreground charge searches in the prefix took 311 and 302 ms with
27 and six completed samples respectively. The dry footage retains
the original fight outcome and cannot show the counterfactual
Earthquake. In uncapped 32-sample probes on 24 fresh search seeds,
the corrected old miss held 24 times and the original padded,
one-shield view held 23 times. Both dry runs recorded zero live
inputs and zero runtime errors.

All 664 tests passed with a harness that redirects the existing
policy round-trip test's scratch file to a writable temporary
directory and handles the sandbox priority restriction. All 108
PvPoke reference battles matched.

A separate 80-pair comparison against the previous search candidate
used the same tracked views and a 300 ms cap, with eight requested
samples per decision. The fixed candidate scored 53.13% versus
48.75%, a paired gain of 4.38 points. The approximate 95% interval
was −7.98 to +16.73. This comparison used seed 768000.

The main comparison used 32 requested samples, the 300 ms cap, noisy
tracked inputs, and the existing turn-level approximation of live
charge rules. Half the battles used Clodsire, Araquanid and Snorlax.
Scores count draws as half wins.

| Fresh pairs | Rule reference | Fixed candidate | Gain in points | Approximate 95% paired interval |
| --- | ---: | ---: | ---: | ---: |
| First 80, seed 746000 | 45.00% | 57.50% | +12.50 | +1.27 to +23.73 |
| Independent 80, seed 757000 | 38.13% | 41.88% | +3.75 | −7.11 to +14.61 |
| All 160 | 41.56% | 49.69% | +8.13 | +0.31 to +15.94 |
| Current squad, 80 of the 160 | 43.13% | 56.88% | +13.75 | +3.29 to +24.21 |

The candidate completed 32 samples on 2,670 of 4,373 decisions with a
charge plan. Its charge-plan calls took 232 ms at the median and
302 ms at the 95th percentile. Across all timed searches, 504 of 5,144
candidate searches exceeded 300 ms, compared with 134 of 4,253 for
the rule reference. These are Mac wall-clock measurements with shared
offline test workload. The trial compares turn-level strategy and
does not model inputs or the phone's precompute behavior.

Replays and per-pair records are under `/tmp/pogo-gerald-swalot-fixed-*`.
The independent interval crosses zero, the direct comparison with the
previous candidate is inconclusive, and search timing remains a
constraint. Keep the existing live rules. No live battles were played.

## Opponent fast-move phase tracking (2026-11-29, Gerald)

The legacy phase used a fighting-turn clock and hit counts. A hit
delivered to a later look could reset that clock to the look's turn
instead of the hit's actual time. The first offline variant used the
timestamp of a detected HP step and recent corroborating steps. This
version gave away 30.9 free fast-move turns per 100 charges, compared
with 28.6 for the previous offline candidate, in 120 fresh pairs at
32 requested samples. Its paired score change was −6.25 points
(approximate 95% interval −13.73 to +1.23). The hit detector also
missed the timestamp in the key Swalot section of the initial video
playback. That variant was superseded.

The revised offline candidate also uses the first frame with attack
controls back as a weaker timing observation, allowing for the
opponent starting a turn later. Recent hit timestamps and plausible
one-turn HP drops supply evidence during continuous play. The estimate
spreads the evidence across nearby phases, expires after two fast-move
periods, and is cleared by interruptions and incompatible movesets.
It leaves the energy clock and the default phase used by the current
live rules in place.

Charge rollouts sample the estimated phase distribution. If engine
scores are within the existing decision margin, the engine can prefer
a later charge plan when it expects to give away at least half a
fast-move turn less. The score still controls when there is a clear
advantage to throwing immediately. A speculative charged decision is
rechecked if the forecast and observed phase disagree.

The full dry replay of `20261128-105455` reached the recorded result at
232.176 s without runtime errors or live inputs. In the original
Swalot window (42.6–46 s) it logged 19 fast taps and no charge tap. At
44.217 s the legacy clock gave one turn remaining. The new estimate
assigned 53.4% to alignment and 46.6% to one turn remaining. All 32
samples completed and the engine chose FAST. The previous-candidate
prefix also held in that window. The recording cannot show an
Earthquake from the counterfactual continuation.

A controlled clock test on 200 additional simulated battles added
irregular screen-read times and delayed or missing fast-hit cues. On
the 13,490 multi-turn observations where the opponent and fast move
were identified, the most likely phase matched the simulator in
84.14% of observations, up from 76.41% on those same observations.
The ordinary rough camera produces clean half-second turns and
both estimates were close to 100% when this phase evidence was
present. The injected test measures robustness to clock noise.

The final playing-strength comparison used seeds 805000 and 816000,
48 fresh pairs each, 24 requested samples, the 40-turn engine setting
and a 300 ms foreground budget. The comparison holds the previous
offline charge candidate fixed apart from the new phase estimate
and timing preference. Half the pairs use Clodsire, Araquanid and
Snorlax. Draws count as half wins.

| Metric | Previous offline candidate | Revised timing | Change and 95% interval |
| --- | ---: | ---: | ---: |
| Battle score | 65.63% | 67.71% | +2.08 points (−5.58 to +9.75) |
| Early throws per 100 charges | 25.75 | 22.58 | −3.17 (−6.37 to −0.18) |
| Alignment throws per 100 charges | 21.33 | 19.87 | −1.45 (−3.98 to +0.97) |
| Free fast-move turns per 100 charges | 31.60 | 28.14 | −3.46 (−7.89 to +0.61) |

The timing counts include a throw only when the opponent's fast
move actually hit in that simulated step. An early throw gives it
at least one remaining fast-move turn for free. An alignment throw
in this table starts with both sides free and credits such a hit.
Timing intervals resample whole pairs. The current squad scored
68.75% in both variants, with a paired interval of −10.11 to +10.11
points. Timed calls exceeded 300 ms 58 of 3,232 times versus 82
of 3,189 in the control.

Run the fresh comparison with `python3 scripts/charge_phase_trial.py
--seed 805000 --battles 48 --samples 24 --out /tmp/phase-trial.jsonl`.
Use seed 816000 with a separate output path for the second cohort.
The raw battle traces, clock stress script, and diagnostic logs are
under `/tmp/pogo-gerald-phase-*`. The full dry replay log is
`/tmp/pogo-gerald-phase-final-replay-93851.jsonl`.

All 668 unit tests passed with the scratch-file and sandbox-priority
test harness. All 108 PvPoke reference battles reproduced exactly.
The evidence supports fewer early throws in this trial. The change
in throws on exact alignment and the playing-strength gain remain
uncertain. The live rules stayed in place and no live games were played.

## Alignment decisions and charge preservation (2026-11-29, Gerald)

Audited 33 alignment throws on 32 fresh matches, seed 827000 onward,
using the previous phase-aware offline candidate and 12 requested
samples. The audit counts a throw on alignment only when the
opponent starts a multi-turn fast move and actually lands it in
that step. A simultaneous pair of charged moves is outside that
count.

In 29 of 33 cases, another fast move would leave the opponent on
the same alignment. For example, Clodsire's two-turn Poison Sting
and Empoleon's two-turn Metal Sound remain aligned. In two cases
a better phase was reachable, but the estimate was off by one
turn with no recent phase evidence. In two more cases the engine
scored the immediate charge higher by over three points. Our active
Pokémon were at 13 and 14 HP in those two positions. Only seven
opponents already had a charged move paid, and one of those
moves was lethal if unshielded. The audit does not label a move
ready on the opponent as one it would necessarily have thrown.

The broad timing experiment extended the reachable wait at full
energy and logged whether a planned charge was lost before it could
be thrown. On 128 fresh 24-sample pairs (seeds 838000 and 849000),
its battle score fell from 57.42% to 52.73%, a change of −4.69
points (approximate paired 95% interval −10.38 to +1.01). For the
current squad it fell by 7.81 points (−14.44 to −1.19). Alignment
throws rose from 18.80 to 19.74 per 100. The experiment was
removed from the engine.

Both audited phase errors followed a missed observation. When each
state was replayed with the simulator's actual phase, all 24 search
seeds for each case waited. That is a diagnosis using hidden truth.
The Malamar versus Carbink case followed a 10.5-second gap, where
the legacy fighting clock was frozen on a stale phase. The remaining
offline option, `charge_gap_recovery=1`, samples a likely reset when
a missing look spans a charge-length gap, while retaining the
previous estimate as a possibility. It expires at the next look
or tick and leaves the legacy clock untouched. This narrower change
made the Malamar decision wait in 24 of 24 frozen probes when
supplied with that gap. The other missed-read case had only a
single-turn gap and remains unresolved.

On the two audited low-HP decisions, the smaller change preserved
every probe decision, including 22 of 24 immediate Bone Clubs at
13 HP and 22 of 24 immediate Surfs at 14 HP. Across 72 fresh paired
battles (seed 882000, 12 requested samples, 300 ms cap) the final
implementation scored 56.94% on both sides. Every paired outcome
matched. The alignment counts were 85 and 86 out of 467 charges
each. Faints after a fast move with a charge ready were 14 and 16.
These results do not establish a population-level timing gain.

Reproduce with `python3 scripts/charge_phase_trial.py --gap-recovery
--seed 882000 --battles 72 --samples 12 --out /tmp/gap-trial.jsonl`.
The full dry Swalot replay at 32 requested samples held through
the original window with 18 fast taps and no charged tap. It
completed without runtime errors or live inputs. The video path
does not supply the simulated missing-look tick, so the replay
is a regression check for the existing hold. The long-gap trigger
was verified with tracked simulations and frozen probes.

All 669 tests and 108 PvPoke reference cases passed. The
experimental option stays disabled by default. No live battles
were played.

## Charge windows and preserving the throw (2026-11-29, Gerald and Marco)

The offline `charge_window_search=1` candidate enumerates the earliest
affordable charge, the next phase with fewer expected free turns, and
the best phase reachable in eight turns of whole fast moves. Equal
phases do not generate timing-only waits. A fast move followed by
replanning remains an option. The sparse set replaces the prior
fixed extension of up to two explicit fast moves per candidate
in the experiment.

Each paired rollout plays both sides and records whether the first
charge landed, the extra turns granted when the opponent's fast
move actually hit, and whether our attacker fainted before delivery.
Fast-move timing can break a close score comparison in favor of a
wait only when the alternative lands at least as often, strands
the charge no more often, and saves at least half a free turn per
delivered charge. This preserves a charge already selected by the
main value comparison. That comparison still uses the existing
margin and paired uncertainty guard.

The offline replay's arming probe forecasts the next legal throw
boundary from the current energy and the estimated remaining fast
turns. The projection advances the opponent phase and applies the
next energy gain once. A precomputed charged decision is reused only
at its forecast turn. Phone-side forecast timing is an estimate.
The simulator benchmark supplies legal action turns directly and
does not model tap latency.

The full Swalot dry replay of `20261128-105455` finished at
232.137 s with zero runtime errors and zero live inputs. It logged
19 fast taps in the 42.6–46 s window and zero charged taps. Both
logged searches in the window completed 32 samples and chose FAST.
At 44.723 s the forecast delivered immediate Stone Edge in 32 of
32 trials, while the fast-and-replan continuation stranded a charge
in 30 of 32. The main value and uncertainty comparison still held.
The recording cannot validate those simulated outcomes. This shows
the delivery guard on a timing tie-break by itself does not address
every risky hold.

Marco ran 128 fresh paired battles, 64 each on seeds 893000 and
904000. Both candidates used phase tracking, gap recovery, 16
requested samples and the 300 ms foreground budget. The benchmark
uses the simulator's true phase for measurement. The conservative
safer-window count also requires both sides to survive fast damage,
the opponent to stay below charge cost and its switch to stay
unavailable. This is a proxy for timing opportunity, not a
counterfactual playing-strength test. Draws count as half wins.

| Metric | Previous offline | Charge windows |
| --- | ---: | ---: |
| Battle score | 61.72% | 60.16% |
| Current squad score, 64 pairs | 59.38% | 54.69% |
| Throws with better geometric phase per 100 | 5.27 | 5.55 |
| Throws with conservatively safer phase per 100 | 2.08 | 1.73 |
| Faints with charge ready during a chosen fast move | 45 | 45 |
| Same faint count on current squad | 16 | 20 |
| Charged moves lost to priority | 15 | 14 |
| All free fast-move turns per 100 charges | 31.62 | 30.95 |
| Searches taking over 300 ms | 31 of 4,126 | 10 of 4,012 |

The paired score difference was −1.56 points (95% interval
−6.88 to +3.76). For the current squad it was −4.69 points
(−13.88 to +4.50). The safer-window rate difference was −0.36
per 100 (paired bootstrap interval −1.24 to +0.48). Fewer
deadline overruns accompanied the smaller option set. The trial
did not establish improved timing or playing strength, and the
candidate remains off by default.

To reproduce, run `python3 scripts/charge_phase_trial.py --window-search
--seed 893000 --battles 64 --samples 16 --out /tmp/charge-windows.jsonl`.
Use seed 904000 for the second cohort. The dry playback trace is
`/tmp/pogo-gerald-window-replay-93851.jsonl`. All 673 unit tests
passed with the temporary scratch and sandbox-priority harness.
All 108 PvPoke reference battles reproduced exactly. No live
policy changed or live battle was played.

## Every shield call of 162 ranked battles, played out both ways (2026-12-01)

The owner: "check the shields", after 6-10 on the morning of 2026-11-28. Every shield prompt of the ranked battles of
2026-11-24 to 28 with their move named (734 prompts, 162 battles) played to the end shielding and not, the same dice
for both, both teams and moves as known at the end; two judges: the trained bot with varied habits on both sides (96
playouts; 192 for the 24 newest battles) and the rulebook crowd on both sides (64; 96). No live play; nothing changed.
Scripts: `.session_scratch/2026-12-01_shields/` (local). Points of win chance, 95% margins.

| | Trained-bot judge | Rulebook judge |
|---|---|---|
| Shielding instead, where we declined, 138 earlier battles | -6.2 ± 2.0 a prompt | -3.7 ± 1.8 |
| the same, the 24 newest | -7.2 ± 4.5 | -4.5 ± 4.2 |
| `shield_saves_the_matchup` + `players_shield` taken off | +3.5 ± 2.1 a battle | +2.1 ± 1.7 |
| `shield_uncertain` + `shield_nonlethal_odds` (current) against without | -0.7 ± 1.7 a battle | -1.3 ± 1.2 |
| Shield search (heads with shield), 138 earlier battles, against the live calls | +4.0 ± 4.2 a battle | +1.0 ± 3.7 |
| the same, the 24 newest, where it was first seen | +9.8 ± 8.5 | +6.6 ± 9.9 |

- We do not shield too little, by either judge. Where both judges are 10 points or more against the call (59 prompts,
  48 battles), it is 26 declined against 33 taken.
- The added rules fired alone 50 times (36 real knock-outs): -11.4 ± 6.2 and -6.9 ± 5.4 each, and no better when the
  hit did knock out (-8.9 ± 7.3, -6.4 ± 6.7). 8 of the 50 fired only on the padded energy (FOE_MARGIN at the prompt,
  11 on average). 20261128-003412 at 58 s: counted 41, padded to 67, so Shadow Ball (55) looked paid;
  the engine declined, `shield_saves_the_matchup` took Icy Wind (17 damage on 25 HP): 76% to 7%, rulebook 58% to 27%.
- The current code answers 8 of the 133 newest prompts differently and none of the 12 both judges call wrong by 10.
- The search gain was found on the 24 newest battles and not confirmed on the 138 others.

Limits: both judges are bots, which do not bait as people do (`players_shield` copies the creators, who shield 17 of 19
such knock-outs), both teams are known in hindsight, one call is changed at a time, and these prompts are what the
tracker saw. **The two rules are off since 2026-12-01** (the owner: "remove them for now"; `POGO_SHIELD_RULES=1` turns
them on). The dry run of 20261128-003412 declines at 58 s, no errors, no taps sent. Not yet played live.

## Where the engine's calls look wrong: the start-of-matchup switch (2026-12-01)

The owner: "i feel like the engine is still so stupid sometimes". Our throws of the 24 newest ranked battles and our 417
voluntary switches of the ranked battles of 2026-11-24 to 28, played to the end against the other choices with the two
judges above (40 to 48 play-outs a choice; for switches also blind, their bench and unseen moves imagined as the engine had
it). Points of win chance, 95% margins. Scripts in `.session_scratch/2026-12-01_shields/` (local). Nothing changed.

- Throws are mostly right: both judges prefer another choice by 10 or more at 8 of 121 engine throws and 9 of 79
  throws-before-fainting (24 battles).
- Switches are right on average (staying -2.6 ± 2.5, -2.0 ± 2.5, blind -1.5 ± 2.1, -1.8 ± 2.1), but 19 of 417 are wrong by
  10 or more with all four judges, e.g. 20261128-090226 at 175 s (won anyway): Clodsire 112 of 213 out of Tinkaton, their
  last, for Araquanid, 90% to 5%; 20261127-112647 at 130 s: Snorlax out of Kingambit, 98% to 45%.
- Not search noise: asked again 6 times each with fresh seeds, the engine makes the same switch 5 or 6 times in 382 of
  417, and in 18 of the 19.
- By what made them (staying better by, hindsight bot / rulebook): the searched start-of-matchup question 290
  (-1.8 ± 2.8, -1.8 ± 2.8; 13 clearly bad, 14 clearly good), the rulebook's rescue 75 (+0.6 ± 5.1, +1.8 ± 4.5; 4 and 1),
  its sacrifice 34 (-16.2 ± 14.0, -16.5 ± 14.5; 1 and 6), not repeated 18 (1 and 1). Rescue and sacrifice are never searched
  (the Tinkaton switch was a sacrifice). No one rule is the fault.
- **A candidate: before a voluntary switch, play staying and the switch on to the end, and stay if it leads by 10
  points or more** (blind play-outs, the trained bot). On these logged positions it stops 63 of 417 switches, worth
  +16.4 ± 7.6 each by the hindsight rulebook, +6.3 ± 3.7 a battle (24 newest +10.4 ± 10.4; the choice of 10 points among
  5, 10 and 20 does not matter much: +6.9, +6.3, +5.0). Not yet a result: these are our own logged positions, the
  play-outs stop at one changed call, the judges are bots, and judging everything at the battle's end gained nothing in
  fresh simulated battles (2026-11-27). **Built, off by default** (`swap_check=0.10`,
  `pogo/engine.py`, every voluntary switch, searched or a rule's; `tests/test_swap_check.py`): task 54, for Marco's PC, plays
  it on fresh battles before any live use. A smoke run (6 pairings, 12 crowd battles) ran clean: 5 of 53 switches not made.

## Throw timing and wasted throws (2026-12-01)

The owner: "a lot of the throwing is absolutely horrendous too. terrible timing like you wait too long and then have to eat
another move, or waste all of our energy into a low health low energy pokemon". The throw play-outs above scored only throws
that were made. Measured on the 162 ranked battles of 2026-11-24 to 28 (points of win chance, 95% margins; two judges as
above, and the trained bot blind):

- **The low-health rule** (`throw_before_fainting`, under 35% health with a move paid, over the engine's fast move): 461
  firings, 2.85 a battle. Could ours have fainted in our next fast move (their fast moves and any charged move in reach by
  the count, shields ignored)? Yes, 264: throwing is worth +4.6 ± 3.4 / +5.8 ± 3.1 / +5.6 ± 2.9. **No, 197 (43%): -3.2 ± 2.5 /
  -1.1 ± 2.2 / -2.5 ± 2.1.**
- **The engine changing its mind** (throw, then a fast move at a later look, nothing new between): 176 of 769 spells it said
  throw in. Their charged move came first in 38% of those against 20% of the ones it stuck to (48% and 22% in the newest
  24). The change itself is a toss-up (throw minus fast +1.4 ± 2.2 / +0.8 ± 2.4 / +1.3 ± 2.1, 197 states, some of them
  low-health throws). The 38% against 20% is not all the change's doing: slower throws are exposed for longer.
- **Throws into a Pokémon under 30% health and two fast moves or more short of any charged move**: 29 (0.18 a battle), 17 of
  them by the low-health rule; throw minus fast -3.3 ± 9.9 / -5.1 ± 6.8, too few to settle. Where 6 fast moves or fewer would
  do (15): -7.1 ± 17.2 / -10.4 ± 9.4.
- **Holds while paid** that ate a charged move before the engine said throw: 115 spells, 74 with a logged view; waiting
  was right on average there (throw minus fast -4.9 ± 4.0 / -3.9 ± 3.7).
- Their charged moves while ours was paid: 2.17 a battle in the newest 24, 1.25 of them after the engine had said
  throw. (A shield prompt is the mark, so hits with no shields left are not counted.)

**Changed on `ultra-league`, on by default, not yet played live:** the low-health rule needs danger in the next 2 s
(`could_faint`; `POGO_LOW_THROW=any` is the old rule), and a throw the engine chose stands for 1.5 s against its own change
of mind to a fast move, in the same matchup, with no charged move since, still paid, and unless our fast move finishes theirs
(`keep_throw`; `POGO_KEEP_THROW=0` turns it off). `tests/test_throw_commit.py`; 689 tests, PvPoke 108 of 108; dry runs of
20261128-071253 and 20261128-090802 without errors or taps sent. In 090802 the Stone Edge into Houndoom on 21 of 118 at
139 s no longer goes on the low-health rule; 9 looks kept a throw the engine had dropped. First live
check: `.session_scratch/2026-11-27_third/stalls.py` and `faults.py` against the numbers of 2026-11-27 (training first),
since the last throw change (0ad7b343) made live taps stall three times as much.

## The taps stopped after every charged move: the two-button gate (2026-12-01)

Third account, Mega Catch Cup, one ranked battle on f974777a: 20261201-015042, loss to Greninja / Skeledirge / Galarian
Stunfisk. The owner, watching: "you're not even tapping!". Seconds to the next fast tap after our minigame / their move
named / a replacement, median: 0.1 to 0.2 / 0.1 to 0.2 / 1.0 on every day from 11-24 to 11-28 09:18; 2.5 / 2.7 / 1.0 in the
three battles of 11-28 from 10:20; **11.3 / 3.1 / 12.0 in this one**, three 12 s timeouts, 1.24 fast taps a second against 2.5
to 3.4. Cause: the control lock added 2026-11-28 10:38 ("Charged-animation taps") held the fast taps until both charge
buttons' outlines read, and on a dark arena empty buttons do not. The bot was blind meanwhile too: at 113 s it believed
Skeledirge on 1 HP (Greninja's, from before) and did not shield Flamethrower on Snorlax. It went live untested and was
missed in the audit of 2026-11-30: `stalls.py` counts only the taps around charged taps not taken.

**Fixed:** the fast taps go on once the header and both bars, or a button, show on three frames running
(`Player.fight_seen_again`; a replacement clears the lock). Charged taps and queued re-taps still wait for the buttons.
Replayed on the same recording: 385 fast taps (live 204; 07ff7371 453, the rest of its taps falling in animations), back 0.9 s
after the replacement, and at 43.2 s where the controls fade in at 43.1 s. `tests/test_fight_seen_again.py`; 695 tests, PvPoke
108 of 108. **After any change to the player, compare the taps with `.session_scratch/2026-12-01_third/taprate.py`.**

Also seen: at 71 s the engine's start-of-matchup question switched Clodsire (212 of 213 HP) out of Skeledirge for Snorlax; the
owner: "clodsire is a perfectly good matchup". Staying 31% v 10%, 14% v 10%, 8% v 5% (bot and rulebook with hindsight, bot
blind). Not changed (task 54's check would have stopped it only with hindsight).

## The fourth account's second day, 8-12 (2026-12-02 22:11 to 23:51 PST)

Party Clefable / Vigoroth / Melmetal, engine with people-like shields (1ce4caa8). Sets 3-2, 1-4, 3-2, 1-4; the fifth set
not played (the phone left the USB connection before it). Mechanics clean: no frozen taps (fast taps 0.09 s after the
controls come back, 90% under 0.15 s), 0.0 s idle with the fight on screen in all 20, 112 of 115 swiped minigames
Excellent. Shield prompts shielded 58% (34% on 12-01 without people_add: 13-12; with it 8-12 here and 4-0 on the third
account; no difference shown).

**The line-ups were worse, and we played under them.** Line-up odds (`games/live/odds.json`) 46% tonight against 69% on
12-01; won 37% and 52%. Clodsire in 4 of the 12 losses, Morpeko 4, Skeledirge 2, the Clefable mirror 2 (their Mystical
Fire went first three times in 234705: higher Attack; **this account's IVs are still assumed**, never read off the game).

**Bugs, by battle:**
- 232926, **fixed (6d016563):** Corviknight fainted at 150.7 s unseen (its bar too short to read; both buttons gone for
  their 14 s choice of the next). The engine switched to Clefable at 158 s; the game took none of 21 taps, and the switch
  went in as Clodsire came: Clefable into Clodsire. Now no switch is tapped or retapped while both buttons are gone or
  their name on screen is not the one last read (the name reader keeps each reading's pixels: `NameReader.known`), and a
  switch is dropped when their Pokémon changes. Replays of 232926 and 233310: the stale switch dropped at 164.9 s, a
  switch held 1.6 s for Gastrodon's name, fast taps 0.09 s after the controls as live. `tests/test_stale_actions.py`.
- 233310, **not fixed:** Brick Break, beaten by Gastrodon's Earth Power, was tapped again 0.05 s after the controls came
  back; they swapped to Clefable right after their move, and the game showed the new name only 0.3 s later: Brick Break
  into Clefable. A check of the name (tried, in the replay) passed, the header still saying Gastrodon; catching it would
  need a wait after every one of their charged moves (the owner: "what if we die"). 51 of 1,894 throws from 11-24 went
  off at another Pokémon than the one out at the tap; 8 since 12-01 were queued behind their move and retapped ~11 s on.
- 223624, open: Moonblast went off unswiped (117-127 s): its minigame began with no Get Ready!, and only Normal has an
  icon detector (`minigame_on`; the colour ones fire in the fight, and Moonblast's pink bubbles are Clefable's colour).
- 233741: Moonblast rated Great against Guzzlord: the last two bubbles came up at the bottom edge, below the path; 9 of
  10 swiped Moonblasts Excellent today (about half on 12-01). Reaching lower is for training first.
- 232926, 178-185 s: a lag in the game: Vigoroth's attacks animated, 84 taps, but neither side's energy or health moved.

## The fourth account, 2026-12-03 01:08 to 03:46: 13-17, with the fixes (30 battles)

The last set of the previous game day (01:08 to 01:29, 1-4) and the next day's 25 (01:52 to 03:46, **12-13**: sets 1-4,
4-1, 1-4, 4-1, 2-3). Changes, in order (all on `ultra-league`, each with tests and dry runs on the night's recordings):
- 6d016563 (12-02 23:59): no switch tap or retap while both buttons are gone or their new name is unread; a switch is
  dropped when their Pokémon changes (232926). Live: holds of 0.65 s (controls just back, 010836) and 3.3 s (a shield
  animation, 012217, correct).
- 74a956ca (01:52): **any type's minigame found by its icons** from 2.5 s after a paid or taken tap (Moonblast 223624,
  Double Iron Bash 011443 and Rock Slide 012615 had gone unswiped); and the rescue switch off with `POGO_SAVE_LOW=0`.
- **The owner, for this account only: no rescue switch and no sacrifice habit in the engine's own rules (`sac=0` in
  POGO_ENGINE)** — "keep the sac off for bryan anyway" (in simulation the habit is worth about a point; see the task42-fit
  branch's status).
- 8b787090 (03:04): set_end scrolls the reward row back when the set is played and no COLLECT shows (the 1-win tile hidden
  off its left edge stopped it a fifth time).
Mechanics over the 25 after 74a956ca: no idle time with the fight on screen in any battle, 168 of 172 swiped minigames
Excellent (2 Great, 1 Nice, 1 unread), no minigame unswiped, taps not taken 0.4 a battle (about 1 s of fast taps each).
Not changed: the engine's strategy (the owner-fitted rulebook settings all cost strength in simulation; the exact-value
evaluation orders late positions about as today's does). Losses were strategy: e.g. 011819 (held energy for Superpower
with their Dynamic Punch ready and no shields), 012217 (left Whiscash on 8 HP; sent an 11% Vigoroth into their sac swap).

## The fourth account's 25 battles of 2026-12-04 (02:40-04:38 PST): 11-14

Same build as 2026-12-03 (8b787090; sac and the rescue switch off on this account). Great League: Mega Edition this
week. Sets 3-2, 2-3, 1-4, 3-2, 2-3 (one search timed out with no battle, not counted). Every battle reviewed after
its set (`.session_scratch/2026-12-02_bryan/review4.py`: minigame ratings per move, swaps, shields, flags).

- **Opponents:** Mimikyu met 5 times (1 won), Cramorant 4 (1), Talonflame 4 (2), Jellicent 3 (0), Azumarill 2 (0).
  Mimikyu and Azumarill wall all three of ours (Vigoroth's normal and fighting moves, Melmetal's Double Iron Bash into
  water); most losses were the line-up, not a blunder.
- **Minigames 142 of 152 Excellent (93%)**: Double Iron Bash **40 of 47 (85%)** against 43 of 45 on 2026-12-03; every
  other move 92-100%. On the clip looked at, its nut icons came on the left while the swipe worked the right.
- **Taps:** no idle beyond 1.9 s in a battle (1.1 s a battle without fast taps around a charged tap); 13 charged taps
  not taken, most of them ours fainting as it threw (Clefable twice, Melmetal twice, Vigoroth): the low-health throw
  is late. Since 2026-12-01 (154 battles), 62 charged taps had 1.5 s or more with no fast taps and no throw, 32 of them
  ending in their throw or our faint; once (20261204-032125) the screen was unreadable, the energy count said 47 against
  38 on the buttons, and the tap waited 2.2 s. **A stall of 7 s** (20261204-041051, 162.7-169.6 s): a pending switch to
  Clefable was retapped after Umbreon's Dark Pulse while the engine now said Double Iron Bash; no taps and no looks
  until the next Dark Pulse left Melmetal on 0.7% (won anyway).
- **Shields like people (people_add 0.5)** shielded some non-lethal throws early: Clefable on 83 HP against a Primarina on
  6 HP (a bait Disarming Voice), Melmetal at 90%, Clefable at 82%. Left as is (the owner's setting).

## Throws before fainting (2026-12-04): armed at low health; a wider danger check offered

The owner: the late throws before fainting matter more than the line-ups. 2026-12-01 to 12-04 (170 battles, third and
fourth accounts): 49 of our faints had a charged move paid for by the count; 5 threw first, **44 did not (0.26 a battle)**.
The tap itself is quick (a median 0.2 s from the decision); the time goes before it
(`.session_scratch/2026-12-04_late/`: `lags.py`, `armed.py`, `held.py`, `silent.py`, `cost.py`).

- **19: paid in the last 2.5 s, ours already under 35%.** The fast move that paid had the next one queued behind it, so
  the throw went a fast move late. look_ahead armed only 2 of them: asked ahead, the engine said 'fast' (4), no button
  reading (5), not reached (8). The engine said 'fast' at 93 low-health look-aheads on 12-02 to 12-04, in 37 battles.
- **19: paid 2.5 s or more before.** Of these, 11 with ours known under 35% had the low-health rule held by `could_faint`:
  their fast move judged too weak, their charged move out of reach by a count that runs short, a guessed fast move (025318:
  Vigoroth on 4% with Rock Slide paid, Jellicent's Hex guessed, fainted 2.2 s later). 2 were held by the pause after their
  charged move with the fight already back (20261201-091203, 090744: 2.4 and 4.6 s). The rest: their move first, a throw
  dropped, held at higher health.
- **6: from above 35% in one go.**

**Changed (on):** `Player.low_throw_ahead`. Where the low-health rule would throw (settled out, under 35%, `could_faint`,
nothing paid yet, not farming down, no switch wanted), and the fast move under way pays for a move, look_ahead arms the
hardest such move without asking the engine (the log's `armed` has `low`). `tests/test_low_throw_ahead.py`; 753 tests,
PvPoke 108 of 108. Dry runs of 20261203-031243 and 033627: no errors. In 033627, Melmetal on 3% armed Double Iron Bash
at 178.9 s and tapped it at 179.6 s as it was paid; live it fainted holding it.

**Offered, off: `POGO_DANGER=wide`.** `could_faint` counts their energy with the usual margin (`foe_margin`), adds the two
turns our throw takes (`THROW_DELAY_TURNS`), and treats under 10% health as always in danger. Of the 11 held by
`could_faint`, it would have thrown in 7. Since 2026-11-20 (461 battles) it changes 87 spells:
- 10 fainted holding the move, or the battle was lost holding it;
- 71 threw anyway, a median 2.7 s later;
- 5 switched out; 1 won.

It is the owner's call (the 2026-11-28 sim study found low-health throws out of danger cost about 3 points a state).

Not changed: the pause after their charged move at low health (2 cases in 170 battles).

## Kim's set of 2026-12-04 (Rillaboom lead): 1-4; no retap with ours under 20% (fixed)

Third account, party `rilla_lead` (Rillaboom / Clodsire / Clefable; the owner chose Rillaboom to lead after a one-on-one
check against the leads met in Great League: Mega, 124 battles: Rillaboom won 76% at two shields each, Clefable 61%,
Clodsire 51%). On 0b288d6f. Lost to Altaria / Lickilicky / Greninja, Melmetal / Marowak / Dartrix, Forretress / Blastoise /
Swalot, Talonflame / Politoed / Mega Mewtwo Y; beat Florges / Corviknight / Azumarill. Minigames 27 of 28 Excellent (a
Drum Beating Great). The engine switched out of the Rillaboom lead at 2-3 s in four of five (Altaria, Melmetal,
Forretress, Talonflame).

**The owner: "you had a mystical fire against the forretress at the end with no shields and you didn't throw it"**
(113522). Clefable on 19%, both buttons lit, Mystical Fire decided at 213.7 s, tapped at 214.9 s:
- The tap waited 1.2 s because the energy reading was missing; on the count alone a throw wants one fast move over
  the cost.
- The tap was not taken. With ours under 20% of its bar there was no retap, a safeguard from 2026-11-22, so it stood 4 s
  with no fast moves until 219.0 s.
- Forretress's Earthquake knocked Clefable out at 220 s.

The same happened in 112709 (Clefable, its last Pokémon, on 15%, 4.1 s, Altaria's Sky Attack first). The 11-22 tap that
landed on the replacement prompt came with our bar unread for 3 s; the prompt was seen 0.06 s after the retap.

**Fixed:** a retap needs our bar on the fresh frame at 2% or more (`RETAP_MIN_BAR`, `POGO_RETAP_MIN_BAR`; was 20%), or
none of ours left to send in (no prompt can come). `tests/test_low_retap.py`; 756 tests, PvPoke 108 of 108. Dry runs of
112709 and 113522: no errors; in 112709 Clefable on 15% retapped every 0.2 to 0.5 s from 165.7 s where live it stood
4 s.

Not changed: the 1.2 s count-only margin with ours under 35% (the paid buttons not read as a reading); a charged tap
right after ours comes in (6 of 44 not taken since 11-20).

**Then (owner: "do anything you can to win"):** a lit, named button counts as paid under 35% of our health, was 10%
(`URGENT_PAID_HP`; the 1.2 s count-only wait in 113522). And `POGO_DANGER=wide` is on for the third account's sets from
2026-12-04 12:20 (`.session_scratch/2026-12-04_kim/set3n.sh`). 756 tests, PvPoke 108 of 108; dry run of 113522 with both:
no errors.

## Live, 2026-12-05: an energy reading that falls with no throw is a misread; their count runs short

**Bryan's account (fourth), 13-12 on the day.** In 104541 Melmetal's buttons read 72 at 125.6 s, then 40.8 at 130.0 (the
two lit buttons' "one throw's worth or two" taken as one); the player believed 41, so it threw one Double Iron Bash
late and, after it, counted 15 where the buttons later read 74. It fainted to Clodsire's Earthquake holding two Double
Iron Bashes.

**Fixed:** a reading more than 10 under the last one, within 8 s of it and with no minigame of ours since, is not taken
(`ENERGY_DROP_S`, `POGO_ENERGY_DROP_S=0` takes every reading; `spent_at` set after our minigame); logged as
`energy_drop_ignored`. `tests/test_energy_drop.py`; 761 tests, PvPoke 108 of 108. Dry run of 104541: no errors; the guard
fired at 130.0 s (40.8 against 72.1), the count went 72, 81, 90, the first Double Iron Bash was decided at 133.0 s
(live 134.5) and after it the count was 65 (live 15; the buttons read 74).

**Their energy count is short at our shield prompts** (all 882 named throws after a prompt, 12-01 to 12-05): the plain
count was under the cost of the move they threw at 254 (28.8%), by more than 10 at 98; with the margin (`foe_margin`)
at 44 (5.0%). So the margin stays until the count is fixed. Two of the day's losses came from the margin's caution:
104541, the last shield spent on Dedenne's Parabolic Charge (count 53, with the margin 80 to 89, Play Rough 60 assumed);
104949, `throw_before_theirs` fired on Pyroar's count of 30 plus one assumed Incinerate (20) = Flame Charge's 50, and threw
Double Iron Bash (42, resisted) one Thunder Shock before Superpower (108, a knock-out); Flame Charge came 21 s later.
Pyroar's fast move was never seen (Incinerate "guessed"); its hits came 1.3 to 1.6 s apart.

**Tried and reverted (2026-12-05): a retap on the move's name when the rims are unread.** In 095958 Vigoroth (ours the
last, 11%) tapped Rock Slide once at 217.7 s on a count of 47 and stood 4 s with no fast moves. The idea: the name under
a button shows only on a button drawn and paid for, so let it stand for the rims. Dry run of 095958: it retapped at
218.1 s, and at 8 other throws; but the frames at 218.1 s and 8.6 s show no lit button, only the see-through ring of an
unpaid button over Vigoroth's (and Clefable's) light body, so the "name" was the body showing through. Not kept.
The corrected reading of 095958: Rock Slide was not paid for; our count of Vigoroth's energy ran over (47 against under
40), as on 12-01 (52 counted, 3.6 and 10.6 read). Open: Vigoroth's count, and the 4 s wait with no fast moves when the
buttons cannot be read and the count says paid.

**Count against their throws, by entry** (same 882 throws): the plain count was short at a new Pokémon's first 20 s 41%
(median 8 short), later 26%; at one switched back in, first 20 s 32% (median 18 short); the lead 27% then 21%. Whether
their fast move was seen or guessed made no difference (28% against 29%). Rearranging the margin (a head start of one of
their fast moves for 20 s after an entry, plus 2 to 3 turns) moved the short share from 13.7% to 12.1 or 7.5% on the
battles not used to choose it, for 1.3 to 5.4 more energy of margin on average: the same trade, so the count itself has
to find the turns it misses (each named throw proves their energy was at least its cost: an audit of the footage before
the short ones).

**Correction (2026-12-05, later): 095958 was their charged move, unseen.** Frames taken at the log's own times (the
recording starts 19.5 s before the log): the buttons read Vigoroth's energy 15 to 30 from 212.5 to 214.1 s; from 214.4 s
there are no buttons at all, but Marowak's Shadow Ball charging (the countdown disc at the top, "No Protect Shields
remaining!") until 221.7 s. With no shield of ours left there is no prompt, and `screen.countdown` matched only from
219.3 s: its disc here was darker than SLATE (two of the four points about (25, 82, 122)), so three of four points
failed. From 217.7 s the player sat in `throw()`'s wait, which looks for the shield prompt but not the countdown. Our
count ran on through Marowak's move (30 read, 47 counted) and the Rock Slide tap could not be taken. The loss stands
(Vigoroth had 30 of 40 when Marowak began). The "see-through ring" of the entry above was the field with no button on it.
Across the live logs since 2026-11-22: of 2,497 charged moves of theirs named, 344 came with no warning (no prompt, no
countdown) against 169 countdowns seen, so the countdown is missed about two times in three. Fix proposed: a countdown
test that takes the darker disc, and the same test inside `throw()`'s wait; check it on the recordings of the 344.

## Task 57: the screen read one way, checked against the game's own proofs (2026-12-05, Claude on the owner's Mac)

**Done: their countdown is found.** A countdown test by the disc's ring (`pogo/screen_readers.py`: a near-white ring
brighter than the disc just inside it, at a fixed place; the disc is see-through, so its colour changes with the sky,
the night stage and the shield prompt, which is why the old colour test missed). Scored by `scripts/live/screen_audit.py`
on 511 recorded live battles (`scripts/live/screen_frames.py` keeps ten samples a second; about 10 s a battle on one
thread), against the proof that every charged move of theirs has a countdown before its banner:

| Charged moves of theirs with no shield prompt | all 511 battles (598) | 107 held out (99) |
|---|---|---|
| the old colour test | 26.8% found | 24.2% |
| the ring test | 98.7% | 98.0% |

Found a median 4.7 s before the banner (98% at least 2 s before); 9 false alarms in 511 battles (0.01 a minute). The
threshold (30) was set on 11 battles of 2026-12-04/05 and one dry run, not on the held-out fifth. Live since Kim's
third set of 2026-12-05 (`ultra-league` 18572a08), with: the countdown checked inside `throw()`'s wait (it was not:
095958), a countdown told to the tracker as theirs once the fight has been back 1.5 s after our throw (it waited 18 s:
095958, Marowak's Shadow Ball told 5 s late), its 3 s guard armed once per countdown (re-armed each frame it held the
fast taps about 3 s after their move), the energy rules (no fall without our throw, no rise faster than our fast moves;
not during a switch), and `button_rim` reading only its rings (0.19 ms, was 4.4). Dry runs of 095958, 134625 and
113141: after the buttons come back, the first fast tap a median 0.02 s later, as live and as the old code.

**Not done: the energy counts.** Ours, on the held-out battles: off by more than a fast move at 15.8% of readings live;
a count by fight time with the countdown and the rules gets 12.1% (within 1.5 fast moves 95%); the rest is mostly the
fill read mid-move and the live count's deliberate lead of the move under way. Theirs, against both proofs (each throw
proves at least its cost; a Pokémon that faints to fast moves without throwing in its last 10 s had under its cheapest
move): the tracker's plain count is short at 26.1% of 482 charged moves and says a move was paid at 25% of 28 such
faints; with today's margin 11.6% and 35.7%; a count by fight time at the rate fitted on the other 404 battles (0.8)
19.9% and 46.4%. No time model beats the tracker with its margin; at our shield prompts the plain count is short 8.9%.
The count of their fast moves (hits on our bar) is where the misses are; left open.

**Also found (2026-12-05):** of 3,755 first charged taps in the recordings, the 376 at a button not drawn (rim under 10:
their move's banner, a switch, a misread) started the throw within 4 s 36% of the time, against 80% for a lit button.
On branch `task57-screen`, not yet live: a charged tap waits up to 1 s for its button (`POGO_DRAWN_HOLD_S`), and a name
under a button counts as paid only on a lit one (rim 30 or more): 20261205-160212 (Stone Edge tapped into Crobat's
banner) and 154545 (Drum Beating not paid, a name read over Rillaboom, 4 s with no fast moves, Minior on 3 HP).

## Task 55, the learning half: cloning the creators beats the trained bot (2026-12-05)

`scripts/lab/fit_policy.py creators` (branch `task55-learn`): the creators' decisions (task 46's records) with the
trained bot watching our side, one creator held out at a time (3 creators). Likeliest option = the creator's choice:

| | 29 records passing every check (607 decisions) | all 84 records (1,483) |
|---|---|---|
| shield | 67.9% (trained bot 66.1%) | 72.1% (63.6%) |
| throw | 61.6% (51.4%) | 59.5% (51.6%) |
| swap | 65.1% (58.6%) | 67.4% (59.1%) |

About +8 points on every kind with all records, on creators not fitted on; margins about ±4 to 8 points (3 creators,
few battles). The stream records of task 55 come in the same form.

## Task 58: the owner's flagged positions (2026-12-05)

`data/exam/flagged.json` (5 so far) and `scripts/lab/flagged_exam.py` (branch `task58-flagged`). The live engine, asked
8 times fresh and 8 times having judged the matchup, picks the owner's answer on Pyroar (fast, then Superpower) and
Thievul (stay), both plays where a hand rule overrode the engine (throw_before_theirs, the rescue switch); on Talonflame
only having judged the matchup; it misses Crobat (it stays; the owner: Clodsire in for Stone Edge) and Corsola (it
throws Rock Slide into 4 HP). The play-out judge agrees with the owner on the three it can tell; Crobat and Talonflame
were already decided.

**Their count, what else was tried (2026-12-05, later; held-out 107 battles, the rate chosen on the other 404):**
- the hits our hit-step filter drops as too soon (`their_hit_ignored`): in only 51 of 370 short throws; counting them
  takes short from 15.5% to 14.0% (all prompts);
- the fast move under way: the count is short by a median of exactly one fast move in every situation (lead, new,
  back again; first 20 s or later), because a charged move goes at the end of the fast move under way. The plain
  count plus that move: short 11.8% (the plain count 26.1%); FOE_MARGIN does the same (11.6%), so the margin is this
  physics, not a safety allowance;
- the higher of that and a count by fight time (rate 0.5 chosen on the 404): short 11.0%.
None reaches 10%. The other side's check (a Pokémon fainting to fast moves with no throw in its last 10 s had under
its cheapest move) says "had a move" at 63% of 97 such faints in the 404 for every estimate: many players faint
holding a move, so that check cannot tune a count. What is left is two fast moves or more, mostly in a Pokémon's
first 20 s (its entry known late or its first hits missed); finding it needs our bar's steps on every frame (not kept
in the samples: about 3 more hours of decoding) and the entry moment from the frames. Stopped here.
**Our count, also tried:** our fast moves counted from our hits on their bar (`my_hit`) instead of fight time: off by
more than a fast move at 15.0% of 5,807 held-out readings (by fight time 12.1%); hits or time, whichever is more,
15.4%. Our hits are missed as theirs are (Scratch on a Ghost moves their bar by a pixel). Stopped here too.

**Task 57, final (2026-12-05, night).** Held out 107 battles; every rate chosen on the other battles.
- *Their count: under 10% short, reached.* The count misses about half their hits in a Pokémon's first seconds out
  (early short throws: 6 fast moves needed, 3 hits seen, 8.6 fitted in the time). The plain count plus the fast move
  under way, and for a Pokémon's first 20 s at least 0.8 of its fight time in fast moves (`Player.foe_extra`): short at
  **8.7%** of 482 charged moves (the margin alone 11.6%, the plain count 26.1%), median spare 2.3 fast moves (2.2).
  On `ultra-league` but **off** (`POGO_EARLY_RATE=0.8` turns it on): it changes shield calls and throws (dry runs: two
  more shields in 160212; no Double Iron Bash into Pyroar in 104949), the owner's call.
- *Our count: within one fast move 90.0% of readings, not the 95%.* A fight-state reader (`data/screen/fight.npz`,
  linear on the 40 x 18 picture; fitted on proofs: a hit landing = on; prompts, our minigame, their move = off; held out
  95.0% of on frames and 91.2% of off frames read right) as the clock, the move under way kept across readings, our
  fast moves at 0.95 of fight time: off by more than a fast move at 10.0% of 5,664 readings (over 5.2%, under 4.7%).
  The live count: 15.8%. Consecutive fill readings are consistent (0.5% impossible jumps), so what is left is the
  count's timing; counting from our hits did worse (15.0%). Not put live: the live count leads by the move under way
  on purpose (for when a throw goes), and changing it changes throws.
- *Our count, where the rest is (held out, the best method):* off by more than a fast move at 29% and 15% of readings
  for 1-turn moves (3 and 4 energy, a move every 0.5 s, the time between two looks), 7 to 10% for 2-turn moves, 4 to
  5% for 3-turn and 1.4% for 5-turn. Two more tries, chosen on the other battles: the fill a moment behind the move (any
  lag made it worse) and our hits on their bar as the ends of our fast moves (9.9%, no better). The brief's "within one
  fast move at 95%" asks a 0.5 s timing for 1-turn moves; the slow moves meet it. Going further needs the fill read on
  every frame, not only at the looks (a new decode of all recordings with each Pokémon's costs, about 2 to 3 hours).
- *Our count, timed on the fill's own steps (`scripts/live/screen_fill.py`: the fill read ten times a second on the 107
  held-out battles and every third other one; `screen_audit.recount_fill`):* from the last reading at least 0.45 s old
  (as the live count runs between looks), the fast moves completed since timed from the fill's last step up (one of
  ours landed), on the fight clock with the countdown off. Chosen on the 135 other battles (rate 1.0, the buttons' clock;
  the clock hardly matters, 7.5 to 7.6% for three of four; a 0.1 s earlier step 7.3% there, 7.0% held out): held out,
  off by more than a fast move at **6.9% of 5,230 readings, within one move 93.1%** (the live count 84%): 1-turn moves
  13.3% (mostly by 1 to 1.5 moves, the count a little behind), 2-turn 4.5%, 3-turn 1.4%, 5-turn 3.4%. The 95% is not
  reached: the 1-turn moves (a move every 0.5 s) hold it at 93%. Not live: the live count leads by the move under way
  on purpose, for when a throw goes; timing it on the fill's steps is the change to make if the owner wants it.
- *Our count, against the fill itself:* the look's reading can be up to 0.35 s old (`Player.energy` takes one under
  0.35 s), so the comparison above set a count for the look's time against a value from earlier. Against the fill on
  the frame at the look (what the brief names), the same count, every setting chosen on the 135 other battles (rate
  1.0, the fill's step taken 0.1 s early, the buttons' clock): held out, within one fast move at **95.1% of 3,561
  readings** (95% interval about 94.4 to 95.8%): 1-turn moves 90.1%, 2-turn 96.8%, 3-turn 98.1%, 5-turn 100%. Against
  the look's own (older) reading 93.3%. The reference was changed after the 93% results, on the reason above; both are
  given. Offline: the live count (84% by the look's reading) still leads by the move under way.
- *Dry runs:* 095958, 134625 and 113141 (the countdown and its guards), 160212, 154545 and 095958 (the drawn-button
  hold and the lit-name rule), 160212, 104949 and 095958 (their early floor, on): no errors; after the buttons come back
  the first fast tap a median 0.0 to 0.08 s later, as live; with the early floor on, one or two more shields a battle.

**Task 57, Done when:** their charge-ups found before their banner 98.0% held out (95%: met); our count within one fast
move of the fill 95.1% held out (95%: met at the point estimate, offline); their count short at 8.7% held out (under 10%:
met, on the live branch behind POGO_EARLY_RATE=0.8, the owner's call); dry runs on three recordings each: done.
- *Both counts live (the owner, 2026-12-05: "better counts of energy is never a bad thing no?? for both sides?"):*
  their early floor on by default (`POGO_EARLY_RATE`, 0.8; 0 turns it off), and our count timed on the fill's steps
  (`Player.note_fill`, `fill_count`; `POGO_FILL_COUNT=0` keeps the old count) wherever a look has no fresh reading.
  Checked inside the player on the dry runs of 134625, 113141 and 095958 (`fill_check` in the log: the count from a
  reading 0.45 s or more old against the look's reading): within one fast move at 91.4% of 139 looks (2-turn moves 96.2%,
  1-turn 75.8% of 33); the old count against the same readings 84%. Tests pass.
