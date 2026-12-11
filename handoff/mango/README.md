# ManGo on the Android runner

The Android reader and tap controller live in [play_android.py](../../scripts/live/play_android.py).
[MangoEngine](../../scripts/live/mango_engine.py) translates its tracked battle state into
ManGo observations, runs Henry's real-time POMCP planner, and translates its decisions back.
The native engine handles positions the adapter cannot represent. The adapter currently
supports the 1500 CP format, including the Mega Great League battles used in the phone trial.

## Changes for the next trial

Before the next phone session, make the changes in [IMPROVEMENTS.md](IMPROVEMENTS.md). It says what the
2026-12-09 trial showed and gives the code for each change. Five changes are ready to make: one of them
replaces the setup below with a ManGo checkout that needs no patches. Until the changes are made, the setup
below reproduces the trial. Changes 9 to 11, from the 2026-12-10 ranked run, are in
[bridge-fixes-2026-12-10.patch](bridge-fixes-2026-12-10.patch); change 9 fixes a problem that change 3 causes,
so make them together.

## Set up the engine checkout

The phone trial used ManGo commit `ded61980cfaa7133e132e74fa3d213a35b4284c9` with
the two patches below. Run these commands from the root of this repository. Use a
fresh ManGo checkout so an existing development branch is left alone.

```sh
integration_dir="$PWD"
git clone https://github.com/Jovenstriker/mango-pomdp.git ../mango-pomdp-phone
git -C ../mango-pomdp-phone switch -c phone-trial ded61980cfaa7133e132e74fa3d213a35b4284c9
git -C ../mango-pomdp-phone apply --unidiff-zero "$integration_dir/handoff/mango/upstream-code.patch"
gzip -dc "$integration_dir/handoff/mango/december-data.patch.gz" | git -C ../mango-pomdp-phone apply
export POGO_MANGO="$(cd ../mango-pomdp-phone && pwd)"
unset POGO_LAB
```

The code patch adds a scoped data override so ManGo's internal policies use the same
move definitions as the adapter. It also contains the data generator changes and
test updates used for the December refresh. The data patch restores the exact
Great League and Mega Great League tables from the trial. The adapter layers the
phone reader's move durations and costs on top at runtime.

## Test and modify

Install the phone tools' Python dependencies from [requirements-live.txt](../../requirements-live.txt).
Run the adapter tests, or replay a recording with its matching team file.

```sh
python -m unittest discover -s tests -p test_mango_engine.py -v
python scripts/live/replay.py STAMP /path/to/recording-folder /path/to/team.json
```

The replay reads the recording's `battle-STAMP.h264` and `battle-STAMP.times` files
and logs to `runs/replay/`. It sends no taps to a device. Raw trial recordings are kept
outside this branch. Search the replay log for `mango_search` to see reused search
rounds and `mango_fallback` to see when the native engine was used.

For device setup and runner options, see the [live runbook](../../docs/live_runbook.md).
The same `POGO_MANGO` setting selects the engine in `run_gbl.py` and `train_loop.py`.
The ranked runner logs `engine: mango:pomcp-rt` at battle start.
