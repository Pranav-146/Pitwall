import altair as alt
import charts
import common
import pandas as pd
import streamlit as st

from pitwall import display as dp

d = common.data()
races = d["races"]

st.title("Pitwall: F1 race simulator")
st.markdown("Pick a race and a starting point to see where each car could have finished, and where it really did. "
            "These are saved results from 1,000 simulated runs, and nothing is simulated live.")
common.notes(explain=False)  # explained under the first chart, to keep the chart on the first screen

# 2025 first, in calendar order, so the page opens on the first 2025 race
order = pd.concat([races[races["set"] == dp.HOLDOUT], races[races["set"] == dp.TRAINING]]).sort_values(["set", "race_id"])
names = common.race_labels(order)
CUTS = {"25": 0.25, "50": 0.5}

# A link such as ?race=202505&cut=25 opens that race and cut. Only exact, known values count; anything else is ignored.
if "race" not in st.session_state:
    st.session_state["race"] = {str(r): r for r in names}.get(st.query_params.get("race"), next(iter(names)))
if "cut" not in st.session_state:
    st.session_state["cut"] = CUTS.get(st.query_params.get("cut"), 0.5)
left, right = st.columns([2, 1])
race = left.selectbox("Race", list(names), format_func=names.get, key="race")
row = races.set_index("race_id").loc[race]
cut = right.radio("Cut", list(CUTS.values()), format_func=lambda f: f"{f:.0%} of the race", horizontal=True, key="cut",
                  help="The cut is the lap where the simulation takes over. Everything before it is what really happened.")
st.query_params["race"], st.query_params["cut"] = str(race), f"{cut * 100:.0f}"  # so the address can be shared
at, end = (row["cut25_lap"], row["end25_lap"]) if cut == 0.25 else (row["cut50_lap"], row["end50_lap"])
tag, meaning = common.SETS[row["set"]]
st.markdown(f"**{tag}.** {meaning} **The cut** is where the simulation takes over: here, lap {at} of {row['laps']}. Earlier laps are what really happened.")

cars = d["replay"][(d["replay"]["race_id"] == race) & (d["replay"]["cut"] == cut)].sort_values("actual_place")
moved = cars[cars["official_place"].notna() & (cars["official_place"] != cars["actual_place"])]
if end < row["laps"]:
    st.info(f"**A red flag ended this comparison early.** It stops at lap {end} of {row['laps']}, the lap before the red flag. The places and gaps below "
            "are the ones at that point, not the official result.", icon="🚩")
if len(moved):
    text = ", ".join(f"{c.driver} is shown {c.actual_place}, officially {c.official_place:.0f}" for c in moved.itertuples())
    why = ("Alonso withdrew, but the scoring didn't count that as a retirement, so Alonso is placed too high. The scoring is frozen, so it stays as it was published."
           if race == 202319 else "Cars that retired are placed behind every car still running, even if the official result ranks them higher.")
    st.info(f"**Some places here differ from the official result.** {text}. {why}", icon="ℹ️")
if race == 202317:
    st.info("**Special tyre rules.** Every set of tyres was limited to 18 laps in this race.", icon="ℹ️")


def frame(t, kind, actual):
    out = pd.DataFrame({"driver": t["driver"], "place": t["actual_place"], "actual": t[actual], "median": t[f"median_{kind}"], "out": t["retired"]})
    for lv in dp.LEVELS:
        out[f"lo{lv}"], out[f"hi{lv}"] = t[f"{kind}_lo{lv}"], t[f"{kind}_hi{lv}"]
    out["miss"] = ~out["actual"].between(out["lo80"], out["hi80"])
    out["wide"] = ~out["actual"].between(out["lo95"], out["hi95"])
    out["label"] = [f"{p} {n}{' (out)' if o else ''}{' ' + charts.MISS if m else ''}" for p, n, o, m in zip(out["place"], out["driver"], out["out"], out["miss"])]
    return out


