"""The Streamlit app starts and every page renders for every organisation without raising."""
import os
from pathlib import Path

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["1  Decision Brief", "2  Capability Landscape", "3  Opportunity Portfolio", "4  Economics & Scenarios",
         "5  Investment Ranking", "6  Delivery Sequence", "7  Evidence & Assumptions"]


@pytest.fixture(scope="module")
def app():
    os.chdir(ROOT)
    at = st_testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.run()
    return at


def _nav(at):
    return [r for r in at.sidebar.radio if r.options and r.options[0].startswith("1  ")][0]


def test_app_starts(app):
    assert not app.exception


def test_product_name_in_title_and_sidebar(app):
    assert any("TechValue Lens" in m.value for m in app.sidebar.markdown)


@pytest.mark.parametrize("company", ["Capital One", "JPMorgan Chase", "Ally Financial", "Lloyds Banking Group"])
def test_all_pages_render(app, company):
    app.sidebar.selectbox[0].set_value(company)
    for page in PAGES:
        _nav(app).set_value(page)
        app.run()
        assert not app.exception, f"{company} / {page}: {[e.value for e in app.exception]}"


def test_all_zero_weights_do_not_break_ranking(app):
    app.sidebar.selectbox[0].set_value("Ally Financial")
    _nav(app).set_value("5  Investment Ranking")
    app.run()
    for s in [s for s in app.slider if s.key and s.key.startswith("w_")]:
        s.set_value(0)
    app.run()
    assert not app.exception
    assert any("All weights were zero" in w.value for w in app.warning)
