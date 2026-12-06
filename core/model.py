"""Scoring, value and prioritisation engine. Pure functions, no UI code."""
from __future__ import annotations

from datetime import date

import pandas as pd

from .data import COMPANIES, DIMENSIONS, DIM_LABEL, HEADROOM, USE_CASES

DEFAULT_GLOBALS = {
    "cost_per_hour": 55.0,        # fully loaded employee cost, USD
    "weeks_per_year": 46,
    "discount_rate": 0.10,
    "ramp": [0.4, 0.8, 1.0],      # share of steady-state benefit realised in years 1-3
    "integration_pct": 0.25,      # integration & change cost as % of build
    "run_floor_pct": 0.15,        # annual run cost floor as % of build
}

# Editable per-use-case drivers: key -> (label, default, min, max, step, help)
UC_PARAMS = {
    "uc1": {
        "knowledge_share": ("Share of staff who are knowledge workers", 0.55, 0.1, 1.0, 0.05, "Estimate; not company-reported."),
        "adoption": ("Target active adoption", 0.60, 0.1, 1.0, 0.05, "Share of those workers using it regularly."),
        "hours_per_week": ("Hours saved per active user per week", 1.0, 0.1, 4.0, 0.1, "Time otherwise spent searching documents."),
        "capture": ("Value capture rate", 0.40, 0.1, 1.0, 0.05, "Share of saved time that becomes real cost/capacity benefit."),
        "run_per_user": ("Run cost per active user per year (USD)", 360.0, 50.0, 1500.0, 10.0, "Licences, inference and support."),
    },
    "uc2": {
        "agent_share": ("Contact-centre agents as % of staff", 0.04, 0.005, 0.15, 0.005, "Estimate; not company-reported."),
        "calls_per_agent": ("Contacts handled per agent per year", 4000, 1000, 8000, 100, ""),
        "minutes_saved": ("After-call work minutes saved per contact", 1.5, 0.2, 4.0, 0.1, ""),
        "adoption": ("Target agent adoption", 0.70, 0.1, 1.0, 0.05, ""),
        "capture": ("Value capture rate", 0.60, 0.1, 1.0, 0.05, ""),
        "run_per_user": ("Run cost per agent per year (USD)", 1200.0, 200.0, 4000.0, 50.0, ""),
    },
    "uc3": {
        "docs_per_employee": ("Documents processed per employee per year", 100, 10, 500, 10, "Estimate; not company-reported."),
        "automatable": ("Share automatable (straight-through)", 0.50, 0.1, 0.9, 0.05, "Depends on document type and exception rate."),
        "minutes_saved": ("Minutes saved per automated document", 6.0, 1.0, 20.0, 0.5, ""),
        "capture": ("Value capture rate", 0.50, 0.1, 1.0, 0.05, ""),
        "cost_per_doc": ("Run cost per automated document (USD)", 0.40, 0.05, 3.0, 0.05, "Inference, review and QA."),
    },
    "uc4": {
        "tickets_per_employee": ("IT tickets per employee per year", 10.0, 1.0, 30.0, 0.5, "Estimate; not company-reported."),
        "share_triaged": ("Share of tickets where triage helps", 0.50, 0.1, 0.9, 0.05, ""),
        "minutes_saved": ("Minutes saved per ticket (handler time + user waiting)", 20.0, 2.0, 60.0, 1.0, ""),
        "capture": ("Value capture rate", 0.50, 0.1, 1.0, 0.05, ""),
        "cost_per_ticket": ("Run cost per triaged ticket (USD)", 0.50, 0.05, 3.0, 0.05, ""),
    },
    "uc5": {
        "spend_per_employee": ("Cloud spend per employee per year (USD)", 5000, 500, 20000, 250, "Estimate; not company-reported."),
        "savings_pct": ("Addressable savings on spend", 0.08, 0.01, 0.25, 0.01, "Waste and over-provisioning identified."),
        "capture": ("Share actually actioned (after approval gates)", 0.60, 0.1, 1.0, 0.05, "SLA and criticality limit what can be changed."),
        "run_pct": ("Run cost as % of cloud spend", 0.005, 0.001, 0.03, 0.001, "Tooling and FinOps effort."),
    },
}

SCENARIOS = {
    "Conservative": {"benefit": 0.60, "cost": 1.25},
    "Base": {"benefit": 1.00, "cost": 1.00},
    "Optimistic": {"benefit": 1.30, "cost": 0.90},
}


def default_params() -> dict:
    return {uc: {k: v[1] for k, v in ps.items()} for uc, ps in UC_PARAMS.items()}


# ---------------------------------------------------------- maturity
def overall_maturity(scores: dict) -> float:
    return sum(scores.values()) / len(scores)


def evidence_confidence(company: str, dim: str) -> str:
    n = len(COMPANIES[company]["evidence"][dim])
    return "High" if n >= 2 else "Medium" if n == 1 else "Low"


