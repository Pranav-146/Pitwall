import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pitwall import holdout as ho

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import phase2_holdout as run  # noqa: E402


def series(values):
    return pd.Series(np.asarray(values, dtype=float))


# --- Verdict wording -------------------------------------------------------------------------

def test_a_met_rule_passes_even_when_the_interval_leaves_the_limits():
    assert ho.label(True, 0.30, 0.90, (0.42, 0.58)) == ho.PASS


@pytest.mark.parametrize("low, high, want", [(0.59, 0.70, ho.FAIL), (0.57, 0.70, ho.INCONCLUSIVE), (0.30, 0.41, ho.FAIL), (0.30, 0.43, ho.INCONCLUSIVE)])
def test_a_missed_rule_fails_only_when_the_interval_is_entirely_outside(low, high, want):
    assert ho.label(False, low, high, (0.42, 0.58)) == want


def test_all_rules_need_every_pass_and_inconclusive_never_becomes_one():
    P, F, I = ho.PASS, ho.FAIL, ho.INCONCLUSIVE
    assert ho.combine([P, P]) == P
    assert ho.combine([P, I]) == I
    assert ho.combine([I, F, P]) == F


def test_coverage_interval_is_clustered_by_race():
    hits, races = np.tile([1, 0], 100), np.repeat(np.arange(10), 20)
    even = ho.coverage(hits, races, (0.42, 0.58))
    assert even["value"] == 0.5 and even["se"] == pytest.approx(0) and even["label"] == ho.PASS
    whole = ho.coverage(np.repeat([1, 0], 100), races, (0.42, 0.58))  # same share, but all or nothing per race
    assert whole["se"] == pytest.approx(np.sqrt(10 / 9 * 10 * 100) / 200)


def test_coverage_limits_include_their_ends():
    hits = np.r_[np.ones(58), np.zeros(42)]
    assert ho.coverage(np.tile(hits, 2), np.repeat([1, 2], 100), (0.42, 0.58))["label"] == ho.PASS


def test_better_needs_both_the_size_and_the_share():
    base = series(np.zeros(20))
    assert ho.better(series(np.r_[-np.ones(12), np.full(8, 0.01)]), base)["label"] == ho.PASS  # 12 of 20 is exactly 60%
    few = ho.better(series(np.r_[-np.ones(11), np.full(9, 0.01)]), base)
    assert few["size"] == ho.PASS and few["share"] == ho.INCONCLUSIVE and few["label"] == ho.INCONCLUSIVE
    rare = ho.better(series(np.r_[np.full(5, -10.0), np.full(15, 0.01)]), base)
    assert rare["share"] == ho.FAIL and rare["label"] == ho.FAIL
    assert ho.better(series(1 + 0.1 * np.arange(20)), base)["size"] == ho.FAIL


def test_no_worse_is_judged_against_the_margin_not_zero():
    base = series(np.full(20, 10.0))
    noise = np.tile([-0.1, 0.1], 10)
    assert ho.no_worse(base + 0.3 + noise, base)["label"] == ho.PASS  # worse, but by less than 5%
    assert ho.no_worse(base + 0.48 + noise, base)["label"] == ho.INCONCLUSIVE
    assert ho.no_worse(base + 1.0 + noise, base)["label"] == ho.FAIL


# --- Scoring ---------------------------------------------------------------------------------

def fake_record(race, cut=0.25, cars=4, runs=200):
    rng = np.random.default_rng(race)
    place = np.arange(1, cars + 1)
    gap = np.arange(cars) * 5.0
    return {"RaceId": race, "Cut": cut, "Cars": list(range(cars)), "Lead": list(range(cars)), "NoTime": [], "Place": place, "GapActual": gap,
            "A2Pos": place, "A2Gap": gap + race % 3, "CarryPos": place[::-1], "CarryGap": gap[::-1] * 1.0,
            "Pos": np.argsort(np.argsort(rng.normal(place, 1, (runs, cars)), axis=1), axis=1) + 1, "Gap": rng.normal(gap, 2, (runs, cars))}


