"""Issue #64 (AC-39): the review's fixes to the shell, the address and the wording."""

from conftest import open_screen
from streamlit.testing.v1 import AppTest


def _app_listing_pages():
    import runpy

    import streamlit as st

    real = st.navigation

    def record(pages, *args, **kwargs):
        chosen = real(pages, *args, **kwargs)  # registers each page's address
        st.session_state["_pages"] = [(p.url_path, p._visibility, p._default, p.title) for p in pages]
        return chosen

    st.navigation = record
    try:
        runpy.run_path("streamlit_app.py", run_name="__main__")
    finally:
        st.navigation = real


def test_ac39_cover_address(engine):
    """/cover is a registered page for the cover, kept out of the menu; "/" stays the default."""
    app = AppTest.from_function(_app_listing_pages, default_timeout=180).run()
    assert not app.exception, [e.value for e in app.exception]
    pages = app.session_state["_pages"]
    hidden = [p for p in pages if p[1] == "hidden"]
    assert [p[0] for p in hidden] == ["cover"], f"pages found: {pages}"
    assert hidden[0][3] == "Home", "/cover should run the cover"
    assert sum(1 for p in pages if p[2]) == 1 and len(pages) - len(hidden) == 6, "menu is Home plus five screens"


def test_ac39_singular_counts(engine):
    """At round 1 screen 5 says '1 race', never '1 races' or '1 stops'."""
    app = open_screen("pit-lane", rnd=1)
    text = " ".join(
        [m.value for m in app.markdown]
        + [c.value for c in app.caption]
        + [str(df.value) for df in app.dataframe]
    )
    assert "1 races" not in text and "1 stops" not in text
    assert "the one race" in text
