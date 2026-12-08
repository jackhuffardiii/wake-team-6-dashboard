"""Screen 3: a placeholder until its own task lands."""

import streamlit as st


def _coming(title: str, task: str) -> None:
    st.title(title)
    st.info(f"This screen is built in a later task ({task}). Screen 1 is ready.")


def screen_pit_lane() -> None:
    _coming("Pit lane", "design.md, screen 3")
