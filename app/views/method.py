import common
import streamlit as st

from pitwall import display as dp

st.title("Method and limits")
common.notes()
st.header("How it works")
st.markdown("""
1. **Tyres.** A model fitted on 2023-24 races estimates how much time tyres lose per lap, separately from fuel burning off.
2. **The race.** From the **cut** (the lap where the simulation takes over: 25% or 50% of the race), it plays out every lap with traffic, overtaking, pit stops and retirements.
3. **1,000 times.** Pace, pit stops, lap-to-lap noise and retirements vary each time. The spread of results gives the ranges.
4. **Hindsight.** The real stops, tyres and safety cars are given. It answers "how could this race have gone from here?", not "what will happen?".
5. **Coverage.** The check on the ranges is how often real results land inside them.

**Training and 2025 races:** training races are from 2023-24. Each was simulated without using that race, but the method was developed on them. The 2025 holdout races were never used to build anything.
""")
st.header("What it can and can't answer")
yes, no = st.columns(2)
yes.markdown("""
**It can answer**, in hindsight:
- where cars could have finished from 25% or 50% of the race, with the measured coverage beside it;
- whether a stop lap was good, **in clear air only** (no car on the same lap within 3 seconds), for simulations starting at 25-50% of the race.
""")
no.markdown("""
**It can't answer:**
- undercuts or track position: failed on training races, inconclusive on 2025;
- anything starting after 50% of the race: failed on training races;
- one stop or two, which compound, or how rivals would have reacted;
- wet races;
- what was knowable at the time.
""")
st.header("Known weak spots")
st.markdown(f"""
- **Safety cars.** {dp.CAVEATS['safety_car'].split(': ', 1)[1].split('. ', 1)[1]} So any answer with a safety car after the cut carries this caveat.
- **Lapped cars** aren't modelled. 28 of the 41 stops with an answer had lapped cars nearby.
- **Tyre compounds.** The data can't show how much the compounds differ, so stop answers are tested under seven assumptions.
- **Retirements** are random and equally likely for every car. That's why many 95% ranges reach last place.
""")
st.header("Where the data comes from")
st.markdown("""
| Source | Used for | Licence |
|---|---|---|
| [OpenF1](https://openf1.org/) | laps, tyres, pit stops, race control | The site shows CC BY-NC-SA 4.0 but doesn't say whether it covers the data |
| [Jolpica-F1](https://github.com/jolpica/jolpica-f1) | results, pit stops, some laps | CC BY-NC-SA 4.0 for its data |

The data was cleaned, corrected and joined, then used to fit the model and simulate races. This site shows only the results of that. The derived data is shared under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), for non-commercial use, and the code under MIT.

**Unofficial. Not associated with Formula 1**, the FIA or any team. F1, FORMULA ONE and GRAND PRIX are trade marks of Formula One Licensing B.V.

[Code, every result and every decision on GitHub](https://github.com/Pranav-146/Pitwall)
""")
common.footer()
