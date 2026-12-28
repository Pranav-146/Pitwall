import charts
import common
import pandas as pd
import streamlit as st

from pitwall import display as dp

LEFT_OUT = [
    ("Australian", "Faulty data: tyre stints don't match the pit stops"), ("Belgian", "Faulty data: tyre stints don't match the pit stops"),
    ("Las Vegas", "Faulty data: tyre stints don't match the pit stops"), ("Miami", "Faulty data: only 55.5% of the laps are there"), ("British", "Wet race"),
    ("Monaco", "Special tyre rules: three sets required"), ("Qatar", "Special tyre rules: 25-lap limit per set"),
    ("Canadian", "Removed after the data check but before scoring: all cars drove through the pit lane behind the safety car, and those passes are logged as stops"),
]
d = common.data()
rules, cov, by = d["rules"], d["coverage"], d["results_2025_by_race"]
new, old = rules[rules["set"] == dp.HOLDOUT], rules[rules["set"] == dp.TRAINING]
pooled = cov[cov["cut"] == "all"]


def pick(t, group, quantity, claim):
    return t[(t["group"] == group) & (t["quantity"] == quantity) & (t["claim"] == claim)].iloc[0]


def num(q, x):
    return f"{x:.1f} s" if q == "Finish gaps" else f"{x:.4f}"


gap80 = pooled[(pooled["set"] == dp.HOLDOUT) & (pooled["quantity"] == "finish gap") & (pooled["level"] == 80)].iloc[0]
st.title("The 2025 results")
st.error(f"## INCONCLUSIVE\n**The simulator is not confirmed on 2025, and this is not a pass.** Five of six rules passed. The one that didn't: the 80% ranges for "
         f"finish gaps held {common.percent(gap80['published_hits'] / gap80['n'])} of real gaps ({gap80['published_hits']} of {gap80['n']}), over the {gap80['limit_hi']:.0%} limit. They were slightly too wide.", icon="❗")
st.markdown("The simulator was built on 2023-24 races, frozen, and scored **once** on 16 races from 2025. The scoring rules and limits were fixed before any 2025 data was loaded. "
            "**This was in hindsight mode:** it was given the real stops and safety cars, so it is not a test of forecasting.")
with st.expander("What do \"inconclusive\", \"coverage\" and \"cut\" mean?"):
    st.markdown("- **Inconclusive:** the limit was missed, but 16 races are too few to say whether the ranges are really outside it.\n"
                "- **Coverage:** how often the real result fell inside the simulator's range. An 80% range should hold about 80%.\n"
                "- **Cut:** the point where the simulation takes over. Every race was scored from 25% and from 50% of its distance.")

st.header("What did hold up")
st.markdown("Lower scores are better. Everything starts from the same cuts.")
single, carry = st.columns(2)
for box, group, title, what in ((single, "main", "It beat a single replay", "One simulated race with no randomness."),
                                (carry, "carry-forward", "It beat carrying the race forward", "Order and gaps at the cut, held to the finish, plus that method's usual errors.")):
    with box.container(border=True):
        st.markdown(f"**{title}**  \n{what}")
        st.markdown("\n".join(["| | Simulator | Other | Better in |", "|---|---|---|---|"] + [
            f"| {q} | {num(q, r['simulator_score'])} | {num(q, r['baseline_score'])} | {r['better_in']} of {r['races']} |"
            for q in ("Positions", "Finish gaps") for r in [pick(new, group, q, "better")]]))
st.markdown("Against a tougher comparison, a single replay with its usual errors added, it was **no worse** on finish gaps. It isn't shown to be better there, because the interval includes zero.")

