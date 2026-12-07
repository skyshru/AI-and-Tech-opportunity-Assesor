"""Excel workbook generation, and reconciliation with the model the app displays."""
import io

import pytest
from openpyxl import load_workbook

from core.data import COMPANIES, DIM_KEYS, SOURCES, USE_CASES
from core.export import build_workbook
from core.model import Config, npv, priority, value_case

SHEETS = ["README", "Assumptions", "Headroom", "Maturity", "Value Model", "Priority", "Sensitivity", "Audit Trail", "Uncertainty", "Model Checks", "Delivery Sequence",
          "Reconciliation", "Sources"]


def load(cfg):
    return load_workbook(io.BytesIO(build_workbook(cfg)))


def cfg_custom(company="Ally Financial"):
    return Config(company=company, employees=23_000, scenario="Conservative", basis="cash",
                  globals_={"discount_rate": 0.12, "cost_per_hour": 61.0},
                  params={"uc1": {"adoption": 0.4, "hours_per_week": 1.5}},
                  headroom={"uc2": 0.55}, weights={"Value": 10, "Feasibility": 60, "Risk": 20, "Speed": 10})


def test_workbook_has_all_sheets():
    assert load(Config(company="Capital One")).sheetnames == SHEETS


@pytest.mark.parametrize("company", list(COMPANIES))
def test_workbook_builds_for_every_organisation(company):
    wb = load(Config(company=company))
    assert wb["Sources"].max_row == len(SOURCES) + 1


def test_workbook_uses_the_selected_employee_scope_and_assumptions():
    cfg = cfg_custom()
    wb = load(cfg)
    assert "23,000" in wb["README"]["A5"].value
    assert "Conservative" in wb["README"]["A6"].value
    rows = {(r[0].value, r[1].value): r[2].value for r in wb["Assumptions"].iter_rows(min_row=2)}
    assert rows[("Organisation", "Employees in scope")] == 23_000
    assert rows[("Organisation", "Loaded cost per productive hour")] == 61.0
    assert rows[("Global", "Discount rate")] == 0.12
    assert rows[("Internal knowledge assistant", "Active adoption")] == 0.4
    assert rows[("Internal knowledge assistant", "Time saved per active user")] == 1.5


def test_workbook_changes_when_employee_scope_changes():
    a = load(Config(company="Ally Financial", employees=10_000))["Value Model"]["B5"].value
    b = load(Config(company="Ally Financial", employees=40_000))["Value Model"]["B5"].value
    assert a != b


def test_headroom_sheet_matches_app_headroom():
    cfg = cfg_custom()
    ws = load(cfg)["Headroom"]
    used = {ws.cell(row=r, column=1).value: ws.cell(row=r, column=6).value for r in range(4, 9)}
    assert used[USE_CASES["uc2"]["name"]] == pytest.approx(0.55)
    for uc in USE_CASES:
        assert used[USE_CASES[uc]["name"]] == pytest.approx(value_case(cfg, uc)["headroom"])


@pytest.mark.parametrize("basis", ["cash", "total"])
def test_value_model_reconciles_with_application(basis):
    cfg = cfg_custom()
    cfg.basis = basis
    ws = load(cfg)["Value Model"]
    rate = ws["B1"].value
    assert rate == pytest.approx(0.12) and ws["B2"].value == basis
    for i, uc in enumerate(USE_CASES):
        r = 5 + i
        v = value_case(cfg, uc)
        costs = [ws.cell(row=r, column=c).value for c in range(2, 6)]
        cash = [ws.cell(row=r, column=c).value for c in range(6, 9)]
        cap = [ws.cell(row=r, column=c).value for c in range(9, 12)]
        assert costs == pytest.approx(v["costs"]) and cash == pytest.approx(v["cash_benefits"]) and cap == pytest.approx(v["capacity_benefits"])
        # recompute what the sheet's formulas do, from the sheet's own cell values
        net_cash = [-costs[0]] + [cash[t] - costs[t + 1] for t in range(3)]
        net_total = [-costs[0]] + [cash[t] + cap[t] - costs[t + 1] for t in range(3)]
        assert npv(net_cash, rate) == pytest.approx(v["metrics"]["cash"]["npv"])
        assert npv(net_total, rate) == pytest.approx(v["metrics"]["total"]["npv"])
        selected = npv(net_cash if basis == "cash" else net_total, rate)
        assert selected == pytest.approx(ws.cell(row=r, column=27).value)        # "NPV per app"
        assert selected == pytest.approx(v["npv"])


def test_value_model_formulas_are_live():
    ws = load(Config(company="Ally Financial"))["Value Model"]
    for col, text in [(12, "=SUM(B5:E5)"), (22, "=O5+NPV($B$1,P5:R5)"), (23, "=O5+NPV($B$1,S5:U5)"), (28, "=Z5-AA5")]:
        assert ws.cell(row=5, column=col).value == text


def test_priority_sheet_reconciles_with_application_and_weights():
    cfg = cfg_custom()
    prio, _ = priority(cfg)
    wb = load(cfg)
    ws = wb["Priority"]
    assert [ws.cell(row=3, column=c).value for c in range(2, 6)] == [10, 60, 20, 10]
    assert ws["B5"].value.startswith("=IF(SUM($B$3:$E$3)>0")
    for i, r in prio.iterrows():
        row = 9 + i
        assert ws.cell(row=row, column=1).value == r["Use case"]
        comps = [ws.cell(row=row, column=c).value for c in range(2, 6)]
        w = [0.1, 0.6, 0.2, 0.1]
        assert sum(a * b for a, b in zip(comps, w)) == pytest.approx(r["Priority score"])
        assert ws.cell(row=row, column=7).value == pytest.approx(r["Priority score"])


def test_all_zero_weights_are_documented_in_workbook():
    cfg = Config(company="Ally Financial", weights={k: 0 for k in ["Value", "Feasibility", "Risk", "Speed"]})
    ws = load(cfg)["Priority"]
    assert "All weights were zero" in ws["A6"].value
    assert ws["F9"].value == "=SUMPRODUCT(B9:E9,$B$5:$E$5)"


def test_maturity_sheet_marks_not_assessed_and_reports_coverage():
    ws = load(Config(company="Capital One"))["Maturity"]
    assert "3 of 7" in ws["A1"].value
    levels = [ws.cell(row=4 + i, column=2).value for i in range(len(DIM_KEYS))]
    assert levels.count("Not assessed: insufficient public evidence") == 4
    assert sorted(x for x in levels if isinstance(x, int)) == [4, 4, 5]       # tech 5, ai 4, governance 4
    assert ws.cell(row=4 + len(DIM_KEYS) + 1, column=2).value == '=IFERROR(AVERAGE(B4:B10),"n/a")'


def test_reconciliation_sheet_values_match_app():
    cfg = cfg_custom()
    ws = load(cfg)["Reconciliation"]
    assert ws["C2"].value == 23_000
    assert ws["C3"].value == pytest.approx(sum(value_case(cfg, u)["npv"] for u in USE_CASES))
    assert ws["D2"].value == "=B2-C2"
