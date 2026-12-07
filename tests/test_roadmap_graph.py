"""The delivery sequence as a dependency graph: structure, forward and backward pass, slack, critical path, what-if slips,
optional planning dependencies, cost of delay and the Excel sheet."""
import io

import pytest
from openpyxl import load_workbook

from core.data import COMPANIES, USE_CASES
from core.export import build_workbook
from core.model import Config
from core.roadmap import (EXTRA_DEPENDENCIES, T_FOUNDATION, T_GATE, T_PLATFORM, T_RESOURCE, T_SEQUENCE, T_VALIDATION, roadmap, slip_impact,
                          steady_net_monthly)

ORGS = list(COMPANIES)
LIMITS = [1, 2, 3]
CONFIGS = [(c, m) for c in ORGS for m in LIMITS]


def build(company, limit=2, **kw):
    cfg = Config(company=company, max_parallel=limit, **kw)
    return cfg, roadmap(cfg)


# ----------------------------------------------------------------- structure
@pytest.mark.parametrize("company,limit", CONFIGS)
def test_graph_is_well_formed(company, limit):
    _, rm = build(company, limit)
    plan, edges = rm["plan"], rm["edges"]
    ids = list(plan["ID"])
    assert len(ids) == len(set(ids))
    pos = {t: i for i, t in enumerate(ids)}
    for _, e in edges.iterrows():
        assert e["From"] in pos and e["To"] in pos
        assert pos[e["From"]] < pos[e["To"]], "edges must run forward, so the graph has no cycles"
    for _, t in plan.iterrows():
        listed = set() if t["Predecessors"] == "none" else set(t["Predecessors"].split(", "))
        assert listed == set(edges[edges["To"] == t["ID"]]["From"])


@pytest.mark.parametrize("company,limit", CONFIGS)
def test_forward_pass_starts_each_task_when_its_last_predecessor_finishes(company, limit):
    _, rm = build(company, limit)
    plan, edges = rm["plan"], rm["edges"]
    fin = dict(zip(plan["ID"], plan["Finish month"]))
    for _, t in plan.iterrows():
        preds = edges[edges["To"] == t["ID"]]["From"].tolist()
        assert t["Start month"] == (max(fin[p] for p in preds) if preds else 0), t["Workstream"]
        assert t["Finish month"] == t["Start month"] + t["Duration (months)"]


@pytest.mark.parametrize("company,limit", CONFIGS)
def test_backward_pass_slack_and_critical_path(company, limit):
    _, rm = build(company, limit)
    plan, summ = rm["plan"], rm["summary"]
    end = int(plan["Finish month"].max())
    assert summ["project_months"] == end
    assert (plan["Slack (months)"] >= 0).all()
    assert (plan["Latest finish month"] >= plan["Finish month"]).all() and (plan["Latest finish month"] <= end).all()
    assert (plan["Slack (months)"] == plan["Latest start month"] - plan["Start month"]).all()
    assert plan["Critical"].equals(plan["Slack (months)"] == 0) and plan["Critical"].any()
    # one tight chain of critical tasks from month 0 to the end, whose durations add up to the plan length
    by = plan.set_index("ID")
    path = summ["path_ids"]
    assert by.loc[path[0], "Start month"] == 0 and by.loc[path[-1], "Finish month"] == end
    assert all(by.loc[a, "Finish month"] == by.loc[b, "Start month"] for a, b in zip(path, path[1:]))
    assert all(by.loc[i, "Critical"] for i in path)
    assert sum(by.loc[i, "Duration (months)"] for i in path) == end
    assert summ["n_critical"] == int(plan["Critical"].sum()) and summ["n_tasks"] == len(plan)


# ----------------------------------------------------------------- what-if slips
@pytest.mark.parametrize("company,limit", CONFIGS)
def test_slip_moves_the_end_by_exactly_the_excess_over_slack(company, limit):
    _, rm = build(company, limit)
    for _, t in rm["plan"].iterrows():
        for k in (1, 3, 8):
            imp = slip_impact(rm, t["ID"], k)
            assert imp["delta"] == max(0, k - t["Slack (months)"]), (t["Workstream"], k, t["Slack (months)"])
            assert imp["new_end"] == imp["old_end"] + imp["delta"]