def test_past_errors_never_come_from_the_scored_race():
    recs = [fake_record(r) for r in (1, 2, 3)]
    errors = [ho.errors_of(r) for r in recs]
    before = ho.score(recs[:1], errors)
    errors[0] = {**errors[0], "A2Gap": errors[0]["A2Gap"] + 1000, "CarryPos": errors[0]["CarryPos"] + 3}
    for a, b in zip(before, ho.score(recs[:1], errors)):
        pd.testing.assert_frame_equal(a, b)
    errors[1] = {**errors[1], "A2Gap": errors[1]["A2Gap"] + 1000}
    assert not before[1]["A2Err"].equals(ho.score(recs[:1], errors)[1]["A2Err"])


def test_carry_comparison_is_reported_outside_the_verdict():
    recs = [fake_record(r, c) for r in range(1, 9) for c in (0.25, 0.5)]
    j = ho.judge(*ho.score(recs, [ho.errors_of(r) for r in recs]))
    assert set(j["rules"]) == set(ho.RULES) and "Positions (carry)" in j
    assert j["all"] == ho.combine(j["rules"].values())


# --- Freezing --------------------------------------------------------------------------------

@pytest.fixture
def repo(tmp_path):
    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init")
    (tmp_path / "code.py").write_bytes(b"x = 1\n")
    (tmp_path / "model.pkl").write_bytes(b"model")
    m = {"settings": {"runs": 1000, "cuts": [0.25, 0.5]}, "versions": {"numpy": "2"},
         "code": {"code.py": ho.file_sha(tmp_path / "code.py")}, "frozen": {"model.pkl": ho.file_sha(tmp_path / "model.pkl")}}
    (tmp_path / "m.json").write_text(json.dumps(m))
    git("add", "code.py", "m.json")
    git("commit", "-m", "x")
    return tmp_path, git


def problems(root, runs=1000, numpy="2"):
    return ho.freeze_problems(root, "m.json", {"runs": runs, "cuts": (0.25, 0.5)}, {"numpy": numpy})


def test_freeze_check_accepts_the_committed_version(repo):
    assert problems(repo[0]) == []


def test_freeze_check_refuses_changed_settings_versions_files_and_code(repo):
    root, git = repo
    assert "setting runs" in problems(root, runs=500)[0]
    assert "version of numpy" in problems(root, numpy="3")[0]
    (root / "model.pkl").write_bytes(b"other")
    assert problems(root) == ["model.pkl: changed since it was frozen"]
    (root / "model.pkl").unlink()
    assert problems(root) == ["model.pkl: missing"]
    (root / "model.pkl").write_bytes(b"model")
    (root / "code.py").write_bytes(b"x = 2\n")
    assert len(problems(root)) == 2  # not committed, and not what was frozen
    git("commit", "-am", "changed")
    assert problems(root) == ["code.py: changed since it was frozen"]  # committing a change doesn't get round the freeze
    (root / "m.json").unlink()
    assert problems(root) == ["m.json is missing"]


def test_committed_needs_the_file_in_head_as_it_is_on_disk(repo):
    root, git = repo
    (root / "list.json").write_text("[]")
    assert ho.committed(root, "list.json") == ["list.json"]
    git("add", "list.json")
    assert ho.committed(root, "list.json") == ["list.json"]  # staged isn't committed
    git("commit", "-m", "list")
    assert ho.committed(root, "list.json") == []
    (root / "list.json").write_text("[1]")
    assert ho.committed(root, "list.json") == ["list.json"]


def test_table_hash_sees_one_changed_value():
    t = pd.DataFrame({"a": [1.0, 2.0], "b": ["x", None]})
    assert ho.table_sha(t) == ho.table_sha(t.copy())
    assert ho.table_sha(t) != ho.table_sha(t.assign(a=[1.0, 2.1]))


# --- The runner's gates ----------------------------------------------------------------------

def forbid(monkeypatch, *names):
    for n in names:
        monkeypatch.setattr(run, n, lambda *a, **k: pytest.fail(f"{n} was called"))


