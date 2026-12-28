"""The 2025 holdout: records, baselines, verdict wording and the freeze checks.

Protocol in notes/phase2_holdout_2025.md. Nothing here is specific to 2025; the runner is
scripts/phase2_holdout.py, and the dry run uses exactly the same functions on training races.
"""

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from pitwall import evaluation as ev
from pitwall import montecarlo as mc
from pitwall import replay as rp
from pitwall import strategy as sg

PASS, FAIL, INCONCLUSIVE = "PASS", "FAIL", "INCONCLUSIVE"
COVERAGE_LIMITS = {0.5: (0.42, 0.58), 0.8: (0.74, 0.86), 0.95: (0.91, 0.99)}  # positions and finish gaps
MIN_SHARE = 0.6  # of races
MARGIN = 0.05  # no worse than the baseline: 5% of its mean score
CONFIDENCE = 0.95
RULES = ("Position coverage", "Finish-gap coverage", "Positions (a)", "Positions (b)", "Finish gaps (a)", "Finish gaps (b)")


# --- Verdicts, with 95% intervals clustered by race ------------------------------------------

def _t(n: int) -> float:
    return float(stats.t.ppf((1 + CONFIDENCE) / 2, n - 1))


def label(met: bool, low: float, high: float, allowed: tuple[float, float]) -> str:
    """PASS if the committed rule is met; otherwise FAIL if [low, high] lies entirely outside the
    allowed range, INCONCLUSIVE if it still reaches it."""
    if met:
        return PASS
    return FAIL if (high < allowed[0] or low > allowed[1]) else INCONCLUSIVE


def combine(labels) -> str:
    """PASS only if every part passes; FAIL if any part fails; otherwise INCONCLUSIVE."""
    labels = list(labels)
    return PASS if all(x == PASS for x in labels) else FAIL if FAIL in labels else INCONCLUSIVE


def coverage(hits, races, limits: tuple[float, float]) -> dict:
    """Share of `hits`, with a race-clustered interval (t, races - 1 df)."""
    g = pd.DataFrame({"y": np.asarray(hits, dtype=float), "r": np.asarray(races)}).groupby("r")["y"].agg(["sum", "size"])
    n, G = g["size"].sum(), len(g)
    p = float(g["sum"].sum() / n)
    se = float(np.sqrt(G / (G - 1) * ((g["sum"] - p * g["size"]) ** 2).sum()) / n)
    low, high = max(p - _t(G) * se, 0.0), min(p + _t(G) * se, 1.0)
    met = limits[0] - 1e-12 <= p <= limits[1] + 1e-12
    return {"value": p, "se": se, "low": low, "high": high, "limits": limits, "n": int(n), "races": G, "label": label(met, low, high, limits)}


def better(sim: pd.Series, base: pd.Series) -> dict:
    """Rule (a): better by more than 2 SE, paired by race, and in at least 60% of races. Each part
    has its own label. The mean's interval is compared with "no difference"; the share's exact
    binomial interval with 60%."""
    d = sim - base
    n = len(d)
    mean, se, wins = float(d.mean()), float(d.std(ddof=1) / np.sqrt(n)), int((d < 0).sum())
    low, high = mean - _t(n) * se, mean + _t(n) * se
    size = label(mean < -2 * se, low, high, (-np.inf, 0.0))
    ci = stats.binomtest(wins, n).proportion_ci(CONFIDENCE, "exact")
    share = label(wins >= int(np.ceil(MIN_SHARE * n)), ci.low, ci.high, (MIN_SHARE, 1.0))
    return {"sim": float(sim.mean()), "base": float(base.mean()), "diff": mean, "se": se, "low": low, "high": high, "wins": wins, "races": n,
            "share_low": float(ci.low), "share_high": float(ci.high), "size": size, "share": share, "label": combine([size, share])}


