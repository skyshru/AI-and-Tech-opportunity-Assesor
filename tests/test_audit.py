"""The calculation trail is complete, internally consistent and reconciles with the model. Also feasibility audit,
score traceability and model sanity checks."""
import pytest

from core.assumptions import ANALYST, HEURISTIC, PUBLIC_FACT, SCENARIOS
from core.audit import CALC, audit_trail, feasibility_audit, model_checks, score_traceability, trail_value
from core.data import COMPANIES, DIM_KEYS, USE_CASES
from core.model import BUILD_REFERENCE_EMPLOYEES, Config, feasibility_detail, npv, scores_for, value_case

CASES = [(c, uc, s) for c in COMPANIES for uc in USE_CASES for s in SCENARIOS]


def tv(t, key):
    return trail_value(t, key)


@pytest.mark.parametrize("company,uc,scenario", CASES)
def test_trail_chain_recomputes_from_its_own_rows(company, uc, scenario):
    cfg = Config(company=company, scenario=scenario)
    t = audit_trail(cfg, uc)
    rel = lambda a, b: pytest.approx(a, rel=1e-9, abs=1e-6) == b
    sb, sc = tv(t, "scenario_benefit"), tv(t, "scenario_cost")
    ramp = [tv(t, f"ramp_y{i}") for i in (1, 2, 3)]

    # capacity bridge
    if uc != "uc5":
        assert tv(t, "gross_value") == pytest.approx(tv(t, "gross_hours") * tv(t, "cost_per_hour"))
        assert tv(t, "after_readiness") == pytest.approx(tv(t, "gross_value") * tv(t, "readiness"))
        assert tv(t, "cash_from_time") + tv(t, "redeployed_value") + tv(t, "unconverted_value") == pytest.approx(tv(t, "after_readiness"))
        assert tv(t, "cash_from_time") == pytest.approx(tv(t, "after_readiness") * tv(t, "cash_share"))
        direct, wait = 0.0, (tv(t, "wait_value") if uc == "uc4" else 0.0)
        assert tv(t, "fte") == pytest.approx(tv(t, "gross_hours") / 1800)
    else:
        direct, wait = tv(t, "direct_cash"), 0.0
        assert direct == pytest.approx(tv(t, "cash_direct_full") * tv(t, "headroom") * tv(t, "readiness"))
    cash_t = tv(t, "cash_from_time") if uc != "uc5" else 0.0
    red = tv(t, "redeployed_value") if uc != "uc5" else 0.0

    # steady state and ramp
    assert tv(t, "steady_cash") == pytest.approx((cash_t + direct) * sb)
    assert tv(t, "steady_capacity") == pytest.approx((red + wait) * sb)
    for i in range(3):
        assert tv(t, f"cash_y{i + 1}") == pytest.approx(tv(t, "steady_cash") * ramp[i])
        assert tv(t, f"cap_y{i + 1}") == pytest.approx(tv(t, "steady_capacity") * ramp[i])

    # costs
    E = tv(t, "employees")
    size = (E / BUILD_REFERENCE_EMPLOYEES) ** tv(t, "build_exponent")
    assert tv(t, "size_factor") == pytest.approx(size)
    assert tv(t, "build") == pytest.approx(tv(t, "base_build") * size)
    assert tv(t, "capex_base") == pytest.approx(tv(t, "build") * (1 + tv(t, "integration_pct")))
    assert tv(t, "run_floor") == pytest.approx(tv(t, "capex_base") * tv(t, "run_floor_pct"))
    assert tv(t, "capex") == pytest.approx(tv(t, "capex_base") * sc)
    assert tv(t, "run_steady") == pytest.approx(max(tv(t, "run_volume"), tv(t, "run_floor")) * sc)
    for i in range(3):
        assert tv(t, f"run_y{i + 1}") == pytest.approx(tv(t, "run_steady") * max(ramp[i], 0.5))

    # results for both bases, recomputed from the trail
    r = tv(t, "discount_rate")
    for bk, use_cap in (("cash", False), ("total", True)):
        flows = [-tv(t, "capex")] + [tv(t, f"cash_y{i}") + (tv(t, f"cap_y{i}") if use_cap else 0) - tv(t, f"run_y{i}") for i in (1, 2, 3)]
        assert [tv(t, f"net_{bk}_y{i}") for i in range(4)] == pytest.approx(flows)
        assert tv(t, f"npv_{bk}") == pytest.approx(npv(flows, r))
        benefits = sum(tv(t, f"cash_y{i}") + (tv(t, f"cap_y{i}") if use_cap else 0) for i in (1, 2, 3))
        costs = tv(t, "capex") + sum(tv(t, f"run_y{i}") for i in (1, 2, 3))
        assert tv(t, f"roi_{bk}") == pytest.approx((benefits - costs) / costs)

    # and the trail equals the model the app displays
    v = value_case(cfg, uc)
    assert tv(t, "npv_cash") == pytest.approx(v["metrics"]["cash"]["npv"])
    assert tv(t, "npv_total") == pytest.approx(v["metrics"]["total"]["npv"])


def test_trail_rows_are_sequential_typed_and_sourced():
    for uc in USE_CASES:
        t = audit_trail(Config(company="Lloyds Banking Group"), uc)
        assert list(t["Step"]) == list(range(1, len(t) + 1))
        assert set(t["Type"]) <= {PUBLIC_FACT, ANALYST, HEURISTIC, CALC}
        assert (t["Item"].str.len() > 0).all() and t["Key"].is_unique
        inputs = t[(t["Section"] == "Inputs")]
        assert (inputs["Basis"].str.len() > 0).all(), "every input needs a basis"
        calc = t[t["Type"] == CALC]
        assert (calc["Formula"].str.len() > 0).all(), "every calculated row shows its formula"


