"""Screens 2 to 4: placeholders until their own tasks land."""

import streamlit as st


def _coming(title: str, task: str) -> None:
    st.title(title)
    st.info(f"This screen is built in a later task ({task}). Screen 1 is ready.")


def screen_reliability() -> None:
    _coming("Reliability", "design.md, screen 2")


def screen_pit_lane() -> None:
    _coming("Pit lane", "design.md, screen 3")


def screen_climbed() -> None:
    _coming("How teams climbed", "design.md, screen 4")
