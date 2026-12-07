"""Benefit, cost, NPV, ROI and payback checked against hand calculations, plus capacity-vs-cash and IT service-desk rules."""
import pytest

from core.assumptions import SCENARIOS
from core.data import COMPANIES, USE_CASES
from core.model import Config, npv, payback_months, sensitivity, simple_roi, value_case

# Ally Financial with 50,000 employees in scope: the build-cost size factor is exactly 1.
# Capability levels are pinned to 3 on every dimension (independent of the evidence data), so feasibility = 60 for every use case
# and the readiness factor = 0.5 + 0.5 * 0.6 = 0.8.


@pytest.fixture(autouse=True)
def pinned_capability_levels(monkeypatch):
    from core.data import DIM_KEYS
    monkeypatch.setattr("core.model.scores_for", lambda company: {d: 3 for d in DIM_KEYS})


def cfg(**kw):
    base = dict(company="Ally Financial", employees=50_000, scenario="Base", basis="cash")
    base.update(kw)
    return Config(**base)


def test_npv_function():
    assert npv([-100, 60, 60, 60], 0.10) == pytest.approx(-100 + 60 / 1.1 + 60 / 1.21 + 60 / 1.331)
    assert npv([-100, 0, 0, 0], 0.10) == -100
    assert npv([5, 0, 0, 0], 0.2) == 5       # year 0 is undiscounted


def test_roi_is_undiscounted_and_guards_zero_cost():
    assert simple_roi(150, 100) == pytest.approx(0.5)
    assert simple_roi(50, 100) == pytest.approx(-0.5)
    assert simple_roi(10, 0) is None


def test_payback_interpolation():
    assert payback_months([-100, 50, 50, 50]) == pytest.approx(24.0)            # cumulative hits 0 exactly at end of year 2
    assert payback_months([-120, 60, 60, 60]) == pytest.approx(24.0)
    assert payback_months([-100, 200, 0, 0]) == pytest.approx(6.0)             # half-way through year 1
    assert payback_months([-100, 10, 10, 10]) is None
    assert payback_months([0, 10, 10, 10]) == 0.0


def test_cloud_cost_hand_calculation():
    # spend = 50,000 x 5,000 = 250M ; cash = 250M x 8% x 60% = 12.0M ; headroom 1 ; readiness 0.8 -> steady 9.6M
    c = cfg(headroom={"uc5": 1.0})
    v = value_case(c, "uc5")
    assert v["realization"] == pytest.approx(0.8)
    assert v["cash_benefits"] == pytest.approx([9.6e6 * 0.4, 9.6e6 * 0.8, 9.6e6 * 1.0])
    assert v["capacity_benefits"] == [0, 0, 0]
    # capex = 1.2M x (50k/50k)^0.5 x 1.25 = 1.5M ; run = max(250M x 0.5% = 1.25M, 1.5M x 15%) = 1.25M
    assert v["capex"] == pytest.approx(1.5e6)
    assert v["costs"] == pytest.approx([1.5e6, 1.25e6 * 0.5, 1.25e6 * 0.8, 1.25e6 * 1.0])
    flows = [-1.5e6, 3.84e6 - 0.625e6, 7.68e6 - 1.0e6, 9.6e6 - 1.25e6]
    m = v["metrics"]["cash"]
    assert m["cash_flows"] == pytest.approx(flows)
    assert m["npv"] == pytest.approx(flows[0] + flows[1] / 1.1 + flows[2] / 1.21 + flows[3] / 1.331)
    assert m["roi"] == pytest.approx((21.12e6 - 4.375e6) / 4.375e6)
    assert m["payback_months"] == pytest.approx(12 * 1.5 / 3.215)
    assert m["cumulative"][-1] == pytest.approx(sum(flows))


def test_capacity_bridge_separates_gross_capacity_cash_and_redeployed():
    # uc1: users = 50,000 x 0.5 x 0.5 = 12,500 ; hours = 12,500 x 2 x 46 = 1.15M ; gross value at $50/h = 57.5M
    c = cfg(headroom={"uc1": 1.0},
            globals_={"cost_per_hour": 50.0},
            params={"uc1": {"knowledge_share": 0.5, "adoption": 0.5, "hours_per_week": 2.0, "cash_share": 0.2, "redeploy_share": 0.5}})
    b = value_case(c, "uc1")["bridge"]
    assert b["gross_hours"] == pytest.approx(1_150_000)
    assert b["fte_equivalent"] == pytest.approx(1_150_000 / 1800)
    assert b["gross_value"] == pytest.approx(57.5e6)
    assert b["after_readiness"] == pytest.approx(57.5e6 * 0.8)
    assert b["cash_from_time"] == pytest.approx(46e6 * 0.2)
    assert b["redeployed_value"] == pytest.approx(46e6 * 0.5)
    assert b["unconverted_value"] == pytest.approx(46e6 * 0.3)
    assert b["cash_from_time"] + b["redeployed_value"] + b["unconverted_value"] == pytest.approx(b["after_readiness"])


def test_cash_only_basis_excludes_redeployed_capacity():
    c = cfg(headroom={"uc1": 1.0})
    v = value_case(c, "uc1")
    assert v["metrics"]["cash"]["npv"] < v["metrics"]["total"]["npv"]
    assert v["metrics"]["cash"]["total_benefit"] == pytest.approx(sum(v["cash_benefits"]))
    assert v["metrics"]["total"]["total_benefit"] == pytest.approx(sum(v["cash_benefits"]) + sum(v["capacity_benefits"]))