def no_worse(sim: pd.Series, base: pd.Series) -> dict:
    """Rule (b): the 95% upper bound of the difference is below 5% of the baseline's mean score."""
    d = sim - base
    n = len(d)
    mean, se = float(d.mean()), float(d.std(ddof=1) / np.sqrt(n))
    low, high, limit = mean - _t(n) * se, mean + _t(n) * se, MARGIN * float(base.mean())
    return {"sim": float(sim.mean()), "base": float(base.mean()), "diff": mean, "se": se, "low": low, "high": high, "limit": limit,
            "wins": int((d < 0).sum()), "races": n, "label": label(high < limit, low, high, (-np.inf, limit))}


# --- One race-cut ----------------------------------------------------------------------------

def record(held: pd.DataFrame, frac: float, parts: dict, results: pd.DataFrame, timeline: pd.Series, vsc: list,
           seed: list, spread: mc.Spread | None = None, runs: int = 0, compounds=sg.BASE) -> dict | None:
    """The truth, the A2 replay and the carry-forward of one race-cut and, with `spread`, the
    simulator's runs. `parts`: model, comps, traffic. None if a red flag on the cut lap leaves
    nothing to replay."""
    model, comps, traffic = parts["model"], parts["comps"], parts["traffic"]
    cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
    if timeline.get(cut) == "RED":
        return None
    neutral = mc.prepare(held, cut, model, comps, timeline, traffic, vsc, mc.ZERO, seed=seed)
    zero = mc.simulate(neutral, comps, traffic, mc.ZERO, 1, seed=seed)
    cars = neutral["cars"]
    cls = mc.actual_classification(held, results, cut, timeline)
    no_time = [c for c, v in zip(cars, zero["final"][0]) if np.isnan(v)]  # a missing plan lap, as in stage B
    cls = cls.drop(index=[c for c in no_time if c in cls.index])
    cls["Place"] = np.arange(1, len(cls) + 1)
    cols = np.array([cars.index(c) for c in cls.index])
    act = rp.actual_state(held, results, cut, timeline)["finish"]["LeadLap"]
    lead = [c for c in cls.index if c in act.index]
    lcols = np.array([cars.index(c) for c in lead], dtype=int)
    start = neutral["t0"].to_numpy(dtype=float)  # carry-forward: order and gaps at the cut
    out = {"RaceId": int(held["RaceId"].iloc[0]), "Track": held["Track"].iloc[0], "Cut": frac, "CutLap": cut, "Cars": list(cls.index),
           "Place": cls["Place"].to_numpy(), "Lead": lead, "NoTime": no_time,
           "GapActual": (act[lead] - act[lead].min()).to_numpy(dtype=float) if lead else np.zeros(0),
           "A2Pos": mc.ranks(mc.order_keys(zero)[:, cols])[0], "A2Gap": mc.gaps(zero, lcols)[0] if lead else np.zeros(0),
           "CarryPos": mc.ranks(start[None, cols])[0], "CarryGap": start[lcols] - start[lcols].min() if lead else np.zeros(0)}
    if spread is not None:
        prep = mc.prepare(held, cut, model, comps, timeline, traffic, vsc, spread, seed=seed, compounds=compounds, draws="lap")
        sim = mc.simulate(prep, comps, traffic, spread, runs, seed=seed)
        out["Pos"] = mc.ranks(mc.order_keys(sim)[:, cols]).astype(np.int16)
        out["Gap"] = mc.gaps(sim, lcols).astype(np.float32) if lead else np.zeros((runs, 0), dtype=np.float32)
    return out


def errors_of(rec: dict) -> dict:
    """Past errors of the two point predictions for one race-cut (actual minus predicted)."""
    return {"RaceId": rec["RaceId"], "Cut": rec["Cut"], "A2Pos": rec["Place"] - rec["A2Pos"], "A2Gap": rec["GapActual"] - rec["A2Gap"],
            "CarryPos": rec["Place"] - rec["CarryPos"], "CarryGap": rec["GapActual"] - rec["CarryGap"]}


