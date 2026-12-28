"""Run with the dashboard's environment, in parallel: .venv-app/Scripts/python -m pytest app/tests -n 8"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from pitwall import display as dp

ROOT = Path(__file__).resolve().parents[2]
VIEWS = ROOT / "app" / "views"
D = dp.load(ROOT / "app" / "data")
RACES = D["races"].set_index("race_id")
ANSWERED = D["stops"][D["stops"]["status"] == dp.ANSWERED]


def open_page(name, **state):
    at = AppTest.from_file(str(VIEWS / f"{name}.py"), default_timeout=30)
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, at.exception
    return at


def visible(at) -> str:
    """Everything written on the page outside the click-to-open boxes."""
    hidden = {id(x) for box in at.expander for kind in ("markdown", "caption") for x in getattr(box, kind)}
    kinds = ("title", "header", "subheader", "markdown", "caption", "warning", "error", "info")
    return "\n".join(x.value for kind in kinds for x in getattr(at, kind) if id(x) not in hidden)


def notes_shown(at):
    text = visible(at).lower()
    boxes = " ".join(x.value.lower() for x in (*at.warning, *at.error))
    assert "not confirmed on 2025" in boxes and "inconclusive" in boxes, "the 2025 note is missing"
    assert "hindsight" in text and ("not a race forecast" in text or "not a test of forecasting" in text), "the hindsight note is missing"


@pytest.mark.parametrize("name", ["replay", "stops", "results", "method"])
def test_page_loads_with_its_notes(name):
    at = open_page(name)
    notes_shown(at)
    assert "validated" not in visible(at).lower()
    assert any("Not associated with Formula 1" in c.value for c in at.caption)


def test_the_app_itself_starts():
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception and at.title[0].value.startswith("Pitwall")


def test_opens_on_the_first_2025_race_at_half_distance():
    at = open_page("replay")
    first = min(r for r in RACES.index if RACES.loc[r, "set"] == dp.HOLDOUT)
    assert at.selectbox(key="race").value == first and at.radio(key="cut").value == 0.5


def linked(**params):
    at = AppTest.from_file(str(VIEWS / "replay.py"), default_timeout=30)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("race,cut", [(202505, 25), (202319, 50), (202524, 50), (202301, 25)])
def test_a_link_opens_its_race_and_cut(race, cut):
    at = linked(race=str(race), cut=str(cut))
    assert (at.selectbox(key="race").value, at.radio(key="cut").value) == (race, cut / 100)
    notes_shown(at)
    at = at.selectbox(key="race").set_value(202516).run()  # the menus still work, and the address follows
    assert not at.exception and at.selectbox(key="race").value == 202516
    assert at.query_params["race"] in ("202516", ["202516"]) and at.query_params["cut"] in (str(cut), [str(cut)])


@pytest.mark.parametrize("params", [
    {"race": "202510", "cut": "50"},  # Canada 2025 isn't in the files
    {"race": "202417", "cut": "50"},  # a 2024 test race
    {"race": "abc", "cut": "33"}, {"race": "", "cut": ""}, {"race": "-1", "cut": "0.5"}, {"race": "202502.0"}, {"cut": "nan"},
    {"race": "9" * 5000}, {"race": "<script>alert(1)</script>", "cut": "../../data"}, {"other": "x"}])
def test_a_bad_link_opens_the_default(params):
    at = linked(**params)
    assert (at.selectbox(key="race").value, at.radio(key="cut").value) == (202502, 0.5)
    assert "script" not in visible(at)


def test_a_half_good_link_keeps_the_good_half():
    at = linked(race="202505", cut="99")
    assert (at.selectbox(key="race").value, at.radio(key="cut").value) == (202505, 0.5)


def test_races_have_their_full_names():
    at = open_page("results", score="Finish gaps", baseline="single_replay")
    lost = next(m.value for m in at.markdown if "It lost in" in m.value).split("**")[3]
    assert all(x.endswith(" GP") for x in lost.split(", "))
    assert at.dataframe[-1].value["Race"].str.endswith(" GP").all()
    left_out = next(m.value for m in at.markdown if m.value.startswith("| Race | Why |")).splitlines()[2:]
    assert len(left_out) == 8 and all(x.split(" | ")[0].endswith(" GP") for x in left_out)
    assert all(" GP 20" in o for page in ("replay", "stops") for o in open_page(page).selectbox(key="race").options)


def test_every_race_is_offered():
    assert len(open_page("replay").selectbox(key="race").options) == len(RACES) == 47


@pytest.mark.parametrize("race", list(RACES.index))
def test_every_race_and_cut(race):
    for cut in (0.25, 0.5):
        at = open_page("replay", race=race, cut=cut)
        text = visible(at)
        notes_shown(at)
        assert ("2025 HOLDOUT RACE" in text) == (race // 100 == 2025) and ("TRAINING RACE" in text) == (race // 100 != 2025)
        t = D["replay"][(D["replay"]["race_id"] == race) & (D["replay"]["cut"] == cut)]
        for kind, actual in (("place", "actual_place"), ("gap", "actual_gap")):
            s = t[t[actual].notna()]
            miss = s[(s[actual] < s[f"{kind}_lo80"]) | (s[actual] > s[f"{kind}_hi80"])]
            said = next(m.value for m in at.markdown if m.value.startswith(f"**{len(s) - len(miss)} of {len(s)}** drivers") and all(f"**{n}**" in m.value for n in miss["driver"]))
            assert said.count("range ") == len(miss)  # every miss is named
        at_end = RACES.loc[race, "end25_lap" if cut == 0.25 else "end50_lap"] == RACES.loc[race, "laps"]
        assert ("A red flag ended this comparison early" in text) == (not at_end)
        moved = t[t["official_place"].notna() & (t["official_place"] != t["actual_place"])]
        assert ("differ from the official result" in text) == bool(len(moved))
        assert all(f"{m.driver} is shown {m.actual_place}, officially {m.official_place:.0f}" in text for m in moved.itertuples())
        assert "**How often these ranges are right**" in text


def test_mexico_2023_says_what_is_different():
    early = visible(open_page("replay", race=202319, cut=0.25))
    assert "stops at lap 32 of 71" in early and "Position at lap 32" in early and "Finishing position" not in early
    text = visible(open_page("replay", race=202319, cut=0.5))
    assert "ALO is shown 16, officially 18" in text and "Alonso withdrew" in text


def test_chart_marks_misses_with_a_shape():
    import charts
    row = {"actual": 9, "miss": True, "label": "9 AAA ✕", **{f"{s}{lv}": v for lv in dp.LEVELS for s, v in (("lo", 2), ("hi", 4))}}
    spec = charts.ranges(pd.DataFrame([row]), "x", [], True).to_dict()
    kinds = [x["mark"]["type"] for x in spec["layer"]]
    assert kinds == ["rule", "bar", "bar", "point", "text"] and spec["layer"][4]["mark"]["text"] == charts.MISS


def in_order(at) -> list[tuple[str, str]]:
    """Every element outside the click-to-open boxes, in reading order: its kind and its text."""
    out = []

    def walk(node):
        for x in getattr(node, "children", {}).values():
            if hasattr(x, "children"):
                if x.type != "expander":
                    walk(x)
            else:
                out.append((x.type, str(getattr(x, "value", "")) if x.type in ("markdown", "caption", "warning", "subheader", "info") else ""))
    walk(at.main)
    return out


@pytest.mark.parametrize("verdict", ["a", "b", "c"])
def test_the_answer_and_chart_come_first_then_the_detail(verdict):
    stop = ANSWERED[ANSWERED["verdict"] == verdict].iloc[0]
    seen = in_order(open_page("stops", race=int(stop["race_id"]), driver=stop["driver"], lap=int(stop["in_lap"])))

    def at(kind, start=""):
        return next(i for i, (k, text) in enumerate(seen) if kind in k and text.startswith(start))
    chart = at("vega_lite_chart")
    assert at("warning", "**Not confirmed on 2025.**") < at("markdown", "### ") < chart
    assert chart < at("markdown", "**Caveats on this answer**") and chart < at("markdown", '**"Clearly better"**')
    assert chart - at("markdown", "### ") <= 3  # only a sentence and the "up is good" line between them
    if verdict == "c":
        assert chart < at("markdown", "Another lap would be clearly better under these")


def test_replay_says_the_results_are_saved():
    at = open_page("replay")
    assert "race simulator" in at.title[0].value
    assert "saved results from 1,000 simulated runs, and nothing is simulated live" in visible(at)


def test_default_shows_answered_stops_only():
    at = open_page("stops")
    assert at.toggle(key="all").value is False
    assert len(at.selectbox(key="race").options) == ANSWERED["race_id"].nunique()
    assert not any("Can't answer" in x.value for x in at.info)
    text = visible(at)
    assert "41 of 1,117 stops can be answered" in text and "at least 1 second" in text and "80% of runs" in text and "seven tyre assumptions" in text


@pytest.mark.parametrize("stop", list(ANSWERED.itertuples()), ids=lambda s: f"{s.race_id}-{s.driver}-{s.in_lap}")
def test_every_answered_stop_with_all_its_caveats(stop):
    at = open_page("stops", race=stop.race_id, driver=stop.driver, lap=stop.in_lap)
    assert (at.selectbox(key="race").value, at.selectbox(key="driver").value, at.selectbox(key="lap").value) == (stop.race_id, stop.driver, stop.in_lap)
    text = visible(at)
    notes_shown(at)
    want = {"b": "Among the best: no other lap was clearly better", "c": "No clear best", "a": "Another lap was clearly better"}[stop.verdict]
    assert f"### {want}" in text and "Up is good" in text
    for code in dp.caveats_for(stop.race_id, stop.car, stop.in_lap, stop.neutral_laps, bool(stop.lapped_near)).split(";"):
        assert dp.CAVEATS[code] in text, code


def test_the_switch_shows_every_stop_with_a_reason():
    seen = 0
    for race in D["stops"]["race_id"].unique():
        s = D["stops"][D["stops"]["race_id"] == race]
        at = open_page("stops", all=True, race=race)
        assert set(at.selectbox(key="driver").options) == set(s["driver"])
        table = at.dataframe[-1].value
        assert len(table) == len(s) and table["Result"].str.startswith("Can't answer: ").sum() == (s["status"] == dp.CANT).sum()
        seen += len(table)
    assert seen == 1117


@pytest.mark.parametrize("reason", list(dp.REASONS))
def test_an_unanswerable_stop_gives_no_answer(reason):
    s = D["stops"][D["stops"]["reason"] == reason].iloc[0]
    at = open_page("stops", all=True, race=int(s["race_id"]), driver=s["driver"], lap=int(s["in_lap"]))
    text = visible(at)
    assert dp.REASONS[reason] in text and "Up is good" not in text and "### " not in text


def test_no_2025_stop_is_offered():
    assert not any("2025" in o for o in open_page("stops", all=True).selectbox(key="race").options)


def test_results_put_the_verdict_first_and_name_the_losses():
    at = open_page("results")
    assert at.error[0].value.startswith("## INCONCLUSIVE") and "86.8%" in at.error[0].value and "401 of 462" in at.error[0].value
    assert [h.value for h in at.header][0] == "What did hold up"
    rules = D["rules"][D["rules"]["set"] == dp.HOLDOUT]
    pairs = {"single_replay": ("main", "better"), "replay_past_errors": ("main", "no worse"), "carry_past_errors": ("carry-forward", "better")}
    for q in ("Positions", "Finish gaps"):
        for col, (group, claim) in pairs.items():
            at = open_page("results", score=q, baseline=col)
            r = rules[(rules["group"] == group) & (rules["claim"] == claim) & (rules["quantity"] == q)].iloc[0]
            text = visible(at)
            assert f"**{r['better_in']} of 16** races" in text and ("It lost in" in text) == (r["better_in"] < 16)


def test_shown_coverage_equals_the_published_report():
    """Every coverage figure, interval included, against the report's own three decimals."""
    text = (ROOT / "notes" / "phase2_holdout_2025_result.md").read_text(encoding="utf-8").split("## Against")[0]
    want = [[float(x) for x in m] for m in re.findall(r"coverage \| \d+% \| ([\d.]+) \| ([\d.]+) to ([\d.]+) \|", text)]
    table = open_page("results").dataframe[0].value
    got = [[round(float(x) / 100, 3) for x in re.findall(r"([\d.]+)%", f"{a} {b}")] for a, b in zip(table["2025"], table["95% interval"])]
    assert len(want) == 6 and got == want


