"""Maturity aggregation with missing evidence, and feasibility calculations."""
import pytest

from core.data import COMPANIES, DIM_KEYS, USE_CASES
from core.model import (aggregate_maturity, feasibility, feasibility_detail, maturity_summary, maturity_table, scores_for)


def test_unassessed_dimensions_are_excluded_not_zero():
    agg = aggregate_maturity({"a": 4, "b": None, "c": 2})
    assert agg["overall"] == 3.0           # (4 + 2) / 2, not (4 + 0 + 2) / 3
    assert agg["assessed"] == 2 and agg["total"] == 3
    assert agg["coverage"] == pytest.approx(2 / 3)
    assert agg["unassessed"] == ["b"]


def test_all_unassessed_gives_no_overall_score():
    agg = aggregate_maturity({"a": None, "b": None})
    assert agg["overall"] is None and agg["assessed"] == 0 and agg["coverage"] == 0


def test_fully_assessed_average():
    assert aggregate_maturity({d: 4 for d in DIM_KEYS})["overall"] == 4.0


@pytest.mark.parametrize("name,assessed", [("Capital One", 3), ("JPMorgan Chase", 5), ("Ally Financial", 5), ("Lloyds Banking Group", 5)])
def test_company_coverage(name, assessed):
    s = maturity_summary(name)
    assert s["assessed"] == assessed and s["total"] == 7
    scores = [v for v in scores_for(name).values() if v is not None]
    assert s["overall"] == pytest.approx(sum(scores) / len(scores))
    assert all(c["label"] == "Not assessed" for d, c in s["confidence"].items() if scores_for(name)[d] is None)


def test_maturity_table_shows_missing_as_blank_level():
    t = maturity_table("Capital One")
    assert t["Level (1-5)"].isna().sum() == 4
    assert (t["Evidence confidence"] == "Not assessed").sum() == 4


@pytest.mark.parametrize("uc", list(USE_CASES))
def test_feasibility_bounds(uc):
    assert feasibility(uc, {d: 5 for d in DIM_KEYS}) == pytest.approx(100)
    assert feasibility(uc, {d: 1 for d in DIM_KEYS}) == pytest.approx(20)
    assert feasibility(uc, {d: 3 for d in DIM_KEYS}) == pytest.approx(60)


def test_feasibility_hand_calculation():
    # uc4 weights: tech .25, data .20, adoption .20, opmodel .15, ai .10, gov .05, talent .05
    scores = {"tech": 4, "data": 2, "adoption": 3, "opmodel": 5, "ai": 1, "gov": 3, "talent": 2}
    expected = 100 * (0.25 * 4 + 0.20 * 2 + 0.20 * 3 + 0.15 * 5 + 0.10 * 1 + 0.05 * 3 + 0.05 * 2) / 5
    assert feasibility("uc4", scores) == pytest.approx(expected)


def test_missing_dimension_uses_placeholder_and_reports_coverage():
    scores = {d: 4 for d in DIM_KEYS}
    scores["data"] = None                              # uc1 weight on data = 0.25
    det = feasibility_detail("uc1", scores, assumed_level=3)
    assert det["coverage"] == pytest.approx(0.75)
    assert det["point"] == pytest.approx(100 * (0.75 * 4 + 0.25 * 3) / 5)
    assert det["low"] == pytest.approx(100 * (0.75 * 4 + 0.25 * 2) / 5)
    assert det["high"] == pytest.approx(100 * (0.75 * 4 + 0.25 * 4) / 5)
    assert det["low"] < det["point"] < det["high"]


def test_no_missing_dimension_gives_zero_width_range():
    det = feasibility_detail("uc2", {d: 3 for d in DIM_KEYS})
    assert det["low"] == det["point"] == det["high"] and det["coverage"] == 1.0


def test_feasibility_range_is_clamped_to_rubric():
    det = feasibility_detail("uc1", {**{d: 5 for d in DIM_KEYS}, "data": None}, assumed_level=5)
    assert det["high"] == det["point"]
    det = feasibility_detail("uc1", {**{d: 1 for d in DIM_KEYS}, "data": None}, assumed_level=1)
    assert det["low"] == det["point"]
