#!/usr/bin/env python3
"""Engine settings against each other, and each against the crowd, PvPoke's AI and a reader (docs/tasks.md, 27-31).

    python3 scripts/engine_versus.py --tag time-grid --baseline "samples=4,horizon=20" \
        --candidates "samples=16" "samples=16,horizon=40" [--pairings 1000] [--crowd 1000] [--pvpoke 500] \
        [--reader 0] [--workers 64] [--seed 2701]

A setting is "key=value,key=value" on top of the confirmed engine (samples 4, horizon 20, edge 0.03, the trained bot
inside the look-ahead, margin 0.02). Keys: samples, horizon, edge, margin, shield_margin (float), shield_toward (0 | 1),
heads (joined by "+", for example
"throw+swap+mid_swap+replace+shield"), opponents (bot | mix | people), profile (0 | 1), unseen (pool | teams), mix (0 | 1),
temperature, shield_mix/throw_mix (nonnegative logit temperatures; 0 uses search argmax), shield_floor (0..0.5),
equilibrium (0 | 1; exact bait/shield game), mix_shield (requires the shield head), mix_switch, random_hold (0 | 1), even_cost (first | best), judge (steps | turn | end), switch_edge, swap_check (win share, 0.10: before a
switch, stay if it wins that much more of swap_check_n battles played to the end, in swap_check_ms), stay_after_replace (0 | 1), mid_swap_search (ready | hit | both), eval (path to an evaluation
.npz), q (path to the trained bot's networks, q.npz: used for the engine's own picks and inside its look-ahead; task 39),
team_file (listed unseen-team prior), and style_file (calibrated mixture with optional human_settings
overrides), and people_shield (shield calls copied from good players, pogo.people_shield; "bot,people_shield=PATH"
gives the trained bot alone with it). Data-file paths are relative to the repository root unless absolute. The
setting "bot" is the trained bot alone.
Tactics lab (opt-in): finish_safe=1 checks survival before a finishing fast move; bait_mix=p draws the cheaper
of two affordable real-bait moves with probability p (off disables; 0 always chooses dearer); shield_two=a and
shield_one=b are shield-head margins by shields left (off inherits shield_margin); swap_after_throw=1
throws before a searched voluntary swap after turn zero (swap or mid_swap head) when it out-hits a fast with shields
down or threatens a KO with shields up, excluding one-fast finishes. Its next action is reconsidered without this
override. Rulebook-only swaps and incomplete searches are excluded. --people N adds paired
battles against the creator exam's human-style opponent; opponents=people uses it inside imagined battles.
Engine lab (lab-learn, all opt-in): opp_q (path) and opp_policy (path to a pogo.lab.policy.PolicyNet; opp_sample 0 | 1,
default 1) give the engine a learned imagined opponent (pogo.lab.engines.ModelledEngine); the bot alone also takes q,
margin, policy (play a PolicyNet; sample 0 | 1), anchor with lam (piKL, pogo.lab.policy.PolicyPlayer) and temperature,
for example "bot,q=runs/lab-learn/population/q.npz" or "bot,anchor=runs/lab-learn/owner-policy/policy.npz,lam=0.02".
"website,q=runs/task44/candidate-2/q.npz" uses WEBSITE settings and the website's top-50 unseen pool on a candidate.
Engine lab (pogo/lab): "website,engine=tree,depth=2,root=sh" plays pogo.lab.tree.TreeEngine; its own keys are depth,
sims, root (flat | sh), c_puct, prior_temp, k0, gumbel, gscale, adversary, protect_pick, closed, tree_heads,
fix_stay and fix_judged.
With --team-pool 50, head-to-head teams are top-50 on both sides; crowd/PvPoke opponents still use --field.

For each candidate, on the same battles for all: head to head against the baseline (every pair of teams both ways
round), against the crowd, against PvPoke's AI, and against a reader (pogo.reader: an engine that predicts its
opponent's next throw decision and plays the best reply), with margins; also the search time per decision. Teams are
drawn half from the good-team list and half at random from the top 50; with --field pvpoke, as PvPoke's usage data
has them (pogo.teamshape.pvpoke_field: Cramorant and Mimikyu included, balanced teams), and the pool the engine and
the crowd imagine from is that field too. Results go to runs/engine_versus/<tag>.json
as they come in; a run started again with the same tag skips what is done. Each player has a private evaluator
cache, so another battle or a different worker schedule cannot change its cached matchup outlooks.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pogo.agents import varied  # noqa: E402
from pogo.arena import low_priority, mean_and_margin  # noqa: E402
from pogo.battle import DRAW, SWITCH, Battle  # noqa: E402
from pogo.evaluation import Evaluator  # noqa: E402
from pogo.gamedata import GameData  # noqa: E402
from pogo.lab import KEYS as LAB_KEYS, engine_class as lab_engine, setting as lab_setting  # noqa: E402
from pogo.learner import Learner, QNet  # noqa: E402
from pogo.lab.tactics import BOT_KEYS as TACTIC_BOT_KEYS, KEYS as TACTIC_KEYS, setting as tactic_setting  # noqa: E402
from pogo.pvpoke_ai import PvpokeAI  # noqa: E402
from pogo.reader import Reader  # noqa: E402
from pogo.realtime import WEBSITE, RealTime  # noqa: E402
from pogo.teamlist import drawer  # noqa: E402
from scripts.wide_teams import run_jobs  # noqa: E402

CONFIRMED = {"samples": 4, "horizon": 20, "edge": 0.03, "margin": 0.02}
CACHE_POLICY = "per-player"
COUNTING = "per-battle-v4-tactics"  # real bait opportunities/throws and throw-before-swap counts
NO_LIMIT = {k: 1e9 for k in ("turn_ms", "unforeseen_ms", "after_charged_ms", "after_faint_ms", "replace_ms", "start_ms")}
LAB_BOT_KEYS = ("q", "margin", "policy", "anchor", "lam", "sample", "temperature")  # the bot alone, engine lab (lab-learn)
_state: dict = {}


def parse(spec: str) -> dict | None:
    """'samples=16,heads=throw+shield' -> settings on top of the confirmed engine; 'bot' -> None (the trained bot)."""
    if spec.strip() == "bot":
        return None
    parts = list(filter(None, (p.strip() for p in spec.split(","))))
    if parts and parts[0] == "bot":  # the trained bot alone with a setting of its own: "bot,people_shield=PATH"
        bot = {"_bot": True}
        for part in parts[1:]:
            key, value = part.split("=", 1)
            if key in TACTIC_BOT_KEYS:
                bot[key] = tactic_setting(key, value)
                continue
            if key in LAB_BOT_KEYS:  # engine lab (lab-learn)
                bot[key] = float(value) if key in ("margin", "lam", "temperature") else (
                    value not in ("0", "") if key == "sample" else value)
                continue
            if key not in ("people_shield", "people_add", "ko_wait"):
                raise SystemExit(f"the bot alone takes only people_shield, people_add, ko_wait and {', '.join(LAB_BOT_KEYS)}, "
                                 f"plus {', '.join(TACTIC_BOT_KEYS)}, not {key!r}")
            bot[key] = float(value) if key == "people_add" else (value not in ("0", "") if key == "ko_wait" else value)
        return bot
    out = dict(CONFIRMED)
    if parts and parts[0] == "website":
        out.update(WEBSITE, pool=50)
        parts = parts[1:]
    for part in parts:
        key, value = part.split("=", 1)
        if key in TACTIC_KEYS:
            out[key] = tactic_setting(key, value)
        elif key == "heads":
            out[key] = tuple(value.split("+"))
        elif key in ("samples", "horizon", "pool", "swap_check_n"):
            out[key] = int(value)
        elif key in ("edge", "margin", "shield_margin", "temperature", "switch_edge", "robust", "people_add",
                     "swap_check", "swap_check_ms",
                     "shield_mix", "throw_mix", "shield_floor"):
            out[key] = float(value)
            if key in ("shield_mix", "throw_mix", "shield_floor"):
                if not math.isfinite(out[key]) or out[key] < 0 or (key == "shield_floor" and out[key] > 0.5):
                    raise SystemExit(f"invalid {key}: {value}")
        elif key == "shield_toward":
            if value not in ("0", "1"):
                raise SystemExit("shield_toward must be 0 or 1")
            out[key] = bool(int(value))
        elif key in ("profile", "mix", "mix_shield", "mix_switch", "random_hold", "matching", "no_tell_bait",
                     "stay_after_replace", "ko_wait", "equilibrium", "opp_sample"):
            out[key] = value not in ("0", "false", "False", "")
        elif key in ("opponents", "unseen", "eval", "q", "team_file", "style_file", "even_cost", "judge",
                     "people_shield", "opp_q", "opp_policy"):
            out[key] = value
        elif key == "mid_swap_search":
            if value not in ("ready", "hit", "both"):
                raise SystemExit(f"unknown mid_swap_search {value!r}")
            out[key] = value
        elif key in LAB_KEYS:  # engine lab (pogo/lab): engine=tree and its settings
            try:
                out[key] = lab_setting(key, value)
            except ValueError as e:
                raise SystemExit(f"{e} in {spec!r}")
        else:
            raise SystemExit(f"unknown setting {key!r} in {spec!r}")
    from pogo.lab.mixed import validate_mixing
    try:
        validate_mixing(**out)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    return out


def wait_while_paused(path: str | None) -> None:
    """Start no more work while the pause file exists (--pause-file; scripts/engine_loop.py runs while its owner says)."""
    while path and Path(path).exists():
        time.sleep(30)


def setup(field: str = "standard", pause: str | None = None, team_pool: int | None = None) -> None:
    low_priority()
    gd = GameData()
    if field == "pvpoke":
        from pogo.teamshape import pvpoke_field
        pool, draw = pvpoke_field(gd)
    elif field == "mixed":
        from pogo.teamshape import mixed_field
        pool, draw = mixed_field(gd)
    else:
        pool = gd.meta(50)
        draw = drawer(gd, pool)
    _state.update(gd=gd, pool=pool, draw=draw, net=QNet.load(str(ROOT / "runs" / "general-decide" / "q.npz")),
                  evals={}, pause=pause, our_draw=drawer(gd, gd.meta(team_pool)) if team_pool else draw,
                  team_pool=team_pool, pools={})


def evaluator(path: str | None, *, state: dict | None = None) -> Evaluator:
    s = _state if state is None else state
    path = path or str(ROOT / "runs" / "eval" / "eval.npz")
    if path not in s["evals"]:
        s["evals"][path] = Evaluator.load(ROOT / path).model
    # Share immutable weights only: the evaluator's outlook cache belongs to one player
    # in one battle, otherwise prior jobs and the opposing player's searches affect it.
    return Evaluator(s["evals"][path])


def network(path: str | None, *, state: dict | None = None) -> QNet:
    """The trained bot's networks: the website's, or those at a path (task 39's rounds)."""
    s = _state if state is None else state
    if path is None:
        return s["net"]
    nets = s.setdefault("nets", {})
    if path not in nets:
        nets[path] = QNet.load(str(ROOT / path))
    return nets[path]


def pilot(settings: dict | None, seed: int, cls=RealTime, *, state: dict | None = None):
    """Build a player, optionally using another screen's models and pool instead of the versus worker's."""
    s = _state if state is None else state
    if settings is None or settings.get("_bot"):
        st = settings or {}
        people = dict(people_shield=st.get("people_shield"), people_add=st.get("people_add"), ko_wait=st.get("ko_wait", False))
        people.update({k: st[k] for k in TACTIC_BOT_KEYS if k in st})
        if any(k in st for k in LAB_BOT_KEYS):  # engine lab (lab-learn)
            from pogo.lab.policy import PolicyPlayer, cached
            return PolicyPlayer(pnet=cached(st["policy"]) if st.get("policy") else None,
                                anchor=cached(st["anchor"]) if st.get("anchor") else None, lam=st.get("lam", 0.0),
                                sample=st.get("sample", False), temperature=st.get("temperature", 0.0),
                                q=network(st.get("q"), state=s), margin=st.get("margin", 0.02), seed=seed, **people)
        return Learner(q=s["net"], margin=0.02, seed=seed, **people)
    kw = dict(settings)
    # Share immutable model weights, not the evaluator's matchup cache across teams or opponents.
    path = kw.pop("eval", None)
    if path and path.startswith("late:"):  # today's evaluation, and the exact-play one in the solver's scope
        from pogo.evaluation import LateBlend
        late, _, scale = path[5:].partition("@")  # late:PATH or late:PATH@a/b (on today's scale: a + b x)
        ev = LateBlend(evaluator(None, state=s).model, evaluator(late, state=s).model,
                       tuple(float(v) for v in scale.split("/")) if scale else None)
    else:
        ev = Evaluator(evaluator(path, state=s).model)
    q = network(kw.pop("q", None), state=s)
    margin = kw.pop("margin")
    n = kw.pop("pool", None)
    pool = s["pool"]
    if n is not None:
        if n not in s["pools"]:
            s["pools"][n] = s["gd"].meta(n)
        pool = s["pools"][n]
    kw.setdefault("rollout", "bot")
    extra = NO_LIMIT if cls is RealTime else {}  # a RealTime subclass passed in keeps its own deadlines
    lab = kw.pop("engine", None)
    if lab is not None and issubclass(cls, RealTime):
        engine = lab_engine(lab)  # engine lab (pogo/lab); with a subclass such as a live-timing one, both
        cls = engine if cls is RealTime else type(f"{cls.__name__}_{engine.__name__}", (engine, cls), {})
    elif lab is None and any(key in LAB_KEYS for key in kw):
        raise SystemExit(f"lab settings {sorted(k for k in kw if k in LAB_KEYS)} need engine=<name>")
    if issubclass(cls, RealTime) and any(k in kw for k in ("opp_q", "opp_policy", "opp_sample")):
        from pogo.lab.engines import ModelledEngine
        from pogo.lab.policy import cached
        if not issubclass(cls, ModelledEngine):
            cls = ModelledEngine if cls is RealTime else type(f"{cls.__name__}_Modelled", (cls, ModelledEngine), {})
        if "opp_q" in kw:
            kw["opp_q"] = network(kw["opp_q"], state=s)
        if "opp_policy" in kw:
            kw["opp_policy"] = cached(kw["opp_policy"])
    return cls(ev, pool, q=q, margin=margin, seed=seed, **kw, **extra)


def points(winner: int, side: int) -> float:
    return 1.0 if winner == side else 0.5 if winner == DRAW else 0.0


class Counted:
    """Count the real battle's shield prompts and voluntary switches after the lead, without enabling Learner.log
    (which changes its gates). Imagined players and reader copies are unwrapped."""

    def __init__(self, inner):
        self.inner, self.mid_swaps = inner, 0
        self.shields, self.prompts = 0, 0
        self.choice_probability_sum, self.probability_choices = 0.0, 0

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def act(self, view):
        if hasattr(self.inner, "last_throw_probability"):
            self.inner.last_throw_probability = None
        action = self.inner.act(view)
        probability = getattr(self.inner, "last_throw_probability", None)
        if probability is not None:
            self.choice_probability_sum += probability
            self.probability_choices += 1
        # replace() is a different call; turn zero is the lead decision.
        self.mid_swaps += action in SWITCH and view.turn > 0
        return action

    def shield(self, view, energy, *move):
        answer = self.inner.shield(view, energy, *move)
        self.prompts += 1
        self.shields += bool(answer)
        probability = getattr(self.inner, "last_shield_probability", None)
        if probability is not None:
            self.choice_probability_sum += probability
            self.probability_choices += 1
        return answer

    def counts(self) -> dict:
        return dict(battles=1, mid_swaps=self.mid_swaps,
                    mid_swap_searches=getattr(self.inner, "mid_swap_searches", 0),
                    searches=getattr(self.inner, "looks", 0),
                    search_seconds=sum(r[3] for r in getattr(self.inner, "rows", [])) / 1000,
                    shields=self.shields, prompts=self.prompts,
                    bait_opportunities=getattr(self.inner, "bait_opportunities", 0),
                    baits_thrown=getattr(self.inner, "baits_thrown", 0),
                    swap_after_throws=getattr(self.inner, "swap_after_throws", 0),
                    swap_checks=getattr(self.inner, "swap_checks", 0), swap_vetoes=getattr(self.inner, "swap_vetoes", 0),
                    choice_probability_sum=self.choice_probability_sum, probability_choices=self.probability_choices)


def add_counts(total: dict, counts: dict) -> None:
    for key, value in counts.items():
        total[key] = total.get(key, 0) + value


def job(task):
    """kind is h2h (both ways), crowd, people, pvpoke or reader; returns points by battle number."""
    try:
        return _job(task)
    except StopIteration as e:  # raised in a worker it would end the result loop quietly, as if every job were done
        raise RuntimeError(f"StopIteration in job {task[:2]} from {task[4]}") from e


def _job(task):
    kind, name, spec, base, start, count, seed = task
    wait_while_paused(_state.get("pause"))
    s = _state
    out, searches, activity = {}, [], {}
    for n in range(start, start + count):
        rng = random.Random(seed * 1_000_003 + n)
        a = s["our_draw"](rng)
        b = (s["our_draw"] if kind in ("h2h", "reader") else s["draw"])(rng)
        dice = rng.getrandbits(32)
        counts = activity[n] = {"ours": {}}
        if kind == "h2h":
            pair = []
            counts["baseline"] = {}
            for ours, theirs in ((a, b), (b, a)):
                me = Counted(pilot(parse(spec), rng.getrandbits(32)))
                them = Counted(pilot(parse(base), rng.getrandbits(32)))
                pair.append(points(Battle(ours, theirs, me, them, seed=dice).run(), 0))
                searches += [r[3] for r in getattr(me, "rows", [])]
                add_counts(counts["ours"], me.counts())
                add_counts(counts["baseline"], them.counts())
            out[n] = sum(pair) / 2
        elif kind == "reader":
            pair = []
            for ours, theirs in ((a, b), (b, a)):
                me = Counted(pilot(parse(spec), rng.getrandbits(32)))
                probe = pilot(dict(CONFIRMED), rng.getrandbits(32), cls=Reader)
                probe.target, probe.target_side = me.inner, 1
                pair.append(points(Battle(theirs, ours, probe, me, seed=dice).run(), 1))
                add_counts(counts["ours"], me.counts())
            out[n] = sum(pair) / 2
        else:
            me = Counted(pilot(parse(spec), dice))
            if kind == "people":
                from pogo.lab.people import people_player
                them = people_player(random.Random(dice), s["net"], s["pool"])
            else:
                them = varied(random.Random(dice), s["pool"]) if kind == "crowd" else PvpokeAI()
            out[n] = points(Battle(a, b, me, them, seed=dice).run(), 0)
            searches += [r[3] for r in getattr(me, "rows", [])]
            add_counts(counts["ours"], me.counts())
    return kind, name, out, searches, activity


def collect(saved: dict, result) -> None:
    """Merge one worker's complete battles by battle number: counts survive restarts and changed chunk sizes, and a
    repeated result cannot count a prompt twice."""
    kind, spec, out, searches, activity = result
    saved.setdefault("results", {}).setdefault(kind, {}).setdefault(spec, {}).update({str(n): v for n, v in out.items()})
    saved.setdefault("activity", {}).setdefault(kind, {}).setdefault(spec, {}).update({str(n): v for n, v in activity.items()})
    hist = saved.setdefault("search_ms", {}).setdefault(spec, {})
    for ms in searches[:200]:
        key = str(round(ms, 1))
        hist[key] = hist.get(key, 0) + 1


def shield_rate(rows, side: str = "ours") -> str:
    shields = sum(row.get(side, {}).get("shields", 0) for row in rows)
    prompts = sum(row.get(side, {}).get("prompts", 0) for row in rows)
    rate = f"{100 * shields / prompts:.1f}%" if prompts else "n/a"
    return f"{shields} / {prompts} ({rate})"


def activity_summary(rows: dict, side: str = "ours") -> str:
    totals = {}
    for row in rows.values():
        add_counts(totals, row.get(side, {}))
    n = totals.get("battles", 0)
    if not n:
        return "no battles"
    choices = totals.get("probability_choices", 0)
    probability = f"{totals['choice_probability_sum'] / choices:.3f}" if choices else "n/a"
    return (f"{totals['mid_swaps'] / n:.3f} mid-matchup swaps/battle, "
            f"{totals['mid_swap_searches'] / n:.3f} mid-matchup searches/battle "
            f"({n} battles; {totals['searches'] / n:.2f} total searches/battle, "
            f"{totals['search_seconds'] / n:.3f} search seconds/battle); "
            f"mean P(chosen) {probability} ({choices} shield/throw-head choices; legacy random choices excluded); "
            f"baits {totals.get('baits_thrown', 0)} / {totals.get('bait_opportunities', 0)} mixed opportunities; "
            f"{totals.get('swap_after_throws', 0)} throws before searched swaps; "
            f"{totals.get('swap_vetoes', 0)} of {totals.get('swap_checks', 0)} checked switches not made")


def estimate(values: list) -> tuple[float, float]:
    """A one-battle smoke has a score, but no estimated margin."""
    return (values[0], float("nan")) if len(values) == 1 else mean_and_margin(values)


def summary(values: list) -> str:
    m, h = estimate(values)
    if math.isnan(h):
        return f"{100 * m:.1f}% (one result; margin unavailable)"
    return f"{100 * m:.1f}% ± {100 * h:.1f}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", required=True, help="name of this comparison; results in runs/engine_versus/<tag>.json")
    parser.add_argument("--baseline", default="")
    parser.add_argument("--candidates", nargs="+", required=True)
    parser.add_argument("--pairings", type=int, default=1000, help="head to head against the baseline, each pair both ways")
    parser.add_argument("--crowd", type=int, default=1000)
    parser.add_argument("--people", type=int, default=0, help="paired battles against the creator exam's PeopleLike")
    parser.add_argument("--pvpoke", type=int, default=500)
    parser.add_argument("--reader", type=int, default=0, help="pairs of battles against the reader probe")
    parser.add_argument("--chunk", type=int, default=5, help="battles (or pairs) per job")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    parser.add_argument("--seed", type=int, default=2701)
    parser.add_argument("--field", choices=("standard", "pvpoke", "mixed"), default="standard",
                        help="opposing teams: the usual draw, or as PvPoke's usage data has them")
    parser.add_argument("--team-pool", type=int, choices=(50,),
                        help="top-50 teams for the compared pilots; --field still supplies crowd/PvPoke teams")
    parser.add_argument("--pause-file", help="while this file exists, workers finish the job they are on and wait")
    args = parser.parse_args()
    for spec in [args.baseline, *args.candidates]:
        parse(spec)  # fail early on a mistyped setting
    path = ROOT / "runs" / "engine_versus" / f"{args.tag}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    saved = json.loads(path.read_text()) if path.exists() else {}
    if saved.get("results") and saved.get("counting") != COUNTING:
        raise SystemExit(f"{path} has incompatible decision counts; use a new tag")
    if saved and saved.get("evaluator_cache") not in (CACHE_POLICY, "per_player"):  # task 29 wrote "per_player"
        raise SystemExit(f"{path} does not record isolated evaluator caches; use a new tag")
    if saved and saved.get("seed") != args.seed:
        raise SystemExit(f"{path} was made with seed {saved.get('seed')}; use that seed or another tag")
    if saved and saved.get("baseline") != args.baseline:
        raise SystemExit(f"{path} used a different baseline; use that baseline or another tag")
    if saved and saved.get("field", "standard") != args.field:
        raise SystemExit(f"{path} was made with --field {saved.get('field', 'standard')}; use that or another tag")
    if saved and saved.get("team_pool") != args.team_pool:
        raise SystemExit(f"{path} used a different --team-pool; use that or another tag")
    saved.update(seed=args.seed, baseline=args.baseline, field=args.field,
                 team_pool=args.team_pool,
                 evaluator_cache=saved.get("evaluator_cache", CACHE_POLICY), counting=COUNTING)
    results = saved.setdefault("results", {})  # results[kind][spec] = {battle number: points}
    activity = saved.setdefault("activity", {})  # same field/spec/battle keys as the scores; h2h keeps both sides
    saved["mid_swap_definition"] = "voluntary SWITCH actions after turn zero; replacements excluded"
    times = saved.setdefault("search_ms", {})
    # Exact frequencies of the rounded timings keep checkpoints small without dropping tail observations.
    for spec, recorded in times.items():
        if isinstance(recorded, list):  # resume checkpoints from before timing histograms
            times[spec] = dict(Counter(str(float(ms)) for ms in recorded))
    saved["timing_storage"] = "rounded_ms_counts"
    named = {"baseline": args.baseline, **{f"candidate {k + 1}": c for k, c in enumerate(args.candidates)}}
    plan = []
    for name, spec in named.items():
        for kind, count in (("h2h", args.pairings if name != "baseline" else 0), ("crowd", args.crowd),
                            ("people", args.people), ("pvpoke", args.pvpoke), ("reader", args.reader)):
            have = results.get(kind, {}).get(spec, {})
            counted = activity.get(kind, {}).get(spec, {})
            missing = [n for n in range(count) if str(n) not in have or str(n) not in counted]
            # Keep jobs contiguous, and never repeat completed battles when resuming with a different chunk size.
            while missing:
                start = missing[0]
                length = 1
                while length < min(args.chunk, len(missing)) and missing[length] == start + length:
                    length += 1
                plan.append((kind, spec, spec, args.baseline, start, length, args.seed))
                missing = missing[length:]
    print(f"{len(plan)} jobs to run on {args.workers} workers", flush=True)
    t0, last = time.time(), time.time()
    if plan:
        for result in run_jobs(job, plan, args.workers, setup, (args.field, args.pause_file, args.team_pool), spawn=True):
            collect(saved, result)
            if time.time() - last > 60:
                path.write_text(json.dumps(saved))
                last = time.time()
                print(f"  {sum(len(v) for r in results.values() for v in r.values())} results, "
                      f"{(time.time() - t0) / 60:.0f} min", flush=True)
    path.write_text(json.dumps(saved))

    def values(kind, spec):
        got = results.get(kind, {}).get(spec, {})
        return [got[k] for k in sorted(got, key=int)]

    print(f"\nbaseline: {args.baseline or 'the confirmed engine'}")
    head_rows = [row for spec in args.candidates for row in activity.get("h2h", {}).get(spec, {}).values()]
    if head_rows:
        print(f"  head to head, all candidates: baseline shields / shield prompts {shield_rate(head_rows, 'baseline')}")
    base = {kind: values(kind, args.baseline) for kind in ("crowd", "people", "pvpoke", "reader")}
    for kind, v in base.items():
        if v:
            print(f"  against the {kind}: {summary(v)}")
            rows = activity[kind][args.baseline]
            print(f"    baseline: {activity_summary(rows)}; shields / shield prompts {shield_rate(rows.values())}")
    for name, spec in named.items():
        if name == "baseline":
            continue
        print(f"\n{name}: {spec}")
        h2h = values("h2h", spec)
        if h2h:
            print(f"  head to head against the baseline, {len(h2h)} pairings both ways: {summary(h2h)}")
            rows = activity["h2h"][spec]
            print(f"    candidate: {activity_summary(rows)}; shields / shield prompts {shield_rate(rows.values())}")
            print(f"    baseline:  {activity_summary(rows, 'baseline')}; shields / shield prompts "
                  f"{shield_rate(rows.values(), 'baseline')}")
        for kind in ("crowd", "people", "pvpoke", "reader"):
            v = values(kind, spec)
            if v and len(v) == len(base[kind]):
                diff = [x - y for x, y in zip(v, base[kind])]
                m, h = estimate(diff)
                margin = " (margin unavailable)" if math.isnan(h) else f" ± {100 * h:.1f}"
                print(f"  against the {kind}: {summary(v)}, {100 * m:+.1f}{margin} points on the baseline")
                rows = activity[kind][spec]
                print(f"    candidate: {activity_summary(rows)}; shields / shield prompts {shield_rate(rows.values())}")
        t = np.array([float(ms) for ms, count in times.get(spec, {}).items() for _ in range(count)])
        if len(t):
            print(f"  search time per searched decision: median {np.median(t):.0f} ms, 99th percentile "
                  f"{np.percentile(t, 99):.0f}, worst {t.max():.0f} (this machine)")
    print(f"\nelapsed: {time.time() - t0:.1f} seconds")
    print(f"results: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
