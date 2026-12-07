"""Auditability: a line-by-line calculation trail, a feasibility audit, model sanity checks and score traceability.

Every row says where a number comes from: a public fact, an analyst assumption, a modelling heuristic or a calculation
from earlier rows. The trail is built from the same `value_case` the app displays, and the tests recompute the chain
from the trail's own values.
"""
from __future__ import annotations

import pandas as pd

from .assumptions import (ANALYST, COST_PER_HOUR_SPEC, GLOBAL_ASSUMPTIONS, HEADROOM_BASIS, HEURISTIC, PUBLIC_FACT, SCENARIOS,
                          USE_CASE_ASSUMPTIONS)
from .data import COMPANIES, DIM_KEYS, DIM_LABEL, NOT_ASSESSED, SIGNAL_STATUS, USE_CASES
from .model import (BUILD_REFERENCE_EMPLOYEES, HOURS_PER_FTE, Config, _drivers, confidence_for, feasibility_detail, headroom_prior,
                    scores_for, value_case)

CALC = "Calculated"


# ---------------------------------------------------------------- calculation trail
def audit_trail(cfg: Config, uc: str, scenario: str | None = None) -> pd.DataFrame:
    """One row per step from inputs to NPV. Columns: Step, Section, Key, Item, Formula, Substitution, Value, Unit, Type, Basis."""
    scenario = scenario or cfg.scenario
    v = value_case(cfg, uc, scenario)
    g, p, E = cfg.g(), cfg.p(uc), cfg.n_employees()
    sc = SCENARIOS[scenario]
    co = COMPANIES[cfg.company]
    gm = {a.key: a for a in GLOBAL_ASSUMPTIONS}
    um = {a.key: a for a in USE_CASE_ASSUMPTIONS[uc]}
    d = _drivers(uc, E, p, g)
    b = v["bridge"]
    rows: list[dict] = []

    def add(section, key, item, formula, subst, value, unit, typ, basis=""):
        rows.append({"Step": len(rows) + 1, "Section": section, "Key": key, "Item": item, "Formula": formula,
                     "Substitution": subst, "Value": value, "Unit": unit, "Type": typ, "Basis": basis})

    # ---- inputs
    emp = co["employees"]
    add("Inputs", "employees", "Employees in scope", "input", "", E, "employees", PUBLIC_FACT,
        f"{emp['status']}; public headcount {emp['value']:,} as of {emp['as_of']}; sources {', '.join(emp['sources'])}")
    add("Inputs", "cost_per_hour", COST_PER_HOUR_SPEC.name, "input", "", g["cost_per_hour"], COST_PER_HOUR_SPEC.unit,
        COST_PER_HOUR_SPEC.kind, COST_PER_HOUR_SPEC.basis)
    for key, a in um.items():
        add("Inputs", key, a.name, "input", "", p[key], a.unit, a.kind, a.basis)
    prior = headroom_prior(cfg.company, uc)
    add("Inputs", "headroom", "Opportunity headroom", "input", f"prior range {prior['low']:.0%} to {prior['high']:.0%}", v["headroom"],
        "share of opportunity", ANALYST, f"Public-evidence status: {prior['status']}. {prior['note']} {HEADROOM_BASIS}")
    for key in ("weeks_per_year", "readiness_floor", "assumed_level", "integration_pct", "run_floor_pct", "build_exponent",
                "ramp_y1", "ramp_y2", "ramp_y3", "discount_rate"):
        a = gm[key]
        add("Inputs", key, a.name, "input", "", g[key], a.unit, a.kind, a.basis)
    add("Inputs", "scenario_benefit", f"{scenario} scenario: benefit multiplier", "input", "", sc["benefit"], "multiplier", ANALYST, sc["why"])
    add("Inputs", "scenario_cost", f"{scenario} scenario: cost multiplier", "input", "", sc["cost"], "multiplier", ANALYST, sc["why"])

    # ---- feasibility and readiness
    fd = v["feasibility"]
    add("Feasibility", "feasibility", "Feasibility (0-100)", "sum of weight x level / 5 x 100", "see feasibility audit", fd["point"], "points",
        CALC, f"Weight on assessed dimensions {fd['coverage']:.0%}; range {fd['low']:.0f} to {fd['high']:.0f} using the placeholder level +/- 1")
    add("Feasibility", "readiness", "Readiness factor", "floor + (1 - floor) x feasibility / 100",
        f"{g['readiness_floor']:.2f} + (1 - {g['readiness_floor']:.2f}) x {fd['point']:.1f} / 100", v["realization"], "factor", HEURISTIC,
        "Heuristic: weaker foundations capture less of the potential. Not empirically calibrated.")

    # ---- volumes and released capacity
    if uc == "uc1":
        users = E * p["knowledge_share"] * p["adoption"]
        add("Volume", "users", "Active users", "employees x knowledge share x adoption",
            f"{E:,} x {p['knowledge_share']:.2f} x {p['adoption']:.2f}", users, "users", CALC)
        add("Volume", "hours_full", "Released hours at full headroom", "users x hours per week x weeks",
            f"{users:,.0f} x {p['hours_per_week']:.2f} x {g['weeks_per_year']}", d["hours"], "hours per year", CALC)
    elif uc == "uc2":
        users = E * p["agent_share"] * p["adoption"]
        add("Volume", "users", "Active agents", "employees x agent share x adoption",
            f"{E:,} x {p['agent_share']:.3f} x {p['adoption']:.2f}", users, "agents", CALC)
        add("Volume", "hours_full", "Released hours at full headroom", "agents x contacts x minutes saved / 60",
            f"{users:,.0f} x {p['calls_per_agent']:,} x {p['minutes_saved']:.2f} / 60", d["hours"], "hours per year", CALC)
    elif uc == "uc3":
        docs = E * p["docs_per_employee"] * p["automatable"]
        add("Volume", "docs", "Automated documents", "employees x documents per employee x straight-through share",
            f"{E:,} x {p['docs_per_employee']} x {p['automatable']:.2f}", docs, "documents per year", CALC)
        add("Volume", "hours_full", "Released hours at full headroom", "documents x minutes saved / 60",
            f"{docs:,.0f} x {p['minutes_saved']:.1f} / 60", d["hours"], "hours per year", CALC)
    elif uc == "uc4":
        tix = E * p["tickets_per_employee"] * p["share_triaged"]
        add("Volume", "tickets", "Tickets where triage helps", "employees x tickets per employee x share helped",
            f"{E:,} x {p['tickets_per_employee']:.1f} x {p['share_triaged']:.2f}", tix, "tickets per year", CALC)
        add("Volume", "hours_full", "Handler hours released at full headroom (labour)", "tickets x handler minutes saved / 60",
            f"{tix:,.0f} x {p['handler_minutes_saved']:.1f} / 60", d["hours"], "hours per year", CALC)
        add("Volume", "wait_full", "User waiting hours avoided at full headroom (not labour)", "tickets x waiting minutes saved / 60",
            f"{tix:,.0f} x {p['wait_minutes_saved']:.1f} / 60", d["wait_hours"], "hours per year", CALC,
            "Reported but not monetised unless 'Value of waiting time' is above 0%.")
    else:
        spend = E * p["spend_per_employee"]
        add("Volume", "spend", "Annual cloud spend", "employees x spend per employee", f"{E:,} x {p['spend_per_employee']:,.0f}", spend, "USD per year",
            ANALYST, "Placeholder: cloud spend is not reported publicly for these organisations.")
        add("Volume", "cash_direct_full", "Actionable savings at full headroom", "spend x addressable waste x share actioned",
            f"{spend:,.0f} x {p['savings_pct']:.2f} x {p['capture']:.2f}", d["cash_direct"], "USD per year", CALC)

    if uc != "uc5":
        add("Capacity", "gross_hours", "Gross capacity released (after headroom)", "released hours x headroom",
            f"{d['hours']:,.0f} x {v['headroom']:.2f}", b["gross_hours"], "hours per year", CALC)
        add("Capacity", "fte", "Full-time equivalent of released capacity", f"gross hours / {HOURS_PER_FTE:,}", "", b["fte_equivalent"], "FTE", CALC,
            "For reasonableness checking only; not used in the valuation.")
        add("Capacity", "gross_value", "Gross value of released capacity", "gross hours x cost per hour",
            f"{b['gross_hours']:,.0f} x {g['cost_per_hour']:.2f}", b["gross_value"], "USD per year", CALC,
            "Economic value of the time. It is not a cash saving.")
        add("Capacity", "after_readiness", "Value after readiness factor", "gross value x readiness",
            f"{b['gross_value']:,.0f} x {v['realization']:.3f}", b["after_readiness"], "USD per year", CALC)
        share = p["cash_share"]
        redeploy = min(p["redeploy_share"], 1 - share)
        add("Conversion", "cash_from_time", "Realisable cash savings", "value after readiness x cash share",
            f"{b['after_readiness']:,.0f} x {share:.2f}", b["cash_from_time"], "USD per year", CALC,
            "Cash only if hiring is avoided, overtime or contractors reduced, or attrition not backfilled.")
        add("Conversion", "redeployed_value", "Value of redeployed capacity (non-cash)", "value after readiness x redeploy share",
            f"{b['after_readiness']:,.0f} x {redeploy:.2f}", b["redeployed_value"], "USD per year", CALC,
            "Staff time moved to other work. Valued, but not a cash saving.")
        add("Conversion", "unconverted_value", "Unconverted (absorbed as slack, not valued)", "value after readiness - cash - redeployed", "",
            b["unconverted_value"], "USD per year", CALC)
        if uc == "uc4":
            add("Conversion", "wait_value", "Waiting-time value included", "wait hours x headroom x readiness x cost per hour x value share",
                f"{d['wait_hours']:,.0f} x {v['headroom']:.2f} x {v['realization']:.3f} x {g['cost_per_hour']:.2f} x {p['wait_value_pct']:.2f}",
                b["wait_value_included"], "USD per year", CALC, "Capacity value only; never cash.")
    else:
        add("Conversion", "direct_cash", "Realisable cash savings", "actionable savings x headroom x readiness",
            f"{d['cash_direct']:,.0f} x {v['headroom']:.2f} x {v['realization']:.3f}", b["direct_cash"], "USD per year", CALC,
            "Direct reduction of the cloud bill.")

    # ---- steady state and yearly benefits
    steady_cash = v["cash_benefits"][0] / g["ramp_y1"]
    steady_cap = v["capacity_benefits"][0] / g["ramp_y1"]
    add("Benefits", "steady_cash", "Steady-state cash savings", "(cash from time + direct cash) x scenario benefit",
        f"x {sc['benefit']:.2f}", steady_cash, "USD per year", CALC)
    add("Benefits", "steady_capacity", "Steady-state redeployed capacity value", "(redeployed + waiting value) x scenario benefit",
        f"x {sc['benefit']:.2f}", steady_cap, "USD per year", CALC)
    for t in range(3):
        add("Benefits", f"cash_y{t + 1}", f"Cash savings, year {t + 1}", "steady-state cash x ramp", f"{steady_cash:,.0f} x {g[f'ramp_y{t + 1}']:.2f}",
            v["cash_benefits"][t], "USD", CALC)
    for t in range(3):
        add("Benefits", f"cap_y{t + 1}", f"Redeployed capacity value, year {t + 1}", "steady-state capacity x ramp",
            f"{steady_cap:,.0f} x {g[f'ramp_y{t + 1}']:.2f}", v["capacity_benefits"][t], "USD", CALC)

    # ---- costs
    size = (E / BUILD_REFERENCE_EMPLOYEES) ** g["build_exponent"]
    build = p["base_build"] * size
    capex_base = build * (1 + g["integration_pct"])
    run_vol = d["run"] * v["headroom"]
    run_floor = capex_base * g["run_floor_pct"]
    add("Costs", "size_factor", "Build-cost size factor", f"(employees / {BUILD_REFERENCE_EMPLOYEES:,}) ^ exponent",
        f"({E:,} / {BUILD_REFERENCE_EMPLOYEES:,}) ^ {g['build_exponent']:g}", size, "factor", HEURISTIC,
        "Heuristic, not an established costing method.")
    add("Costs", "build", "Build cost", "base build x size factor", f"{p['base_build']:,.0f} x {size:.3f}", build, "USD", CALC)
    add("Costs", "capex_base", "One-off cost incl. integration (before scenario)", "build x (1 + integration)",
        f"{build:,.0f} x (1 + {g['integration_pct']:.2f})", capex_base, "USD", CALC)
    add("Costs", "run_volume", "Volume-based running cost (after headroom)", "running cost at full volume x headroom",
        f"{d['run']:,.0f} x {v['headroom']:.2f}", run_vol, "USD per year", CALC)
    add("Costs", "run_floor", "Running-cost floor", "one-off cost x floor share", f"{capex_base:,.0f} x {g['run_floor_pct']:.2f}", run_floor, "USD per year", CALC)
    add("Costs", "capex", "One-off cost (year 0, after scenario)", "one-off cost x scenario cost", f"{capex_base:,.0f} x {sc['cost']:.2f}",
        v["capex"], "USD", CALC)
    add("Costs", "run_steady", "Steady-state running cost (after scenario)", "max(volume cost, floor) x scenario cost",
        f"max({run_vol:,.0f}, {run_floor:,.0f}) x {sc['cost']:.2f}", v["run_steady"], "USD per year", CALC)
    for t in range(3):
        r = g[f"ramp_y{t + 1}"]
        add("Costs", f"run_y{t + 1}", f"Running cost, year {t + 1}", "steady-state running cost x max(ramp, 50%)",
            f"{v['run_steady']:,.0f} x {max(r, 0.5):.2f}", v["costs"][t + 1], "USD", CALC)

    # ---- results, both bases
    for label, bk in (("cash savings only", "cash"), ("cash + redeployed capacity", "total")):
        m = v["metrics"][bk]
        flows = m["cash_flows"]
        for t in range(4):
            add("Results", f"net_{bk}_y{t}", f"Net cash flow, year {t} ({label})",
                "- one-off cost" if t == 0 else "benefit - running cost", "", flows[t], "USD", CALC)
        r = g["discount_rate"]
        add("Results", f"npv_{bk}", f"3-year NPV ({label})", "CF0 + CF1/(1+r) + CF2/(1+r)^2 + CF3/(1+r)^3", f"r = {r:.0%}", m["npv"], "USD", CALC,
            "Discounted. Year 0 is not discounted.")
        add("Results", f"roi_{bk}", f"3-year ROI ({label}, undiscounted)", "(total benefit - total cost) / total cost",
            f"({m['total_benefit']:,.0f} - {m['total_cost']:,.0f}) / {m['total_cost']:,.0f}", m["roi"], "ratio", CALC,
            "Not discounted, so it can be positive while NPV is negative.")
        add("Results", f"payback_{bk}", f"Payback ({label})", "months until cumulative undiscounted net cash >= 0", "",
            m["payback_months"], "months", CALC, "Empty means not reached within 3 years.")
    return pd.DataFrame(rows)


