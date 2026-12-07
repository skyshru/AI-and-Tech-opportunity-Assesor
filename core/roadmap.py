"""Delivery sequence as an explicit dependency graph.

This is a rules-based planning heuristic, not an optimised schedule. What it adds over a ranked list:

- Every workstream is a task with an ID, a duration and typed predecessors.
- Dependency types: capability foundation, validation, governance gate, shared platform (optional planning
  assumption), pilot-capacity limit (resource) and scale-after-pilot (sequence).
- A forward pass gives the earliest dates; a backward pass gives the latest dates that do not delay the end,
  so every task has slack, and tasks with zero slack form the critical path.
- A what-if tool slips any task and recomputes the dates through the same graph.

Slack is relative to this schedule and its resource assumptions (the cap on parallel pilots). It is not a
statement about what is technically possible.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from .data import COMPANIES, DIM_LABEL, SIGNAL_STATUS, USE_CASES
from .model import Config, key_driver, priority_table, scores_for, value_case

ENABLERS = {
    "tech": ("Platform & integration foundations", "CIO / Head of Architecture", "Reference architecture, API access to core systems, secure AI platform"),
    "data": ("Data quality, catalogue & access controls", "Chief Data Officer", "Critical data domains owned, catalogued and permissioned"),
    "gov": ("AI governance & model-risk controls", "Chief Risk Officer", "Approved AI policy, review gates, monitoring and audit trail"),
    "talent": ("Skills & capacity build", "CHRO / Head of AI", "Hiring plan and upskilling for builders and business owners"),
    "opmodel": ("AI operating model & funding", "COO / Transformation Office", "Central platform team, business sponsors, benefit tracking"),
    "adoption": ("Change management & training", "Business unit heads", "Champions network, training, usage dashboards"),
}
GATE_RISK_THRESHOLD = 3.5
GATE_MONTHS = 1
SCALE_MONTHS = 6
VALIDATE_MONTHS = 2
FOUNDATION_BASE_MONTHS, FOUNDATION_PER_LEVEL = 3, 3

T_FOUNDATION, T_VALIDATION, T_GATE = "Capability foundation", "Validation", "Governance gate"
T_PLATFORM, T_RESOURCE, T_SEQUENCE = "Shared platform (planning assumption)", "Pilot-capacity limit", "Scale after pilot"

# Optional dependencies between use cases. They are planning assumptions about reuse, not findings about any organisation,
# and are off by default. The successor starts only after the predecessor's pilot finishes.
EXTRA_DEPENDENCIES = {
    "uc2<-uc1": ("Agent assist reuses the knowledge-assistant retrieval layer and content", "uc2", "uc1"),
    "uc3<-uc1": ("Document extraction reuses the knowledge-assistant model platform and PII controls", "uc3", "uc1"),
}


def steady_net_monthly(cfg: Config, uc: str) -> float:
    """Steady-state net benefit per month in $M on the selected basis: what one month of delay defers (indicative)."""
    v = value_case(cfg, uc)
    r1 = cfg.g()["ramp_y1"]
    steady = v["cash_benefits"][0] / r1 + (v["capacity_benefits"][0] / r1 if cfg.basis == "total" else 0.0)
    return (steady - v["run_steady"]) / 12 / 1e6


def roadmap(cfg: Config, prio: pd.DataFrame | None = None, start: date = date(2027, 1, 1)) -> dict:
    """Build the task graph and schedule.

    Rules:
    1. Only positive-NPV opportunities (selected basis) are scheduled; the rest are held for re-testing.
    2. A required capability is MET, a GAP (assessed below the level) or UNKNOWN (not assessed). A gap creates a foundation task,
       unknown creates a short validation task. A use case cannot start before those finish.
    3. High-risk use cases (effective risk >= 3.5) pass a one-month governance gate first.
    4. Optional planning dependencies (cfg.extra_deps) delay a use case until another use case's pilot has finished.
    5. At most cfg.max_parallel pilots run at once, in priority order; a delayed pilot records which pilot it waited for.
    6. Scale follows the pilot.
    """
    prio = prio if prio is not None else priority_table(cfg)
    scores = scores_for(cfg.company)
    sched = prio[prio["NPV ($M)"] > 0]
    held = prio[prio["NPV ($M)"] <= 0]
    notes: list[str] = []

    tasks: dict[str, dict] = {}

    def new(name, kind, stage, owner, st, dur, preds, depends, risk, success, why, uc=None):
        tid = f"T{len(tasks) + 1:02d}"
        tasks[tid] = {"id": tid, "name": name, "kind": kind, "stage": stage, "owner": owner, "start": st, "dur": dur, "preds": preds,
                      "depends": depends, "risk": risk, "success": success, "why": why, "uc": uc}
        return tid

    fin = lambda tid: tasks[tid]["start"] + tasks[tid]["dur"]

    # ---- foundations and validation, from the capabilities the scheduled use cases need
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
    dim_task: dict[str, tuple[str, str]] = {}
    for dim, n in needed.items():
        name, owner, success = ENABLERS[dim]
        if n["kind"] == "gap":
            dur = FOUNDATION_BASE_MONTHS + FOUNDATION_PER_LEVEL * n["gap"]
            tid = new(name, "Foundation", "Build foundation", owner, 0, dur, [], "Executive sponsorship",
                      f"Assessed level {scores[dim]} is below the level required by scheduled use cases", success,
                      f"{DIM_LABEL[dim]} assessed at level {scores[dim]}; scheduled use cases need level {n['req']}")
            dim_task[dim] = (tid, T_FOUNDATION)
        else:
            tid = new(f"Validate {DIM_LABEL[dim]} capability (internal assessment)", "Validation", "Validate", owner, 0, VALIDATE_MONTHS, [],
                      "Access to internal data", "Public evidence is insufficient; the capability may already be adequate or may need a foundation build",
                      "Internal assessment completed and level agreed", f"{DIM_LABEL[dim]} was not assessable from public evidence")
            dim_task[dim] = (tid, T_VALIDATION)

    # ---- optional planning dependencies that actually apply
    active: dict[str, list[str]] = {}
    for key in cfg.extra_deps:
        if key not in EXTRA_DEPENDENCIES:
            continue
        label, succ, pred = EXTRA_DEPENDENCIES[key]
        if succ not in set(sched["uc"]):
            notes.append(f"Ignored '{label}': {USE_CASES[succ]['short']} is not scheduled.")
        elif pred not in set(sched["uc"]):
            notes.append(f"Ignored '{label}': {USE_CASES[pred]['short']} is not scheduled, so nothing is waited for.")
        elif COMPANIES[cfg.company]["signals"][pred][0] == "live":
            notes.append(f"Ignored '{label}': public sources show {USE_CASES[pred]['short']} already live at scale, so the platform is assumed to exist.")
        else:
            active.setdefault(succ, []).append(pred)

    # ---- schedule use cases in priority order, respecting planning dependencies and the pilot cap
    remaining = list(sched["uc"])
    pilots: list[tuple[int, int, str]] = []
    pilot_task: dict[str, str] = {}
    rows = {r["uc"]: r for _, r in sched.iterrows()}
    while remaining:
        uc = next(u for u in remaining if all(p in pilot_task for p in active.get(u, [])))
        remaining.remove(uc)
        r, u = rows[uc], USE_CASES[uc]
        preds = [dim_task[d] for d in u["requires"] if d in dim_task] + [(pilot_task[p], T_PLATFORM) for p in active.get(uc, [])]
        ready = max([fin(t) for t, _ in preds] + [0])
        gate = GATE_MONTHS if r["Effective risk (1-5)"] >= GATE_RISK_THRESHOLD else 0
        waits = [d for d in u["requires"] if d in dim_task]
        dep_text = u["depends"] + ("; " + ", ".join(DIM_LABEL[d] for d in waits) + " work" if waits else "") + \
            ("; " + ", ".join(USE_CASES[p]["short"] + " pilot" for p in active.get(uc, [])) if uc in active else "")
        gate_id = None
        if gate:
            gate_id = new(f"{u['short']}: risk review", "Use case", "Governance gate", u["owner"], ready, gate, preds, dep_text, u["risks"],
                          "Risk review signed off", f"Effective risk {r['Effective risk (1-5)']:.1f} is at or above {GATE_RISK_THRESHOLD}", uc)
        t0 = ready + gate
        t, dur = t0, u["months_to_value"]
        while sum(1 for a, b, _ in pilots if a < t + dur and t < b) >= cfg.max_parallel:
            t += 1
        blocker = next((tid for a, b, tid in pilots if b == t), None) if t > t0 else None
        p_preds = ([(gate_id, T_GATE)] if gate_id else list(preds)) + ([(blocker, T_RESOURCE)] if blocker else [])
        why = f"Priority rank {r['Rank']}. " + (f"Waits {ready} months for foundation, validation or platform work. " if ready else "No foundation work required. ")
        if t > t0:
            why += f"Delayed {t - t0} months by the limit of {cfg.max_parallel} parallel pilots."
        pid = new(f"{u['short']}: build & pilot", "Use case", "Pilot", u["owner"], t, dur, p_preds, dep_text, u["risks"], u["kpis"], why, uc)
        pilots.append((t, t + dur, pid))
        pilot_task[uc] = pid
        new(f"{u['short']}: scale", "Use case", "Scale", u["owner"], t + dur, SCALE_MONTHS, [(pid, T_SEQUENCE)], "Pilot meets success measures",
            u["risks"], u["kpis"], "Scale only if the pilot meets its success measures", uc)

    # ---- backward pass: latest dates that do not delay the end
    end = max([fin(t) for t in tasks] + [0])
    succs: dict[str, list[str]] = {t: [] for t in tasks}
    for tid, t in tasks.items():
        for p, _ in t["preds"]:
            succs[p].append(tid)
    late_finish: dict[str, int] = {}
    for tid in reversed(list(tasks)):                       # edges always run from earlier to later task IDs
        late_finish[tid] = min([late_finish[s] - tasks[s]["dur"] for s in succs[tid]] + [end])

    ts = lambda m: pd.Timestamp(start) + pd.DateOffset(months=int(m))
    cod = {uc: steady_net_monthly(cfg, uc) for uc in rows}
    plan_rows, edge_rows = [], []
    for tid, t in tasks.items():
        slack = late_finish[tid] - t["dur"] - t["start"]
        plan_rows.append({
            "ID": tid, "Workstream": t["name"], "Type": t["kind"], "Stage": t["stage"], "Owner": t["owner"],
            "Start month": t["start"], "Duration (months)": t["dur"], "Finish month": t["start"] + t["dur"],
            "Start": ts(t["start"]), "Finish": ts(t["start"] + t["dur"]),
            "Predecessors": ", ".join(p for p, _ in t["preds"]) or "none",
            "Dependency types": ", ".join(dict.fromkeys(k for _, k in t["preds"])) or "none",
            "Depends on": t["depends"], "Key risk": t["risk"], "Success measure": t["success"], "Why here": t["why"],
            "Latest start month": late_finish[tid] - t["dur"], "Latest finish month": late_finish[tid], "Slack (months)": slack,
            "Critical": slack == 0, "Cost of delay ($M/month)": cod.get(t["uc"]) if t["stage"] in ("Pilot", "Scale", "Governance gate") else None,
            "uc": t["uc"]})
        for p, kind in t["preds"]:
            edge_rows.append({"From": p, "To": tid, "Type": kind, "From name": tasks[p]["name"], "To name": t["name"]})
    plan = pd.DataFrame(plan_rows)
    edges = pd.DataFrame(edge_rows, columns=["From", "To", "Type", "From name", "To name"])

    # ---- traceability: capability requirement -> roadmap action
    trace = []
    for _, r in prio.iterrows():
        u = USE_CASES[r["uc"]]
        for dim, lvl in u["requires"].items():
            sc = scores[dim]
            status = "Unknown (not assessed)" if sc is None else ("Met" if sc >= lvl else "Gap")
            action = "None" if status == "Met" else "Validate internally" if status.startswith("Unknown") else "Build foundation"
            trace.append({"Rank": r["Rank"], "Use case": u["name"], "Requires": DIM_LABEL[dim], "Required level": lvl,
                          "Assessed level": sc if sc is not None else "n/a", "Status": status,
                          "Roadmap action": action if r["NPV ($M)"] > 0 else "Not scheduled (negative NPV)"})

    held_rows = []
    for _, r in held.iterrows():
        drv, _ = key_driver(cfg, r["uc"])
        held_rows.append({"Rank": r["Rank"], "Use case": r["Use case"], "NPV ($M)": r["NPV ($M)"],
                          "Why held": "Negative NPV on current assumptions", "Biggest value driver to re-test": drv})

    summary = critical_path(plan, edges)
    summary["notes"] = notes
    return {"plan": plan, "edges": edges, "held": pd.DataFrame(held_rows), "trace": pd.DataFrame(trace), "summary": summary,
            "label": "Rules-based planning heuristic. It is not an optimised or validated schedule."}


def critical_path(plan: pd.DataFrame, edges: pd.DataFrame) -> dict:
    """Project length and one longest chain of zero-slack tasks (there can be several)."""
    if plan.empty:
        return {"project_months": 0, "path_ids": [], "path": [], "n_critical": 0, "n_tasks": 0}
    end = int(plan["Finish month"].max())
    crit = plan[plan["Critical"]]
    by_id = plan.set_index("ID")
    cur = crit[crit["Finish month"] == end].iloc[-1]["ID"]
    path = [cur]
    while True:
        preds = edges[edges["To"] == cur]["From"].tolist()
        cands = [p for p in preds if by_id.loc[p, "Critical"] and by_id.loc[p, "Finish month"] == by_id.loc[cur, "Start month"]]
        if not cands:
            break
        cur = cands[0]
        path.append(cur)
    path.reverse()
    return {"project_months": end, "path_ids": path, "path": [by_id.loc[i, "Workstream"] for i in path],
            "n_critical": int(plan["Critical"].sum()), "n_tasks": len(plan)}


def slip_impact(result: dict, task_id: str, months: int) -> dict:
    """Slip one task by `months` and recompute every date through the same graph.

    Tasks with predecessors start when the last predecessor finishes; tasks without predecessors keep their start.
    Value deferred = months of shift in a use case's scale start x its steady-state monthly net benefit (indicative)."""
    plan, edges = result["plan"], result["edges"]
    dur = dict(zip(plan["ID"], plan["Duration (months)"]))
    base_start = dict(zip(plan["ID"], plan["Start month"]))
    dur[task_id] += months
    new_start: dict[str, int] = {}
    for tid in plan["ID"]:                                   # IDs are in dependency order
        preds = edges[edges["To"] == tid]["From"].tolist()
        new_start[tid] = max([new_start[p] + dur[p] for p in preds]) if preds else base_start[tid]
    new_end = max(new_start[t] + dur[t] for t in new_start)
    old_end = int(plan["Finish month"].max())
    shifts = plan[["ID", "Workstream", "Stage", "uc", "Start month", "Cost of delay ($M/month)"]].copy()
    shifts["New start month"] = shifts["ID"].map(new_start)
    shifts["New finish month"] = [new_start[i] + dur[i] for i in shifts["ID"]]
    shifts["Start shift (months)"] = shifts["New start month"] - shifts["Start month"]
    moved = shifts[shifts["Start shift (months)"] != 0]
    scale = moved[moved["Stage"] == "Scale"]
    deferred = float((scale["Start shift (months)"] * scale["Cost of delay ($M/month)"].fillna(0)).sum())
    return {"old_end": old_end, "new_end": int(new_end), "delta": int(new_end) - old_end, "moved": moved.reset_index(drop=True),
            "value_deferred_m": deferred, "slack_of_task": int(plan.loc[plan["ID"] == task_id, "Slack (months)"].iloc[0])}