def score(records: list[dict], errors: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per car: RPS and PIT for positions, CRPS and interval hits for finish gaps, for the
    simulator, the A2 point, A2 plus past errors and carry-forward plus past errors. A record's
    own race never supplies its past errors."""
    rng = np.random.default_rng(99)
    cars, gaps = [], []
    for r in records:
        pool = {k: np.concatenate([e[k] for e in errors if e["Cut"] == r["Cut"] and e["RaceId"] != r["RaceId"]])
                for k in ("A2Pos", "A2Gap", "CarryPos", "CarryGap")}
        K = len(r["Place"])
        probs = mc.position_probs(r["Pos"].T, K)
        for j, y in enumerate(int(v) for v in r["Place"]):
            row = {"RaceId": r["RaceId"], "Cut": r["Cut"], "Car": r["Cars"][j], "Sim": mc.rps(probs[j], y),
                   "A2": mc.rps(np.eye(K)[int(r["A2Pos"][j]) - 1], y), "PIT": mc.randomised_pit(probs[j], y, rng.random())}
            for name in ("A2", "Carry"):
                p = mc.position_probs(np.clip(int(r[f"{name}Pos"][j]) + pool[f"{name}Pos"], 1, K), K)[0]
                row[f"{name}Err"] = mc.rps(p, y)
            cars.append(row)
        for j, car in enumerate(r["Lead"]):
            s, y = r["Gap"][:, j].astype(float), float(r["GapActual"][j])
            row = {"RaceId": r["RaceId"], "Cut": r["Cut"], "Car": car, "Sim": mc.crps(s, y), "A2": abs(float(r["A2Gap"][j]) - y)}
            for name in ("A2", "Carry"):
                row[f"{name}Err"] = mc.crps(r[f"{name}Gap"][j] + pool[f"{name}Gap"], y)
            for lv in mc.LEVELS:
                lo, hi = np.nanquantile(s, [(1 - lv) / 2, (1 + lv) / 2])
                row[f"In{int(lv * 100)}"] = lo <= y <= hi
            gaps.append(row)
    cars, gaps = pd.DataFrame(cars), pd.DataFrame(gaps)
    for lv in mc.LEVELS:
        cars[f"In{int(lv * 100)}"] = (cars["PIT"] >= (1 - lv) / 2) & (cars["PIT"] <= (1 + lv) / 2)
    return cars, gaps


def per_race(d: pd.DataFrame, col: str) -> pd.Series:
    """Mean over cars per race-cut, then over the race's cuts (as stage B)."""
    return d.groupby(["RaceId", "Cut"])[col].mean().groupby("RaceId").mean()


def judge(cars: pd.DataFrame, gaps: pd.DataFrame) -> dict:
    out = {"coverage": {}, "rules": {}}
    for name, d in (("Position coverage", cars), ("Finish-gap coverage", gaps)):
        c = {lv: coverage(d[f"In{int(lv * 100)}"], d["RaceId"], COVERAGE_LIMITS[lv]) for lv in mc.LEVELS}
        out["coverage"][name] = c
        out["rules"][name] = combine(x["label"] for x in c.values())
    for name, d in (("Positions", cars), ("Finish gaps", gaps)):
        sim = per_race(d, "Sim")
        out[f"{name} (a)"], out[f"{name} (b)"] = better(sim, per_race(d, "A2")), no_worse(sim, per_race(d, "A2Err"))
        out[f"{name} (carry)"] = better(sim, per_race(d, "CarryErr"))
        for part in ("(a)", "(b)"):
            out["rules"][f"{name} {part}"] = out[f"{name} {part}"]["label"]
    out["all"] = combine(out["rules"][k] for k in RULES)
    return out


# --- Undercut check --------------------------------------------------------------------------

def mix_spreads(lo: mc.Spread, hi: mc.Spread, total: int, cut: int) -> mc.Spread:
    """Variances linear in the cut lap between the 25% and 50% cuts (stage C rules, section 4)."""
    from dataclasses import replace
    w = sg.cut_weight(total, cut)
    if w in (0.0, 1.0):
        return hi if w else lo
    return replace(lo, **{k: (1 - w) * getattr(lo, k) + w * getattr(hi, k) for k in ("tau2", "s2", "slope_var")})


def undercut_p(held, pair: dict, parts: dict, spread: mc.Spread, timeline, vsc, runs: int) -> float:
    """Simulated P(A ahead of B at the end of B's out-lap), cut at A's in-lap."""
    A, B, la, lb = (int(pair[k]) for k in ("A", "B", "InA", "InB"))
    seed = [int(pair["RaceId"]), A, la, 7]
    prep = mc.prepare(held, la, parts["model"], parts["comps"], timeline, parts["traffic"], vsc, spread, seed=seed, compounds=sg.BASE, draws="lap")
    if A not in prep["cars"] or B not in prep["cars"] or lb + 1 > prep["last"]:
        return np.nan
    end = mc.simulate(prep, parts["comps"], parts["traffic"], spread, runs, seed=seed, history=True)["history"][lb + 1]
    return float((end[:, prep["cars"].index(A)] < end[:, prep["cars"].index(B)]).mean())


def logistic_fit(x, y, iters: int = 50) -> np.ndarray:
    X = np.column_stack([np.ones(len(x)), np.asarray(x, dtype=float)])
    beta = np.zeros(2)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ beta))
        beta = beta + np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]) + 1e-9 * np.eye(2), X.T @ (np.asarray(y, dtype=float) - p))
    return beta


