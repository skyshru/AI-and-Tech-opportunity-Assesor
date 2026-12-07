"""Prioritisation, weight handling, negative-NPV treatment and the rules-based roadmap."""
import numpy as np
import pytest

from core.data import COMPANIES, USE_CASES
from core.model import (DEFAULT_WEIGHTS, Config, normalise_weights, priority, priority_table, rank_under_weightings, roadmap,
                        value_table)

NUMERIC = ["Priority score", "Value score", "Feasibility score", "Risk score", "Speed score"]


def test_weights_are_normalised():
    w, msg = normalise_weights({"Value": 50, "Feasibility": 30, "Risk": 10, "Speed": 10})
    assert sum(w.values()) == pytest.approx(1.0) and w["Value"] == 0.5 and msg is None


def test_all_zero_weights_restore_defaults_with_message():
    w, msg = normalise_weights({"Value": 0, "Feasibility": 0, "Risk": 0, "Speed": 0})
    assert msg and "All weights were zero" in msg
    assert sum(w.values()) == pytest.approx(1.0)
    assert w["Value"] == pytest.approx(0.40)


def test_negative_or_missing_weights_are_treated_as_zero():
    w, msg = normalise_weights({"Value": -5, "Feasibility": 10})
    assert w["Value"] == 0 and w["Feasibility"] == 1.0 and msg is None


def test_all_zero_weights_never_produce_nan():
    for company in COMPANIES:
        cfg = Config(company=company, weights={k: 0 for k in DEFAULT_WEIGHTS})
        df, msg = priority(cfg)
        assert msg
        assert not df[NUMERIC].isna().any().any()
        assert np.isfinite(df[NUMERIC].to_numpy(dtype=float)).all()
        assert list(df["Rank"]) == [1, 2, 3, 4, 5]


def test_priority_scores_in_range_and_ranks_unique():
    for company in COMPANIES:
        df = priority_table(Config(company=company))
        assert (df[NUMERIC] >= -1e-9).all().all() and (df[NUMERIC] <= 100 + 1e-9).all().all()
        assert sorted(df["Rank"]) == [1, 2, 3, 4, 5]
        assert df["Priority score"].is_monotonic_decreasing


def test_ranking_changes_with_weights():
    only = lambda k: {x: (100 if x == k else 0) for x in DEFAULT_WEIGHTS}
    cfg = Config(company="Ally Financial")
    vt = value_table(cfg)
    top_value = priority_table(Config(company="Ally Financial", weights=only("Value"))).iloc[0]["Use case"]
    assert top_value == vt.sort_values("NPV ($M)").iloc[-1]["Use case"]
    top_speed = priority_table(Config(company="Ally Financial", weights=only("Speed"))).iloc[0]["Use case"]
    assert top_speed == USE_CASES["uc4"]["name"]          # shortest time to first value (4 months)
    assert top_value != top_speed


def test_ranking_changes_when_assumptions_change():
    base = priority_table(Config(company="Ally Financial"))
    boosted = priority_table(Config(company="Ally Financial", params={"uc3": {"docs_per_employee": 500, "automatable": 0.9}},
                                    headroom={"uc3": 1.0}))
    rank = lambda df, name: int(df[df["Use case"] == name]["Rank"].iloc[0])
    assert rank(boosted, USE_CASES["uc3"]["name"]) < rank(base, USE_CASES["uc3"]["name"])


def test_negative_npv_is_flagged_and_scores_zero_value():
    cfg = Config(company="Ally Financial", basis="cash")
    df = priority_table(cfg)
    neg = df[df["NPV ($M)"] <= 0]
    assert not neg.empty
    assert (neg["Value status"] == "Negative NPV").all() and (neg["Value score"] == 0).all()
    pos = df[df["NPV ($M)"] > 0]
    assert (pos["Value status"] == "Positive NPV").all() and pos["Value score"].max() == pytest.approx(100)


def test_all_negative_npv_gives_zero_value_scores_not_nan():
    cfg = Config(company="Ally Financial", headroom={uc: 0.0 for uc in USE_CASES})     # no benefit anywhere
    df = priority_table(cfg)
    assert (df["NPV ($M)"] < 0).all()
    assert (df["Value score"] == 0).all() and not df[NUMERIC].isna().any().any()