def maturity_table(company: str) -> pd.DataFrame:
    c = COMPANIES[company]
    rows = []
    for key, label in DIMENSIONS:
        s = c["scores"][key]
        rows.append({
            "Dimension": label, "Score": s, "Level": _level(s),
            "Evidence items": len(c["evidence"][key]),
            "Confidence": evidence_confidence(company, key),
            "Rationale": c["rationale"][key],
        })
    return pd.DataFrame(rows)


def _level(s: float) -> str:
    from .data import LEVELS
    return LEVELS[min(5, max(1, round(s)))]


def feasibility(company: str, uc: str, scores: dict | None = None) -> float:
    """0-100: how well the company's foundations match what the use case needs."""
    scores = scores or COMPANIES[company]["scores"]
    fit = USE_CASES[uc]["fit"]
    return 100 * sum(w * scores[d] for d, w in fit.items()) / 5


def headroom(company: str, uc: str) -> tuple[float, str]:
    status = COMPANIES[company]["signals"][uc][0]
    return HEADROOM[status], status


# ---------------------------------------------------------- value model
def _volumes(uc: str, E: float, p: dict, g: dict) -> dict:
    """Return steady-state annual gross benefit and run cost (before headroom/readiness)."""
    h = g["cost_per_hour"]
    if uc == "uc1":
        users = E * p["knowledge_share"] * p["adoption"]
        benefit = users * p["hours_per_week"] * g["weeks_per_year"] * h * p["capture"]
        run = users * p["run_per_user"]
    elif uc == "uc2":
        users = E * p["agent_share"] * p["adoption"]
        benefit = users * p["calls_per_agent"] * (p["minutes_saved"] / 60) * h * p["capture"]
        run = users * p["run_per_user"]
    elif uc == "uc3":
        docs = E * p["docs_per_employee"] * p["automatable"]
        benefit = docs * (p["minutes_saved"] / 60) * h * p["capture"]
        run = docs * p["cost_per_doc"]
    elif uc == "uc4":
        tix = E * p["tickets_per_employee"] * p["share_triaged"]
        benefit = tix * (p["minutes_saved"] / 60) * h * p["capture"]
        run = tix * p["cost_per_ticket"]
    else:
        spend = E * p["spend_per_employee"]
        benefit = spend * p["savings_pct"] * p["capture"]
        run = spend * p["run_pct"]
    return {"benefit": benefit, "run": run}


def value_case(company: str, uc: str, params: dict, g: dict, scenario: str = "Base",
               employees: float | None = None, scores: dict | None = None) -> dict:
    """Three-year value case for one company x use case."""
    E = employees or COMPANIES[company]["employees"]
    sc = SCENARIOS[scenario]
    feas = feasibility(company, uc, scores)
    hr, status = headroom(company, uc)
    realization = 0.5 + 0.5 * feas / 100        # weaker foundations capture less value
    v = _volumes(uc, E, params[uc], g)

    # build cost: base_build is the cost for a 50,000-employee firm; scales with sqrt of size
    size_factor = (E / 50_000) ** 0.5
    build = USE_CASES[uc]["base_build"] * size_factor * sc["cost"]
    integration = build * g["integration_pct"]
    capex = build + integration
    # run cost scales with the volume still to be served (headroom), with a floor
    run_steady = max(v["run"] * hr, capex * g["run_floor_pct"]) * sc["cost"]

    steady_benefit = v["benefit"] * hr * realization * sc["benefit"]
    benefits = [steady_benefit * r for r in g["ramp"]]
    costs = [capex] + [run_steady * r for r in g["ramp"]]  # Y0 build; Y1-3 run (scaled with ramp)
    # run cost does not fall below 50% of steady state in ramp years
    costs = [costs[0]] + [max(c, run_steady * 0.5) for c in costs[1:]]

    cash = [-costs[0]] + [benefits[i] - costs[i + 1] for i in range(3)]
    r = g["discount_rate"]
    npv = sum(cf / (1 + r) ** t for t, cf in enumerate(cash))
    total_cost, total_benefit = sum(costs), sum(benefits)
    roi = (total_benefit - total_cost) / total_cost if total_cost else 0

    cum, payback = [], None
    running = 0
    for t, cf in enumerate(cash):
        prev = running
        running += cf
        cum.append(running)
        if payback is None and running >= 0 and t > 0:
            payback = (t - 1) + (-prev / cf if cf else 0)
    return {
        "company": company, "uc": uc, "name": USE_CASES[uc]["name"], "scenario": scenario,
        "feasibility": feas, "headroom": hr, "status": status, "realization": realization,
        "steady_benefit": steady_benefit, "benefits": benefits, "costs": costs, "cash": cash,
        "cumulative": cum, "npv": npv, "roi": roi, "payback_years": payback,
        "total_benefit": total_benefit, "total_cost": total_cost,
    }


