"""Excel appendix. Built from the same Config the app displays, so the two reconcile.

Inputs (yearly costs and benefits from the app's model) are written as values; totals, NPV, ROI and the
priority score are live Excel formulas. A Reconciliation sheet compares those formulas with the app's own results.
"""
from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .assumptions import (ALL_ASSUMPTIONS, COST_PER_HOUR_SPEC, GLOBAL_ASSUMPTIONS, HEADROOM_BASIS,
                          USE_CASE_ASSUMPTIONS)
from .audit import audit_trail, model_checks, trail_value
from .data import COMPANIES, DIM_KEYS, DIM_LABEL, KIND_LABEL, NOT_ASSESSED, REVIEW_LABEL, SOURCES, USE_CASES
from .model import (BASES, Config, confidence_for, headroom_prior, maturity_summary, priority, sensitivity,
                    value_case)
from .roadmap import EXTRA_DEPENDENCIES, roadmap
from .uncertainty import simulate

NAVY = "0B2545"
HEAD = PatternFill("solid", fgColor=NAVY)
INPUT = PatternFill("solid", fgColor="FFF4CC")
NOTE = PatternFill("solid", fgColor="EAF2FB")
WHITE_B = Font(bold=True, color="FFFFFF")
WRAP = Alignment(wrap_text=True, vertical="top")
USD = '#,##0;[Red]-#,##0'

DISCLAIMER = ("Independent analysis based on public sources. Maturity levels are analyst judgements; financial figures are modelled "
              "estimates, not company-reported results or predictions. The organisations have not reviewed or endorsed this work.")


def _header(ws, row, values):
    for i, v in enumerate(values, 1):
        c = ws.cell(row=row, column=i, value=v)
        c.fill, c.font = HEAD, WHITE_B
        c.alignment = Alignment(wrap_text=True, vertical="center")