def test_zero_slip_reproduces_the_schedule():
    for company in ORGS:
        _, rm = build(company)
        imp = slip_impact(rm, rm["plan"]["ID"].iloc[0], 0)
        assert imp["delta"] == 0 and imp["moved"].empty and imp["value_deferred_m"] == 0


def test_slip_value_deferred_matches_scale_start_shifts():
    cfg, rm = build("Capital One")
    root = rm["summary"]["path_ids"][0]
    imp = slip_impact(rm, root, 3)
    moved = imp["moved"]
    scale = moved[moved["Stage"] == "Scale"]
    expected = sum(r["Start shift (months)"] * steady_net_monthly(cfg, r["uc"]) for _, r in scale.iterrows())
    assert imp["value_deferred_m"] == pytest.approx(expected) and imp["value_deferred_m"] > 0
    assert (moved["Start shift (months)"] > 0).all()


def test_slipping_a_slack_task_within_its_slack_changes_nothing_downstream():
    _, rm = build("Capital One")
    t = rm["plan"][rm["plan"]["Slack (months)"] >= 2].iloc[0]
    imp = slip_impact(rm, t["ID"], 2)
    assert imp["delta"] == 0


# ----------------------------------------------------------------- dependency types
def test_validation_edges_for_unassessed_capabilities():
    _, rm = build("Capital One")
    assert T_VALIDATION in set(rm["edges"]["Type"]) and T_SEQUENCE in set(rm["edges"]["Type"])
    assert (rm["plan"]["Stage"] == "Validate").any()


def test_assessed_gap_creates_capability_foundation_edge(monkeypatch):
    monkeypatch.setitem(COMPANIES["Ally Financial"]["assessments"]["tech"], "score", 2)
    _, rm = build("Ally Financial")
    assert T_FOUNDATION in set(rm["edges"]["Type"])
    found = rm["plan"][rm["plan"]["Stage"] == "Build foundation"]
    assert not found.empty and (found["Duration (months)"] == 6).any()
    by = rm["plan"].set_index("ID")
    for _, e in rm["edges"][rm["edges"]["Type"] == T_FOUNDATION].iterrows():
        assert by.loc[e["To"], "Start month"] >= by.loc[e["From"], "Finish month"]


def test_governance_gate_precedes_high_risk_pilots():
    _, rm = build("Lloyds Banking Group")           # governance level 3 keeps agent assist at effective risk 3.5
    gates = rm["plan"][rm["plan"]["Stage"] == "Governance gate"]
    assert not gates.empty
    by = rm["plan"].set_index("ID")
    for _, e in rm["edges"][rm["edges"]["Type"] == T_GATE].iterrows():
        assert by.loc[e["To"], "Stage"] == "Pilot" and by.loc[e["To"], "Start month"] >= by.loc[e["From"], "Finish month"]


@pytest.mark.parametrize("company", ORGS)
def test_resource_edges_point_from_a_pilot_that_finishes_when_the_waiting_pilot_starts(company):
    _, rm = build(company, 1)
    by = rm["plan"].set_index("ID")
    res = rm["edges"][rm["edges"]["Type"] == T_RESOURCE]
    assert not res.empty
    for _, e in res.iterrows():
        assert by.loc[e["From"], "Stage"] == "Pilot" and by.loc[e["To"], "Stage"] == "Pilot"
        assert by.loc[e["From"], "Finish month"] == by.loc[e["To"], "Start month"]


def test_more_pilot_capacity_never_lengthens_the_plan():
    for company in ORGS:
        lengths = [build(company, m)[1]["summary"]["project_months"] for m in LIMITS]
        assert lengths[0] >= lengths[1] >= lengths[2]
        counts = [len(build(company, m)[1]["edges"].query("Type == @T_RESOURCE")) for m in LIMITS]
        assert counts[0] >= counts[1] >= counts[2]