def test_the_short_note_matches_the_data():
    c = D["coverage"]
    r = c[(c["set"] == dp.HOLDOUT) & (c["cut"] == "all") & (c["quantity"] == "finish gap") & (c["level"] == 80)].iloc[0]
    assert f"{r['published_hits'] / r['n']:.1%}" == "86.8%" and r["limit_hi"] == 0.86 and r["result"] == "INCONCLUSIVE"


GUARD = '''
import sys
seen, root, out = set(), sys.argv[1], []
def hook(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        seen.add(str(args[0]).replace("\\\\", "/"))
    if event in ("socket.connect", "socket.getaddrinfo"):
        out.append((event, str(args[1:] if event == "socket.connect" else args)))
sys.addaudithook(hook)
from streamlit.testing.v1 import AppTest
sys.path[:0] = [root + "/app", root + "/src"]
at = AppTest.from_file(root + "/app/streamlit_app.py", default_timeout=60).run()
assert not at.exception, at.exception
for v in ("replay", "stops", "results", "method"):
    at = AppTest.from_file(f"{root}/app/views/{v}.py", default_timeout=60).run()
    assert not at.exception, at.exception
print("FILES", sorted({p.split("/app/data/")[1] for p in seen if "/app/data/" in p}))
print("PROJECT_DATA", sorted(p for p in seen if p.lower().startswith(sys.argv[2].lower() + "/data/")))
print("OUTSIDE", [x for x in out if "127.0.0.1" not in x[1] and "::1" not in x[1] and "localhost" not in x[1]])
print("SIMULATOR", sorted(m for m in sys.modules if m.split(".")[0] in ("fastf1", "scipy", "sklearn", "lightgbm") or (m.startswith("pitwall.") and m != "pitwall.display")))
'''


