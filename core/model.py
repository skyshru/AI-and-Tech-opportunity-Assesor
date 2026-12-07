"""TechValue Lens analytical engine. Deterministic functions only; no UI code.

Contents: configuration, maturity aggregation, feasibility, headroom, value model,
sensitivity, prioritisation and a rules-based roadmap.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import date

import pandas as pd

from .assumptions import (GLOBAL_ASSUMPTIONS, HEADROOM_PRIORS, SCENARIOS,
                          USE_CASE_ASSUMPTIONS, defaults_global, defaults_uc)
from .data import COMPANIES, DIM_KEYS, DIM_LABEL, SIGNAL_STATUS, USE_CASES
from .evidence import assess_confidence

HOURS_PER_FTE = 1800            # productive hours per full-time equivalent (for FTE-equivalent reporting only)
BUILD_REFERENCE_EMPLOYEES = 50_000
LONDON_LABOUR_COST_GBP = 45.70  # ONS financial & insurance labour cost per hour (period unconfirmed), source S32
DEFAULT_WEIGHTS = {"Value": 40, "Feasibility": 25, "Risk": 20, "Speed": 15}
BASES = {"cash": "Cash savings only", "total": "Cash savings + redeployed capacity"}


# ---------------------------------------------------------------- configuration
@dataclass
class Config:
    """Everything the model needs. The app and the Excel export both consume the same Config,
    so the exported workbook reconciles with what is displayed."""
    company: str
    employees: int | None = None
    scenario: str = "Base"
    globals_: dict = field(default_factory=dict)
    params: dict = field(default_factory=dict)
    headroom: dict = field(default_factory=dict)      # uc -> override in [0, 1]
    weights: dict = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    basis: str = "total"
    max_parallel: int = 2

    def g(self) -> dict:
        out = defaults_global()
        out.update(self.globals_)
        if "cost_per_hour" not in out or out.get("cost_per_hour") is None:
            out["cost_per_hour"] = default_cost_per_hour(self.company, out["fx_usd_per_gbp"])
        return out

    def p(self, uc: str) -> dict:
        out = defaults_uc()[uc]
        out.update(self.params.get(uc, {}))
        return out

    def n_employees(self) -> int:
        return int(self.employees or COMPANIES[self.company]["employees"]["value"])

    def with_param(self, uc: str, key: str, value: float) -> "Config":
        c = copy.deepcopy(self)
        c.params.setdefault(uc, {})[key] = value
        return c

    def with_global(self, key: str, value: float) -> "Config":
        c = copy.deepcopy(self)
        c.globals_[key] = value
        return c

    def with_headroom(self, uc: str, value: float) -> "Config":
        c = copy.deepcopy(self)
        c.headroom[uc] = value
        return c


def default_cost_per_hour(company: str, fx: float) -> float:
    from .assumptions import COST_PER_HOUR_DEFAULT_USD
    if COMPANIES[company]["currency"] == "GBP":
        return round(LONDON_LABOUR_COST_GBP * fx, 2)
    return COST_PER_HOUR_DEFAULT_USD


# ---------------------------------------------------------------- maturity
def scores_for(company: str) -> dict:
    return {d: COMPANIES[company]["assessments"][d]["score"] for d in DIM_KEYS}


def aggregate_maturity(scores: dict) -> dict:
    """Mean of ASSESSED dimensions only. Unassessed dimensions (None) are excluded, never counted as zero."""
    assessed = {k: v for k, v in scores.items() if v is not None}
    n_total = len(scores)
    return {"overall": (sum(assessed.values()) / len(assessed)) if assessed else None,
            "assessed": len(assessed), "total": n_total,
            "coverage": len(assessed) / n_total if n_total else 0.0,
            "unassessed": [k for k, v in scores.items() if v is None]}


def confidence_for(company: str, dim: str) -> dict:
    return assess_confidence(COMPANIES[company]["assessments"][dim]["evidence"])


def maturity_summary(company: str) -> dict:
    scores = scores_for(company)
    agg = aggregate_maturity(scores)
    conf = {d: confidence_for(company, d) for d in DIM_KEYS}
    strengths = [conf[d]["strength"] for d in DIM_KEYS if scores[d] is not None]
    agg["avg_evidence_strength"] = sum(strengths) / len(strengths) if strengths else None
    agg["confidence"] = conf
    return agg


def maturity_table(company: str) -> pd.DataFrame:
    rows = []
    a = COMPANIES[company]["assessments"]
    for d in DIM_KEYS:
        conf = confidence_for(company, d)
        rows.append({"Dimension": DIM_LABEL[d], "Level (1-5)": a[d]["score"], "Evidence confidence": conf["label"],
                     "Direct items": conf["n_direct"], "Independent origins": conf["n_origins"],
                     "Rationale": a[d]["rationale"]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- feasibility
def feasibility_detail(uc: str, scores: dict, assumed_level: float = 3) -> dict:
    """0-100 fit between capability levels and what the use case needs.
    Unassessed dimensions use `assumed_level` (point) and +/-1 (range); `coverage` is the share of weight on assessed dimensions."""
    fit = USE_CASES[uc]["fit"]

    def calc(level_for_missing):
        return 100 * sum(w * (scores[d] if scores.get(d) is not None else level_for_missing) for d, w in fit.items()) / 5

    cov = sum(w for d, w in fit.items() if scores.get(d) is not None) / sum(fit.values())
    return {"point": calc(assumed_level), "low": calc(max(1, assumed_level - 1)), "high": calc(min(5, assumed_level + 1)),
            "coverage": cov}


def feasibility(uc: str, scores: dict, assumed_level: float = 3) -> float:
    return feasibility_detail(uc, scores, assumed_level)["point"]


# ---------------------------------------------------------------- headroom
def headroom_prior(company: str, uc: str) -> dict:
    code, note, sids = COMPANIES[company]["signals"][uc]
    status = SIGNAL_STATUS[code]
    low, mid, high = HEADROOM_PRIORS[status]
    return {"status": status, "low": low, "central": mid, "high": high, "note": note, "sources": sids}


def headroom_value(cfg: Config, uc: str) -> float:
    if uc in cfg.headroom and cfg.headroom[uc] is not None:
        return min(1.0, max(0.0, cfg.headroom[uc]))
    return headroom_prior(cfg.company, uc)["central"]


# ---------------------------------------------------------------- financial metrics
def npv(cash_flows: list[float], rate: float) -> float:
    """Discounted sum. Year 0 is undiscounted; year t is divided by (1 + rate) ** t."""
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(cash_flows))


def simple_roi(total_benefit: float, total_cost: float) -> float | None:
    """Undiscounted three-year ROI = (benefit - cost) / cost. None if cost is zero."""
    return None if total_cost <= 0 else (total_benefit - total_cost) / total_cost


def payback_months(cash_flows: list[float]) -> float | None:
    """Months until cumulative undiscounted cash turns positive (linear within a year). None if not within the horizon."""
    cum = 0.0
    for t, cf in enumerate(cash_flows):
        prev = cum
        cum += cf
        if t == 0:
            if cum >= 0:
                return 0.0
            continue
        if cum >= 0:
            return ((t - 1) + (-prev / cf if cf else 0.0)) * 12
    return None


# ---------------------------------------------------------------- value model
def _drivers(uc: str, E: float, p: dict, g: dict) -> dict:
    """Steady-state volumes before headroom, readiness and scenario factors."""
    if uc == "uc1":
        users = E * p["knowledge_share"] * p["adoption"]
        return {"hours": users * p["hours_per_week"] * g["weeks_per_year"], "wait_hours": 0.0, "cash_direct": 0.0,
                "run": users * p["run_per_user"]}
    if uc == "uc2":
        users = E * p["agent_share"] * p["adoption"]
        return {"hours": users * p["calls_per_agent"] * p["minutes_saved"] / 60, "wait_hours": 0.0, "cash_direct": 0.0,
                "run": users * p["run_per_user"]}
    if uc == "uc3":
        docs = E * p["docs_per_employee"] * p["automatable"]
        return {"hours": docs * p["minutes_saved"] / 60, "wait_hours": 0.0, "cash_direct": 0.0, "run": docs * p["cost_per_doc"]}
    if uc == "uc4":
        tix = E * p["tickets_per_employee"] * p["share_triaged"]
        return {"hours": tix * p["handler_minutes_saved"] / 60, "wait_hours": tix * p["wait_minutes_saved"] / 60,
                "cash_direct": 0.0, "run": tix * p["cost_per_ticket"]}
    spend = E * p["spend_per_employee"]
    return {"hours": 0.0, "wait_hours": 0.0, "cash_direct": spend * p["savings_pct"] * p["capture"], "run": spend * p["run_pct"]}


def _basis_metrics(cash_b, cap_b, costs, rate, use_capacity):
    benefits = [c + (k if use_capacity else 0.0) for c, k in zip(cash_b, cap_b)]
    flows = [-costs[0]] + [benefits[i] - costs[i + 1] for i in range(3)]
    tb, tc = sum(benefits), sum(costs)
    cum, run = [], 0.0
    for f in flows:
        run += f
        cum.append(run)
    return {"benefits": benefits, "cash_flows": flows, "cumulative": cum, "npv": npv(flows, rate),
            "roi": simple_roi(tb, tc), "payback_months": payback_months(flows), "total_benefit": tb, "total_cost": tc}


def value_case(cfg: Config, uc: str, scenario: str | None = None) -> dict:
    scenario = scenario or cfg.scenario
    sc = SCENARIOS[scenario]
    g, p, E = cfg.g(), cfg.p(uc), cfg.n_employees()
    scores = scores_for(cfg.company)
    feas = feasibility_detail(uc, scores, g["assumed_level"])
    realization = g["readiness_floor"] + (1 - g["readiness_floor"]) * feas["point"] / 100
    hr = headroom_value(cfg, uc)
    d = _drivers(uc, E, p, g)
    cph = g["cost_per_hour"]

    # --- capacity bridge (steady state, before the scenario factor)
    cash_share = p.get("cash_share", 0.0)
    redeploy = min(p.get("redeploy_share", 0.0), 1 - cash_share)
    gross_hours = d["hours"] * hr
    gross_value = gross_hours * cph
    after_readiness = gross_value * realization
    cash_from_time = after_readiness * cash_share
    redeploy_value = after_readiness * redeploy
    unconverted = after_readiness - cash_from_time - redeploy_value
    wait_value = d["wait_hours"] * hr * realization * cph * p.get("wait_value_pct", 0.0)
    cash_direct = d["cash_direct"] * hr * realization
    steady_cash = (cash_from_time + cash_direct) * sc["benefit"]
    steady_cap = (redeploy_value + wait_value) * sc["benefit"]

    ramp = [g["ramp_y1"], g["ramp_y2"], g["ramp_y3"]]
    cash_b = [steady_cash * r for r in ramp]
    cap_b = [steady_cap * r for r in ramp]

    # --- costs (base values first, then the scenario factor once)
    build = p["base_build"] * (E / BUILD_REFERENCE_EMPLOYEES) ** g["build_exponent"]
    capex_base = build * (1 + g["integration_pct"])
    run_base = max(d["run"] * hr, capex_base * g["run_floor_pct"])
    capex = capex_base * sc["cost"]
    run_steady = run_base * sc["cost"]
    costs = [capex] + [run_steady * max(r, 0.5) for r in ramp]   # running cost does not fall below 50% of steady state

    rate = g["discount_rate"]
    metrics = {"cash": _basis_metrics(cash_b, cap_b, costs, rate, False),
               "total": _basis_metrics(cash_b, cap_b, costs, rate, True)}
    m = metrics[cfg.basis]
    prior = headroom_prior(cfg.company, uc)
    return {
        "uc": uc, "name": USE_CASES[uc]["name"], "scenario": scenario, "feasibility": feas, "realization": realization,
        "headroom": hr, "status": prior["status"],
        "bridge": {"gross_hours": gross_hours, "fte_equivalent": gross_hours / HOURS_PER_FTE, "gross_value": gross_value,
                   "after_readiness": after_readiness, "cash_from_time": cash_from_time, "redeployed_value": redeploy_value,
                   "unconverted_value": unconverted, "direct_cash": cash_direct,
                   "wait_hours_unmonetised": d["wait_hours"] * hr, "wait_value_included": wait_value},
        "cash_benefits": cash_b, "capacity_benefits": cap_b, "costs": costs, "capex": capex, "run_steady": run_steady,
        "build_before_integration": build * sc["cost"], "metrics": metrics,
        "npv": m["npv"], "roi": m["roi"], "payback_months": m["payback_months"],
        "total_benefit": m["total_benefit"], "total_cost": m["total_cost"],
    }


def value_table(cfg: Config, scenario: str | None = None) -> pd.DataFrame:
    rows = []
    for uc in USE_CASES:
        v = value_case(cfg, uc, scenario)
        rows.append({
            "uc": uc, "Use case": v["name"], "Public-evidence status": v["status"], "Headroom assumed": v["headroom"],
            "Feasibility": v["feasibility"]["point"],
            "Cash NPV ($M)": v["metrics"]["cash"]["npv"] / 1e6, "Total NPV ($M)": v["metrics"]["total"]["npv"] / 1e6,
            "NPV ($M)": v["npv"] / 1e6, "3-yr benefit ($M)": v["total_benefit"] / 1e6, "3-yr cost ($M)": v["total_cost"] / 1e6,
            "ROI (3-yr, undiscounted)": v["roi"], "Payback (months)": v["payback_months"],
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- sensitivity
def _flex(spec_low, spec_high, current, pct):
    return max(spec_low, current * (1 - pct)), min(spec_high, current * (1 + pct))


def sensitivity(cfg: Config, uc: str, pct: float = 0.20) -> pd.DataFrame:
    """One-at-a-time sensitivity of the use case's NPV (selected basis) to each assumption moved by +/- pct,
    limited to the assumption's allowed range."""
    base = value_case(cfg, uc)["npv"]
    rows = []

    def add(label, key, kind, low_v, high_v, make):
        lo = value_case(make(low_v), uc)["npv"]
        hi = value_case(make(high_v), uc)["npv"]
        rows.append({"key": key, "Assumption": label, "Scope": kind, "Low value": low_v, "High value": high_v,
                     "NPV at low ($M)": lo / 1e6, "NPV at high ($M)": hi / 1e6,
                     "Swing ($M)": abs(hi - lo) / 1e6, "Base NPV ($M)": base / 1e6})

    for a in USE_CASE_ASSUMPTIONS[uc]:
        cur = cfg.p(uc)[a.key]
        if cur == 0:
            continue
        lo, hi = _flex(a.low, a.high, cur, pct)
        add(a.name, a.key, "Use case", lo, hi, lambda v, k=a.key: cfg.with_param(uc, k, v))
    for a in GLOBAL_ASSUMPTIONS:
        if a.key in ("ramp_y1", "ramp_y2", "ramp_y3", "assumed_level", "fx_usd_per_gbp", "weeks_per_year"):
            continue
        cur = cfg.g()[a.key]
        lo, hi = _flex(a.low, a.high, cur, pct)
        add(a.name, a.key, "Global", lo, hi, lambda v, k=a.key: cfg.with_global(k, v))
    from .assumptions import COST_PER_HOUR_SPEC as ch
    cur = cfg.g()["cost_per_hour"]
    lo, hi = _flex(ch.low, ch.high, cur, pct)
    add(ch.name, "cost_per_hour", "Global", lo, hi, lambda v: cfg.with_global("cost_per_hour", v))
    cur = headroom_value(cfg, uc)
    lo, hi = _flex(0.0, 1.0, cur, pct)
    add("Opportunity headroom", "headroom", "Use case", lo, hi, lambda v: cfg.with_headroom(uc, v))
    return pd.DataFrame(rows).sort_values("Swing ($M)", ascending=False).reset_index(drop=True)