def summary(t, unit):
    hit = len(t) - int(t["miss"].sum())
    form = (lambda v: f"{v:.0f}") if unit == "" else (lambda v: f"{v:.1f}")
    lost = "; ".join(f"**{r.driver}** ({form(r.actual)}{unit}, range {form(r.lo80)} to {form(r.hi80)}{unit}{', also outside the 95% range' if r.wide else ''})"
                     for r in t[t["miss"]].itertuples())
    st.markdown(f"**{hit} of {len(t)}** drivers landed inside their 80% range. " + (f"Missed: {lost}." if lost else "No misses."))


def coverage(quantity):
    c = d["coverage"]
    c = c[(c["set"] == row["set"]) & (c["cut"] == f"{cut:.0%}") & (c["quantity"] == quantity)]
    st.markdown(f"**How often these ranges are right**  \nAll {'16 races of the 2025 holdout' if row['set'] == dp.HOLDOUT else '31 training races'}, {cut:.0%} cut:")
    lines = ["| Range | Held (published) | Held (as drawn) |", "|---|---|---|"]
    st.markdown("\n".join(lines + [f"| {r.level}% | {common.percent(r.published_hits / r.n)} | {common.percent(r.plain_hits / r.n)} |" for r in c.itertuples()]))
    both = d["coverage"]
    both = both[(both["set"] == row["set"]) & (both["cut"] == "all") & (both["quantity"] == quantity) & (both["level"] == 80)].iloc[0]
    st.caption(f"The scored figure takes both cuts together: {common.percent(both.published_hits / both.n)} for the 80% range (limits {both.limit_lo:.0%} to {both.limit_hi:.0%}).")
    st.caption("This is called coverage. An 80% range should hold about 80% of real results."
               + (" The two columns differ because places are whole numbers: see the note below." if quantity == "position" else ""))


def tips(unit):
    f = "d" if unit == "" else ".1f"
    return [alt.Tooltip("driver:N", title="Driver"), alt.Tooltip("actual:Q", title=f"Actual{unit}", format=f), alt.Tooltip("t50:N", title="50% range"),
            alt.Tooltip("t80:N", title="80% range"), alt.Tooltip("t95:N", title="95% range")]


def section(t, title, quantity, axis, unit):
    form = (lambda v: f"{v:.0f}") if unit == "" else (lambda v: f"{v:.1f}")
    for lv in dp.LEVELS:
        t[f"t{lv}"] = [f"{form(a)} to {form(b)}{unit}" for a, b in zip(t[f"lo{lv}"], t[f"hi{lv}"])]
    st.subheader(title)
    summary(t, unit)
    a, b = st.columns([3, 1])
    with a:
        st.html(charts.LEGEND)
        st.altair_chart(charts.ranges(t, axis, tips(unit), unit == ""), width="stretch", key=f"chart_{quantity}")
    with b:
        coverage(quantity)
    with st.expander(f"The numbers: {title.lower()}"):
        table = t[["driver", "actual", "median", "t50", "t80", "t95"]].assign(result=["missed the 80% range" if m else "inside the 80% range" for m in t["miss"]])
        st.dataframe(table.rename(columns={"driver": "Driver", "actual": "Actual", "median": "Middle run", "t50": "50% range", "t80": "80% range",
                                           "t95": "95% range", "result": "Result"}), hide_index=True, width="stretch")


early = end < row["laps"]
section(frame(cars, "place", "actual_place"), f"Position at lap {end}" if early else "Finishing position", "position", f"Place at lap {end}" if early else "Finishing place", "")
st.caption(f"Drivers are in the order they actually {f'stood at lap {end}' if early else 'finished'}. "
           "**The 95% lines often reach last place because any car can retire** in a simulated race. "
           "\"(out)\" means the car retired. Cars that stopped before the cut, or were disqualified, aren't shown.")
with st.expander("Why does a 50% range hold more than 50%?"):
    st.markdown(dp.RANGE_NOTE)

common.explain_notes()

lead = cars[cars["actual_gap"].notna()]
if len(lead):
    section(frame(lead, "gap", "actual_gap"), f"Gap to the leader at lap {end}" if early else "Finish gap to the winner", "finish gap", "Seconds behind the first car", " s")
    st.caption(f"Only cars {'on the lead lap at that point' if early else 'that finished on the lead lap'}. "
               "In each simulated race the gap is measured to the first of these cars, and runs where the car retires are left out.")
common.footer()
