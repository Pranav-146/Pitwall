"""Shared by the pages: the data, the notes every answer needs, and small formatting helpers."""

from pathlib import Path

import pandas as pd
import streamlit as st

from pitwall import display as dp

DATA = Path(__file__).resolve().parent / "data"
SETS = {dp.HOLDOUT: ("2025 HOLDOUT RACE", "Never used to build the simulator. Scored once."),
        dp.TRAINING: ("TRAINING RACE", "Simulated without itself, but the method was developed on races like this one.")}


@st.cache_data
def data() -> dict[str, pd.DataFrame]:
    d = dp.load(DATA)
    bad = dp.problems(d)
    if bad:
        raise ValueError("The data files break the limits on what may be shown: " + "; ".join(bad))
    return d


def compact():
    """Less empty space than Streamlit's default, so the first chart starts on a laptop screen. Looks only."""
    st.html("""<style>
    [data-testid="stMainBlockContainer"] {padding-top: 3.6rem; padding-bottom: 2rem;}
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap: 0.6rem;}
    [data-testid="stMainBlockContainer"] h1 {font-size: 1.9rem; padding: 0.3rem 0;}
    [data-testid="stMainBlockContainer"] h2 {font-size: 1.6rem; padding: 0.6rem 0 0.7rem;}
    [data-testid="stMainBlockContainer"] h3 {font-size: 1.3rem; padding: 0.3rem 0 0.6rem;}
    [data-testid="stAlertContainer"] {padding: 0.5rem 0.9rem;}
    </style>""")


def notes(explain: bool = True):
    """The two notes that go with every simulator answer. Short and visible, details one click away."""
    st.warning("**Not confirmed on 2025.** The 80% finish-gap ranges held 86.8% of real gaps, over the 86% limit. Overall result: INCONCLUSIVE.  \n"
               "**Hindsight mode.** The simulator is given the real stops and safety cars. This is not a race forecast.", icon="⚠️")
    if explain:
        explain_notes()


def explain_notes():
    with st.expander("What do these notes mean?"):
        st.markdown(
            "- **Hindsight:** the simulator already knows when every car stopped and when the safety cars came out. It only works out how the race "
            "would play out from there. Nobody could have used it like this during the race.\n"
            "- **Coverage:** how often the real result fell inside the simulator's range. A good 80% range holds about 80% of real results.\n"
            "- **Not confirmed on 2025:** the simulator was scored once, on 16 races from 2025 it had never seen. Its 80% ranges for finish gaps "
            "were slightly too wide, just past a limit fixed beforehand. The other five of the six rules passed. INCONCLUSIVE is not a pass.")


def footer():
    st.divider()
    st.caption("Unofficial. Not associated with Formula 1. Data from OpenF1 and Jolpica-F1, changed and simulated by this project. "
               "Derived data: CC BY-NC-SA 4.0. Code: MIT. See Method and limits.")


def gp(name: str) -> str:
    """The full name of a race: the files hold "Saudi Arabian", pages say "Saudi Arabian GP"."""
    return f"{name} GP"


def race_name(row) -> str:
    return f"{gp(row['race'])} {row['year']}"


def race_labels(races: pd.DataFrame) -> dict[int, str]:
    return {int(r["race_id"]): f"{race_name(r)} ({'2025 holdout' if r['set'] == dp.HOLDOUT else 'training'})" for _, r in races.iterrows()}


def percent(x) -> str:
    """One decimal, halves up, so figures stored with four decimals round as they were published."""
    return f"{int(x * 1000 + 0.5 + 1e-9) / 10:.1f}%"