def trail_value(trail: pd.DataFrame, key: str) -> float:
    return trail.loc[trail["Key"] == key, "Value"].iloc[0]


# ---------------------------------------------------------------- feasibility audit
def feasibility_audit(company: str, uc: str, assumed_level: float = 3) -> pd.DataFrame:
    """Per-dimension trace of the feasibility rating: weight, level used, whether assessed, confidence, sources."""
    scores = scores_for(company)
    fit = USE_CASES[uc]["fit"]
    rows = []
    for dim, w in fit.items():
        assessed = scores[dim] is not None
        level = scores[dim] if assessed else assumed_level
        conf = confidence_for(company, dim)
        sids = sorted({s for e in COMPANIES[company]["assessments"][dim]["evidence"] if e["relevance"] == "direct" for s in e["sources"]})
        rows.append({"Dimension": DIM_LABEL[dim], "Weight": w, "Level used": level,
                     "Basis": "Assessed from public evidence" if assessed else "Placeholder (not assessed)",
                     "Evidence confidence": conf["label"], "Sources": ", ".join(sids) if sids else "none",
                     "Points": w * level / 5 * 100})
    return pd.DataFrame(rows).sort_values("Points", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------- score traceability
def score_traceability() -> pd.DataFrame:
    """Every organisation x dimension: level, confidence, strength and the sources behind it."""
    rows = []
    for name, c in COMPANIES.items():
        for dim in DIM_KEYS:
            a = c["assessments"][dim]
            conf = confidence_for(name, dim)
            direct = sorted({s for e in a["evidence"] if e["relevance"] == "direct" for s in e["sources"]})
            context = sorted({s for e in a["evidence"] if e["relevance"] != "direct" for s in e["sources"]})
            rows.append({"Organisation": name, "Dimension": DIM_LABEL[dim],
                         "Level": NOT_ASSESSED if a["score"] is None else str(a["score"]),
                         "Evidence confidence": conf["label"], "Strength (0-1)": conf["strength"],
                         "Independent origins": conf["n_origins"], "Direct sources": ", ".join(direct) or "none",
                         "Context-only sources": ", ".join(context) or "none", "Why not higher / limits": a["limits"]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- model sanity checks
FTE_WARN, BENEFIT_COST_WARN, NONCASH_WARN, CLOUD_SHARE_WARN = 0.05, 10.0, 0.70, 0.25


def model_checks(cfg: Config) -> pd.DataFrame:
    """Reasonableness checks on the current assumptions. Status is Pass, Warn or Info. None of these prove the model right;
    they flag results that deserve a second look."""
    rows = []

    def add(scope, check, status, detail):
        rows.append({"Scope": scope, "Check": check, "Status": status, "Detail": detail})

    E = cfg.n_employees()
    g = cfg.g()
    scores = scores_for(cfg.company)
    for uc, u in USE_CASES.items():
        v = value_case(cfg, uc)
        name = u["name"]
        # 1 released FTE as a share of the staff in scope
        fte = v["bridge"]["fte_equivalent"]
        share = fte / E if E else 0
        add(name, "Released capacity vs staff in scope", "Warn" if share > FTE_WARN else "Pass",
            f"{fte:,.0f} FTE-equivalent released = {share:.1%} of {E:,} employees (warn above {FTE_WARN:.0%}).")
        # 2 benefit to cost
        tb, tc = v["total_benefit"], v["total_cost"]
        ratio = tb / tc if tc else float("inf")
        add(name, "Benefit-to-cost ratio", "Warn" if ratio > BENEFIT_COST_WARN else "Pass",
            f"3-year benefit is {ratio:,.1f}x 3-year cost on the selected basis (warn above {BENEFIT_COST_WARN:.0f}x).")
        # 3 how much value is non-cash
        cash, cap = sum(v["cash_benefits"]), sum(v["capacity_benefits"])
        nc = cap / (cash + cap) if cash + cap > 0 else 0
        add(name, "Share of benefit that is non-cash", "Warn" if nc > NONCASH_WARN else "Pass",
            f"{nc:.0%} of modelled 3-year benefit is redeployed capacity, not cash (warn above {NONCASH_WARN:.0%}).")
        # 4 does the answer depend on counting redeployed capacity
        cn, tn = v["metrics"]["cash"]["npv"], v["metrics"]["total"]["npv"]
        if cn <= 0 < tn:
            add(name, "Value depends on redeployed capacity", "Info", f"NPV is negative on cash savings alone ({cn / 1e6:,.1f}M) and positive only when redeployed capacity is counted ({tn / 1e6:,.1f}M).")
        # 5 headroom vs evidence
        status = v["status"]
        if status == SIGNAL_STATUS["live"] and v["headroom"] >= 0.9:
            add(name, "Headroom vs public evidence", "Warn", "Capability is evidenced live at scale but headroom is set at 90% or more.")
        elif status == SIGNAL_STATUS["none"] and v["headroom"] >= 1.0:
            add(name, "Headroom vs public evidence", "Warn", "No evidence was found, but that does not show the capability is absent; 100% headroom ignores that.")
        # 6 conversion shares
        if "cash_share" in cfg.p(uc) and cfg.p(uc)["cash_share"] + cfg.p(uc)["redeploy_share"] > 1:
            add(name, "Conversion shares", "Warn", "Cash share plus redeployed share exceeds 100%; the redeployed share is reduced.")
        # 7 feasibility coverage
        cov = v["feasibility"]["coverage"]
        if cov < 0.5:
            add(name, "Feasibility rests on placeholders", "Warn", f"Only {cov:.0%} of the feasibility weight is on assessed dimensions.")
        # 8 payback
        if v["payback_months"] is None:
            add(name, "Payback", "Info", "No payback within three years on the selected basis.")

    ctx = COMPANIES[cfg.company].get("public_context")
    spend = COMPANIES[cfg.company]["employees"]["value"] * cfg.p("uc5")["spend_per_employee"]
    if ctx:
        r = spend / ctx["tech_budget_usd"]
        add("Cloud cost optimisation", "Implied cloud spend vs reported technology budget", "Warn" if r > CLOUD_SHARE_WARN else "Pass",
            f"Implied cloud spend ${spend / 1e9:,.2f}B is {r:.0%} of the reported ${ctx['tech_budget_usd'] / 1e9:,.0f}B {ctx['year']} technology budget "
            f"(warn above {CLOUD_SHARE_WARN:.0%}). Sources {', '.join(ctx['sources'])}.")
    else:
        add("Cloud cost optimisation", "Implied cloud spend vs reported technology budget", "Info",
            f"Implied cloud spend is ${spend / 1e9:,.2f}B. No public technology-budget figure was found in the sources reviewed, so this cannot be sanity-checked.")

    unassessed = [DIM_LABEL[d] for d in DIM_KEYS if scores[d] is None]
    if unassessed:
        add("Whole model", "Capability coverage", "Info", f"{len(unassessed)} dimension(s) not assessed: {', '.join(unassessed)}.")
    ramp = [g["ramp_y1"], g["ramp_y2"], g["ramp_y3"]]
    add("Whole model", "Benefit ramp is non-decreasing", "Pass" if ramp == sorted(ramp) else "Warn", f"Ramp {ramp[0]:.0%} / {ramp[1]:.0%} / {ramp[2]:.0%}.")
    return pd.DataFrame(rows)