# ----------------------------------------------------------------- optional planning dependencies
def test_extra_dependency_delays_successor_until_predecessor_pilot_finishes():
    _, base = build("Capital One")
    cfg, rm = build("Capital One", extra_deps=["uc2<-uc1"])
    plan = rm["plan"]
    pilot = lambda uc: plan[(plan["uc"] == uc) & (plan["Stage"] == "Pilot")].iloc[0]
    assert pilot("uc2")["Start month"] >= pilot("uc1")["Finish month"]
    assert T_PLATFORM in set(rm["edges"]["Type"])
    assert rm["summary"]["project_months"] >= base["summary"]["project_months"]
    assert not rm["summary"]["notes"]


def test_extra_dependency_is_ignored_when_predecessor_is_already_live_at_scale():
    _, base = build("JPMorgan Chase")
    _, rm = build("JPMorgan Chase", extra_deps=["uc2<-uc1"])     # LLM Suite is evidenced live
    assert any("already live at scale" in n for n in rm["summary"]["notes"])
    assert rm["plan"][["Workstream", "Start month", "Duration (months)"]].equals(base["plan"][["Workstream", "Start month", "Duration (months)"]])


def test_extra_dependency_is_ignored_when_a_side_is_not_scheduled():
    cfg = Config(company="Ally Financial", basis="cash", extra_deps=["uc3<-uc1"])     # uc3 has negative NPV on cash
    rm = roadmap(cfg)
    assert any("not scheduled" in n for n in rm["summary"]["notes"])
    assert T_PLATFORM not in set(rm["edges"]["Type"])


def test_unknown_extra_dependency_keys_are_harmless():
    _, rm = build("Capital One", extra_deps=["nonsense"])
    assert rm["summary"]["project_months"] > 0


def test_extra_dependencies_are_documented_as_assumptions():
    for key, (label, succ, pred) in EXTRA_DEPENDENCIES.items():
        assert key == f"{succ}<-{pred}" and succ in USE_CASES and pred in USE_CASES and label


# ----------------------------------------------------------------- cost of delay
@pytest.mark.parametrize("company", ORGS)
def test_cost_of_delay_present_only_on_use_case_delivery_tasks(company):
    cfg, rm = build(company)
    plan = rm["plan"]
    for _, t in plan.iterrows():
        v = t["Cost of delay ($M/month)"]
        if t["Stage"] in ("Pilot", "Scale", "Governance gate"):
            assert v == pytest.approx(steady_net_monthly(cfg, t["uc"]))
            assert v > 0, "only positive-NPV use cases are scheduled, so a month of delay defers positive value"
        else:
            assert v is None or v != v


# ----------------------------------------------------------------- Excel
def test_delivery_sheet_formulas_recompute_slack_and_plan_length():
    cfg = Config(company="Capital One", max_parallel=2, extra_deps=["uc2<-uc1"])
    rm = roadmap(cfg)
    ws = load_workbook(io.BytesIO(build_workbook(cfg)))["Delivery Sequence"]
    plan = rm["plan"]
    for i, (_, t) in enumerate(plan.iterrows()):
        r = 4 + i
        start, dur, late_fin = ws.cell(row=r, column=5).value, ws.cell(row=r, column=6).value, ws.cell(row=r, column=8).value
        assert (start, dur, late_fin) == (t["Start month"], t["Duration (months)"], t["Latest finish month"])
        assert ws.cell(row=r, column=7).value == f"=E{r}+F{r}" and ws.cell(row=r, column=10).value == f"=I{r}-E{r}"
        assert late_fin - dur - start == t["Slack (months)"]            # what the sheet's formulas compute
    last = 3 + len(plan)
    assert ws.cell(row=last + 2, column=2).value == f"=MAX(G4:G{last})"
    assert max(ws.cell(row=4 + i, column=5).value + ws.cell(row=4 + i, column=6).value for i in range(len(plan))) == rm["summary"]["project_months"]
    assert "Shared platform" in " ".join(str(c.value) for row in ws.iter_rows(min_row=last + 6) for c in row if c.value)
    rec = load_workbook(io.BytesIO(build_workbook(cfg)))["Reconciliation"]
    assert rec["C7"].value == rm["summary"]["project_months"] and rec["B7"].value == f"='Delivery Sequence'!B{last + 2}"