def test_rank_under_alternative_weightings_shape():
    t = rank_under_weightings(Config(company="Capital One"))
    assert {"Use case", "Your weights", "Equal weights", "Value-led", "Speed-led"} <= set(t.columns)
    assert len(t) == 5


# ----------------------------------------------------------------- roadmap
def plan_for(company="Ally Financial", **kw):
    cfg = Config(company=company, **kw)
    return cfg, roadmap(cfg)


def test_roadmap_only_schedules_positive_npv_and_holds_the_rest():
    cfg, rm = plan_for()
    prio = priority_table(cfg)
    scheduled = {r["Workstream"].split(":")[0] for _, r in rm["plan"].iterrows() if r["Type"] == "Use case"}
    for _, r in prio.iterrows():
        short = USE_CASES[r["uc"]]["short"]
        assert (short in scheduled) == (r["NPV ($M)"] > 0)
        if r["NPV ($M)"] <= 0:
            assert r["Use case"] in set(rm["held"]["Use case"])
    assert rm["label"].startswith("Rules-based planning heuristic")


def test_not_assessed_dimension_creates_validation_step_before_dependent_use_case():
    cfg, rm = plan_for("Capital One")     # data is not assessed; uc1/uc3 require it
    plan = rm["plan"]
    val = plan[plan["Stage"] == "Validate"]
    assert not val.empty and (val["Start month"] == 0).all()
    pilot = plan[(plan["Stage"] == "Pilot") & (plan["Workstream"].str.startswith(USE_CASES["uc1"]["short"]))]
    data_val = val[val["Workstream"].str.contains("Data Foundations")]
    assert not pilot.empty and not data_val.empty
    assert pilot["Start month"].iloc[0] >= data_val["Start month"].iloc[0] + data_val["Duration (months)"].iloc[0]


def test_assessed_gap_creates_foundation_work_that_gates_the_use_case(monkeypatch):
    monkeypatch.setitem(COMPANIES["Ally Financial"]["assessments"]["tech"], "score", 2)    # below the level 3 that uc5 needs
    cfg, rm = plan_for()
    plan = rm["plan"]
    found = plan[plan["Stage"] == "Build foundation"]
    tech = found[found["Workstream"].str.contains("Platform")]
    assert not tech.empty and tech["Duration (months)"].iloc[0] == 6        # 3 + 3 x gap of 1
    pilot = plan[(plan["Stage"] == "Pilot") & (plan["Workstream"].str.startswith(USE_CASES["uc5"]["short"]))]
    if not pilot.empty:
        assert pilot["Start month"].iloc[0] >= 6
    trace = rm["trace"]
    assert ((trace["Requires"] == "Technology & Cloud") & (trace["Status"] == "Gap")).any()


@pytest.mark.parametrize("limit", [1, 2, 3])
def test_parallel_pilot_limit_is_respected(limit):
    for company in COMPANIES:
        cfg = Config(company=company, max_parallel=limit)
        plan = roadmap(cfg)["plan"]
        pilots = plan[plan["Stage"] == "Pilot"][["Start month", "Duration (months)"]].to_numpy()
        for m in range(0, 60):
            active = sum(1 for s, d in pilots if s <= m < s + d)
            assert active <= limit


def test_every_scheduled_use_case_has_owner_dependency_risk_and_success_measure():
    for company in COMPANIES:
        plan = roadmap(Config(company=company))["plan"]
        for col in ["Owner", "Depends on", "Key risk", "Success measure", "Why here"]:
            assert plan[col].astype(str).str.len().gt(0).all()
        assert (plan["Finish"] > plan["Start"]).all()


def test_scale_follows_pilot():
    plan = roadmap(Config(company="JPMorgan Chase"))["plan"]
    for short in {w.split(":")[0] for w in plan["Workstream"] if w.endswith("build & pilot")}:
        p = plan[plan["Workstream"] == f"{short}: build & pilot"].iloc[0]
        s = plan[plan["Workstream"] == f"{short}: scale"].iloc[0]
        assert s["Start month"] == p["Start month"] + p["Duration (months)"]


def test_trace_covers_every_requirement():
    cfg, rm = plan_for("Lloyds Banking Group")
    expected = sum(len(u["requires"]) for u in USE_CASES.values())
    assert len(rm["trace"]) == expected