def test_cash_and_redeploy_shares_cannot_exceed_100_percent():
    c = cfg(params={"uc1": {"cash_share": 0.7, "redeploy_share": 0.7}}, headroom={"uc1": 1.0})
    b = value_case(c, "uc1")["bridge"]
    assert b["cash_from_time"] + b["redeployed_value"] <= b["after_readiness"] + 1e-6
    assert b["unconverted_value"] >= -1e-6


def test_service_desk_waiting_time_is_not_monetised_by_default():
    c0 = cfg(headroom={"uc4": 1.0})
    v0 = value_case(c0, "uc4")
    assert v0["bridge"]["wait_value_included"] == 0
    assert v0["bridge"]["wait_hours_unmonetised"] > 0
    # waiting minutes change nothing financially when waiting time is not monetised
    v_more_wait = value_case(cfg(headroom={"uc4": 1.0}, params={"uc4": {"wait_minutes_saved": 60.0}}), "uc4")
    assert v_more_wait["npv"] == pytest.approx(v0["npv"])
    # only handler labour appears in the benefit: tickets x triaged x handler minutes
    tickets = 50_000 * 10 * 0.5
    assert v0["bridge"]["gross_hours"] == pytest.approx(tickets * 6 / 60)


def test_service_desk_waiting_time_value_is_optional_capacity_not_cash():
    base = value_case(cfg(headroom={"uc4": 1.0}), "uc4")
    mon = value_case(cfg(headroom={"uc4": 1.0}, params={"uc4": {"wait_value_pct": 0.25}}), "uc4")
    assert mon["bridge"]["wait_value_included"] > 0
    assert mon["cash_benefits"] == pytest.approx(base["cash_benefits"])          # waiting time never becomes cash
    assert sum(mon["capacity_benefits"]) > sum(base["capacity_benefits"])
    # value = wait hours x readiness x cost per hour x 25%
    assert mon["bridge"]["wait_value_included"] == pytest.approx(mon["bridge"]["wait_hours_unmonetised"] * 0.8 * 55.0 * 0.25)


def test_headroom_scales_benefit_and_running_cost_not_build():
    full = value_case(cfg(headroom={"uc5": 1.0}), "uc5")
    half = value_case(cfg(headroom={"uc5": 0.5}), "uc5")
    assert sum(half["cash_benefits"]) == pytest.approx(sum(full["cash_benefits"]) / 2)
    assert half["capex"] == pytest.approx(full["capex"])


def test_headroom_default_for_no_evidence_is_not_full():
    v = value_case(cfg(), "uc5")                # Ally has no public cloud-cost signal
    assert v["status"].startswith("No evidence identified") and v["headroom"] == 0.75


def test_build_cost_scale_exponent():
    small = value_case(cfg(employees=12_500), "uc5")
    zero = value_case(cfg(employees=12_500, globals_={"build_exponent": 0.0}), "uc5")
    one = value_case(cfg(employees=12_500, globals_={"build_exponent": 1.0}), "uc5")
    assert zero["capex"] == pytest.approx(1.5e6)                    # no scaling
    assert one["capex"] == pytest.approx(1.5e6 * 0.25)              # proportional: 12.5k / 50k
    assert small["capex"] == pytest.approx(1.5e6 * 0.5)             # square root


def test_scenarios_order_npv_and_expose_multipliers():
    for company in COMPANIES:
        for uc in USE_CASES:
            c = Config(company=company, basis="total")
            n = {s: value_case(c, uc, s)["npv"] for s in SCENARIOS}
            assert n["Conservative"] < n["Base"] < n["Optimistic"], (company, uc, n)
    v = value_case(cfg(headroom={"uc5": 1.0}), "uc5", "Conservative")
    assert v["capex"] == pytest.approx(1.5e6 * 1.25)
    assert sum(v["cash_benefits"]) == pytest.approx(9.6e6 * 0.6 * 2.2)   # ramp 0.4 + 0.8 + 1.0 = 2.2


def test_discount_rate_changes_npv_but_not_roi():
    lo = value_case(cfg(globals_={"discount_rate": 0.05}), "uc5")
    hi = value_case(cfg(globals_={"discount_rate": 0.20}), "uc5")
    assert lo["npv"] > hi["npv"]
    assert lo["roi"] == pytest.approx(hi["roi"])


def test_employee_scope_changes_results():
    a = value_case(cfg(employees=20_000), "uc1")
    b = value_case(cfg(employees=40_000), "uc1")
    assert b["bridge"]["gross_hours"] == pytest.approx(2 * a["bridge"]["gross_hours"])


def test_sensitivity_is_sorted_and_includes_headroom_and_global_drivers():
    s = sensitivity(cfg(), "uc5")
    assert list(s["Swing ($M)"]) == sorted(s["Swing ($M)"], reverse=True)
    assert {"headroom", "discount_rate", "build_exponent", "spend_per_employee"} <= set(s["key"])
    assert (s["Swing ($M)"] >= 0).all()


def test_one_labour_cost_placeholder_for_every_organisation_and_no_currency_conversion():
    for company in COMPANIES:
        assert Config(company=company).g()["cost_per_hour"] == 55.0
    assert "fx_usd_per_gbp" not in Config(company="Lloyds Banking Group").g()
    assert Config(company="Lloyds Banking Group", globals_={"cost_per_hour": 61.0}).g()["cost_per_hour"] == 61.0
