"""Seeded simulation, rank stability and break-even analysis."""
import numpy as np
import pytest

from core.data import COMPANIES, USE_CASES
from core.model import DEFAULT_WEIGHTS, Config, priority_ranks_fast, priority_table, sensitivity, value_case
from core.uncertainty import _tri, break_even, break_evens, simulate

N = 300


@pytest.fixture(scope="module")
def sim():
    return simulate(Config(company="Ally Financial"), n=N, seed=11)


def test_simulation_is_reproducible_and_seed_dependent():
    cfg = Config(company="Ally Financial")
    a, b = simulate(cfg, n=60, seed=5), simulate(cfg, n=60, seed=5)
    c = simulate(cfg, n=60, seed=6)
    assert a["npv"].equals(b["npv"]) and a["rank"].equals(b["rank"])
    assert not a["npv"].equals(c["npv"])


def test_simulation_shapes_and_probabilities(sim):
    assert sim["npv"].shape == (N, 5) and sim["rank"].shape == (N, 5) and sim["n_varied"] > 20
    s = sim["summary"]
    for col in ["Probability NPV > 0", "Probability ranked #1", "Probability in top 3"]:
        assert s[col].between(0, 1).all()
    assert s["Probability ranked #1"].sum() == pytest.approx(1.0)
    assert s["Probability in top 3"].sum() == pytest.approx(3.0)
    assert (s["NPV P10 ($M)"] <= s["NPV median ($M)"]).all() and (s["NPV median ($M)"] <= s["NPV P90 ($M)"]).all()
    assert list(s["Base-case rank"]) == [1, 2, 3, 4, 5]


def test_every_draw_has_a_valid_ranking(sim):
    assert all(sorted(row) == [1, 2, 3, 4, 5] for row in sim["rank"].to_numpy())


def test_dominant_opportunity_is_stable():
    cfg = Config(company="Ally Financial", params={"uc5": {"spend_per_employee": 20000, "savings_pct": 0.25, "capture": 1.0}},
                 headroom={"uc5": 1.0})
    s = simulate(cfg, n=200, seed=3)["summary"]
    top = s[s["uc"] == "uc5"].iloc[0]
    assert top["Probability ranked #1"] >= 0.95 and top["Probability NPV > 0"] >= 0.99


def test_hopeless_opportunity_never_has_positive_npv():
    # tiny volumes and the maximum build cost: no draw within +/-30% can make this pay back
    cfg = Config(company="Ally Financial", params={"uc3": {"base_build": 10_000_000, "docs_per_employee": 10, "automatable": 0.1}})
    assert value_case(cfg, "uc3")["npv"] < 0
    row = simulate(cfg, n=200, seed=2)["summary"].query("uc == 'uc3'").iloc[0]
    assert row["Probability NPV > 0"] == 0 and row["NPV P90 ($M)"] < 0


def test_triangular_helper_handles_degenerate_and_out_of_range_mode():
    rng = np.random.default_rng(1)
    assert (_tri(rng, 2, 2, 2, 5) == 2).all()
    d = _tri(rng, 1, 9, 3, 500)                       # mode above range is clipped to the top
    assert d.min() >= 1 and d.max() <= 3


def test_fast_ranking_matches_priority_table():
    weight_sets = [DEFAULT_WEIGHTS, {"Value": 100, "Feasibility": 0, "Risk": 0, "Speed": 0}, {"Value": 5, "Feasibility": 5, "Risk": 70, "Speed": 20},
                   {"Value": 0, "Feasibility": 0, "Risk": 0, "Speed": 0}]
    for company in COMPANIES:
        for w in weight_sets:
            cfg = Config(company=company, weights=w)
            table = priority_table(cfg)
            ranks, npv_m = priority_ranks_fast(cfg)
            assert ranks == dict(zip(table["uc"], table["Rank"]))
            for _, r in table.iterrows():
                assert npv_m[r["uc"]] == pytest.approx(r["NPV ($M)"])


# ----------------------------------------------------------------- break-even
def test_break_even_is_where_npv_crosses_zero():
    cfg = Config(company="Ally Financial")
    r = break_even(cfg, "uc5", "spend_per_employee")
    be = r["Break-even"]
    assert be is not None and 500 <= be < r["Current"]
    at = value_case(cfg.with_param("uc5", "spend_per_employee", be), "uc5")["npv"]
    assert abs(at) < 1.0                                           # within one dollar of zero
    assert value_case(cfg.with_param("uc5", "spend_per_employee", be * 1.05), "uc5")["npv"] > 0
    assert value_case(cfg.with_param("uc5", "spend_per_employee", be * 0.95), "uc5")["npv"] < 0
    assert "falls below" in r["Reading"] and r["Margin"] < 0


def test_break_even_for_a_negative_case_finds_where_it_turns_positive():
    cfg = Config(company="Ally Financial", basis="cash")
    r = break_even(cfg, "uc2", "minutes_saved")
    if r["Break-even"] is not None:
        assert "turns positive" in r["Reading"] and r["Break-even"] > r["Current"]
        assert value_case(cfg.with_param("uc2", "minutes_saved", r["Break-even"]), "uc2")["npv"] == pytest.approx(0, abs=1.0)


def test_break_even_none_when_sign_never_changes():
    r = break_even(Config(company="Ally Financial"), "uc5", "discount_rate")     # NPV positive across 5-20%
    assert r["Break-even"] is None and "stays positive" in r["Reading"]


def test_break_evens_follow_sensitivity_order():
    cfg = Config(company="JPMorgan Chase")
    be = break_evens(cfg, "uc1", 5)
    assert list(be["key"]) == list(sensitivity(cfg, "uc1")["key"].head(5))
    assert (be["Reading"].str.len() > 0).all()