st.header("The six rules")
st.caption("On a phone, the tables scroll sideways.")
st.subheader("Rules 1 and 2: coverage")
wide = pooled.pivot(index=["quantity", "level"], columns="set")
rows = []
for q in ("position", "finish gap"):
    for lv in dp.LEVELS:
        r = wide.loc[(q, lv)]
        g = lambda k, s=dp.HOLDOUT: r[(k, s)]  # noqa: E731
        rows.append({"Rule": "1. Positions" if q == "position" else "2. Finish gaps", "Range": f"{lv}%", "2025 result": f"{'✓' if g('result') == 'PASS' else '✕'} {g('result')}",
                     "2025": common.percent(g("published_hits") / g("n")), "95% interval": f"{common.percent(g('low'))} to {common.percent(g('high'))}", "Limits": f"{g('limit_lo'):.0%} to {g('limit_hi'):.0%}",
                     "Training races": common.percent(g("published_hits", dp.TRAINING) / g("n", dp.TRAINING))})
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def rule_table(items, group):
    out = []
    for label, q, claim in items:
        n, o = pick(new, group, q, claim), pick(old, group, q, claim)
        out.append({"2025 result": f"{'✓' if n['result'] == 'PASS' else '✕'} {n['result']}", "Rule": label, "Simulator": f"{n['simulator_score']:.4f}", "Baseline": f"{n['baseline_score']:.4f}",
                    "Difference (95% interval)": f"{n['difference']:+.4f} ({n['low']:+.4f} to {n['high']:+.4f})", "Better in": f"{n['better_in']} of {n['races']}",
                    "Training races": f"{o['result']}: {o['simulator_score']:.4f} / {o['baseline_score']:.4f}, {o['better_in']} of {o['races']}"})
    st.dataframe(pd.DataFrame(out), hide_index=True, width="stretch")


st.subheader("Rules 3 to 6: scores")
rule_table([("3. Positions: better than a single replay", "Positions", "better"), ("4. Positions: no worse than replay + its errors", "Positions", "no worse"),
            ("5. Finish gaps: better than a single replay", "Finish gaps", "better"), ("6. Finish gaps: no worse than replay + its errors", "Finish gaps", "no worse")], "main")
st.caption("Position scores are RPS and finish-gap scores are CRPS, in seconds. Both measure how far the simulated results sit from the real one. Lower is better. "
           "The last column gives the same for the training races: result, simulator / baseline, and races it was better in.")

st.header("Reported on its own: carrying the race forward")
rule_table([("Positions: better than carry-forward + its errors", "Positions", "better"), ("Finish gaps: better than carry-forward + its errors", "Finish gaps", "better")], "carry-forward")

st.header("Undercut check: inconclusive")
st.markdown("Can it say whether stopping before a rival gets you ahead? 38 cases in 15 races weren't enough to show it, and the same check **failed** on training races. "
            "**So undercut and track-position answers stay closed.**")
rule_table([("Better than always guessing the average", "Undercut", "better"), ("No worse than using only the gap", "Undercut", "no worse")], "undercut")

st.header("Race by race, including the ones it lost")
a, b = st.columns(2)
q = a.radio("Score", ["Positions", "Finish gaps"], horizontal=True, key="score")
bases = {"single_replay": "A single replay", "replay_past_errors": "A single replay + its errors", "carry_past_errors": "Carry-forward + its errors"}
which = b.selectbox("Compared with", list(bases), format_func=bases.get, key="baseline")
t = by[by["quantity"] == ("position" if q == "Positions" else "finish gap")].groupby("race_id")[["simulator", which]].mean().rename(columns={which: "other"}).reset_index()
t["diff"] = t["simulator"] - t["other"]
t["name"] = t["race_id"].map(d["races"].set_index("race_id")["race"]).map(common.gp)
t["lost"] = t["diff"] >= 0
t["label"] = [n + (f" {charts.MISS}" if x else "") for n, x in zip(t["name"], t["lost"])]
lost = ", ".join(t.loc[t["lost"], "name"])
st.markdown(f"The simulator was better in **{(~t['lost']).sum()} of {len(t)}** races. " + (f"{charts.MISS} It lost in: **{lost}**." if lost else "It lost none."))
st.altair_chart(charts.by_race(t.sort_values("diff"), " (s)" if q == "Finish gaps" else ""), width="stretch", key="race_chart")
with st.expander("The numbers"):
    st.dataframe(t.sort_values("race_id")[["name", "simulator", "other", "diff"]].round(4).rename(columns={"name": "Race", "simulator": "Simulator", "other": bases[which], "diff": "Difference"}),
                 hide_index=True, width="stretch")
    st.caption("Averages of the 25% and 50% cuts.")

st.header("The 8 races left out")
st.markdown("\n".join(["| Race | Why |", "|---|---|"] + [f"| {common.gp(r)} | {w} |" for r, w in LEFT_OUT]))
st.markdown("The rule that removed the Canadian GP was added after the data check and before scoring. 2025 is now used up: the simulator won't be tuned or rerun on it.")
common.footer()
