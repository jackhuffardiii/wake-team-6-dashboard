"""Shared test setup: one database connection for the whole test run.

Tests that need the database ask for the `engine` fixture. When
.streamlit/secrets.toml does not exist yet, those tests are skipped with a
note saying so, and the offline tests still run.
"""

from pathlib import Path

import pytest
from sqlalchemy import text

from dashboard import db

SECRETS = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"


@pytest.fixture(scope="session")
def engine():
    if not SECRETS.is_file():
        pytest.skip(
            "No .streamlit/secrets.toml yet: copy secrets.toml.example and fill it in"
        )
    eng = db.engine_from_secrets(SECRETS)
    yield eng
    eng.dispose()


def scalar(engine, sql: str, params: dict | None = None):
    """The single value an independent SQL query returns."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params or {}).scalar_one()


@pytest.fixture(autouse=True)
def _fresh_streamlit_secrets():
    """Forget secrets Streamlit read earlier in this run.

    A test that runs the app from a temporary folder (with a placeholder
    password) leaves its secrets in Streamlit's memory, and the next app run
    would use them instead of .streamlit/secrets.toml.
    """
    import streamlit as st

    st.secrets._reset()
    # Cached query results outlive the app run that made them, so a test that
    # expects the app to connect (or fail to) would read an earlier test's data.
    st.cache_data.clear()
    yield


def _app_recording_page():
    """Runs streamlit_app.py and notes which page st.navigation chose."""
    import runpy

    import streamlit as st

    real = getattr(st.navigation, "_real", st.navigation)

    def record(pages, *args, **kwargs):
        chosen = real(pages, *args, **kwargs)
        st.session_state["_url_path"] = chosen.url_path or "cover"  # the default page (the cover, #31) has no address
        return chosen

    record._real = real
    st.navigation = record
    try:
        runpy.run_path("streamlit_app.py", run_name="__main__")
    finally:
        st.navigation = real  # later tests get Streamlit's own st.navigation back


def open_screen(page: str, rnd: int | None = None):
    """The app on `page` (a url_path), optionally with the slider at `rnd`.

    Fails if the harness fell back to another page, so a screen that does
    not exist yet cannot pass on another screen's figures.
    """
    from streamlit.testing.v1 import AppTest
    from streamlit.util import calc_hash

    app = AppTest.from_function(_app_recording_page, default_timeout=180)
    app._page_hash = calc_hash(page)
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    loaded = app.session_state["_url_path"] if "_url_path" in app.session_state else None
    assert loaded == page, f"asked for screen {page!r}, the app showed {loaded!r}"
    if rnd is not None:
        sliders = [s for s in app.sidebar.slider if s.label == "Through round"]
        assert len(sliders) == 1, f"expected one 'Through round' slider, found {len(sliders)}"
        sliders[0].set_value(rnd).run()
        assert not app.exception, [e.value for e in app.exception]
    return app
