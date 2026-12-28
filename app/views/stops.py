import charts
import common
import streamlit as st

from pitwall import display as dp

CLEAR_GAIN, CLEAR_P = 1.0, 0.8  # as committed for stage C (pitwall.strategy)
SETTINGS = {
    "base": "Standard assumptions",
    "m 1.0": "All compounds wear at the same rate",
    "m 1.5": "Bigger wear difference between compounds",
    "gap 0.0": "No pace difference between compounds",
    "gap 0.4": "Bigger pace difference between compounds",
    "wear x0.75": "25% less tyre wear",
    "wear x1.25": "25% more tyre wear",
    "fuel only": "No tyre wear at all (extra check, not used for the answer)",
}
RESULTS = {"b": "Among the best: no other lap was clearly better", "c": "No clear best: it depends on the tyre assumptions", "a": "Another lap was clearly better"}

d = common.data()
stops, gains = d["stops"], d["stop_gains"]
yes = stops[stops["status"] == dp.ANSWERED]
count = yes["verdict"].value_counts()

st.title("Was it a good lap to stop?")
st.markdown(f"One stop is moved to other laps and the race is simulated again. **{len(yes)} of {len(stops):,} stops can be answered**: in "
            f"{count['b']} the actual lap was among the best, {count['c']} have no clear best, and in {count['a']} another lap was clearly better.")
common.notes()
st.markdown(f"**\"Clearly better\"** needs an average gain of at least {CLEAR_GAIN:.0f} second and coming out ahead in at least {CLEAR_P:.0%} of runs, under all seven tyre assumptions.")
with st.expander("More about \"clearly better\", \"among the best\" and \"no clear best\""):
    small = sum(gains[(gains["race_id"] == s.race_id) & (gains["car"] == s.car) & (gains["in_lap"] == s.in_lap) & (gains["setting"] == "base")]["gain"].max() > 0
                for s in yes[yes["verdict"] == "b"].itertuples())
    st.markdown(f"Another lap is clearly better only if, compared with the actual stop, it:\n"
                f"1. gains at least **{CLEAR_GAIN:.0f} second** on average, and\n"
                f"2. comes out ahead in at least **{CLEAR_P:.0%} of the simulated races**, and\n"
                f"3. does both under **all seven tyre assumptions**, because the data can't tell us exactly how the compounds differ.\n\n"
                f"If no lap manages 1 and 2 under any assumption, the actual lap was **among the best**. If some lap manages it under only some of them, "
                f"there's **no clear best**.\n\nSo \"among the best\" doesn't mean \"perfect\": in {small} of those {count['b']} stops another lap has a small average gain "
                "that doesn't reach the bar.")

everything = st.toggle(f"Show all {len(stops):,} stops, including those that can't be answered", key="all")
pool = stops if everything else yes
names = common.race_labels(d["races"][d["races"]["race_id"].isin(pool["race_id"])])
a, b, c = st.columns([2, 1, 1])
race = a.selectbox("Race", list(names), format_func=names.get, key="race")
pool = pool[pool["race_id"] == race]
driver = b.selectbox("Driver", sorted(pool["driver"].unique()), key="driver")
mine = pool[pool["driver"] == driver].sort_values("in_lap")
lap = c.selectbox("Stop on lap", [int(x) for x in mine["in_lap"]], key="lap")
stop = mine[mine["in_lap"] == lap].iloc[0]
info = d["races"].set_index("race_id").loc[race]
tyres = f"{str(stop['tyres_before']).lower()} to {str(stop['tyres_after']).lower()}" if isinstance(stop["tyres_after"], str) else str(stop["tyres_before"]).lower()

st.subheader(f"{driver}, {common.race_name(info)}, lap {lap} of {info['laps']} ({tyres})")
st.markdown(f"**{common.SETS[info['set']][0]}.** {common.SETS[info['set']][1]}")

if stop["status"] != dp.ANSWERED:
    st.info(f"**Can't answer.** {dp.REASONS[stop['reason']]}.", icon="🚫")
else:
    g = gains[(gains["race_id"] == race) & (gains["car"] == stop["car"]) & (gains["in_lap"] == lap)].copy()
    g["clear"] = (g["gain"] >= CLEAR_GAIN) & (g["p_beats_actual"] >= CLEAR_P)
    base = g[g["setting"] == "base"]
    best = base.loc[base["gain"].idxmax()]
    st.markdown(f"### {RESULTS[stop['verdict']]}")
    if stop["verdict"] == "a":
        x = base[base["lap"] == stop["better_lap"]].iloc[0]
        st.markdown(f"**Lap {x['lap']:.0f}** gains {x['gain']:.1f} s on average (80% range {x['lo']:+.1f} to {x['hi']:+.1f} s) and comes out ahead in {x['p_beats_actual']:.0%} of runs.")
    elif stop["verdict"] == "b":
        st.markdown(f"The best other lap, lap {best['lap']:.0f}, averages {best['gain']:.2f} s faster and comes out ahead in {best['p_beats_actual']:.0%} of runs. That isn't enough to call it clearly better."
                    if best["gain"] > 0 else "Every other lap is slower on average, under the standard assumptions.")
    else:
        parts = [p.split(": ") for p in stop["depends_on"].split("; ")]
        st.markdown("Another lap would be clearly better under only some of the tyre assumptions:\n"
                    + "\n".join(f"- **{SETTINGS[n]}:** {'lap' if ',' not in laps else 'laps'} {laps}" for n, laps in parts))
    with st.container(border=True):
        st.markdown("**Caveats on this answer**\n" + "\n".join(f"- {dp.CAVEATS[x]}" for x in stop["caveats"].split(";")))
    setting = st.selectbox("Tyre assumption shown in the chart", list(SETTINGS), format_func=SETTINGS.get, key="setting")
    shown = g[g["setting"] == setting]
    st.markdown("**Up is good:** points above the dashed zero line are laps that would have been faster than the actual stop (◆, at zero).")
    st.altair_chart(charts.gains(shown, lap), width="stretch", key="gain_chart")
    st.caption("● average gain. ▲ average gain that meets the bar for \"clearly better\" under this assumption. Lines: 80% of the simulated races. "
               "Laps are missing where a stint would be under 3 laps, or longer than any seen on that tyre at this track.")
    with st.expander("The numbers"):
        t = shown[["lap", "gain", "lo", "hi", "p_beats_actual"]].assign(p_beats_actual=(shown["p_beats_actual"] * 100).round(1))
        st.dataframe(t.rename(columns={"lap": "Stop on lap", "gain": "Average gain (s)", "lo": "80% range from", "hi": "to", "p_beats_actual": "Ahead in (% of runs)"}),
                     hide_index=True, width="stretch")

with st.expander(f"All {'stops' if everything else 'answered stops'} in this race ({len(pool)})"):
    t = pool.assign(result=[RESULTS[v] if s == dp.ANSWERED else "Can't answer: " + dp.REASONS[r] for s, v, r in zip(pool["status"], pool["verdict"], pool["reason"])])
    st.dataframe(t[["driver", "in_lap", "tyres_before", "tyres_after", "result"]].rename(columns={
        "driver": "Driver", "in_lap": "Lap", "tyres_before": "From", "tyres_after": "To", "result": "Result"}), hide_index=True, width="stretch")
st.caption("This compares stop laps, not whole strategies: the number of stops, the compounds and everyone else's race stay as they were. There are no answers for 2025.")
common.footer()