def _widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def build_workbook(cfg: Config) -> bytes:
    """Create the appendix for exactly the scope and assumptions in `cfg`."""
    wb = Workbook()
    g = cfg.g()
    co = COMPANIES[cfg.company]
    emp = cfg.n_employees()
    prio, wmsg = priority(cfg)
    summary = maturity_summary(cfg.company)

    # ---------------------------------------------------------------- README
    ws = wb.active
    ws.title = "README"
    lines = [
        ("TechValue Lens - analytical appendix", True),
        ("Understanding the value behind technology investments.", False),
        ("", False),
        (f"Organisation: {cfg.company}", False),
        (f"Employees in scope: {emp:,}  (public headcount {co['employees']['value']:,}, as of {co['employees']['as_of']}; "
         f"status: {co['employees']['status']})", False),
        (f"Scenario: {cfg.scenario}    |    Value basis: {BASES[cfg.basis]}    |    Currency: USD", False),
        (f"Maturity coverage: {summary['assessed']} of {summary['total']} dimensions assessed", False),
        ("", False),
        (DISCLAIMER, False),
        ("Yellow cells are inputs. Totals, NPV, ROI and the priority score are live formulas. The Reconciliation sheet "
         "compares them with the application's results.", False),
        ("Sheets: Assumptions | Headroom | Maturity | Value Model | Priority | Sensitivity | Audit Trail | Uncertainty | Model Checks | Delivery Sequence | Reconciliation | Sources", False),
    ]
    for i, (t, b) in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=t)
        c.font = Font(bold=b, size=14 if b else 11)
        c.alignment = Alignment(wrap_text=True)
    ws.column_dimensions["A"].width = 150

    # ---------------------------------------------------------------- Assumptions
    wa = wb.create_sheet("Assumptions")
    _header(wa, 1, ["Scope", "Assumption", "Value used", "Unit", "Default", "Allowed range", "Type", "Definition", "Basis"])
    r = 2

    def arow(scope, name, used, unit, default, rng, kind, definition, basis):
        nonlocal r
        for i, v in enumerate([scope, name, used, unit, default, rng, kind, definition, basis], 1):
            c = wa.cell(row=r, column=i, value=v)
            c.alignment = WRAP
        wa.cell(row=r, column=3).fill = INPUT
        r += 1

    arow("Organisation", "Employees in scope", emp, "employees", co["employees"]["value"], "1,000 to 500,000", "Public fact (see status)",
         "Number of employees whose activity is in scope of the volumes.", f"{co['employees']['status']}; sources {', '.join(co['employees']['sources'])}")
    arow("Organisation", COST_PER_HOUR_SPEC.name, g["cost_per_hour"], COST_PER_HOUR_SPEC.unit, COST_PER_HOUR_SPEC.default,
         f"{COST_PER_HOUR_SPEC.low:g} to {COST_PER_HOUR_SPEC.high:g}", COST_PER_HOUR_SPEC.kind, COST_PER_HOUR_SPEC.definition, COST_PER_HOUR_SPEC.basis)
    for a in GLOBAL_ASSUMPTIONS:
        arow("Global", a.name, g[a.key], a.unit, a.default, f"{a.low:g} to {a.high:g}", a.kind, a.definition, a.basis)
    for uc, lst in USE_CASE_ASSUMPTIONS.items():
        for a in lst:
            arow(USE_CASES[uc]["name"], a.name, cfg.p(uc)[a.key], a.unit, a.default, f"{a.low:g} to {a.high:g}", a.kind, a.definition, a.basis)
    _widths(wa, [30, 40, 16, 26, 14, 20, 22, 70, 90])

    # ---------------------------------------------------------------- Headroom
    wh = wb.create_sheet("Headroom")
    wh["A1"] = HEADROOM_BASIS
    wh["A1"].alignment = WRAP
    wh["A1"].fill = NOTE
    wh.merge_cells("A1:H1")
    wh.row_dimensions[1].height = 60
    _header(wh, 3, ["Use case", "Public-evidence status", "Prior low", "Prior central", "Prior high", "Headroom used", "Note", "Sources"])
    for i, uc in enumerate(USE_CASES):
        p = headroom_prior(cfg.company, uc)
        row = 4 + i
        vals = [USE_CASES[uc]["name"], p["status"], p["low"], p["central"], p["high"], value_case(cfg, uc)["headroom"], p["note"],
                ", ".join(p["sources"])]
        for j, v in enumerate(vals, 1):
            wh.cell(row=row, column=j, value=v).alignment = WRAP
        wh.cell(row=row, column=6).fill = INPUT
    _widths(wh, [34, 40, 11, 13, 11, 14, 70, 16])

    # ---------------------------------------------------------------- Maturity
    wm = wb.create_sheet("Maturity")
    wm["A1"] = (f"Coverage: {summary['assessed']} of {summary['total']} dimensions assessed. Overall (mean of assessed dimensions only): "
                + ("n/a" if summary["overall"] is None else f"{summary['overall']:.2f} of 5")
                + ". Unassessed dimensions are excluded, not counted as zero.")
    wm["A1"].fill = NOTE
    wm.merge_cells("A1:H1")
    wm["A1"].alignment = WRAP
    _header(wm, 3, ["Dimension", "Level (1-5)", "Evidence confidence", "Strength (0-1)", "Direct items", "Independent origins", "Rationale", "Evidence and sources"])
    for i, d in enumerate(DIM_KEYS):
        a = co["assessments"][d]
        conf = confidence_for(cfg.company, d)
        ev = "\n".join(f"- [{e['relevance']}] {e['text']} ({', '.join(e['sources'])})" for e in a["evidence"]) or "No evidence items."
        vals = [DIM_LABEL[d], a["score"] if a["score"] is not None else NOT_ASSESSED, conf["label"], conf["strength"],
                conf["n_direct"], conf["n_origins"], a["rationale"] + "  Limits: " + a["limits"], ev]
        for j, v in enumerate(vals, 1):
            wm.cell(row=4 + i, column=j, value=v).alignment = WRAP
        wm.row_dimensions[4 + i].height = 75
    last = 3 + len(DIM_KEYS)
    wm.cell(row=last + 2, column=1, value="Mean of assessed levels").font = Font(bold=True)
    wm.cell(row=last + 2, column=2, value=f"=IFERROR(AVERAGE(B4:B{last}),\"n/a\")")
    wm.cell(row=last + 3, column=1, value="Dimensions assessed").font = Font(bold=True)
    wm.cell(row=last + 3, column=2, value=f"=COUNT(B4:B{last})")
    _widths(wm, [26, 14, 18, 14, 12, 18, 70, 90])

    # ---------------------------------------------------------------- Value Model
    wv = wb.create_sheet("Value Model")
    wv["A1"], wv["B1"] = "Discount rate", g["discount_rate"]
    wv["B1"].fill, wv["B1"].number_format = INPUT, "0%"
    wv["A2"], wv["B2"] = "Value basis for selected NPV", cfg.basis
    wv["B2"].fill = INPUT
    wv["C2"] = "(cash = cash savings only; total = cash + redeployed capacity)"
    cols = ["Use case", "Y0 one-off cost", "Y1 run cost", "Y2 run cost", "Y3 run cost",
            "Y1 cash savings", "Y2 cash savings", "Y3 cash savings",
            "Y1 capacity value", "Y2 capacity value", "Y3 capacity value",
            "3-yr cost", "3-yr cash savings", "3-yr capacity value",
            "Net Y0", "Net Y1 (cash only)", "Net Y2 (cash only)", "Net Y3 (cash only)",
            "Net Y1 (cash+capacity)", "Net Y2 (cash+capacity)", "Net Y3 (cash+capacity)",
            "NPV cash only", "NPV cash + capacity", "ROI cash only (3-yr, undiscounted)", "ROI cash + capacity (3-yr, undiscounted)",
            "NPV, selected basis", "NPV per app", "Difference", "Payback per app (months)"]
    _header(wv, 4, cols)
    row0 = 5
    for i, uc in enumerate(USE_CASES):
        v = value_case(cfg, uc)
        rr = row0 + i
        vals = [v["name"], *v["costs"], *v["cash_benefits"], *v["capacity_benefits"]]
        for j, x in enumerate(vals, 1):
            wv.cell(row=rr, column=j, value=x)
        f = {
            12: f"=SUM(B{rr}:E{rr})", 13: f"=SUM(F{rr}:H{rr})", 14: f"=SUM(I{rr}:K{rr})",
            15: f"=-B{rr}", 16: f"=F{rr}-C{rr}", 17: f"=G{rr}-D{rr}", 18: f"=H{rr}-E{rr}",
            19: f"=F{rr}+I{rr}-C{rr}", 20: f"=G{rr}+J{rr}-D{rr}", 21: f"=H{rr}+K{rr}-E{rr}",
            22: f"=O{rr}+NPV($B$1,P{rr}:R{rr})", 23: f"=O{rr}+NPV($B$1,S{rr}:U{rr})",
            24: f"=IF(L{rr}>0,(M{rr}-L{rr})/L{rr},\"n/a\")", 25: f"=IF(L{rr}>0,(M{rr}+N{rr}-L{rr})/L{rr},\"n/a\")",
            26: f"=IF($B$2=\"cash\",V{rr},W{rr})", 27: v["npv"], 28: f"=Z{rr}-AA{rr}",
            29: "n/a" if v["payback_months"] is None else v["payback_months"],
        }
        for j, x in f.items():
            wv.cell(row=rr, column=j, value=x)
        for j in range(2, 29):
            wv.cell(row=rr, column=j).number_format = USD
        wv.cell(row=rr, column=24).number_format = "0%"
        wv.cell(row=rr, column=25).number_format = "0%"
    n = len(USE_CASES)
    wv.cell(row=row0 + n + 1, column=1, value="Formulas: NPV = Year-0 net cash + Excel NPV(rate, Year 1-3 net cash). ROI = (3-year benefit - 3-year cost) / 3-year cost, "
            "undiscounted. NPV discounts cash flows; ROI does not.")
    wv.cell(row=row0 + n + 2, column=1, value="Cash savings are realisable cash. Capacity value is the value of redeployed staff time, which is not a cash saving.")
    _widths(wv, [34] + [14] * 28)
    wv.freeze_panes = "B5"

    # ---------------------------------------------------------------- Priority
    wp = wb.create_sheet("Priority")
    wp["A1"] = "Weights entered (raw)"
    for i, k in enumerate(["Value", "Feasibility", "Risk", "Speed"]):
        wp.cell(row=2, column=2 + i, value=k).font = Font(bold=True)
        wp.cell(row=3, column=2 + i, value=cfg.weights.get(k, 0)).fill = INPUT
    wp["A5"] = "Weights used (normalised)"
    for i in range(4):
        col = get_column_letter(2 + i)
        wp.cell(row=5, column=2 + i, value=f"=IF(SUM($B$3:$E$3)>0,{col}3/SUM($B$3:$E$3),\"see note\")")
        wp.cell(row=5, column=2 + i).number_format = "0%"
    if wmsg:
        wp["A6"] = wmsg
        wp["A6"].fill = NOTE
    _header(wp, 8, ["Use case", "Value score", "Feasibility score", "Risk score", "Speed score", "Priority score (formula)",
                    "Priority score (app)", "Difference", "NPV ($M)", "Value status"])
    for i, r_ in prio.iterrows():
        rr = 9 + i
        vals = [r_["Use case"], r_["Value score"], r_["Feasibility score"], r_["Risk score"], r_["Speed score"]]
        for j, x in enumerate(vals, 1):
            wp.cell(row=rr, column=j, value=x)
        wp.cell(row=rr, column=6, value=f"=SUMPRODUCT(B{rr}:E{rr},$B$5:$E$5)")
        wp.cell(row=rr, column=7, value=r_["Priority score"])
        wp.cell(row=rr, column=8, value=f"=F{rr}-G{rr}")
        wp.cell(row=rr, column=9, value=r_["NPV ($M)"])
        wp.cell(row=rr, column=10, value=r_["Value status"])
        for j in range(2, 10):
            wp.cell(row=rr, column=j).number_format = "0.00"
    wp.cell(row=9 + len(prio) + 1, column=1,
            value="Value score = NPV relative to the best positive NPV (0 if NPV <= 0). Feasibility = fit of capability levels to the use case. "
                  "Risk score rises as effective risk falls. Speed score rises as months to first value fall. The ranking is decision support, not an objective answer.")
    _widths(wp, [34, 14, 16, 12, 12, 22, 20, 12, 12, 16])

    # ---------------------------------------------------------------- Sensitivity
    wsn = wb.create_sheet("Sensitivity")
    wsn["A1"] = "NPV (selected basis) when each assumption is moved by +/-20%, limited to its allowed range. USD millions."
    row = 3
    for uc in USE_CASES:
        wsn.cell(row=row, column=1, value=USE_CASES[uc]["name"]).font = Font(bold=True)
        row += 1
        _header(wsn, row, ["Assumption", "Scope", "Low value", "High value", "NPV at low ($M)", "NPV at high ($M)", "Swing ($M)"])
        row += 1
        for _, s in sensitivity(cfg, uc).head(8).iterrows():
            for j, k in enumerate(["Assumption", "Scope", "Low value", "High value", "NPV at low ($M)", "NPV at high ($M)", "Swing ($M)"], 1):
                wsn.cell(row=row, column=j, value=s[k])
            row += 1
        row += 1
    _widths(wsn, [46, 12, 14, 14, 16, 16, 12])

    # ---------------------------------------------------------------- Audit Trail
    wt = wb.create_sheet("Audit Trail")
    _header(wt, 1, ["Use case", "Step", "Section", "Item", "Formula", "Substitution", "Value", "Unit", "Type", "Basis"])
    audit_npv = 0.0
    for uc in USE_CASES:
        trail = audit_trail(cfg, uc)
        audit_npv += float(trail_value(trail, f"npv_{cfg.basis}"))
        for _, t in trail.iterrows():
            val = None if t["Value"] != t["Value"] else t["Value"]       # NaN -> blank
            wt.append([USE_CASES[uc]["name"], int(t["Step"]), t["Section"], t["Item"], t["Formula"], t["Substitution"], val, t["Unit"],
                       t["Type"], t["Basis"]])
    for row in wt.iter_rows(min_row=2):
        for c in row:
            c.alignment = WRAP
        row[6].number_format = "#,##0.00"
    _widths(wt, [30, 7, 12, 52, 44, 46, 18, 22, 22, 90])
    wt.freeze_panes = "A2"

    # ---------------------------------------------------------------- Uncertainty
    sim = simulate(cfg)
    wu = wb.create_sheet("Uncertainty")
    wu["A1"] = (f"{sim['n']:,} draws, seed {sim['seed']}, {sim['n_varied']} assumptions varied together (triangular, +/-{sim['band']:.0%} around current values, "
                "limited to allowed ranges; headroom across its evidence-based range). Values are static results of the app's simulation. "
                "This is a stress test of assumptions, not a statistical confidence interval or a forecast.")
    wu["A1"].alignment = WRAP
    wu["A1"].fill = NOTE
    wu.merge_cells("A1:J1")
    wu.row_dimensions[1].height = 55
    cols_u = ["Use case", "Base-case rank", "Base-case NPV ($M)", "NPV P10 ($M)", "NPV median ($M)", "NPV P90 ($M)", "Probability NPV > 0",
              "Probability ranked #1", "Probability in top 3", "Median rank"]
    _header(wu, 3, cols_u)
    for i, (_, r_) in enumerate(sim["summary"].iterrows()):
        for j, k in enumerate(cols_u, 1):
            c = wu.cell(row=4 + i, column=j, value=r_[k] if not hasattr(r_[k], "item") else r_[k].item())
            if k.startswith("Probability"):
                c.number_format = "0%"
            elif "NPV" in k:
                c.number_format = "0.00"
    _widths(wu, [34, 14, 18, 14, 16, 14, 18, 20, 20, 12])

    # ---------------------------------------------------------------- Model Checks
    wc = wb.create_sheet("Model Checks")
    _header(wc, 1, ["Scope", "Check", "Status", "Detail"])
    for _, r_ in model_checks(cfg).iterrows():
        wc.append([r_["Scope"], r_["Check"], r_["Status"], r_["Detail"]])
    for row in wc.iter_rows(min_row=2):
        for c in row:
            c.alignment = WRAP
    _widths(wc, [34, 50, 10, 120])

    # ---------------------------------------------------------------- Delivery Sequence
    rm = roadmap(cfg, prio)
    wd = wb.create_sheet("Delivery Sequence")
    wd["A1"] = ("Rules-based planning heuristic, not an optimised schedule. Start, duration and latest finish are inputs from the app; finish, latest start, slack and the critical flag are "
                f"live formulas. Max parallel pilots: {cfg.max_parallel}. Optional planning dependencies: "
                + (", ".join(EXTRA_DEPENDENCIES[k][0] for k in cfg.extra_deps if k in EXTRA_DEPENDENCIES) or "none") + ".")
    wd["A1"].alignment = WRAP
    wd["A1"].fill = NOTE
    wd.merge_cells("A1:N1")
    wd.row_dimensions[1].height = 45
    _header(wd, 3, ["ID", "Workstream", "Stage", "Owner", "Start month", "Duration (months)", "Finish month", "Latest finish month", "Latest start month",
                    "Slack (months)", "Critical", "Predecessors", "Dependency types", "Why here"])
    plan_ = rm["plan"]
    for i, (_, t) in enumerate(plan_.iterrows()):
        r = 4 + i
        vals = {1: t["ID"], 2: t["Workstream"], 3: t["Stage"], 4: t["Owner"], 5: int(t["Start month"]), 6: int(t["Duration (months)"]),
                7: f"=E{r}+F{r}", 8: int(t["Latest finish month"]), 9: f"=H{r}-F{r}", 10: f"=I{r}-E{r}", 11: f'=IF(J{r}=0,"yes","no")',
                12: t["Predecessors"], 13: t["Dependency types"], 14: t["Why here"]}
        for c, v in vals.items():
            wd.cell(row=r, column=c, value=v).alignment = WRAP
        wd.cell(row=r, column=5).fill = INPUT
        wd.cell(row=r, column=6).fill = INPUT
    last_d = 3 + len(plan_)
    wd.cell(row=last_d + 2, column=1, value="Plan length (months)").font = Font(bold=True)
    wd.cell(row=last_d + 2, column=2, value=f"=MAX(G4:G{last_d})" if len(plan_) else 0)
    wd.cell(row=last_d + 3, column=1, value="Critical path (one longest chain)").font = Font(bold=True)
    wd.cell(row=last_d + 3, column=2, value=" -> ".join(rm["summary"]["path"]) or "n/a")
    er = last_d + 5
    wd.cell(row=er, column=1, value="Dependencies").font = Font(bold=True)
    _header(wd, er + 1, ["From", "To", "Type", "From workstream", "To workstream"])
    for k, (_, e) in enumerate(rm["edges"].iterrows()):
        for c, v in enumerate([e["From"], e["To"], e["Type"], e["From name"], e["To name"]], 1):
            wd.cell(row=er + 2 + k, column=c, value=v)
    _widths(wd, [8, 56, 18, 34, 12, 14, 14, 16, 16, 14, 10, 18, 40, 90])
    wd.freeze_panes = "A4"
    plan_end_row = last_d + 2

    # ---------------------------------------------------------------- Reconciliation
    wr = wb.create_sheet("Reconciliation")
    _header(wr, 1, ["Check", "Excel (formula)", "Application", "Difference"])
    wr.append(["Employees in scope", emp, emp, "=B2-C2"])
    wr.append(["Total NPV, selected basis ($)", f"=SUM('Value Model'!Z{row0}:Z{row0 + n - 1})", sum(value_case(cfg, u)["npv"] for u in USE_CASES), "=B3-C3"])
    wr.append(["Total priority score, all use cases", f"=SUM(Priority!F9:F{8 + len(prio)})", float(prio["Priority score"].sum()), "=B4-C4"])
    wr.append(["Dimensions assessed", f"=COUNT(Maturity!B4:B{3 + len(DIM_KEYS)})", summary["assessed"], "=B5-C5"])
    wr.append(["Total NPV per audit trail, selected basis ($)", f"=SUM('Value Model'!Z{row0}:Z{row0 + n - 1})", audit_npv, "=B6-C6"])
    wr.append(["Plan length (months)", f"='Delivery Sequence'!B{plan_end_row}", rm["summary"]["project_months"], "=B7-C7"])
    for rr in range(2, 8):
        wr.cell(row=rr, column=2).number_format = "#,##0.00"
        wr.cell(row=rr, column=3).number_format = "#,##0.00"
        wr.cell(row=rr, column=4).number_format = "0.0000"
    wr["A9"] = "Differences should be zero (allow rounding at the fourth decimal place). Open in Excel to recalculate the formulas."
    _widths(wr, [40, 22, 22, 16])

    # ---------------------------------------------------------------- Sources
    wsrc = wb.create_sheet("Sources")
    _header(wsrc, 1, ["ID", "Title", "Type", "Origin group", "Published", "Accessed", "Reviewed", "URL", "Note"])
    for k, s in SOURCES.items():
        wsrc.append([k, s["title"], KIND_LABEL[s["kind"]], s["origin"], s["published"] or "not verified", s["accessed"],
                     REVIEW_LABEL[s["review"]], s["url"], s["note"]])
    _widths(wsrc, [7, 80, 22, 24, 14, 12, 24, 100, 70])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