def value_table(company: str, params: dict, g: dict, scenario: str = "Base", **kw) -> pd.DataFrame:
    rows = []
    for uc in USE_CASES:
        c = value_case(company, uc, params, g, scenario, **kw)
        rows.append({
            "uc": uc, "Use case": c["name"], "Public signal": c["status"],
            "3-yr benefit ($M)": c["total_benefit"] / 1e6, "3-yr cost ($M)": c["total_cost"] / 1e6,
            "NPV ($M)": c["npv"] / 1e6, "ROI": c["roi"],
            "Payback (months)": None if c["payback_years"] is None else c["payback_years"] * 12,
            "Feasibility": c["feasibility"],
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------- prioritisation
DEFAULT_WEIGHTS = {"Value": 40, "Feasibility": 25, "Risk": 20, "Speed": 15}


def priority_table(company: str, params: dict, g: dict, weights: dict, scenario: str = "Base", **kw) -> pd.DataFrame:
    vt = value_table(company, params, g, scenario, **kw)
    gov = (kw.get("scores") or COMPANIES[company]["scores"])["gov"]
    max_npv = max(vt["NPV ($M)"].max(), 1e-9)
    total_w = sum(weights.values()) or 1
    rows = []
    for _, r in vt.iterrows():
        uc = USE_CASES[r["uc"]]
        eff_risk = min(5, max(1, uc["inherent_risk"] - 0.5 * (gov - 3)))
        s_value = max(0, r["NPV ($M)"]) / max_npv * 100
        s_feas = r["Feasibility"]
        s_risk = 100 * (5 - eff_risk) / 4
        s_speed = max(0, 100 * (1 - uc["months_to_value"] / 24))
        score = (weights["Value"] * s_value + weights["Feasibility"] * s_feas
                 + weights["Risk"] * s_risk + weights["Speed"] * s_speed) / total_w
        rows.append({
            "uc": r["uc"], "Use case": r["Use case"], "Value score": s_value, "Feasibility score": s_feas,
            "Risk score": s_risk, "Speed score": s_speed, "Priority score": score,
            "NPV ($M)": r["NPV ($M)"], "Effective risk (1-5)": eff_risk,
            "Months to first value": uc["months_to_value"],
        })
    df = pd.DataFrame(rows).sort_values("Priority score", ascending=False).reset_index(drop=True)
    df.insert(0, "Rank", df.index + 1)
    return df


# ---------------------------------------------------------- roadmap
ENABLERS = {
    "tech": ("Platform & integration foundations", "CIO / Head of Architecture", "Reference architecture, API access to core systems, secure AI platform"),
    "data": ("Data quality, catalogue & access controls", "Chief Data Officer", "Critical data domains owned, catalogued and permissioned"),
    "gov": ("AI governance & model-risk controls", "Chief Risk Officer", "Approved AI policy, review gates, monitoring and audit trail"),
    "talent": ("Skills & capacity build", "CHRO / Head of AI", "Hiring plan, upskilling for builders and business owners"),
    "opmodel": ("AI operating model & funding", "COO / Transformation Office", "Central platform team, business sponsors, benefit tracking"),
    "adoption": ("Change management & training", "Business unit heads", "Champions network, training, usage dashboards"),
}


def roadmap(company: str, prio: pd.DataFrame, threshold: float = 3.5, start: date | None = None) -> pd.DataFrame:
    start = start or date(2027, 1, 1)
    scores = COMPANIES[company]["scores"]
    rows = []

    def add(phase, item, kind, owner, start_m, dur, depends, risk, success):
        s = pd.Timestamp(start) + pd.DateOffset(months=start_m)
        rows.append({"Phase": phase, "Workstream": item, "Type": kind, "Owner": owner,
                     "Start": s, "Finish": s + pd.DateOffset(months=dur), "Start month": start_m,
                     "Duration (months)": dur, "Depends on": depends, "Key risk": risk, "Success measure": success})

    # enablers for the weakest dimensions (below threshold), at most 3
    gaps = sorted([(v, k) for k, v in scores.items() if v < threshold])[:3]
    for v, k in gaps:
        name, owner, success = ENABLERS[k]
        add("Wave 1: Foundations (0-6 months)", name, "Enabler", owner, 0, 6,
            "Executive sponsorship", f"Current score {v:.1f} / 5 limits use-case value", success)

    wave_start = {0: 3, 1: 3, 2: 9, 3: 15, 4: 15}
    wave_name = {0: "Wave 1: Quick wins (3-12 months)", 1: "Wave 1: Quick wins (3-12 months)",
                 2: "Wave 2: Scale (9-21 months)", 3: "Wave 3: Extend (15-27 months)", 4: "Wave 3: Extend (15-27 months)"}
    for i, r in prio.iterrows():
        uc = USE_CASES[r["uc"]]
        dur = uc["months_to_value"] + 6
        deps = uc["depends"] + ("; enablers above" if gaps else "")
        add(wave_name[i], f"{uc['name']}", "Use case", uc["owner"], wave_start[i], dur, deps,
            uc["risks"], uc["kpis"])
    return pd.DataFrame(rows)