def key_driver(cfg: Config, uc: str) -> tuple[str, float]:
    s = sensitivity(cfg, uc)
    return s.iloc[0]["Assumption"], s.iloc[0]["Swing ($M)"]


def assumption_register(cfg: Config) -> pd.DataFrame:
    """Full register with current value and the NPV swing for a +/-20% move.
    Use-case assumptions use that use case's NPV; global assumptions use total portfolio NPV."""
    rows = []
    sens = {uc: sensitivity(cfg, uc).set_index("key") for uc in USE_CASES}
    g = cfg.g()
    for a in GLOBAL_ASSUMPTIONS:
        swing = sum(sens[uc]["Swing ($M)"].get(a.key, 0.0) for uc in USE_CASES)  # upper bound: sum of per-use-case swings
        rows.append({"Scope": "Global", "Assumption": a.name, "Definition": a.definition, "Unit": a.unit, "Default": a.default,
                     "Current": g[a.key], "Range": f"{a.low:g} to {a.high:g}", "Type": a.kind, "Basis": a.basis,
                     "NPV swing for +/-20% ($M)": swing if a.key in sens["uc1"].index else None})
    from .assumptions import COST_PER_HOUR_SPEC as ch
    rows.append({"Scope": "Global", "Assumption": ch.name, "Definition": ch.definition, "Unit": ch.unit, "Default": ch.default,
                 "Current": g["cost_per_hour"], "Range": f"{ch.low:g} to {ch.high:g}", "Type": ch.kind, "Basis": ch.basis,
                 "NPV swing for +/-20% ($M)": sum(sens[uc]["Swing ($M)"].get("cost_per_hour", 0.0) for uc in USE_CASES)})
    for uc, lst in USE_CASE_ASSUMPTIONS.items():
        for a in lst:
            rows.append({"Scope": USE_CASES[uc]["name"], "Assumption": a.name, "Definition": a.definition, "Unit": a.unit,
                         "Default": a.default, "Current": cfg.p(uc)[a.key], "Range": f"{a.low:g} to {a.high:g}", "Type": a.kind,
                         "Basis": a.basis, "NPV swing for +/-20% ($M)": sens[uc]["Swing ($M)"].get(a.key)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- prioritisation
def normalise_weights(weights: dict) -> tuple[dict, str | None]:
    """Return weights that sum to 1. If every weight is zero or negative, restore the defaults and say so."""
    clean = {k: max(0.0, float(weights.get(k, 0))) for k in DEFAULT_WEIGHTS}
    total = sum(clean.values())
    if total <= 0:
        d = sum(DEFAULT_WEIGHTS.values())
        return ({k: v / d for k, v in DEFAULT_WEIGHTS.items()},
                "All weights were zero, so the default weights (Value 40, Feasibility 25, Risk 20, Speed 15) are shown.")
    return {k: v / total for k, v in clean.items()}, None


def _score_components(cfg: Config, vt: pd.DataFrame) -> pd.DataFrame:
    scores = scores_for(cfg.company)
    gov = scores["gov"] if scores["gov"] is not None else 3     # no mitigation credit without evidence
    positives = vt["NPV ($M)"].clip(lower=0)
    max_npv = positives.max()
    rows = []
    for _, r in vt.iterrows():
        u = USE_CASES[r["uc"]]
        eff_risk = min(5.0, max(1.0, u["inherent_risk"] - 0.5 * (gov - 3)))
        s_value = 0.0 if max_npv <= 0 else max(0.0, r["NPV ($M)"]) / max_npv * 100
        rows.append({"uc": r["uc"], "Use case": r["Use case"], "NPV ($M)": r["NPV ($M)"],
                     "Value status": "Positive NPV" if r["NPV ($M)"] > 0 else "Negative NPV",
                     "Value score": s_value, "Feasibility score": r["Feasibility"],
                     "Risk score": 100 * (5 - eff_risk) / 4, "Speed score": max(0.0, 100 * (1 - u["months_to_value"] / 24)),
                     "Effective risk (1-5)": eff_risk, "Months to first value": u["months_to_value"]})
    return pd.DataFrame(rows)


def _combine(comp: pd.DataFrame, w: dict) -> pd.DataFrame:
    df = comp.copy()
    df["Value pts"] = df["Value score"] * w["Value"]
    df["Feasibility pts"] = df["Feasibility score"] * w["Feasibility"]
    df["Risk pts"] = df["Risk score"] * w["Risk"]
    df["Speed pts"] = df["Speed score"] * w["Speed"]
    df["Priority score"] = df[["Value pts", "Feasibility pts", "Risk pts", "Speed pts"]].sum(axis=1)
    df = df.sort_values(["Priority score", "NPV ($M)"], ascending=False).reset_index(drop=True)
    df.insert(0, "Rank", df.index + 1)
    return df


def priority(cfg: Config) -> tuple[pd.DataFrame, str | None]:
    w, msg = normalise_weights(cfg.weights)
    return _combine(_score_components(cfg, value_table(cfg)), w), msg


def priority_table(cfg: Config) -> pd.DataFrame:
    return priority(cfg)[0]


ALT_WEIGHTINGS = {
    "Your weights": None,
    "Equal weights": {"Value": 25, "Feasibility": 25, "Risk": 25, "Speed": 25},
    "Value-led": {"Value": 70, "Feasibility": 10, "Risk": 10, "Speed": 10},
    "Feasibility-led": {"Value": 10, "Feasibility": 70, "Risk": 10, "Speed": 10},
    "Risk-averse": {"Value": 15, "Feasibility": 15, "Risk": 60, "Speed": 10},
    "Speed-led": {"Value": 15, "Feasibility": 15, "Risk": 10, "Speed": 60},
}


def rank_under_weightings(cfg: Config) -> pd.DataFrame:
    comp = _score_components(cfg, value_table(cfg))
    out = {}
    for name, w in ALT_WEIGHTINGS.items():
        nw, _ = normalise_weights(cfg.weights if w is None else w)
        ranked = _combine(comp, nw)
        out[name] = dict(zip(ranked["Use case"], ranked["Rank"]))
    df = pd.DataFrame(out)
    df.index.name = "Use case"
    return df.sort_values("Your weights").reset_index()


# ---------------------------------------------------------------- roadmap (rules-based planning heuristic)
ENABLERS = {
    "tech": ("Platform & integration foundations", "CIO / Head of Architecture", "Reference architecture, API access to core systems, secure AI platform"),
    "data": ("Data quality, catalogue & access controls", "Chief Data Officer", "Critical data domains owned, catalogued and permissioned"),
    "gov": ("AI governance & model-risk controls", "Chief Risk Officer", "Approved AI policy, review gates, monitoring and audit trail"),
    "talent": ("Skills & capacity build", "CHRO / Head of AI", "Hiring plan and upskilling for builders and business owners"),
    "opmodel": ("AI operating model & funding", "COO / Transformation Office", "Central platform team, business sponsors, benefit tracking"),
    "adoption": ("Change management & training", "Business unit heads", "Champions network, training, usage dashboards"),
}
GATE_RISK_THRESHOLD = 3.5
SCALE_MONTHS = 6
VALIDATE_MONTHS = 2


def roadmap(cfg: Config, prio: pd.DataFrame | None = None, start: date = date(2027, 1, 1)) -> dict:
    """Sequence use cases with a transparent rule set (NOT an optimised schedule):
    1. Only use cases with positive NPV on the selected basis are scheduled; the rest are held for re-testing.
    2. Each use case lists the capability levels it requires. A requirement is MET, a GAP (assessed below the level)
       or UNKNOWN (dimension not assessed). A gap creates a foundation workstream; unknown creates a short validation step.
    3. A use case cannot start until its foundation or validation work is finished.
    4. High-risk use cases pass a one-month governance gate first.
    5. At most `max_parallel` use-case pilots run at the same time, in priority order.
    """
    prio = prio if prio is not None else priority_table(cfg)
    scores = scores_for(cfg.company)
    rows, trace = [], []
    ts = lambda m: pd.Timestamp(start) + pd.DateOffset(months=int(m))

    def add(stage, kind, item, owner, s, dur, dep, risk, success, why):
        rows.append({"Workstream": item, "Type": kind, "Stage": stage, "Owner": owner, "Start month": s, "Duration (months)": dur,
                     "Start": ts(s), "Finish": ts(s + dur), "Depends on": dep, "Key risk": risk, "Success measure": success,
                     "Why here": why})

    sched = prio[prio["NPV ($M)"] > 0]
    held = prio[prio["NPV ($M)"] <= 0]

    # foundation / validation workstreams needed by any scheduled use case
    needed: dict[str, dict] = {}
    for _, r in sched.iterrows():
        for dim, lvl in USE_CASES[r["uc"]]["requires"].items():
            sc = scores[dim]
            if sc is not None and sc >= lvl:
                continue
            kind = "unknown" if sc is None else "gap"
            gap = 0 if sc is None else lvl - sc
            cur = needed.get(dim)
            if cur is None or (cur["kind"] == "unknown" and kind == "gap"):
                needed[dim] = {"kind": kind, "gap": gap, "req": lvl}
            elif kind == "gap":
                cur["gap"] = max(cur["gap"], gap)
                cur["req"] = max(cur["req"], lvl)
    enabler_finish: dict[str, int] = {}
    for dim, n in needed.items():
        name, owner, success = ENABLERS[dim]
        if n["kind"] == "gap":
            dur = 3 + 3 * n["gap"]
            add("Build foundation", "Foundation", name, owner, 0, dur, "Executive sponsorship",
                f"Assessed level {scores[dim]} is below the level required by scheduled use cases", success,
                f"{DIM_LABEL[dim]} assessed at level {scores[dim]}; scheduled use cases need level {n['req']}")
        else:
            dur = VALIDATE_MONTHS
            add("Validate", "Validation", f"Validate {DIM_LABEL[dim]} capability (internal assessment)", owner, 0, dur,
                "Access to internal data", "Public evidence is insufficient; the capability may already be adequate or may need a foundation build",
                "Internal assessment completed and level agreed", f"{DIM_LABEL[dim]} was not assessable from public evidence")
        enabler_finish[dim] = dur

    # schedule use cases in priority order, limited parallel pilots
    pilots: list[tuple[int, int]] = []
    for _, r in sched.iterrows():
        u = USE_CASES[r["uc"]]
        ready = max([enabler_finish.get(d, 0) for d in u["requires"]] + [0])
        gate = 1 if r["Effective risk (1-5)"] >= GATE_RISK_THRESHOLD else 0
        t = ready + gate
        dur = u["months_to_value"]
        while sum(1 for (a, b) in pilots if a < t + dur and t < b) >= cfg.max_parallel:
            t += 1
        pilots.append((t, t + dur))
        waits = [d for d in u["requires"] if d in enabler_finish]
        dep = u["depends"] + ("; " + ", ".join(DIM_LABEL[d] for d in waits) + " work" if waits else "")
        if gate:
            add("Governance gate", "Use case", f"{u['short']}: risk review", u["owner"], ready, gate, dep, u["risks"], "Risk review signed off",
                f"Effective risk {r['Effective risk (1-5)']:.1f} is at or above {GATE_RISK_THRESHOLD}")
        why = f"Priority rank {r['Rank']}. " + (f"Waits {ready} months for foundation/validation work. " if ready else "No foundation work required. ")
        if t > ready + gate:
            why += f"Delayed {t - ready - gate} months by the limit of {cfg.max_parallel} parallel pilots."
        add("Pilot", "Use case", f"{u['short']}: build & pilot", u["owner"], t, dur, dep, u["risks"], u["kpis"], why)
        add("Scale", "Use case", f"{u['short']}: scale", u["owner"], t + dur, SCALE_MONTHS, "Pilot meets success measures",
            u["risks"], u["kpis"], "Scale only if the pilot meets its success measures")

    for _, r in prio.iterrows():
        u = USE_CASES[r["uc"]]
        for dim, lvl in u["requires"].items():
            sc = scores[dim]
            status = "Unknown (not assessed)" if sc is None else ("Met" if sc >= lvl else "Gap")
            action = ("None" if status == "Met" else
                      "Validate internally" if status.startswith("Unknown") else "Build foundation")
            trace.append({"Rank": r["Rank"], "Use case": u["name"], "Requires": DIM_LABEL[dim], "Required level": lvl,
                          "Assessed level": sc if sc is not None else "n/a", "Status": status,
                          "Roadmap action": action if r["NPV ($M)"] > 0 else "Not scheduled (negative NPV)"})

    held_rows = []
    for _, r in held.iterrows():
        drv, _ = key_driver(cfg, r["uc"])
        held_rows.append({"Rank": r["Rank"], "Use case": r["Use case"], "NPV ($M)": r["NPV ($M)"],
                          "Why held": "Negative NPV on current assumptions", "Biggest value driver to re-test": drv})
    return {"plan": pd.DataFrame(rows), "held": pd.DataFrame(held_rows), "trace": pd.DataFrame(trace),
            "label": "Rules-based planning heuristic. It is not an optimised or validated schedule."}