def test_works_without_the_data_folder_the_network_or_the_simulator(tmp_path):
    """A copy with only the app and the two files it imports: no data/ folder exists there. The real one isn't touched."""
    shutil.copytree(ROOT / "app", tmp_path / "app", ignore=shutil.ignore_patterns("tests", "__pycache__"))
    (tmp_path / "src" / "pitwall").mkdir(parents=True)
    for f in ("__init__.py", "display.py"):
        shutil.copy(ROOT / "src" / "pitwall" / f, tmp_path / "src" / "pitwall" / f)
    assert not (tmp_path / "data").exists()
    run = subprocess.run([sys.executable, "-c", GUARD, tmp_path.as_posix(), ROOT.as_posix()], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-2000:]
    lines = dict(x.split(" ", 1) for x in run.stdout.splitlines() if x.split(" ")[0] in ("FILES", "PROJECT_DATA", "OUTSIDE", "SIMULATOR"))
    assert eval(lines["FILES"]) == sorted(dp.FILES)
    assert lines["PROJECT_DATA"] == lines["OUTSIDE"] == lines["SIMULATOR"] == "[]"


def test_the_simulator_isnt_installed_here():
    from importlib.util import find_spec
    assert not any(find_spec(m) for m in ("fastf1", "lightgbm", "sklearn", "scipy"))


def test_changing_race_by_hand_keeps_working():
    """The driver and lap menus must follow the race, whatever was chosen before."""
    at = open_page("stops")
    for everything in (False, True, False):
        at = at.toggle(key="all").set_value(everything).run()
        races = (D["stops"] if everything else ANSWERED)["race_id"].unique()
        for race in races:
            at = at.selectbox(key="race").set_value(int(race)).run()
            assert not at.exception, at.exception
            assert at.selectbox(key="race").value == race
            name = f"{RACES.loc[race, 'race']} GP {RACES.loc[race, 'year']}"
            assert name in at.subheader[0].value and f"lap {at.selectbox(key='lap').value} " in at.subheader[0].value