@pytest.mark.parametrize("step", ["--audit", "--score", "--report"])
def test_nothing_from_2025_runs_without_a_committed_approval(monkeypatch, step):
    forbid(monkeypatch, "race_calendar", "openf1_table", "load_results", "build_lap_table", "score", "report")
    monkeypatch.setattr(run.ho, "committed", lambda root, *p: list(p))
    monkeypatch.setattr(sys, "argv", ["x", step])
    with pytest.raises(SystemExit, match="approval"):
        run.main()


@pytest.fixture
def mode(monkeypatch, tmp_path):
    files = {"list": tmp_path / "list.json", "out": tmp_path / "out.pkl", "started": tmp_path / "started.txt", "report": tmp_path / "r.md", "title": "test"}
    monkeypatch.setitem(run.MODES, "holdout", files)
    monkeypatch.setattr(run, "REPO_ROOT", tmp_path)
    return files


def test_scoring_needs_a_committed_list_and_happens_once(monkeypatch, mode):
    with pytest.raises(SystemExit, match="run the audit first"):
        run.score("holdout")
    mode["list"].write_text('{"races": []}')
    monkeypatch.setattr(run.ho, "committed", lambda root, *p: list(p))
    with pytest.raises(SystemExit, match="must be committed"):
        run.score("holdout")
    assert not mode["started"].exists()
    mode["started"].write_text("x")
    with pytest.raises(SystemExit, match="already started"):
        run.score("holdout")
    mode["out"].write_text("x")
    with pytest.raises(SystemExit, match="scored once"):
        run.score("holdout")


def audited(monkeypatch, share=1.0, reasons=(), table=None, name="Somewhere"):
    monkeypatch.setattr(run, "completeness", lambda *a: share)
    audit = run.ql.RaceAudit(2024, 1, name, 1)
    audit.reasons += list(reasons)
    monkeypatch.setattr(run.ql, "audit_race", lambda *a: audit)
    build = table if callable(table) else lambda rows: table
    monkeypatch.setattr(run, "build_lap_table", build)
    return run.audit_one(2024, 1, name, 1)


def test_audit_uses_dry_races_and_quarantines_incomplete_ones(monkeypatch):
    dry, wet = pd.DataFrame({"is_wet": [False, False]}), pd.DataFrame({"is_wet": [False, True]})
    assert audited(monkeypatch, table=dry)["use"]
    assert not audited(monkeypatch, table=wet)["use"]
    assert audited(monkeypatch, share=0.55, table=dry)["status"] == "quarantined"
    assert audited(monkeypatch, reasons=["bad stints"], table=dry)["status"] == "quarantined"
    for name in ("Monaco", "Qatar"):
        assert audited(monkeypatch, table=dry, name=name)["status"] == "excluded"


def test_only_data_faults_quarantine_a_race(monkeypatch):
    def raising(err):
        def f(rows):
            raise err
        return f
    assert audited(monkeypatch, table=raising(ValueError("10 laps became 11")))["status"] == "quarantined"
    for err in (json.JSONDecodeError("cut short", "", 0), ConnectionError("offline"), KeyError("bug")):
        with pytest.raises(type(err)):
            audited(monkeypatch, table=raising(err))


def test_audit_refuses_missing_allocation_rows(monkeypatch, mode):
    forbid(monkeypatch, "audit_one")
    monkeypatch.setattr(run.ho, "committed", lambda root, *p: [])
    monkeypatch.setattr(run, "ALLOCATION", mode["list"].parent / "a.csv")
    pd.DataFrame({"year": [2024], "round": [1]}).to_csv(run.ALLOCATION, index=False)
    with pytest.raises(SystemExit, match="allocation rows missing"):
        run.audit("holdout", pd.DataFrame({"Year": [2099], "Round": [1], "Race": ["Somewhere"], "SessionKey": [1]}))
    assert not mode["list"].exists()


def test_the_dry_run_is_labelled_and_uses_no_2025_race():
    m, real = run.MODES["dry run"], run.MODES["holdout"]
    assert all(y < 2025 for y, _ in run.DRY_RACES)
    assert "NOT a holdout" in m["title"]
    assert not {m[k] for k in ("list", "out", "started", "report")} & {real[k] for k in ("list", "out", "started", "report")}