def judge_undercut(pairs: pd.DataFrame, base_rate: float, beta: np.ndarray) -> dict:
    """Brier per race against the frozen base rate and gap-only logistic. `pairs`: P, Gap, Success."""
    d = pairs.dropna(subset=["P"]).copy()
    y = d["Success"].astype(float)
    logit = 1 / (1 + np.exp(-(beta[0] + beta[1] * d["Gap"])))
    per = pd.DataFrame({"r": d["RaceId"], "Sim": (d["P"] - y) ** 2, "Base": (base_rate - y) ** 2, "Logit": (logit - y) ** 2}).groupby("r").mean()
    a, b = better(per["Sim"], per["Base"]), no_worse(per["Sim"], per["Logit"])
    return {"base": a, "logit": b, "pairs": len(d), "races": len(per), "label": combine([a["label"], b["label"]])}


# --- Freezing --------------------------------------------------------------------------------

def file_sha(path: Path) -> str:
    """SHA-256 of a file; line endings are normalised in text files, so a checkout doesn't matter."""
    data = Path(path).read_bytes()
    if Path(path).suffix in (".py", ".json", ".csv", ".txt", ".md"):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def committed(root: Path, *paths: str) -> list[str]:
    """Those of `paths` that aren't in HEAD exactly as they are on disk."""
    bad = []
    for p in paths:
        known = subprocess.run(["git", "cat-file", "-e", f"HEAD:{p}"], cwd=root, capture_output=True).returncode == 0
        same = known and subprocess.run(["git", "diff", "--quiet", "HEAD", "--", p], cwd=root, capture_output=True).returncode == 0
        if not same:
            bad.append(p)
    return bad


def freeze_problems(root: Path, manifest_path: str, settings: dict, versions: dict) -> list[str]:
    """Every way the frozen files, settings, code or library versions differ from the committed
    manifest. Empty means the run may go ahead."""
    full = Path(root) / manifest_path
    if not full.exists():
        return [f"{manifest_path} is missing"]
    m = json.loads(full.read_text(encoding="utf-8"))
    out = [f"{p}: not committed as it is on disk" for p in committed(root, manifest_path, *m["code"])]
    for group in ("code", "frozen"):
        for p, sha in m[group].items():
            f = Path(root) / p
            if not f.exists():
                out.append(f"{p}: missing")
            elif file_sha(f) != sha:
                out.append(f"{p}: changed since it was frozen")
    now = json.loads(json.dumps(settings))
    out += [f"setting {k}: {now.get(k)!r}, frozen {m['settings'].get(k)!r}" for k in sorted({*now, *m["settings"]})
            if now.get(k) != m["settings"].get(k)]
    out += [f"version of {k}: {versions.get(k)}, frozen {v}" for k, v in m["versions"].items() if versions.get(k) != v]
    return out


def table_sha(table: pd.DataFrame) -> str:
    """Hash of a lap table's contents."""
    return hashlib.sha256(pd.util.hash_pandas_object(table.reset_index(drop=True), index=False).to_numpy().tobytes()).hexdigest()
