"""Excel export: assumptions, evidence, value model (with live formulas) and priority scoring."""
from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .data import COMPANIES, DIMENSIONS, SOURCES, USE_CASES
from .model import UC_PARAMS, priority_table, value_case

NAVY = "0B2545"
HEAD = PatternFill("solid", fgColor=NAVY)
INPUT = PatternFill("solid", fgColor="FFF4CC")
WHITE_B = Font(bold=True, color="FFFFFF")


def _header(ws, row, values):
    for i, v in enumerate(values, 1):
        c = ws.cell(row=row, column=i, value=v)
        c.fill, c.font = HEAD, WHITE_B
        c.alignment = Alignment(wrap_text=True, vertical="center")


def _widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def build_workbook(company: str, params: dict, g: dict, weights: dict, scenario: str) -> bytes:
    wb = Workbook()

    # ---- README
    ws = wb.active
    ws.title = "README"
    lines = [
        ("Enterprise Tech & AI Opportunity Assessment - analytical appendix", True),
        (f"Company: {company}    |    Scenario: {scenario}", False),
        ("Independent analysis based on public sources. Maturity scores are analyst judgements; value inputs are modelled estimates, not company-reported figures.", False),
        ("Yellow cells are inputs. Totals, NPV, ROI and priority scores are live Excel formulas, so change an input and the sheet recalculates.", False),
        ("Sheets: Assumptions | Maturity | Value Model | Priority | Sources", False),
    ]
    for i, (t, b) in enumerate(lines, 1):
        ws.cell(row=i, column=1, value=t).font = Font(bold=b, size=14 if b else 11)
    ws.column_dimensions["A"].width = 150

    # ---- Assumptions
    wa = wb.create_sheet("Assumptions")
    _header(wa, 1, ["Group", "Assumption", "Value", "Note"])
    r = 2
    for k, v in g.items():
        if k == "ramp":
            v = ", ".join(f"{x:.0%}" for x in v)
        wa.append(["Global", k, v, "Applies to all use cases"])
        wa.cell(row=r, column=3).fill = INPUT
        r += 1
    wa.append(["Company", "Employees (approx., rounded)", COMPANIES[company]["employees"], "Check latest annual report"])
    wa.cell(row=r, column=3).fill = INPUT
    r += 1
    for uc, ps in UC_PARAMS.items():
        for k, spec in ps.items():
            wa.append([USE_CASES[uc]["name"], spec[0], params[uc][k], spec[5] or "Modelled estimate"])
            wa.cell(row=r, column=3).fill = INPUT
            r += 1
    _widths(wa, [34, 60, 16, 50])

    # ---- Maturity
    wm = wb.create_sheet("Maturity")
    _header(wm, 1, ["Dimension", "Score (1-5)", "Evidence items", "Rationale", "Evidence & sources"])
    c = COMPANIES[company]
    for key, label in DIMENSIONS:
        ev = c["evidence"][key]
        text = "\n".join(f"- {t} [{', '.join(s)}]" for t, s in ev) or "No direct public datapoint reviewed; inferred."
        wm.append([label, c["scores"][key], len(ev), c["rationale"][key], text])
        wm.row_dimensions[wm.max_row].height = 70
        for col in (4, 5):
            wm.cell(row=wm.max_row, column=col).alignment = Alignment(wrap_text=True, vertical="top")
    wm.append(["Overall (average)", f"=AVERAGE(B2:B{wm.max_row})"])
    _widths(wm, [26, 12, 14, 60, 90])

    # ---- Value model (formulas)
    wv = wb.create_sheet("Value Model")
    wv["A1"] = "Discount rate"
    wv["B1"] = g["discount_rate"]
    wv["B1"].fill = INPUT
    wv["B1"].number_format = "0%"
    _header(wv, 3, ["Use case", "Y0 cost", "Y1 cost", "Y2 cost", "Y3 cost", "Y1 benefit", "Y2 benefit",
                    "Y3 benefit", "Total cost", "Total benefit", "Net cash Y0", "Net Y1", "Net Y2", "Net Y3",
                    "NPV", "ROI (3 yr)"])
    row = 4
    for uc in USE_CASES:
        v = value_case(company, uc, params, g, scenario)
        vals = [v["name"], *v["costs"], *v["benefits"]]
        for i, x in enumerate(vals, 1):
            wv.cell(row=row, column=i, value=x)
        wv.cell(row=row, column=9, value=f"=SUM(B{row}:E{row})")
        wv.cell(row=row, column=10, value=f"=SUM(F{row}:H{row})")
        wv.cell(row=row, column=11, value=f"=-B{row}")
        wv.cell(row=row, column=12, value=f"=F{row}-C{row}")
        wv.cell(row=row, column=13, value=f"=G{row}-D{row}")
        wv.cell(row=row, column=14, value=f"=H{row}-E{row}")
        wv.cell(row=row, column=15, value=f"=K{row}+NPV($B$1,L{row}:N{row})")
        wv.cell(row=row, column=16, value=f"=(J{row}-I{row})/I{row}")
        for col in range(2, 16):
            wv.cell(row=row, column=col).number_format = '#,##0;[Red]-#,##0'
        wv.cell(row=row, column=16).number_format = "0%"
        row += 1
    wv.cell(row=row + 1, column=1, value="Costs and benefits (USD) come from the app's model for the selected scenario; totals, NPV and ROI are live formulas.")
    _widths(wv, [34] + [14] * 15)

    # ---- Priority (formulas)
    wp = wb.create_sheet("Priority")
    wp["A1"], wp["B1"] = "Weights", ""
    for i, (k, w) in enumerate(weights.items()):
        wp.cell(row=2, column=2 + i, value=k).font = Font(bold=True)
        cell = wp.cell(row=3, column=2 + i, value=w)
        cell.fill = INPUT
    _header(wp, 5, ["Use case", "Value score", "Feasibility score", "Risk score", "Speed score", "Priority score", "NPV ($M)"])
    prio = priority_table(company, params, g, weights, scenario)
    for i, r_ in prio.iterrows():
        rr = 6 + i
        wp.cell(row=rr, column=1, value=r_["Use case"])
        wp.cell(row=rr, column=2, value=round(r_["Value score"], 2))
        wp.cell(row=rr, column=3, value=round(r_["Feasibility score"], 2))
        wp.cell(row=rr, column=4, value=round(r_["Risk score"], 2))
        wp.cell(row=rr, column=5, value=round(r_["Speed score"], 2))
        wp.cell(row=rr, column=6, value=f"=SUMPRODUCT(B{rr}:E{rr},$B$3:$E$3)/SUM($B$3:$E$3)")
        wp.cell(row=rr, column=6).number_format = "0.0"
        wp.cell(row=rr, column=7, value=round(r_["NPV ($M)"], 2))
    _widths(wp, [34, 14, 16, 12, 12, 14, 12])

    # ---- Sources
    wsrc = wb.create_sheet("Sources")
    _header(wsrc, 1, ["ID", "Title", "Type", "URL"])
    for k, (t, u, ty) in SOURCES.items():
        wsrc.append([k, t, ty, u])
    _widths(wsrc, [8, 90, 24, 120])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
