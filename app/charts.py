"""The charts. Colours work on light and dark backgrounds, and shape or position always says the same thing as colour."""

import altair as alt
import pandas as pd
import streamlit as st

BLUE, GREY = "#2e83e6", "#8a8a8a"
MISS = "✕"
LEGEND = f"""<div style="display:flex;flex-wrap:wrap;gap:4px 18px;font-size:0.9rem;align-items:center">
<span><span style="display:inline-block;width:26px;height:12px;border-radius:3px;background:{BLUE};vertical-align:middle"></span> 50% range</span>
<span><span style="display:inline-block;width:26px;height:12px;border-radius:3px;background:{BLUE};opacity:.45;vertical-align:middle"></span> 80% range</span>
<span><span style="display:inline-block;width:26px;height:2px;background:{GREY};vertical-align:middle"></span> 95% range</span>
<span>◆ actual, inside the 80% range</span><span><b>{MISS}</b> actual, missed the 80% range</span></div>"""


def ink() -> tuple[str, str]:
    """Text and background colours of the viewer's theme."""
    dark = getattr(getattr(st.context, "theme", None), "type", None) == "dark"
    return ("#ffffff", "#0e1117") if dark else ("#111111", "#ffffff")


def ranges(d: pd.DataFrame, title: str, tips: list, positions: bool) -> alt.LayerChart:
    """One row per driver. `d`: label, actual, miss and lo/hi 50, 80, 95, in the order to draw."""
    d = d.copy()
    if positions:  # a whole place wide, so a range of one place can still be seen
        for lv in (50, 80, 95):
            d[f"lo{lv}"], d[f"hi{lv}"] = d[f"lo{lv}"] - 0.42, d[f"hi{lv}"] + 0.42
        top = int(d["hi95"].max().round())
        scale = alt.Scale(domain=[0.4, top + 0.6], nice=False)
        axis = alt.Axis(values=[1, *range(5, top + 1, 5)], format="d", grid=True)
    else:
        scale, axis = alt.Scale(domainMin=0), alt.Axis(grid=True, tickCount=6)
    text, back = ink()
    y = alt.Y("label:N", sort=list(d["label"]), title=None, axis=alt.Axis(labelLimit=130, labelFontSize=13, ticks=False, domain=False, labelOverlap=False, labelFlush=False))
    base = alt.Chart(d).encode(y=y, tooltip=tips)

    def span(lv):
        return {"x": alt.X(f"lo{lv}:Q", title=title, scale=scale, axis=axis), "x2": f"hi{lv}:Q"}

    return alt.layer(
        base.mark_rule(color=GREY, strokeWidth=1.5).encode(**span(95)),
        base.mark_bar(color=BLUE, opacity=0.45, height=15, cornerRadius=3).encode(**span(80)),
        base.mark_bar(color=BLUE, height=15, cornerRadius=3).encode(**span(50)),
        base.transform_filter("!datum.miss").mark_point(shape="diamond", size=130, filled=True, opacity=1, color=text, stroke=back, strokeWidth=1.5).encode(x="actual:Q"),
        base.transform_filter("datum.miss").mark_text(text=MISS, fontSize=19, fontWeight="bold", color=text).encode(x="actual:Q"),
    ).properties(height=alt.Step(27))


def gains(g: pd.DataFrame, actual: int) -> alt.LayerChart:
    """Average gain and 80% range of every other stop lap, with the actual lap at zero."""
    text, back = ink()
    tips = [alt.Tooltip("lap:Q", title="Stop on lap"), alt.Tooltip("gain:Q", title="Average gain (s)", format="+.2f"),
            alt.Tooltip("lo:Q", title="80% range from", format="+.2f"), alt.Tooltip("hi:Q", title="to", format="+.2f"),
            alt.Tooltip("p_beats_actual:Q", title="Better in", format=".0%")]
    laps = [int(x) for x in sorted({*g["lap"], actual})]
    x = alt.X("lap:Q", title="Lap of the stop", scale=alt.Scale(domain=[laps[0] - 0.7, laps[-1] + 0.7], nice=False),
              axis=alt.Axis(values=laps, format="d", grid=False, labelOverlap=True, labelFlush=False))
    base = alt.Chart(g).encode(x=x, tooltip=tips)
    here = alt.Chart(pd.DataFrame({"lap": [actual], "gain": [0.0], "name": ["actual"]}))
    y = alt.Y("gain:Q", title="Seconds gained (up = faster than the actual stop)", axis=alt.Axis(grid=True, format="+.0f"))
    return alt.layer(
        alt.Chart(pd.DataFrame({"gain": [0.0]})).mark_rule(color=GREY, strokeWidth=1.5, strokeDash=[6, 4]).encode(y="gain:Q"),
        base.mark_rule(color=BLUE, strokeWidth=3, opacity=0.45).encode(y=alt.Y("lo:Q", title="Seconds gained (up = faster than the actual stop)"), y2="hi:Q"),
        base.transform_filter("!datum.clear").mark_point(shape="circle", size=80, filled=True, opacity=1, color=BLUE, stroke=back, strokeWidth=1.5).encode(y=y),
        base.transform_filter("datum.clear").mark_point(shape="triangle-up", size=190, filled=True, opacity=1, color=BLUE, stroke=text, strokeWidth=1.5).encode(y=y),
        here.mark_point(shape="diamond", size=170, filled=True, opacity=1, color=text, stroke=back, strokeWidth=1.5).encode(x=x, y=y, tooltip=["name:N"]),
        here.mark_text(dy=-17, color=text, fontWeight="bold", fontSize=13).encode(x=x, y=y, text="name:N"),
    ).properties(height=360)


def by_race(d: pd.DataFrame, unit: str) -> alt.LayerChart:
    """Simulator score minus the baseline's, one bar per race. Left of zero is better."""
    tips = [alt.Tooltip("name:N", title="Race"), alt.Tooltip("simulator:Q", title="Simulator", format=".3f"),
            alt.Tooltip("other:Q", title="Baseline", format=".3f"), alt.Tooltip("diff:Q", title="Difference", format="+.3f")]
    y = alt.Y("label:N", sort=list(d["label"]), title=None, axis=alt.Axis(labelLimit=170, labelFontSize=13, ticks=False, domain=False, labelOverlap=False, labelFlush=False))
    text, _ = ink()
    bars = alt.Chart(d).encode(y=y, tooltip=tips)
    x = alt.X("diff:Q", title=f"Score difference{unit}, left = better", axis=alt.Axis(tickCount=5))
    return alt.layer(
        bars.transform_filter("datum.diff < 0").mark_bar(color=BLUE, height=15, cornerRadius=3).encode(x=x),
        bars.transform_filter("datum.diff >= 0").mark_bar(color=GREY, height=15, cornerRadius=3).encode(x=x),
        alt.Chart(pd.DataFrame({"zero": [0.0]})).mark_rule(color=text, strokeWidth=1.5).encode(x="zero:Q"),
    ).properties(height=alt.Step(27))