def test_trail_shows_headcount_status_and_headroom_prior():
    t = audit_trail(Config(company="Lloyds Banking Group"), "uc1")
    emp = t[t["Key"] == "employees"].iloc[0]
    assert emp["Type"] == PUBLIC_FACT and "Unresolved" in emp["Basis"]
    hr = t[t["Key"] == "headroom"].iloc[0]
    assert "prior range" in hr["Substitution"] and "not a finding" in hr["Basis"].lower()


def test_trail_respects_employee_scope_and_overrides():
    cfg = Config(company="Ally Financial", employees=20_000, params={"uc1": {"hours_per_week": 2.5}}, headroom={"uc1": 0.6})
    t = audit_trail(cfg, "uc1")
    assert tv(t, "employees") == 20_000 and tv(t, "hours_per_week") == 2.5 and tv(t, "headroom") == 0.6


def test_service_desk_trail_separates_labour_from_waiting_time():
    t = audit_trail(Config(company="Ally Financial"), "uc4")
    assert "labour" in t[t["Key"] == "hours_full"]["Item"].iloc[0].lower()
    assert "not labour" in t[t["Key"] == "wait_full"]["Item"].iloc[0].lower()
    assert tv(t, "wait_value") == 0.0


# ----------------------------------------------------------------- feasibility audit
@pytest.mark.parametrize("company", list(COMPANIES))
@pytest.mark.parametrize("uc", list(USE_CASES))
def test_feasibility_audit_sums_to_feasibility(company, uc):
    fa = feasibility_audit(company, uc, 3)
    assert fa["Points"].sum() == pytest.approx(feasibility_detail(uc, scores_for(company), 3)["point"])
    assert fa["Weight"].sum() == pytest.approx(1.0)
    scores = scores_for(company)
    for _, r in fa.iterrows():
        placeholder = r["Basis"].startswith("Placeholder")
        assert placeholder == (r["Evidence confidence"] == "Not assessed")
    assert len(fa) == len(USE_CASES[uc]["fit"])


def test_feasibility_audit_lists_sources_for_assessed_dimensions():
    fa = feasibility_audit("JPMorgan Chase", "uc1")
    ai = fa[fa["Dimension"] == "AI Capability"].iloc[0]
    assert ai["Basis"].startswith("Assessed") and "S9" in ai["Sources"]
    data = fa[fa["Dimension"] == "Data Foundations"].iloc[0]
    assert data["Basis"].startswith("Placeholder") and data["Sources"] == "none"


# ----------------------------------------------------------------- traceability
def test_score_traceability_covers_every_cell_and_is_consistent():
    tr = score_traceability()
    assert len(tr) == len(COMPANIES) * len(DIM_KEYS)
    for _, r in tr.iterrows():
        if r["Level"].startswith("Not assessed"):
            assert r["Direct sources"] == "none" and r["Evidence confidence"] == "Not assessed"
        else:
            assert r["Direct sources"] != "none" and r["Evidence confidence"] in ("High", "Medium", "Low")
            assert r["Why not higher / limits"]


# ----------------------------------------------------------------- model checks
def checks(cfg):
    return model_checks(cfg)


def has(df, check, status):
    return ((df["Check"] == check) & (df["Status"] == status)).any()


def test_default_jpm_cloud_check_uses_public_budget():
    df = checks(Config(company="JPMorgan Chase"))
    row = df[df["Check"] == "Implied cloud spend vs reported technology budget"].iloc[0]
    assert row["Status"] == "Pass" and "S12" in row["Detail"]
    assert has(checks(Config(company="JPMorgan Chase", params={"uc5": {"spend_per_employee": 20000}})),
               "Implied cloud spend vs reported technology budget", "Warn")


def test_other_organisations_report_no_public_benchmark():
    for c in ("Capital One", "Ally Financial", "Lloyds Banking Group"):
        row = checks(Config(company=c))
        row = row[row["Check"] == "Implied cloud spend vs reported technology budget"].iloc[0]
        assert row["Status"] == "Info" and "cannot be sanity-checked" in row["Detail"]


def test_extreme_assumptions_trigger_warnings():
    cfg = Config(company="Ally Financial", params={"uc1": {"knowledge_share": 1.0, "adoption": 1.0, "hours_per_week": 4.0}},
                 headroom={"uc1": 1.0})
    assert has(checks(cfg), "Released capacity vs staff in scope", "Warn")
    assert has(checks(Config(company="JPMorgan Chase", headroom={"uc1": 1.0})), "Headroom vs public evidence", "Warn")      # live at scale
    assert has(checks(Config(company="Ally Financial", headroom={"uc5": 1.0})), "Headroom vs public evidence", "Warn")       # no evidence
    assert has(checks(Config(company="Ally Financial", params={"uc1": {"cash_share": 0.7, "redeploy_share": 0.7}})), "Conversion shares", "Warn")
    assert has(checks(Config(company="Ally Financial", globals_={"ramp_y1": 0.9, "ramp_y2": 0.5})), "Benefit ramp is non-decreasing", "Warn")


def test_value_that_depends_on_capacity_is_called_out():
    df = checks(Config(company="Ally Financial"))
    assert has(df, "Value depends on redeployed capacity", "Info") or has(df, "Share of benefit that is non-cash", "Warn")
    assert has(df, "Capability coverage", "Info")


def test_checks_have_required_columns_and_valid_status():
    for c in COMPANIES:
        df = checks(Config(company=c))
        assert list(df.columns) == ["Scope", "Check", "Status", "Detail"]
        assert set(df["Status"]) <= {"Pass", "Warn", "Info"} and (df["Detail"].str.len() > 0).all()
